<?php

namespace App\Imports;

use App\Connectors\CallResult;
use App\Connectors\CallService;
use App\Connectors\ConnectionManager;
use App\Models\ApiConnection;
use App\Models\AuditEntry;
use App\Models\ImportRun;
use App\Models\User;
use App\Support\Notifier;
use Illuminate\Validation\ValidationException;

/**
 * Import-Assistent (#214 Escola, #215 CMI): Zuordnen, Prüfen, Probelauf, Freigabe, Ausführen, Kontrolle. Alle Aufrufe
 * laufen über CallService (Schreibschutz, Protokoll). Live geschrieben wird nur mit Freigabe und im Import-Modus.
 *
 * Escola, zwei Wege (E4, Entscheid 11.12.2026): «text» – den Massenimport macht Escola selbst (Text einfügen, WF-11);
 * «api» – der Assistent legt jede Schüler:in mit POST /api/v1/students an und verknüpft die Eltern-Zeilen darunter mit
 * POST /api/v1/students/{id}/guardians. Beide prüfen vorher mit POST /api/v1/import/validate und setzen danach den Klassenbeginn
 * (POST /api/v1/classes/{id}/class-start), Kontrolle mit GET /api/v1/students?klasse_id=.
 * CMI: POST /api/v1/contacts/sync, Kontrolle mit GET /api/v1/contacts?fremdkey=.
 */
class ImportService
{
    /** Zielfelder je API: Feld => [Bezeichnung, Pflicht] */
    public const FIELDS = [
        'escola' => [
            'nachname' => ['Nachname', true],
            'vorname' => ['Vorname', true],
            'geschlecht' => ['Geschlecht (w, m, d)', true],
            'art' => ['Art (schueler oder eltern)', false],
            'schulhaus' => ['Schulhaus (Pflicht beim Weg «per API»)', false],
            'funktion' => ['Funktion der Bezugsperson (Mutter, Vater …)', false],
        ],
        'cmi' => [
            'fremdkey' => ['Fremdschlüssel (z. B. escola-650)', true],
            'name' => ['Name', true],
            'vorname' => ['Vorname', false],
            'geburtsdatum' => ['Geburtsdatum (JJJJ-MM-TT)', false],
            'email' => ['E-Mail geschäftlich', false],
            'email2' => ['E-Mail privat', false],
            'natel' => ['Natel', false],
        ],
    ];

    public function __construct(
        private readonly CallService $calls,
        private readonly ConnectionManager $connections,
        private readonly Notifier $notifier,
    ) {}

    /**
     * Vorschlag der Zuordnung: gleiche oder ähnliche Spaltennamen.
     *
     * @param  list<string>  $columns
     * @return array<string, string>
     */
    public static function guessMapping(string $api, array $columns): array
    {
        $aus = [];
        foreach (array_keys(self::FIELDS[$api] ?? []) as $feld) {
            foreach ($columns as $c) {
                $n = strtolower(preg_replace('/[^a-z0-9]/i', '', $c) ?? '');
                if ($n === $feld || str_starts_with($n, $feld) || ($feld === 'name' && $n === 'nachname')) {
                    $aus[$feld] = $c;
                    break;
                }
            }
        }

        return $aus;
    }

    /** @param array<string, string> $mapping */
    public function saveMapping(ImportRun $run, array $mapping): void
    {
        $spalten = $run->columns ?? [];
        $felder = self::FIELDS[$run->api] ?? [];
        $sauber = [];
        foreach ($felder as $feld => [$label, $pflicht]) {
            $spalte = $mapping[$feld] ?? '';
            if ($spalte !== '' && in_array($spalte, $spalten, true)) {
                $sauber[$feld] = $spalte;
            } elseif ($pflicht) {
                throw ValidationException::withMessages(['mapping.'.$feld => '«'.$label.'» braucht eine Spalte.']);
            }
        }
        $run->forceFill(['mapping' => $sauber, 'step' => 3, 'status' => 'entwurf', 'check_result' => null])->save();
    }

