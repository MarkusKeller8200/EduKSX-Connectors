<?php

namespace App\Http\Controllers;

use App\Auth\TwoFactor;
use App\Connectors\ConnectionManager;
use App\Connectors\PluginRegistry;
use App\Connectors\Target;
use App\Models\ApiConnection;
use App\Models\AuditEntry;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Verbindungen je API umschalten (#211): Simulation, Live lesen, Live schreiben (befristet, Grund, 2FA-Code,
 * Bestätigungswort «<API> LIVE», nur Testobjekte).
 */
class ConnectionController extends Controller
{
    public function __construct(
        private readonly PluginRegistry $plugins,
        private readonly ConnectionManager $connections,
    ) {}

    public function index(): Response
    {
        $liste = [];
        foreach ($this->plugins->apis() as $name => $api) {
            $c = $this->connections->get($name);
            $sim = Target::for($name, Target::SIMULATION);
            $liste[] = [
                'name' => $name,
                'title' => $api['title'],
                'mode' => $c->effectiveMode(),
                'writeUntil' => $c->effectiveMode() === ApiConnection::LIVE_WRITE ? $c->write_until?->toIso8601String() : null,
                'writeReason' => $c->effectiveMode() === ApiConnection::LIVE_WRITE ? $c->write_reason : null,
                'writeScope' => $c->effectiveMode() === ApiConnection::LIVE_WRITE ? $c->write_scope : null,
                'simulation' => $sim->label(),
                'liveAvailable' => Target::for($name, Target::LIVE)->available(),
                'testObjects' => array_values((array) config('testplattform.test_objects.'.$name, [])),
                'confirmWord' => strtoupper($name).config('testplattform.confirm_suffix', ' LIVE'),
            ];
        }
        $verlauf = AuditEntry::query()->with('user:id,name')->where('event', 'connection')->latest('id')->limit(20)->get()
            ->map(fn (AuditEntry $e) => ['id' => $e->id, 'at' => $e->created_at?->toIso8601String(), 'api' => $e->api, 'note' => $e->note, 'user' => $e->user?->name]);

        return Inertia::render('verbindungen', [
            'connections' => $liste,
            'history' => $verlauf,
            'minutes' => array_values((array) config('testplattform.live_write_minutes', [15, 30])),
        ]);
    }

    public function mode(Request $request, string $api): RedirectResponse
    {
        abort_if($this->plugins->api($api) === null, 404);
        $data = $request->validate(['mode' => ['required', 'in:simulation,live_read']]);
        if ($data['mode'] === ApiConnection::LIVE_READ) {
            Gate::authorize('connections.live_read');
        }
        /** @var User $user */
        $user = $request->user();
        $this->connections->setMode($api, (string) $data['mode'], $user);

        return back()->with('status', $data['mode'] === ApiConnection::SIMULATION ? 'Verbindung auf Simulation gestellt.' : 'Verbindung auf Live lesen gestellt.');
    }

    public function enableWrite(Request $request, string $api, TwoFactor $twoFactor): RedirectResponse
    {
        abort_if($this->plugins->api($api) === null, 404);
        [, $max] = (array) config('testplattform.live_write_minutes', [15, 30]);
        $data = $request->validate([
            'minutes' => ['required', 'integer', 'min:1', 'max:'.(int) $max],
            'reason' => ['required', 'string', 'min:5', 'max:200'],
            'confirm' => ['required', 'string', 'max:40'],
            'code' => ['required', 'string', 'max:20'],
        ]);
        self::checkConfirmWord($api, (string) $data['confirm']);
        /** @var User $user */
        $user = $request->user();
        StepUpController::verifyCode($request, $twoFactor, $user, (string) $data['code']);
        $this->connections->enableWrite($api, $user, (int) $data['minutes'], (string) $data['reason']);

        return back()->with('status', 'Live schreiben für '.$data['minutes'].' Minuten eingeschaltet – nur Testobjekte.');
    }

    public function endWrite(Request $request, string $api): RedirectResponse
    {
        abort_if($this->plugins->api($api) === null, 404);
        /** @var User $user */
        $user = $request->user();
        $this->connections->endWrite($api, $user);

        return back()->with('status', 'Live schreiben beendet; die Verbindung ist wieder «Live lesen».');
    }

    public static function checkConfirmWord(string $api, string $eingabe): void
    {
        $wort = strtoupper($api).config('testplattform.confirm_suffix', ' LIVE');
        if (trim($eingabe) !== $wort) {
            throw ValidationException::withMessages(['confirm' => 'Zur Bestätigung genau «'.$wort.'» eingeben.']);
        }
    }
}
