<?php

namespace App\Connectors;

use App\Models\ApiConnection;
use App\Models\AuditEntry;
use App\Models\ImportRun;
use App\Models\User;
use App\Support\Notifier;
use Illuminate\Validation\ValidationException;

/**
 * Verbindung je API umschalten (#211). Vorgabe Simulation; Live startet nur lesend; «Live schreiben» befristet
 * (höchstens 30 Minuten), mit Grund und nur für Testobjekte – im Import-Modus nur mit Freigabe der Projektleitung.
 */
class ConnectionManager
{
    public function __construct(private readonly Notifier $notifier) {}

    public function get(string $api): ApiConnection
    {
        $c = ApiConnection::query()->find($api) ?? new ApiConnection(['api' => $api, 'mode' => ApiConnection::SIMULATION]);
        // abgelaufenes «Live schreiben» zurücksetzen und protokollieren
        if ($c->exists && $c->mode === ApiConnection::LIVE_WRITE && $c->effectiveMode() === ApiConnection::LIVE_READ) {
            $c->forceFill(['mode' => ApiConnection::LIVE_READ, 'write_until' => null, 'write_reason' => null, 'write_scope' => null, 'import_run_id' => null])->save();
            $this->audit($api, null, 'Live schreiben abgelaufen');
        }

        return $c;
    }

    public function target(string $api): Target
    {
        return Target::for($api, $this->get($api)->isLive() ? Target::LIVE : Target::SIMULATION);
    }

    public function setMode(string $api, string $mode, User $user): ApiConnection
    {
        if (! in_array($mode, [ApiConnection::SIMULATION, ApiConnection::LIVE_READ], true)) {
            throw ValidationException::withMessages(['mode' => 'Unbekannte Verbindung.']);
        }
        if ($mode === ApiConnection::LIVE_READ && ! Target::for($api, Target::LIVE)->available()) {
            throw ValidationException::withMessages(['mode' => 'Für diese API ist keine Live-Adresse eingerichtet ('.strtoupper($api).'_LIVE_URL).']);
        }
        $c = $this->get($api);
        $c->forceFill(['api' => $api, 'mode' => $mode, 'write_until' => null, 'write_reason' => null, 'write_scope' => null, 'import_run_id' => null, 'changed_by' => $user->id])->save();
        $this->audit($api, $user, $mode === ApiConnection::SIMULATION ? 'auf Simulation gestellt' : 'auf Live lesen gestellt');

        return $c;
    }

    public function enableWrite(string $api, User $user, int $minutes, string $reason, ?ImportRun $import = null): ApiConnection
    {
        [$vorgabe, $max] = (array) config('testplattform.live_write_minutes', [15, 30]);
        $minutes = max(1, min((int) $max, $minutes ?: (int) $vorgabe));
        if (! Target::for($api, Target::LIVE)->available()) {
            throw ValidationException::withMessages(['mode' => 'Für diese API ist keine Live-Adresse eingerichtet.']);
        }
        if ($import !== null && (! $import->isApproved() || $import->api !== $api)) {
            throw ValidationException::withMessages(['import' => 'Der Import-Modus braucht die Freigabe der Projektleitung.']);
        }
        $c = $this->get($api);
        $c->forceFill([
            'api' => $api,
            'mode' => ApiConnection::LIVE_WRITE,
            'write_until' => now()->addMinutes($minutes),
            'write_reason' => mb_substr($reason, 0, 200),
            'write_scope' => $import !== null ? 'import' : 'test_objects',
            'import_run_id' => $import?->id,
            'changed_by' => $user->id,
        ])->save();
        $this->audit($api, $user, 'Live schreiben für '.$minutes.' Min. ('.($import !== null ? 'Import-Modus' : 'Testobjekte').')');
        $this->notifier->liveWriteEnabled($api, $user, $c);

        return $c;
    }

    public function endWrite(string $api, User $user): ApiConnection
    {
        $c = $this->get($api);
        if ($c->mode === ApiConnection::LIVE_WRITE) {
            $c->forceFill(['mode' => ApiConnection::LIVE_READ, 'write_until' => null, 'write_reason' => null, 'write_scope' => null, 'import_run_id' => null, 'changed_by' => $user->id])->save();
            $this->audit($api, $user, 'Live schreiben beendet');
        }

        return $c;
    }

    private function audit(string $api, ?User $user, string $note): void
    {
        AuditEntry::query()->create([
            'user_id' => $user?->id, 'api' => $api, 'target' => 'live', 'event' => 'connection', 'note' => $note,
        ]);
    }
}