    /** @return list<array<string, string>> Zeilen als Zielfelder */
    public function records(ImportRun $run): array
    {
        $index = array_flip($run->columns ?? []);
        $aus = [];
        foreach ($run->rows ?? [] as $z) {
            $r = [];
            foreach ((array) $run->mapping as $feld => $spalte) {
                $r[$feld] = trim((string) ($z[$index[$spalte] ?? -1] ?? ''));
            }
            $aus[] = $r;
        }

        return $aus;
    }

    public function check(ImportRun $run, User $user): void
    {
        $records = $this->records($run);
        $ergebnis = [];
        if ($run->api === 'escola') {
            $personen = array_map(fn ($r) => array_filter([
                'nachname' => $r['nachname'] ?? '',
                'vorname' => $r['vorname'] ?? '',
                'geschlecht' => strtolower(substr($r['geschlecht'] ?? '', 0, 1)),
                'art' => in_array(strtolower($r['art'] ?? ''), ['eltern', 'elternteil', 'bezugsperson'], true) ? 'eltern' : 'schueler',
                'schulhaus' => ($r['schulhaus'] ?? '') !== '' ? $r['schulhaus'] : null,
            ], fn ($v) => $v !== null), $records);
            $antwort = $this->expectOk($this->calls->call($user, 'escola', 'POST', '/api/v1/import/validate', ['format' => 'json'], (string) json_encode(['personen' => $personen], JSON_UNESCAPED_UNICODE))['result'], 'Prüfung in Escola');
            $liste = is_array($antwort) ? (array_is_list($antwort) ? $antwort : (array) ($antwort['zeilen'] ?? $antwort['ergebnis'] ?? [])) : [];
            foreach ($records as $i => $r) {
                $e = is_array($liste[$i] ?? null) ? $liste[$i] : [];
                $status = (string) ($e['status'] ?? 'neu');
                $ergebnis[] = [
                    'zeile' => $i + 2,
                    'name' => trim(($r['nachname'] ?? '').' '.($r['vorname'] ?? '')),
                    'art' => $personen[$i]['art'],
                    'status' => $status,
                    'fehler' => array_values(array_map('strval', (array) ($e['fehler'] ?? []))),
                    'duplikate' => array_values(array_map(fn ($d) => is_array($d) ? trim(($d['id'] ?? '').' '.($d['name'] ?? '')) : (string) $d, (array) ($e['duplikate'] ?? []))),
                ];
            }
        } else {
            $gesehen = [];
            foreach ($records as $i => $r) {
                $fehler = [];
                $key = $r['fremdkey'] ?? '';
                if ($key === '') {
                    $fehler[] = 'Fremdschlüssel fehlt';
                } elseif (isset($gesehen[$key])) {
                    $fehler[] = 'Fremdschlüssel doppelt (Zeile '.$gesehen[$key].')';
                }
                if (($r['name'] ?? '') === '') {
                    $fehler[] = 'Name fehlt';
                }
                $gesehen[$key] = $i + 2;
                $status = $fehler !== [] ? 'fehler' : 'neu';
                if ($fehler === [] && $i < 200) {
                    $treffer = $this->calls->call($user, 'cmi', 'GET', '/api/v1/contacts', ['fremdkey' => $key, 'format' => 'json'])['result'];
                    $daten = $treffer->ok() ? $treffer->decoded() : null;
                    if (is_array($daten) && array_is_list($daten) && $daten !== [] && ! ($daten[0]['simulation'] ?? false)) {
                        $status = 'vorhanden';
                    }
                }
                $ergebnis[] = ['zeile' => $i + 2, 'name' => trim(($r['name'] ?? '').' '.($r['vorname'] ?? '')), 'art' => 'kontakt', 'status' => $status, 'fehler' => $fehler, 'duplikate' => []];
            }
        }
        $run->forceFill(['check_result' => ['rows' => $ergebnis, 'counts' => self::count($ergebnis), 'at' => now()->toIso8601String()], 'step' => 3, 'status' => 'geprueft'])->save();
        $this->audit($run, $user, 'geprüft');
    }

