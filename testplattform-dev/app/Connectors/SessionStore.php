<?php

namespace App\Connectors;

use Illuminate\Contracts\Session\Session;

/**
 * Sitzung einer API mit eigener Anmeldung (Escola, #212): Die API liefert nach Login und 2FA einen Sitzungsschlüssel
 * (Feld aus plugin.json › sitzung.feld). Er bleibt in der (verschlüsselten) Sitzung der Plattform, getrennt je Ziel, und
 * geht nie an den Browser.
 */
class SessionStore
{
    public function __construct(private readonly Session $session) {}

    public function get(string $api, string $kind): ?string
    {
        $wert = $this->session->get($this->key($api, $kind));

        return is_string($wert) && $wert !== '' ? $wert : null;
    }

    public function put(string $api, string $kind, string $token): void
    {
        $this->session->put($this->key($api, $kind), $token);
        $this->session->put($this->key($api, $kind).'_at', now()->getTimestamp());
    }

    public function since(string $api, string $kind): ?int
    {
        $at = $this->session->get($this->key($api, $kind).'_at');

        return is_int($at) ? $at : null;
    }

    public function forget(string $api, string $kind): void
    {
        $this->session->forget([$this->key($api, $kind), $this->key($api, $kind).'_at']);
    }

    private function key(string $api, string $kind): string
    {
        return 'api_sitzung.'.$api.'.'.$kind;
    }
}
