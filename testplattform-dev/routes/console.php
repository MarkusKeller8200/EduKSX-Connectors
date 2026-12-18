<?php

use Illuminate\Support\Facades\Schedule;

// Zeitpläne von eduksx/core (Mail-Protokoll, Sicherheitsprotokoll aufräumen) laufen über eduksx.schedule.
// Eigene Befehle der Testplattform: app/Console/Commands (testplattform:konto-anlegen, testplattform:manifeste).

// Prüfspur nach Ablauf der Frist löschen (#290); der Zeitplan läuft im Container über docker/entrypoint.sh
Schedule::command('testplattform:pruefspur-aufraeumen')->dailyAt('02:40')->name('testplattform-audit-prune');
