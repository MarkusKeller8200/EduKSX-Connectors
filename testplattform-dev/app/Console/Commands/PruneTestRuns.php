<?php

namespace App\Console\Commands;

use App\Models\TestRun;
use Illuminate\Console\Command;

/**
 * Testläufe aufräumen (#367): Läufe, die älter sind als die Frist (config testplattform.test_runs.retention_days),
 * werden gelöscht. Testszenarien bleiben, bis jemand sie löscht. Läuft täglich über den Zeitplan (routes/console.php).
 */
class PruneTestRuns extends Command
{
    protected $signature = 'testplattform:testlaeufe-aufraeumen';

    protected $description = 'Testläufe nach Ablauf der Aufbewahrungsfrist löschen';

    public function handle(): int
    {
        $days = (int) config('testplattform.test_runs.retention_days');
        if ($days < 1) {
            $this->error('testplattform.test_runs.retention_days muss mindestens 1 sein – nichts gelöscht.');

            return self::FAILURE;
        }
        $deleted = TestRun::query()->where('created_at', '<', now()->subDays($days))->delete();
        $this->info($deleted.' Testläufe gelöscht (älter als '.$days.' Tage).');

        return self::SUCCESS;
    }
}
