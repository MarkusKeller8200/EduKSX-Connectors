<?php

namespace App\Support;

/** Version der Testplattform aus testplattform-dev.json (#209) und Build-Angabe aus der Umgebung (Docker). */
final class Version
{
    /** @return array{version: string, stage: string, build: string|null} */
    public static function info(): array
    {
        $datei = base_path('testplattform-dev.json');
        $info = is_file($datei) ? json_decode((string) file_get_contents($datei), true) : null;
        $build = config('testplattform.build');

        return [
            'version' => is_array($info) ? (string) ($info['version'] ?? '0.0.0') : '0.0.0',
            'stage' => 'DEV',
            'build' => is_string($build) && $build !== '' ? substr($build, 0, 12) : null,
        ];
    }
}
