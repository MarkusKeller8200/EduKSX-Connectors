<?php

// Konfiguration von eduksx/core (Vorlage: vendor/eduksx/core/config/eduksx.php) für die Testplattform DEV (#209).

return [
    /*
    | Modulschlüssel: die Testplattform ist kein Plattformmodul mit eigenem Register-Eintrag; der Schlüssel benennt
    | nur Fehlertypen und Protokolle. Steckbrief und Ereignisse bleiben aus.
    */
    'module' => 'connectorsdev',

    'version' => env('EDUKSX_VERSION'),

    'manifest' => [
        'name' => 'EduKSX-Connectors – Testplattform DEV',
        'operation_mode' => 'isolated',
        'api_versions' => [],
        'scopes_offered' => [],
        'scopes_required' => [],
        'roles' => [],
        'events_emitted' => [],
        'events_consumed' => [],
        'classification' => 'confidential',
        'data_license' => null,
        'urls' => [
            'openapi' => null,
            'security_contact' => 'https://github.com/MarkusKeller8200/EduKSX-Connectors/security',
        ],
        'ui' => null,
    ],

    /*
    | Rechte und Rollen (#210). Standardrollen nach RO1: reader (nur ansehen), editor (Entwicklung: testen, Live lesen,
    | Live schreiben mit Testobjekten, Importe vorbereiten), admin (Projektleitung: Importe freigeben, Konten, Mail).
    */
    'access' => [
        'abilities' => [
            'platform.read' => ['scope_action' => 'read', 'label' => 'Übersicht, Protokoll und Testläufe ansehen'],
            'apis.call' => ['scope_action' => 'write', 'label' => 'Endpunkte aufrufen (Simulation, Live lesen, Probelauf)'],
            'connections.live_read' => ['scope_action' => 'write', 'label' => 'Verbindung einer API auf Live lesen stellen'],
            'connections.live_write' => ['scope_action' => 'write', 'class' => 'privileged', 'label' => 'Live schreiben befristet einschalten (nur Testobjekte)'],
            'tests.write' => ['scope_action' => 'write', 'label' => 'Testfälle speichern und Testläufe starten'],
            'imports.write' => ['scope_action' => 'write', 'label' => 'Importe vorbereiten, prüfen und Probelauf'],
            'imports.approve' => ['scope_action' => 'admin', 'class' => 'privileged', 'label' => 'Import-Modus freigeben (Vier-Augen) und Import live ausführen'],
            'mail.view' => ['scope_action' => 'read', 'label' => 'Mail-Verbindungen und Mail-Protokoll ansehen'],
            'mail.manage' => ['scope_action' => 'admin', 'label' => 'Mail-Verbindungen verwalten und Testmail senden'],
            'users.manage' => ['scope_action' => 'admin', 'label' => 'Konten und Rollen verwalten'],
            'audit.read' => ['scope_action' => 'read', 'label' => 'Protokoll aller Aufrufe ansehen'],
        ],
        'roles' => [
            'reader' => ['platform.read', 'audit.read', 'mail.view'],
            'editor' => ['reader', 'apis.call', 'connections.live_read', 'connections.live_write', 'tests.write', 'imports.write'],
            'admin' => ['editor', 'imports.approve', 'mail.manage', 'users.manage'],
        ],
    ],

    'role_requests' => [
        'roles' => [],
        'request_ability' => null,
        'confirm_ability' => null,
        'valid_days' => 7,
        'approver_role_days' => 7,
        'retention_days' => 365,
        'table' => 'role_requests',
    ],

    'archive_offers' => [
        'enabled' => false,
        'disk' => null,
        'path' => 'archive-offers',
        'reminder_days' => 90,
        'table' => 'archive_offers',
    ],

    'health' => [
        'checks' => ['database', 'migrations', 'storage'],
        'critical' => ['database', 'migrations'],
    ],

    'routes' => [
        'manifest' => false,
        'health' => true,
    ],

    'events' => [
        'path' => 'api/v1/platform-events',
        'keys' => [],
        'sources' => [],
        'tolerance' => 300,
        'max_bytes' => 262144,
        'rate_limit' => 600,
        'retention_days' => 30,
    ],

    'history' => [
        'table' => 'data_changes',
    ],

    'problem_base_url' => env('EDUKSX_PROBLEM_BASE_URL', 'https://docs.eduksx.ch/problems'),

    'api_paths' => ['api/*'],

    'settings' => [
        'table' => 'settings',
        'definitions' => [],
    ],

    'logging' => [
        'mask_keys' => ['passwort', 'benutzername', 'code', 'session', 'api_key'],
        'package' => [
            'public_key' => env('EDUKSX_SUPPORT_PUBLIC_KEY'),
            'sources' => null,
            'directory' => null,
            'max_days' => 31,
            'max_bytes' => 20 * 1024 * 1024,
            'retention_days' => 30,
        ],
    ],

    'security_log' => [
        'table' => 'security_events',
        'retention_days' => 365,
    ],

    /*
    | Mail-Protokoll ohne Inhalt (#216): Zeit, Art, maskierte Adresse, Ergebnis.
    */
    'mail_log' => [
        'enabled' => true,
        'table' => 'mail_log',
        'retention_days' => 90,
        'namespaces' => ['App\\Mail\\'],
        'kinds' => [
            'PlatformNotice' => 'Benachrichtigung Testplattform',
        ],
    ],

    /*
    | E-Mail-Versand mit dem Baustein aus eduksx/core (#216). Endpunkte unter /mail/verbindungen; Lesen mit mail.view,
    | Ändern und Testmail mit mail.manage und frischer 2FA-Bestätigung.
    */
    'mail' => [
        'table' => 'mail_connections',
        'environment' => (bool) env('EDUKSX_MAIL_ENVIRONMENT', false),
        'routes' => true,
        'path' => 'mail/verbindungen',
        'middleware' => ['web', 'auth', 'two-factor', 'can:mail.view'],
        'middleware_write' => ['web', 'auth', 'two-factor', 'can:mail.manage', 'two-factor.fresh'],
        'default_requires_test' => true,
        'smtp_ca_file' => env('EDUKSX_MAIL_SMTP_CA_FILE'),
        'smtp_private_hosts' => (bool) env('EDUKSX_MAIL_SMTP_PRIVATE_HOSTS', false),
        'smtp_ports' => [25, 465, 587, 1025, 2525],
        'endpoints' => [
            'microsoft_login' => 'https://login.microsoftonline.com',
            'microsoft_graph' => 'https://graph.microsoft.com',
            'google_token' => 'https://oauth2.googleapis.com/token',
            'gmail' => 'https://gmail.googleapis.com',
        ],
    ],

    'service_accounts' => [
        'scopes' => [],
        'scope_abilities' => [],
        'ability' => null,
        'manage_all_ability' => null,
        'legacy_prefixes' => [],
        'legacy_scopes' => [],
        'tables' => [
            'accounts' => 'service_accounts',
            'tokens' => 'service_account_tokens',
            'audit' => 'service_account_audit',
        ],
    ],

    'schedule' => true,

    /*
    | Lokales Login mit TOTP-Pflicht (#210). Sitzung: 30 Minuten Leerlauf für alles (Entwicklerwerkzeug mit Live-Zugriff).
    */
    'auth' => [
        'local' => true,
        'admin_paths' => ['*'],
        'login_path' => '/anmelden',
        'password_blocklist' => env('EDUKSX_PASSWORD_BLOCKLIST'),
        'step_up_minutes' => 10,
    ],

    'step_up' => [
        'routes' => false,
        'path' => 'bestaetigen',
        'middleware' => ['web', 'auth'],
        'view' => 'eduksx::step-up',
        'home' => '/',
    ],

    'rate_limit' => [
        'api' => (int) env('EDUKSX_RATE_LIMIT_API', 120),
    ],

    'security_headers' => [
        'frame_src' => ["'self'"],
        'hsts' => 'max-age=31536000; includeSubDomains',
    ],

    'cors' => [
        'paths' => [],
        'allowed_methods' => ['GET', 'HEAD', 'OPTIONS'],
        'allowed_origins' => [],
        'allowed_origins_patterns' => [],
        'allowed_headers' => ['Accept', 'Content-Type', 'X-Request-Id'],
        'exposed_headers' => ['X-Request-Id'],
        'max_age' => 86400,
        'supports_credentials' => false,
    ],
];