    public function dryRun(ImportRun $run, User $user): void
    {
        if ($run->check_result === null) {
            throw ValidationException::withMessages(['import' => 'Zuerst prüfen.']);
        }
        $bericht = (array) ($run->report ?? []);
        if ($run->api === 'escola') {
            if ($run->method === 'api') {
                $plan = $this->apiPlan($run);
                if ($plan['fehler'] !== []) {
                    throw ValidationException::withMessages(['import' => implode(' ', array_slice($plan['fehler'], 0, 5))]);
                }
                $bericht['plan'] = ['schueler' => count($plan['schueler']), 'bezugspersonen' => array_sum(array_map(fn ($s) => count($s['eltern']), $plan['schueler'])), 'uebersprungen' => $plan['uebersprungen']];
                unset($bericht['einfuegen'], $bericht['einfuegen_zeilen']);
            } else {
                $gueltig = $this->validRows($run);
                $bericht['einfuegen'] = ImportFile::pasteText($run->columns ?? [], $gueltig);
                $bericht['einfuegen_zeilen'] = count($gueltig);
                unset($bericht['plan']);
            }
            if ($run->target_ref !== null && $run->target_ref !== '') {
                $bericht['probelauf'] = $this->expectOk($this->calls->call($user, 'escola', 'POST', '/api/v1/classes/'.rawurlencode($run->target_ref).'/class-start', ['probelauf' => 'true'], '{"ab":"eintritt"}')['result'], 'Probelauf Klassenbeginn');
            }
        } else {
            $bericht['probelauf'] = $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/api/v1/contacts/sync', ['probelauf' => 'true'], $this->cmiBody($run))['result'], 'Probelauf Kontakte-Sync');
        }
        $run->forceFill(['report' => $bericht, 'step' => 4])->save();
        $this->audit($run, $user, 'Probelauf');
    }

    public function requestApproval(ImportRun $run, User $user): void
    {
        if ((int) $run->step < 4) {
            throw ValidationException::withMessages(['import' => 'Zuerst den Probelauf ausführen.']);
        }
        $run->forceFill(['approval_requested_by' => $user->id, 'status' => 'freigabe_angefragt'])->save();
        $this->audit($run, $user, 'Freigabe angefragt');
        $this->notifier->importApprovalRequested($run, $user);
    }

    public function approve(ImportRun $run, User $approver): void
    {
        if ($run->status !== 'freigabe_angefragt') {
            throw ValidationException::withMessages(['import' => 'Es ist keine Freigabe angefragt.']);
        }
        if (config('testplattform.import_four_eyes', false) && in_array($approver->id, [$run->approval_requested_by, $run->created_by], true)) {
            throw ValidationException::withMessages(['import' => 'Vier-Augen: Freigeben muss eine andere Person.']);
        }
        $run->forceFill(['approved_by' => $approver->id, 'approved_at' => now(), 'status' => 'freigegeben', 'step' => 5])->save();
        $this->audit($run, $approver, 'freigegeben');
        $this->notifier->importApproved($run, $approver, User::query()->find($run->approval_requested_by));
    }

