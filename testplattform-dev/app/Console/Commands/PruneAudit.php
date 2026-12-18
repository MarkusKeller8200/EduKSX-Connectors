<?php

namespace App\Console\Commands;

use App\Models\AuditEntry;
use Illuminate\Console\Command;

/**
 * Prüfspur aufräumen (#290): Einträge, die älter sind als die Frist (config testplattform.audit.retention_days),
 * werden gelöscht. Läuft täglich über den Zeitplan (routes/console.php).
 */
class PruneAudit extends Command
{
    protected $signature = 'testplattform:pruefspur-aufraeumen';

    protected $description = 'Einträge der Prüfspur nach Ablauf der Aufbewahrungsfrist löschen';

    public function handle(): int
    {
        $days = (int) config('testplattform.audit.retention_days');
        if ($days < 1) {
            $this->error('testplattform.audit.retention_days muss mindestens 1 sein – nichts gelöscht.');

            return self::FAILURE;
        }
        $deleted = AuditEntry::query()->where('created_at', '<', now()->subDays($days))->delete();
        $this->info($deleted.' Einträge der Prüfspur gelöscht (älter als '.$days.' Tage).');

        return self::SUCCESS;
    }
}
