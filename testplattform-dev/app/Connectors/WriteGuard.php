<?php

namespace App\Connectors;

use App\Models\ApiConnection;

/**
 * Schreibschutz der Plattform (#211), unabhängig vom Schalter <NAME>_SCHREIBEN der API selbst:
 *
 * - Simulation: alles erlaubt (Attrappe bzw. eigene Testinstanz).
 * - Live lesen: schreibende Endpunkte nur als Probelauf (?probelauf=true), sonst 423.
 * - Live schreiben: ausdrückliche Bestätigung, vorher derselbe Aufruf als Probelauf (sonst 428), nur Testobjekte
 *   (sonst 403) – ausser im freigegebenen Import-Modus.
 * - Endpunkte ohne Probelauf (z. B. Deepsign) brauchen in Live schreiben nur die Bestätigung und ein Testobjekt.
 */
class WriteGuard
{
    public function __construct(private readonly DryRuns $dryRuns) {}

    /**
     * @param  array<string, mixed>  $endpoint
     * @param  array<string, string>  $query
     */
    public function check(ApiConnection $connection, array $endpoint, string $method, string $path, array $query, ?string $body, string $userId, bool $confirmed): ?CallResult
    {
        if (($endpoint['status'] ?? null) === 'planned') {
            return CallResult::blocked(409, 'geplant', '«'.($endpoint['label'] ?? $endpoint['path']).'» ist nur geplant und nicht aufrufbar.');
        }
        if (! PluginRegistry::writes($endpoint)) {
            return null;
        }
        $mode = $connection->effectiveMode();
        if ($mode === ApiConnection::SIMULATION) {
            return null;
        }
        $probelauf = self::isDryRun($query);
        $kannProbelauf = (bool) ($endpoint['probelauf'] ?? false);

        if ($probelauf && $kannProbelauf) {
            return null;
        }
        if ($mode === ApiConnection::LIVE_READ) {
            return CallResult::blocked(423, 'live_lesen', $kannProbelauf
                ? 'Live lesen: schreibende Endpunkte nur als Probelauf. Zum Schreiben «Live schreiben» einschalten.'
                : 'Live lesen: Dieser Endpunkt schreibt und kennt keinen Probelauf. Zum Schreiben «Live schreiben» einschalten.');
        }
        // Live schreiben
        if (! $confirmed) {
            return CallResult::blocked(428, 'bestaetigung_noetig', 'Schreibt live im Fremdsystem. Bitte ausdrücklich bestätigen.');
        }
        $fp = DryRuns::fingerprint($connection->api, $method, $path, $query, $body);
        if ($kannProbelauf && ! $this->dryRuns->has($userId, $fp)) {
            return CallResult::blocked(428, 'probelauf_noetig', 'Zuerst denselben Aufruf als Probelauf senden (gilt '.intdiv((int) config('testplattform.dry_run_valid_seconds', 600), 60).' Minuten).');
        }
        if ($connection->write_scope === 'import') {
            return null;
        }
        $fremd = $this->foreignObjects($connection->api, $endpoint, $path, $body);
        if ($fremd === null) {
            return CallResult::blocked(403, 'kein_testobjekt', 'Kein Testobjekt erkennbar: Live schreiben ist nur mit Testobjekten erlaubt (Anlegen neuer Objekte nur im Import-Modus).');
        }
        if ($fremd !== []) {
            return CallResult::blocked(403, 'kein_testobjekt', 'Nur Testobjekte erlaubt; nicht erlaubt: '.implode(', ', array_slice($fremd, 0, 5)).'.');
        }

        return null;
    }

    /** @param array<string, string> $query */
    public static function isDryRun(array $query): bool
    {
        return in_array(strtolower((string) ($query['probelauf'] ?? '')), ['true', '1', 'ja'], true);
    }

    /**
     * Objekte des Aufrufs, die keine Testobjekte sind; null = gar kein Objekt erkennbar.
     *
     * @param  array<string, mixed>  $endpoint
     * @return list<string>|null
     */
    public function foreignObjects(string $api, array $endpoint, string $path, ?string $body): ?array
    {
        $erlaubt = array_map('strval', (array) config('testplattform.test_objects.'.$api, []));
        $werte = [];
        $idParams = (array) config('testplattform.id_params.'.$api, []);
        foreach (PluginRegistry::pathValues((string) $endpoint['path'], $path) as $name => $wert) {
            if (in_array($name, $idParams, true)) {
                $werte[] = rawurldecode($wert);
            }
        }
        $json = $body !== null && $body !== '' ? json_decode($body, true) : null;
        if (is_array($json)) {
            $werte = array_merge($werte, $this->bodyIds($json, 2));
        }
        if ($werte === []) {
            return null;
        }

        return array_values(array_unique(array_filter($werte, fn ($w) => ! in_array($w, $erlaubt, true))));
    }

    /**
     * @param  array<mixed>  $daten
     * @return list<string>
     */
    private function bodyIds(array $daten, int $tiefe): array
    {
        $felder = (array) config('testplattform.id_fields', []);
        $aus = [];
        foreach ($daten as $k => $v) {
            if (is_string($k) && in_array($k, $felder, true)) {
                foreach (is_array($v) ? $v : [$v] as $x) {
                    if (is_scalar($x) && (string) $x !== '') {
                        $aus[] = (string) $x;
                    }
                }
            } elseif (is_array($v) && $tiefe > 0) {
                $aus = array_merge($aus, $this->bodyIds($v, $tiefe - 1));
            }
        }

        return $aus;
    }
}