    /** Ausführen: in Simulation immer, live nur im Import-Modus dieses Imports. */
    public function execute(ImportRun $run, User $user): void
    {
        if (! $run->isApproved()) {
            throw ValidationException::withMessages(['import' => 'Der Import ist nicht freigegeben.']);
        }
        $c = $this->connections->get($run->api);
        if ($c->isLive() && ($c->effectiveMode() !== ApiConnection::LIVE_WRITE || $c->write_scope !== 'import' || $c->import_run_id !== $run->id)) {
            throw ValidationException::withMessages(['import' => 'Zuerst «Live schreiben» im Import-Modus für diesen Import einschalten.']);
        }
        $bericht = (array) ($run->report ?? []);
        if ($run->api === 'escola') {
            if ($run->method === 'api') {
                $bericht['angelegt'] = $this->executeViaApi($run, $user);
            }
            if ($run->target_ref !== null && $run->target_ref !== '') {
                $pfad = '/api/v1/classes/'.rawurlencode($run->target_ref).'/class-start';
                $this->expectOk($this->calls->call($user, 'escola', 'POST', $pfad, ['probelauf' => 'true'], '{"ab":"eintritt"}')['result'], 'Probelauf Klassenbeginn');
                $bericht['ausgefuehrt'] = $this->expectOk($this->calls->call($user, 'escola', 'POST', $pfad, [], '{"ab":"eintritt"}', true)['result'], 'Klassenbeginn setzen');
            }
        } else {
            $body = $this->cmiBody($run);
            $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/api/v1/contacts/sync', ['probelauf' => 'true'], $body)['result'], 'Probelauf Kontakte-Sync');
            $bericht['ausgefuehrt'] = $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/api/v1/contacts/sync', [], $body, true)['result'], 'Kontakte-Sync');
        }
        $run->forceFill(['report' => $bericht, 'executed_at' => now(), 'status' => 'ausgefuehrt'])->save();
        $this->audit($run, $user, 'ausgeführt');
    }

    /** Kontrolle durch erneutes Lesen, Bericht mit Zählern, Personendaten der Datei löschen, Mail. */
    public function control(ImportRun $run, User $user): void
    {
        if ($run->executed_at === null) {
            throw ValidationException::withMessages(['import' => 'Zuerst ausführen.']);
        }
        $records = $this->records($run);
        $gefunden = 0;
        $fehlend = [];
        if ($run->api === 'escola') {
            $soll = array_filter($records, fn ($r) => ! in_array(strtolower($r['art'] ?? ''), ['eltern', 'elternteil', 'bezugsperson'], true));
            $ist = [];
            if ($run->target_ref !== null && $run->target_ref !== '') {
                $daten = $this->expectOk($this->calls->call($user, 'escola', 'GET', '/api/v1/students', ['klasse_id' => (string) $run->target_ref, 'refresh' => 'true'])['result'], 'Kontrolle lesen');
                foreach (is_array($daten) && array_is_list($daten) ? $daten : [] as $s) {
                    if (is_array($s)) {
                        $ist[mb_strtolower(trim(($s['nachname'] ?? '').' '.($s['vorname'] ?? '')))] = true;
                    }
                }
            }
            foreach ($soll as $r) {
                $k = mb_strtolower(trim(($r['nachname'] ?? '').' '.($r['vorname'] ?? '')));
                isset($ist[$k]) ? $gefunden++ : $fehlend[] = $k;
            }
            $zaehler = ['Schüler:innen in der Datei' => count($soll), 'in der Klasse gefunden' => $gefunden, 'nicht gefunden' => count($fehlend)];
        } else {
            foreach (array_slice($records, 0, 200) as $r) {
                $daten = $this->calls->call($user, 'cmi', 'GET', '/api/v1/contacts', ['fremdkey' => (string) ($r['fremdkey'] ?? ''), 'format' => 'json'])['result']->decoded();
                is_array($daten) && $daten !== [] ? $gefunden++ : $fehlend[] = (string) ($r['fremdkey'] ?? '');
            }
            $zaehler = ['Kontakte in der Datei' => count($records), 'in CMI gefunden' => $gefunden, 'nicht gefunden' => count($fehlend)];
        }
        $bericht = (array) ($run->report ?? []);
        unset($bericht['einfuegen']);
        $bericht['kontrolle'] = ['zaehler' => $zaehler, 'fehlend' => count($fehlend), 'at' => now()->toIso8601String()];
        // Personendaten der Datei nach Abschluss löschen (nur Zähler bleiben)
        $run->forceFill(['report' => $bericht, 'status' => 'abgeschlossen', 'rows' => null, 'columns' => null, 'check_result' => ['counts' => $run->check_result['counts'] ?? []]])->save();
        $this->audit($run, $user, 'abgeschlossen');
        $this->notifier->importFinished($run, $user, $zaehler);
        if ($this->connections->get($run->api)->import_run_id === $run->id) {
            $this->connections->endWrite($run->api, $user);
        }
    }

