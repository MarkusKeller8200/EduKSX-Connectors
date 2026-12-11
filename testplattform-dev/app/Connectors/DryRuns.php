<?php

namespace App\Connectors;

use Illuminate\Support\Facades\Cache;

/**
 * Probelauf vor dem Schreiben (#211): Nach einem erfolgreichen Probelauf darf genau derselbe Aufruf (API, Methode,
 * Pfad, Abfrage ohne «probelauf», Inhalt) innerhalb der Frist live ausgeführt werden – nur von derselben Person.
 */
class DryRuns
{
    /** @param array<string, string> $query */
    public static function fingerprint(string $api, string $method, string $path, array $query, ?string $body): string
    {
        unset($query['probelauf']);
        ksort($query);
        $inhalt = $body;
        $json = $body !== null && $body !== '' ? json_decode($body, true) : null;
        if (is_array($json)) {
            $inhalt = (string) json_encode(self::sorted($json));
        }

        return hash('sha256', implode("\n", [$api, strtoupper($method), rtrim($path, '/'), http_build_query($query), (string) $inhalt]));
    }

    public function remember(string $userId, string $fingerprint): void
    {
        Cache::put($this->key($userId, $fingerprint), true, (int) config('testplattform.dry_run_valid_seconds', 600));
    }

    public function has(string $userId, string $fingerprint): bool
    {
        return Cache::has($this->key($userId, $fingerprint));
    }

    public function forget(string $userId, string $fingerprint): void
    {
        Cache::forget($this->key($userId, $fingerprint));
    }

    private function key(string $userId, string $fingerprint): string
    {
        return 'probelauf:'.$userId.':'.$fingerprint;
    }

    private static function sorted(mixed $wert): mixed
    {
        if (! is_array($wert)) {
            return $wert;
        }
        if (! array_is_list($wert)) {
            ksort($wert);
        }

        return array_map(self::sorted(...), $wert);
    }
}
