<?php

namespace App\Connectors;

/**
 * Ziel eines Aufrufs (#211): Simulation (eigene API-Instanz oder eingebaute Attrappe, url = null) bzw. Live.
 */
final class Target
{
    public const SIMULATION = 'simulation';

    public const LIVE = 'live';

    public function __construct(
        public readonly string $api,
        public readonly string $kind,
        public readonly ?string $url,
        private readonly ?string $apiKey,
    ) {}

    public static function for(string $api, string $kind): self
    {
        $c = (array) config('testplattform.targets.'.$api, []);
        $url = $kind === self::LIVE ? ($c['live_url'] ?? null) : ($c['sim_url'] ?? null);
        $key = $kind === self::LIVE ? ($c['live_api_key'] ?? null) : ($c['sim_api_key'] ?? null);
        $url = is_string($url) && $url !== '' ? rtrim($url, '/') : null;

        return new self($api, $kind, $url, is_string($key) && $key !== '' ? $key : null);
    }

    public function isMock(): bool
    {
        return $this->kind === self::SIMULATION && $this->url === null;
    }

    public function isLive(): bool
    {
        return $this->kind === self::LIVE;
    }

    /** Live ist nur verfügbar, wenn eine Adresse gesetzt ist. */
    public function available(): bool
    {
        return $this->kind === self::SIMULATION || $this->url !== null;
    }

    /** @return array<string, string> */
    public function headers(): array
    {
        return $this->apiKey !== null ? ['X-API-Key' => $this->apiKey] : [];
    }

    public function label(): string
    {
        return match (true) {
            $this->isMock() => 'Simulation (Attrappe)',
            $this->kind === self::SIMULATION => 'Simulation',
            default => 'Live',
        };
    }
}
