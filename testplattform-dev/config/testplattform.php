<?php

/*
| Testplattform DEV (#209–#217): eigene Einstellungen. Zugangsdaten nur über die Umgebung (.env), nie im Repo.
*/

$liste = static fn (?string $wert): array => array_values(array_filter(array_map('trim', explode(',', (string) $wert)), fn ($x) => $x !== ''));
// (nur beim Laden ausgewertet; config:cache speichert die fertigen Listen)

return [
    /*
    | Prüfspur (Tabelle audit_entries, #290): Einträge älter als so viele Tage löscht der tägliche Lauf
    | `testplattform:pruefspur-aufraeumen`. Frist: docs/DATENSCHUTZ.md.
    */
    'audit' => [
        'retention_days' => 90,
    ],

    /*
    | Testläufe (Tabelle test_runs, #367): ältere löscht der tägliche Lauf `testplattform:testlaeufe-aufraeumen`.
    | Testszenarien bleiben, bis jemand sie löscht. Frist: docs/DATENSCHUTZ.md.
    */
    'test_runs' => [
        'retention_days' => 90,
    ],

    /*
    | Ordner mit den APIs (apis/<name>/api.json). Vorgabe: Repository, in dem die Plattform liegt; im Docker-Image
    | wird er mitkopiert (TESTPLATTFORM_APIS_PATH).
    */
    'apis_path' => env('TESTPLATTFORM_APIS_PATH', dirname(__DIR__, 2).'/apis'),

    /*
    | Adresse und API-Key je API und Ziel. <NAME> = Name aus api.json in Grossbuchstaben (ESCOLA, CMI, SLPLANER,
    | DEEPSIGN). Simulation: <NAME>_SIM_URL (leer = eingebaute Attrappe aus den Beispielen der Beschreibung).
    | Live: <NAME>_LIVE_URL und <NAME>_LIVE_API_KEY (leer = Live nicht verfügbar).
    */
    /*
    | Ziele je API (aus apis/<name>/api.json): Simulation <NAME>_SIM_URL (leer = eingebaute Attrappe aus den Beispielen der
    | Beschreibung) und <NAME>_SIM_API_KEY; Live <NAME>_LIVE_URL und <NAME>_LIVE_API_KEY (leer = Live nicht verfügbar).
    | <NAME> = Name aus api.json in Grossbuchstaben, z. B. ESCOLA_LIVE_URL=https://connectors.example/escola.
    */
    'targets' => (static function (string $pfad): array {
        $ziele = [];
        foreach (glob(rtrim($pfad, '/').'/*/api.json') ?: [] as $datei) {
            $name = basename(dirname($datei));
            if (str_starts_with($name, '_')) {
                continue;
            }
            $p = strtoupper($name).'_';
            $ziele[$name] = [
                'sim_url' => env($p.'SIM_URL'),
                'sim_api_key' => env($p.'SIM_API_KEY'),
                'live_url' => env($p.'LIVE_URL'),
                'live_api_key' => env($p.'LIVE_API_KEY'),
            ];
        }

        return $ziele;
    })((string) env('TESTPLATTFORM_APIS_PATH', dirname(__DIR__, 2).'/apis')),

    // Beschreibungen (plugin.json) als Rückfall, wenn keine API läuft: php artisan testplattform:manifeste
    'manifest_path' => env('TESTPLATTFORM_MANIFEST_PATH', storage_path('app/manifeste')),

    // Höchstdauer «Live schreiben» in Minuten (#211, Vorschlag: 15, höchstens 30)
    'live_write_minutes' => [15, 30],

    // Wie lange ein Probelauf gilt, bevor derselbe Aufruf live ausgeführt werden darf (Sekunden)
    'dry_run_valid_seconds' => 600,

    // Bestätigungswort zum Einschalten von Live schreiben: «<API> LIVE», z. B. «ESCOLA LIVE»
    'confirm_suffix' => ' LIVE',

    /*
    | Testobjekte je API (AGENTS.md): schreibend nur mit diesen IDs, ausser im freigegebenen Import-Modus.
    | Geprüft werden alle Zahlen-IDs im Pfad und die ID-Felder im Body. Leer = Schreiben nur im Import-Modus.
    */
    'test_objects' => [
        'escola' => $liste(env('ESCOLA_TEST_OBJECTS', '649,650,120,3')),
        'cmi' => $liste(env('CMI_TEST_OBJECTS', 'escola-649,escola-650')),
        'slplaner' => [],
        'deepsign' => $liste(env('DEEPSIGN_TEST_OBJECTS', '')),
    ],

    // Pfad-Parameter, die ein Objekt bezeichnen (Testobjekt-Prüfung); andere (z. B. lesson_id, day) zählen nicht
    'id_params' => [
        'escola' => ['pid', 'class_id', 'membership_id', 'teacher_id'],
        'cmi' => ['guid'],
        'slplaner' => [],
        'deepsign' => ['document_id'],
    ],

    // Body-Felder, die ein Objekt bezeichnen (auch in Listen von Objekten, eine Ebene tief)
    'id_fields' => ['pid', 'person_id', 'schueler_id', 'schueler_ids', 'klasse_id', 'fremdkey', 'guid', 'kontakt_guid'],

    /*
    | Mail-Umleitung auf DEV (#216): Empfänger ausserhalb dieser Domains gehen an die Umleitungsadresse; ohne
    | Umleitungsadresse wird nicht gesendet. In Produktion gibt es diese Plattform nicht.
    */
    'mail' => [
        'allowed_suffixes' => $liste(env('TESTPLATTFORM_MAIL_ALLOWED', '.example')),
        'redirect_to' => env('TESTPLATTFORM_MAIL_REDIRECT'),
        // Empfänger der Benachrichtigungen an die Projektleitung (Funktionsadresse)
        'lead' => env('TESTPLATTFORM_MAIL_LEAD'),
    ],

    // Zeitüberschreitung für Aufrufe an die APIs (Sekunden)
    'timeout' => (int) env('TESTPLATTFORM_TIMEOUT', 120),

    // Build-Angabe (Commit) aus dem Docker-Image
    'build' => env('TESTPLATTFORM_BUILD'),

    // Import-Freigabe durch eine zweite Person (Vier-Augen, E3): Entscheid 11.12.2026 «nie Pflicht», Projektleitung gibt selbst frei
    'import_four_eyes' => (bool) env('TESTPLATTFORM_IMPORT_FOUR_EYES', false),

    /*
    | Links der Fusszeile (MV8-O1, #299). Leer = der Link erscheint nicht.
    */
    'links' => [
        'version' => env('TESTPLATTFORM_LINK_VERSION', 'https://github.com/MarkusKeller8200/EduKSX-Connectors/blob/main/CHANGELOG.md'),
        'source' => env('TESTPLATTFORM_LINK_QUELLCODE', 'https://github.com/MarkusKeller8200/EduKSX-Connectors'),
        'issues' => env('TESTPLATTFORM_LINK_FEHLER', 'https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/new/choose'),
    ],

    /*
    | Angaben zur Betreiberin für Impressum und Datenschutz (#299): nur in der Umgebung, nie im Repository. Zeilen der
    | Anschrift mit | trennen. Fehlt eine Angabe, sagt es die Seite.
    */
    'operator' => [
        'name' => env('TESTPLATTFORM_BETREIBERIN_NAME'),
        'address' => env('TESTPLATTFORM_BETREIBERIN_ANSCHRIFT'),
        'contact' => env('TESTPLATTFORM_BETREIBERIN_KONTAKT'),
        'privacy_contact' => env('TESTPLATTFORM_DATENSCHUTZ_KONTAKT'),
    ],

    // Höchstgrösse einer Importdatei (KB)
    'import_max_kb' => 5120,
];
