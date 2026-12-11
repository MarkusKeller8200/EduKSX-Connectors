<?php

namespace App\Connectors;

use App\Models\AuditEntry;
use App\Models\User;
use App\Support\Notifier;
use Illuminate\Http\UploadedFile;

/**
 * Ein Aufruf an eine API über die Plattform (#211, #212): Verbindung und Ziel bestimmen, nur Endpunkte aus der
 * Beschreibung, Schreibschutz, API-Sitzung einsetzen, senden (bzw. Attrappe), Probelauf merken, protokollieren.
 */
class CallService
{
    public function __construct(
        private readonly PluginRegistry $plugins,
        private readonly ConnectionManager $connections,
        private readonly WriteGuard $guard,
        private readonly DryRuns $dryRuns,
        private readonly ConnectorClient $client,
        private readonly MockResponder $mock,
        private readonly SessionStore $sessions,
        private readonly Notifier $notifier,
    ) {}

    /**
     * @param  array<string, string>  $query
     * @param  array<string, UploadedFile|list<UploadedFile>>  $files
     * @param  array<string, string>  $fields
     * @return array{result: CallResult, endpoint: array<string, mixed>|null, target: Target}
     */
    public function call(User $user, string $api, string $method, string $path, array $query = [], ?string $body = null, bool $confirmed = false, array $files = [], array $fields = [], ?string $contentType = null): array
    {
        $method = strtoupper($method);
        $path = '/'.ltrim($path, '/');
        $connection = $this->connections->get($api);
        $target = $this->connections->target($api);

        if (in_array('..', explode('/', $path), true) || str_contains($path, '://')) {
            return $this->done($user, $api, $target, null, $method, CallResult::blocked(400, 'pfad_ungueltig', 'Pfad ungültig.'), false);
        }
        if (! $target->available()) {
            return $this->done($user, $api, $target, null, $method, CallResult::blocked(503, 'kein_ziel', 'Für dieses Ziel ist keine Adresse eingerichtet.'), false);
        }
        $endpoint = PluginRegistry::find($this->plugins->endpoints($api, $target), $method, $path);
        if ($endpoint === null) {
            return $this->done($user, $api, $target, null, $method, CallResult::blocked(404, 'unbekannt', $method.' '.$path.' steht nicht in der Beschreibung der API.'), false);
        }
        $sperre = $this->guard->check($connection, $endpoint, $method, $path, $query, $body, $user->id, $confirmed);
        if ($sperre !== null) {
            return $this->done($user, $api, $target, $endpoint, $method, $sperre, WriteGuard::isDryRun($query));
        }

        $sitzung = $this->plugins->api($api)['session'] ?? null;
        $headers = [];
        if ($contentType !== null && $files === []) {
            $headers['Content-Type'] = $contentType;
        }
        if (is_array($sitzung) && isset($sitzung['header']) && ($token = $this->sessions->get($api, $target->kind)) !== null) {
            $headers[(string) $sitzung['header']] = $token;
        }

        $result = $target->isMock()
            ? $this->mock->respond($endpoint, $method, $path, $query, $body)
            : $this->client->send($target, $method, $path, $query, $body, $headers, $files, $fields);

        $result = $this->captureSession($api, $target, $sitzung, $endpoint, $result);
        $probelauf = WriteGuard::isDryRun($query);
        $fp = DryRuns::fingerprint($api, $method, $path, $query, $body);
        // Nur ein Probelauf gegen das Live-System zählt für «Live schreiben» (nicht einer aus der Simulation)
        if ($result->ok() && $probelauf && $target->isLive() && PluginRegistry::writes($endpoint)) {
            $this->dryRuns->remember($user->id, $fp);
        }
        if ($result->ok() && ! $probelauf && $target->isLive() && PluginRegistry::writes($endpoint)) {
            $this->dryRuns->forget($user->id, $fp);
            $this->notifier->liveWrite($api, $user, $method, (string) $endpoint['path'], $result->status);
        }

        return $this->done($user, $api, $target, $endpoint, $method, $result, $probelauf);
    }

    /**
     * Sitzungsschlüssel aus Login/2FA übernehmen und aus der Antwort entfernen; beim Abmelden vergessen.
     *
     * @param  array<string, mixed>|null  $sitzung
     * @param  array<string, mixed>  $endpoint
     */
    private function captureSession(string $api, Target $target, ?array $sitzung, array $endpoint, CallResult $result): CallResult
    {
        if (! is_array($sitzung)) {
            return $result;
        }
        $pfad = (string) $endpoint['path'];
        if (str_ends_with($pfad, '/logout')) {
            $this->sessions->forget($api, $target->kind);

            return $result;
        }
        $feld = (string) ($sitzung['feld'] ?? 'session');
        $daten = $result->decoded();
        if (is_array($daten) && isset($daten[$feld]) && is_string($daten[$feld]) && $result->ok()) {
            $this->sessions->put($api, $target->kind, $daten[$feld]);
            $daten[$feld] = '(gespeichert in der Sitzung der Testplattform)';

            return $result->withBody((string) json_encode($daten, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
        }

        return $result;
    }

    /**
     * @param  array<string, mixed>|null  $endpoint
     * @return array{result: CallResult, endpoint: array<string, mixed>|null, target: Target}
     */
    private function done(User $user, string $api, Target $target, ?array $endpoint, string $method, CallResult $result, bool $dryRun): array
    {
        AuditEntry::query()->create([
            'user_id' => $user->id,
            'api' => $api,
            'target' => $target->kind,
            'event' => $result->blocked ? 'blocked' : 'call',
            'method' => $method,
            'endpoint' => $endpoint !== null ? mb_substr((string) $endpoint['path'], 0, 200) : null,
            'status' => $result->status,
            'dry_run' => $dryRun,
            'writes' => $endpoint !== null && PluginRegistry::writes($endpoint),
            'duration_ms' => $result->durationMs,
            'note' => $result->blocked ? $result->code : null,
        ]);

        return ['result' => $result, 'endpoint' => $endpoint, 'target' => $target];
    }
}
