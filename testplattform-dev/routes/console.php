<?php

use Illuminate\Support\Facades\Schedule;

// Zeitpläne von eduksx/core (Mail-Protokoll, Sicherheitsprotokoll aufräumen) laufen über eduksx.schedule.
// Eigene Befehle der Testplattform: app/Console/Commands (testplattform:konto-anlegen, testplattform:manifeste).

// Prüfspur nach Ablauf der Frist löschen (#290); der Zeitplan läuft im Container über docker/entrypoint.sh
Schedule::command('testplattform:pruefspur-aufraeumen')->dailyAt('02:40')->name('testplattform-audit-prune');

// Testläufe nach Ablauf der Frist löschen (#367), Testszenarien bleiben
Schedule::command('testplattform:testlaeufe-aufraeumen')->dailyAt('02:50')->name('testplattform-test-runs-prune');
