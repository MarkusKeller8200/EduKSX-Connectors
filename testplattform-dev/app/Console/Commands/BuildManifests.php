<?php

namespace App\Console\Commands;

use App\Connectors\PluginRegistry;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\File;
use Symfony\Component\Process\Process;

/**
 * Beschreibungen (plugin.json) aller APIs als Rückfall erzeugen (#212): mit shared/plugin_export.py aus dem Code der
 * API, ohne dass sie läuft. Braucht Python mit den Abhängigkeiten der APIs (im Docker-Image vorhanden).
 */
class BuildManifests extends Command
{
    protected $signature = 'testplattform:manifeste {--python=python3}';

    protected $description = 'plugin.json aller APIs nach storage/app/manifeste schreiben';

    public function handle(PluginRegistry $plugins): int
    {
        $apis = rtrim((string) config('testplattform.apis_path'), '/');
        $skript = dirname($apis).'/shared/plugin_export.py';
        if (! is_file($skript)) {
            $this->error('shared/plugin_export.py fehlt neben '.$apis);

            return self::FAILURE;
        }
        $ziel = (string) config('testplattform.manifest_path');
        File::ensureDirectoryExists($ziel);
        $fehler = 0;
        foreach (array_keys($plugins->apis()) as $name) {
            $p = new Process([(string) $this->option('python'), $skript, $apis.'/'.$name], dirname($apis));
            $p->setTimeout(120)->run();
            $json = json_decode($p->getOutput(), true);
            if (! $p->isSuccessful() || ! is_array($json) || ! isset($json['service']['endpoints'])) {
                $this->warn($name.': fehlgeschlagen ('.trim(mb_substr($p->getErrorOutput(), -300)).')');
                $fehler++;

                continue;
            }
            File::put($ziel.'/'.$name.'.json', (string) json_encode($json, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
            $this->info($name.': '.count($json['service']['endpoints']).' Endpunkte');
        }

        return $fehler === 0 ? self::SUCCESS : self::FAILURE;
    }
}
