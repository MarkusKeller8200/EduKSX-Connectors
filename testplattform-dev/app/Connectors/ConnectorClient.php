<?php

namespace App\Connectors;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Throwable;

/**
 * Sendet einen Aufruf an die API des Ziels (#212): API-Key aus der Umgebung (der Browser sieht ihn nie), nur die
 * nötigen Kopfzeilen, keine Weiterleitungen. Antwort-Kopfzeilen nur Inhaltstyp und Dateiname.
 */
class ConnectorClient
{
    private const KEEP = ['content-type', 'content-disposition'];

    /**
     * @param  array<string, string>  $query
     * @param  array<string, string>  $headers
     * @param  array<string, UploadedFile|list<UploadedFile>>  $files
     * @param  array<string, string>  $fields  Formularfelder (multipart)
     */
    public function send(Target $target, string $method, string $path, array $query = [], ?string $body = null, array $headers = [], array $files = [], array $fields = []): CallResult
    {
        $start = hrtime(true);
        try {
            $req = Http::withHeaders($target->headers() + $headers)
                ->timeout((int) config('testplattform.timeout', 120))
                ->connectTimeout(3)
                ->withoutRedirecting()
                ->withQueryParameters($query);
            if ($files !== []) {
                foreach ($files as $name => $list) {
                    foreach (is_array($list) ? $list : [$list] as $file) {
                        $req = $req->attach($name, (string) file_get_contents($file->getRealPath()), $file->getClientOriginalName());
                    }
                }
                $response = match (strtoupper($method)) {
                    'PUT' => $req->put($target->url.$path, $fields),
                    'PATCH' => $req->patch($target->url.$path, $fields),
                    default => $req->post($target->url.$path, $fields),
                };
            } elseif ($body !== null && $body !== '') {
                $response = $req->withBody($body, $headers['Content-Type'] ?? 'application/json')->send($method, $target->url.$path);
            } else {
                $response = $req->send($method, $target->url.$path);
            }
        } catch (Throwable $e) {
            return CallResult::blocked(503, 'nicht_erreichbar', 'API nicht erreichbar ('.class_basename($e).').')
                ->withDuration(self::ms($start));
        }
        $kopf = [];
        foreach (self::KEEP as $k) {
            if ($response->header($k) !== '') {
                $kopf[$k] = $response->header($k);
            }
        }

        return new CallResult($response->status(), $response->body(), $kopf, self::ms($start));
    }

    private static function ms(int|float $start): int
    {
        return (int) ((hrtime(true) - $start) / 1_000_000);
    }
}
