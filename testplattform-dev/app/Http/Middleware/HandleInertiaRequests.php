<?php

namespace App\Http\Middleware;

use App\Connectors\ConnectionManager;
use App\Connectors\PluginRegistry;
use App\Connectors\SessionStore;
use App\Connectors\Target;
use App\Models\ApiConnection;
use App\Models\User;
use App\Support\Version;
use EduKSX\Core\Access\Abilities;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Inertia\Middleware;

/**
 * Gemeinsame Angaben für alle Seiten (#209): Konto und Rechte, Meldungen, Version und – angemeldet – die APIs mit
 * Verbindung und Gruppen der Endpunkte für die Seitenleiste. Nie Adressen, Schlüssel oder Sitzungen der APIs.
 */
class HandleInertiaRequests extends Middleware
{
    protected $rootView = 'app';

    /** @return array<string, mixed> */
    public function share(Request $request): array
    {
        $user = $request->user();

        return [
            ...parent::share($request),
            'name' => config('app.name'),
            'auth' => $user instanceof User ? [
                'user' => ['name' => $user->name, 'role' => $user->role, 'roleLabel' => $user->roleLabel()],
                'can' => array_values(array_filter(array_keys(Abilities::all()), fn ($a) => Gate::forUser($user)->allows($a))),
            ] : null,
            'flash' => [
                'status' => $request->hasSession() ? $request->session()->get('status') : null,
                'error' => $request->hasSession() ? $request->session()->get('error') : null,
            ],
            'version' => fn (): array => Version::info(),
            'links' => fn (): array => $this->links(),
            'platform' => fn (): ?array => $user instanceof User ? $this->platform($request) : null,
        ];
    }

    /**
     * Adressen der Fusszeile (#299); leer = null, der Link entfällt.
     *
     * @return array<string, string|null>
     */
    private function links(): array
    {
        return array_map(
            fn (mixed $adresse): ?string => is_string($adresse) && trim($adresse) !== '' ? trim($adresse) : null,
            (array) config('testplattform.links'),
        );
    }

    /** @return array<string, mixed> */
    private function platform(Request $request): array
    {
        $plugins = app(PluginRegistry::class);
        $connections = app(ConnectionManager::class);
        $sessions = new SessionStore($request->session());
        $apis = [];
        foreach ($plugins->apis() as $name => $api) {
            $c = $connections->get($name);
            $mode = $c->effectiveMode();
            $target = Target::for($name, $mode === ApiConnection::SIMULATION ? Target::SIMULATION : Target::LIVE);
            $gruppen = [];
            foreach ($plugins->endpoints($name, $target) as $e) {
                $g = (string) ($e['group'] ?? 'Allgemein');
                $gruppen[$g] = ($gruppen[$g] ?? 0) + 1;
            }
            $sitzung = is_array($api['session']) ? $sessions->since($name, $target->kind) : null;
            $apis[] = [
                'name' => $name,
                'title' => $api['title'],
                'version' => $api['version'],
                'mode' => $mode,
                'writeUntil' => $mode === ApiConnection::LIVE_WRITE ? $c->write_until?->toIso8601String() : null,
                'writeScope' => $mode === ApiConnection::LIVE_WRITE ? $c->write_scope : null,
                'writeReason' => $mode === ApiConnection::LIVE_WRITE ? $c->write_reason : null,
                'liveAvailable' => Target::for($name, Target::LIVE)->available(),
                'mock' => $target->isMock(),
                'groups' => array_map(fn ($g, $n) => ['name' => $g, 'count' => $n], array_keys($gruppen), $gruppen),
                'needsSession' => is_array($api['session']),
                'sessionSince' => $sitzung,
            ];
        }

        return ['apis' => $apis];
    }
}
