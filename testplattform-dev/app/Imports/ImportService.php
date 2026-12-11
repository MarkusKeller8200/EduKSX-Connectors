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
 * Escola: Den Massenimport macht Escola selbst (Text einfügen, WF-11); der Assistent prüft vorher mit
 * POST /import/pruefen und setzt danach den Klassenbeginn (POST /klassen/{id}/klassenbeginn), Kontrolle mit
 * GET /schueler?klasse_id=. CMI: POST /kontakte/sync, Kontrolle mit GET /kontakte?fremdkey=.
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
            'schulhaus' => ['Schulhaus', false],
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
            $antwort = $this->expectOk($this->calls->call($user, 'escola', 'POST', '/import/pruefen', ['format' => 'json'], (string) json_encode(['personen' => $personen], JSON_UNESCAPED_UNICODE))['result'], 'Prüfung in Escola');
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
                    $treffer = $this->calls->call($user, 'cmi', 'GET', '/kontakte', ['fremdkey' => $key, 'format' => 'json'])['result'];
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
            $gueltig = $this->validRows($run);
            $bericht['einfuegen'] = ImportFile::pasteText($run->columns ?? [], $gueltig);
            $bericht['einfuegen_zeilen'] = count($gueltig);
            if ($run->target_ref !== null && $run->target_ref !== '') {
                $bericht['probelauf'] = $this->expectOk($this->calls->call($user, 'escola', 'POST', '/klassen/'.rawurlencode($run->target_ref).'/klassenbeginn', ['probelauf' => 'true'], '{"ab":"eintritt"}')['result'], 'Probelauf Klassenbeginn');
            }
        } else {
            $bericht['probelauf'] = $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/kontakte/sync', ['probelauf' => 'true'], $this->cmiBody($run))['result'], 'Probelauf Kontakte-Sync');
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
        if (config('testplattform.import_four_eyes', true) && in_array($approver->id, [$run->approval_requested_by, $run->created_by], true)) {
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
            if ($run->target_ref !== null && $run->target_ref !== '') {
                $pfad = '/klassen/'.rawurlencode($run->target_ref).'/klassenbeginn';
                $this->expectOk($this->calls->call($user, 'escola', 'POST', $pfad, ['probelauf' => 'true'], '{"ab":"eintritt"}')['result'], 'Probelauf Klassenbeginn');
                $bericht['ausgefuehrt'] = $this->expectOk($this->calls->call($user, 'escola', 'POST', $pfad, [], '{"ab":"eintritt"}', true)['result'], 'Klassenbeginn setzen');
            }
        } else {
            $body = $this->cmiBody($run);
            $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/kontakte/sync', ['probelauf' => 'true'], $body)['result'], 'Probelauf Kontakte-Sync');
            $bericht['ausgefuehrt'] = $this->expectOk($this->calls->call($user, 'cmi', 'POST', '/kontakte/sync', [], $body, true)['result'], 'Kontakte-Sync');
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
                $daten = $this->expectOk($this->calls->call($user, 'escola', 'GET', '/schueler', ['klasse_id' => (string) $run->target_ref, 'refresh' => 'true'])['result'], 'Kontrolle lesen');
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
                $daten = $this->calls->call($user, 'cmi', 'GET', '/kontakte', ['fremdkey' => (string) ($r['fremdkey'] ?? ''), 'format' => 'json'])['result']->decoded();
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