    /**
     * Plan für den Weg «per API»: Schüler:innen mit ihren Eltern-Zeilen (Eltern stehen direkt unter dem Kind).
     * Zeilen mit Fehler, vorhandene und mögliche Duplikate werden übersprungen.
     *
     * @return array{schueler: list<array{zeile: int, daten: array<string, string>, eltern: list<array{zeile: int, daten: array<string, string>}>}>, uebersprungen: int, fehler: list<string>}
     */
    private function apiPlan(ImportRun $run): array
    {
        $status = [];
        foreach ((array) ($run->check_result['rows'] ?? []) as $r) {
            $status[(int) $r['zeile'] - 2] = (string) ($r['status'] ?? 'neu');
        }
        $plan = ['schueler' => [], 'uebersprungen' => 0, 'fehler' => []];
        $aktuell = null;
        foreach ($this->records($run) as $i => $r) {
            $eltern = in_array(strtolower($r['art'] ?? ''), ['eltern', 'elternteil', 'bezugsperson'], true);
            $ok = ($status[$i] ?? 'neu') === 'neu';
            if (! $eltern) {
                $aktuell = null;
                if (! $ok) {
                    $plan['uebersprungen']++;

                    continue;
                }
                if (trim($r['schulhaus'] ?? '') === '') {
                    $plan['fehler'][] = 'Zeile '.($i + 2).': Schulhaus fehlt (Pflicht beim Weg «per API»).';

                    continue;
                }
                $plan['schueler'][] = ['zeile' => $i + 2, 'daten' => $r, 'eltern' => []];
                $aktuell = array_key_last($plan['schueler']);
            } elseif ($aktuell === null || ! $ok) {
                $plan['uebersprungen']++;
                if ($aktuell === null && $ok) {
                    $plan['fehler'][] = 'Zeile '.($i + 2).': Eltern-Zeile ohne Schüler:in darüber.';
                }
            } else {
                $plan['schueler'][$aktuell]['eltern'][] = ['zeile' => $i + 2, 'daten' => $r];
            }
        }

        return $plan;
    }

    /**
     * Weg «per API»: jede Schüler:in anlegen (in die Klasse, sonst ohne Klasse), dann ihre Eltern als Bezugspersonen.
     * Ein Fehler bricht nicht ab; der Bericht zählt angelegt, Duplikate und Fehler.
     *
     * @return array<string, mixed>
     */
    private function executeViaApi(ImportRun $run, User $user): array
    {
        $plan = $this->apiPlan($run);
        if ($plan['fehler'] !== []) {
            throw ValidationException::withMessages(['import' => implode(' ', array_slice($plan['fehler'], 0, 5))]);
        }
        @set_time_limit(0);
        $aus = ['schueler' => 0, 'bezugspersonen' => 0, 'duplikate' => 0, 'fehler' => []];
        $klasse = $run->target_ref !== null && $run->target_ref !== '' ? (int) $run->target_ref : null;
        foreach ($plan['schueler'] as $s) {
            $d = $s['daten'];
            $body = array_filter([
                'nachname' => trim($d['nachname'] ?? ''), 'vorname' => trim($d['vorname'] ?? ''),
                'geschlecht' => strtolower(substr(trim($d['geschlecht'] ?? ''), 0, 1)),
                'schulhaus' => trim($d['schulhaus'] ?? ''), 'klasse_id' => $klasse,
            ], fn ($v) => $v !== null);
            $res = $this->calls->call($user, 'escola', 'POST', '/api/v1/students', [], (string) json_encode($body, JSON_UNESCAPED_UNICODE), true)['result'];
            $antwort = $res->decoded();
            $id = is_array($antwort) ? ($antwort['id'] ?? null) : null;
            if ($res->status === 409) {
                $aus['duplikate']++;

                continue;
            }
            if (! $res->ok() || ! is_scalar($id)) {
                $aus['fehler'][] = 'Zeile '.$s['zeile'].': Status '.$res->status;

                continue;
            }
            $aus['schueler']++;
            foreach ($s['eltern'] as $e) {
                $ed = $e['daten'];
                $eb = array_filter([
                    'nachname' => trim($ed['nachname'] ?? ''), 'vorname' => trim($ed['vorname'] ?? ''),
                    'geschlecht' => strtolower(substr(trim($ed['geschlecht'] ?? ''), 0, 1)),
                    'funktion' => trim($ed['funktion'] ?? '') !== '' ? trim($ed['funktion']) : null,
                ], fn ($v) => $v !== null);
                $r = $this->calls->call($user, 'escola', 'POST', '/api/v1/students/'.rawurlencode((string) $id).'/guardians', [], (string) json_encode($eb, JSON_UNESCAPED_UNICODE), true)['result'];
                if ($r->ok()) {
                    $aus['bezugspersonen']++;
                } elseif ($r->status === 409) {
                    $aus['duplikate']++;
                } else {
                    $aus['fehler'][] = 'Zeile '.$e['zeile'].': Status '.$r->status;
                }
            }
        }
        $aus['fehler'] = array_slice($aus['fehler'], 0, 50);

        return $aus;
    }

