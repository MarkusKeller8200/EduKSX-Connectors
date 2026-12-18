<?php

namespace App\Connectors;

/**
 * Eingebaute Attrappe für «Simulation» (#211): antwortet ohne Fremdsystem aus der Beschreibung des Endpunkts. Zeigt
 * offen, dass es eine Attrappe ist; Inhalte sind nur Beispiele bzw. die eigene Eingabe.
 */
class MockResponder
{
    /**
     * @param  array<string, mixed>  $endpoint
     * @param  array<string, string>  $query
     */
    public function respond(array $endpoint, string $method, string $path, array $query, ?string $body): CallResult
    {
        $eingabe = $body !== null && $body !== '' ? json_decode($body, true) : null;
        $probelauf = in_array(strtolower($query['probelauf'] ?? ''), ['true', '1', 'ja'], true);
        $pfad = (string) $endpoint['path'];

        if (str_ends_with($pfad, '/api/v1/auth/login') || str_ends_with($pfad, '/api/v1/auth/2fa')) {
            return CallResult::json(200, ['status' => 'angemeldet', 'session' => 'sim-'.bin2hex(random_bytes(8)), 'simulation' => true]);
        }
        if ($pfad === '/api/v1/status' || str_ends_with($pfad, '/api/v1/auth/status')) {
            return CallResult::json(200, ['status' => 'ok', 'angemeldet' => true, 'simulation' => true]);
        }

        // Vorprüfung einer Importliste (Escola): jede Zeile «neu», Pflichtfelder geprüft
        if (str_ends_with($pfad, '/api/v1/import/validate')) {
            $personen = is_array($eingabe) && is_array($eingabe['personen'] ?? null) ? $eingabe['personen'] : [];

            return CallResult::json(200, ['simulation' => true, 'zeilen' => array_map(function ($p): array {
                $p = is_array($p) ? $p : [];
                $fehler = [];
                foreach (['nachname', 'vorname', 'geschlecht'] as $f) {
                    if (trim((string) ($p[$f] ?? '')) === '') {
                        $fehler[] = $f.' fehlt';
                    }
                }

                return ['status' => $fehler === [] ? 'neu' : 'fehler', 'fehler' => $fehler, 'duplikate' => []];
            }, array_values($personen))]);
        }

        // Escola: Schüler:in bzw. Bezugsperson anlegen – mit erfundener ID, damit der Import «per API» weiterläuft
        if (strtoupper($method) === 'POST' && $pfad === '/api/v1/students') {
            return CallResult::json(201, ['simulation' => true, 'angelegt' => true, 'id' => random_int(90000, 99999), 'eingabe' => $eingabe]);
        }
        if (strtoupper($method) === 'POST' && str_ends_with($pfad, '/guardians')) {
            return CallResult::json(201, ['simulation' => true, 'person_id' => random_int(90000, 99999), 'beziehung_id' => random_int(1000, 9999), 'eingabe' => $eingabe]);
        }

        $daten = [
            'simulation' => true,
            'hinweis' => 'Attrappe der Testplattform – keine Daten aus dem Fremdsystem.',
            'endpunkt' => $endpoint['id'] ?? $pfad,
            'methode' => strtoupper($method),
            'pfad' => $path,
            'parameter' => PluginRegistry::pathValues($pfad, $path),
        ];
        if (PluginRegistry::writes($endpoint)) {
            $daten += ['probelauf' => $probelauf, 'geschrieben' => ! $probelauf, 'eingabe' => $eingabe];
        } else {
            $daten['beispiel'] = $endpoint['body'] ?? null;
        }

        return CallResult::json(strtoupper($method) === 'POST' && ! $probelauf && PluginRegistry::writes($endpoint) ? 201 : 200, $daten);
    }
}
