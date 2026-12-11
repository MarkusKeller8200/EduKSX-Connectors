<?php

namespace App\Connectors;

/**
 * Antwort eines Aufrufs an eine API oder an die Attrappe; `blocked` = von der Plattform abgewiesen (nie gesendet).
 */
final class CallResult
{
    /** @param array<string, string> $headers */
    public function __construct(
        public readonly int $status,
        public readonly string $body,
        public readonly array $headers = [],
        public readonly int $durationMs = 0,
        public readonly bool $blocked = false,
        public readonly ?string $code = null,
    ) {}

    /** @param array<string, mixed> $data */
    public static function json(int $status, array $data, bool $blocked = false, ?string $code = null): self
    {
        return new self($status, (string) json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), ['content-type' => 'application/json'], 0, $blocked, $code);
    }

    public static function blocked(int $status, string $code, string $message): self
    {
        return self::json($status, ['fehler' => $code, 'meldung' => $message], true, $code);
    }

    public function ok(): bool
    {
        return $this->status >= 200 && $this->status < 300;
    }

    public function decoded(): mixed
    {
        if (! str_contains(strtolower($this->headers['content-type'] ?? ''), 'json')) {
            return null;
        }

        return json_decode($this->body, true);
    }

    public function withBody(string $body): self
    {
        return new self($this->status, $body, $this->headers, $this->durationMs, $this->blocked, $this->code);
    }

    public function withDuration(int $ms): self
    {
        return new self($this->status, $this->body, $this->headers, $ms, $this->blocked, $this->code);
    }
}