    /** @return list<list<string>> Zeilen ohne Fehler (für den Escola-Import) */
    private function validRows(ImportRun $run): array
    {
        $fehler = [];
        foreach ((array) ($run->check_result['rows'] ?? []) as $r) {
            if (($r['status'] ?? '') === 'fehler') {
                $fehler[(int) $r['zeile'] - 2] = true;
            }
        }

        return array_values(array_filter($run->rows ?? [], fn ($z, $i) => ! isset($fehler[$i]), ARRAY_FILTER_USE_BOTH));
    }

    private function cmiBody(ImportRun $run): string
    {
        $fehler = [];
        foreach ((array) ($run->check_result['rows'] ?? []) as $r) {
            if (($r['status'] ?? '') === 'fehler') {
                $fehler[(int) $r['zeile'] - 2] = true;
            }
        }
        $kontakte = [];
        foreach ($this->records($run) as $i => $r) {
            if (! isset($fehler[$i])) {
                $kontakte[] = array_filter($r + ['subjektart' => 'Natürlich'], fn ($v) => $v !== '');
            }
        }

        return (string) json_encode(['kontakte' => $kontakte], JSON_UNESCAPED_UNICODE);
    }

    /**
     * @param  list<array<string, mixed>>  $rows
     * @return array<string, int>
     */
    private static function count(array $rows): array
    {
        $aus = ['total' => count($rows), 'neu' => 0, 'vorhanden' => 0, 'moegliche_duplikate' => 0, 'fehler' => 0];
        foreach ($rows as $r) {
            $s = (string) $r['status'];
            $aus[$s] = ($aus[$s] ?? 0) + 1;
        }

        return $aus;
    }

    private function expectOk(CallResult $r, string $schritt): mixed
    {
        if (! $r->ok()) {
            $d = $r->decoded();
            $meldung = is_array($d) ? (string) ($d['meldung'] ?? $d['detail'] ?? $d['message'] ?? '') : '';
            throw ValidationException::withMessages(['import' => $schritt.': Status '.$r->status.($meldung !== '' ? ' – '.$meldung : '')]);
        }

        return $r->decoded();
    }

    private function audit(ImportRun $run, User $user, string $note): void
    {
        AuditEntry::query()->create([
            'user_id' => $user->id, 'api' => $run->api, 'target' => $this->connections->get($run->api)->isLive() ? 'live' : 'simulation',
            'event' => 'import', 'note' => mb_substr($run->title.': '.$note, 0, 300),
        ]);
    }
}
