<?php

namespace App\Connectors;

use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\File;
use Illuminate\Support\Facades\Http;
use Throwable;

/**
 * Die APIs als Plugins (#212, Entscheid #42): Liste aus apis/<name>/api.json, Beschreibung (plugin.json) von der
 * laufenden API des gewählten Ziels, sonst die zuletzt geladene bzw. gebaute Kopie in storage/app/manifeste.
 */
class PluginRegistry
{
    /** @var array<string, array<string, mixed>>|null */
    private ?array $apis = null;

    /**
     * @return array<string, array{name: string, title: string, version: string, port: int, description: string,
     *     data_notice: string|null, session: array<string, string>|null, status: string}>
     */
    public function apis(): array
    {
        if ($this->apis !== null) {
            return $this->apis;
        }
        $aus = [];
        foreach (glob(rtrim((string) config('testplattform.apis_path'), '/').'/*/api.json') ?: [] as $datei) {
            $info = json_decode((string) file_get_contents($datei), true);
            if (! is_array($info)) {
                continue;
            }
            $name = (string) ($info['name'] ?? basename(dirname($datei)));
            if (str_starts_with($name, '_')) {
                continue;
            }
            $plugin = is_array($info['plugin'] ?? null) ? $info['plugin'] : [];
            $aus[$name] = [
                'name' => $name,
                'title' => (string) ($info['titel'] ?? $name),
                'version' => (string) ($info['version'] ?? ''),
                'port' => (int) ($plugin['port'] ?? 8080),
                'description' => (string) ($plugin['beschreibung'] ?? ''),
                'data_notice' => isset($plugin['data_notice']) ? (string) $plugin['data_notice'] : null,
                'session' => is_array($plugin['sitzung'] ?? null) ? $plugin['sitzung'] : null,
                'status' => (string) ($plugin['status'] ?? 'partial'),
            ];
        }
        ksort($aus);

        return $this->apis = $aus;
    }

    /** @return array<string, mixed>|null */
    public function api(string $name): ?array
    {
        return $this->apis()[$name] ?? null;
    }

    /**
     * Beschreibung (plugin.json) für das Ziel; null, wenn weder API noch Kopie vorhanden ist.
     *
     * @return array<string, mixed>|null
     */
    public function manifest(string $api, ?Target $target = null, bool $fresh = false): ?array
    {
        if ($this->api($api) === null) {
            return null;
        }
        if ($target !== null && $target->url !== null) {
            $key = 'manifest:'.$api.':'.$target->kind;
            if ($fresh) {
                Cache::forget($key);
            }
            $geladen = Cache::remember($key, 60, function () use ($target, $api): ?array {
                try {
                    $r = Http::timeout(5)->withoutRedirecting()->withHeaders($target->headers())->get($target->url.'/plugin.json');
                    $m = $r->successful() ? $r->json() : null;
                } catch (Throwable) {
                    $m = null;
                }
                if (is_array($m) && isset($m['service']['endpoints'])) {
                    $this->store($api, $m);

                    return $m;
                }

                return null;
            });
            if (is_array($geladen)) {
                return $geladen;
            }
        }

        return $this->stored($api);
    }

    /** @return list<array<string, mixed>> */
    public function endpoints(string $api, ?Target $target = null): array
    {
        $m = $this->manifest($api, $target);

        return array_values(array_filter((array) ($m['service']['endpoints'] ?? []), 'is_array'));
    }

    /**
     * Endpunkt zu Methode und konkretem Pfad; feste Pfade vor Platzhaltern (wie die bisherige Testplattform).
     *
     * @param  list<array<string, mixed>>  $endpoints
     * @return array<string, mixed>|null
     */
    public static function find(array $endpoints, string $method, string $path): ?array
    {
        $treffer = [];
        foreach ($endpoints as $e) {
            if (strtoupper((string) ($e['method'] ?? 'GET')) !== strtoupper($method)) {
                continue;
            }
            if (preg_match(self::pattern((string) $e['path']), $path) === 1) {
                $treffer[] = $e;
            }
        }
        usort($treffer, fn ($a, $b) => substr_count((string) $a['path'], '{') <=> substr_count((string) $b['path'], '{'));

        return $treffer[0] ?? null;
    }

    /**
     * Werte der Pfad-Parameter, z. B. /api/v1/students/{pid} + /api/v1/students/650 → ['pid' => '650'].
     *
     * @return array<string, string>
     */
    public static function pathValues(string $template, string $path): array
    {
        if (preg_match(self::pattern($template, true), $path, $m) !== 1) {
            return [];
        }

        return array_filter($m, fn ($k) => is_string($k), ARRAY_FILTER_USE_KEY);
    }

    private static function pattern(string $template, bool $named = false): string
    {
        $teile = preg_split('/(\{[^}]+\})/', $template, -1, PREG_SPLIT_DELIM_CAPTURE) ?: [];
        $re = '';
        foreach ($teile as $t) {
            if (str_starts_with($t, '{')) {
                $name = preg_replace('/[^A-Za-z0-9_]/', '', substr($t, 1, -1));
                $re .= $named ? '(?<'.$name.'>[^/]+)' : '[^/]+';
            } else {
                $re .= preg_quote($t, '#');
            }
        }

        return '#^'.$re.'/?$#';
    }

    /** Schreibt der Endpunkt im Fremdsystem? (danger aus der Beschreibung; effect=read zählt nie) */
    public static function writes(array $endpoint): bool
    {
        if (($endpoint['effect'] ?? null) === 'read') {
            return false;
        }
        if (array_key_exists('danger', $endpoint)) {
            return (bool) $endpoint['danger'];
        }

        return strtoupper((string) ($endpoint['method'] ?? 'GET')) !== 'GET';
    }

    /** @param array<string, mixed> $manifest */
    private function store(string $api, array $manifest): void
    {
        $dir = (string) config('testplattform.manifest_path');
        try {
            File::ensureDirectoryExists($dir);
            File::put($dir.'/'.$api.'.json', (string) json_encode($manifest, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
        } catch (Throwable) {
            // Kopie ist nur ein Rückfall
        }
    }

    /** @return array<string, mixed>|null */
    private function stored(string $api): ?array
    {
        $datei = (string) config('testplattform.manifest_path').'/'.$api.'.json';
        if (! is_file($datei)) {
            return null;
        }
        $m = json_decode((string) file_get_contents($datei), true);

        return is_array($m) ? $m : null;
    }
}
