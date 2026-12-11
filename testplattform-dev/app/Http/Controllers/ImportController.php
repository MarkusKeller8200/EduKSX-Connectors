<?php

namespace App\Http\Controllers;

use App\Auth\TwoFactor;
use App\Connectors\ConnectionManager;
use App\Imports\ImportFile;
use App\Imports\ImportService;
use App\Models\ApiConnection;
use App\Models\ImportRun;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Import-Assistent (#214 Escola, #215 CMI) in fünf Schritten: Datei, Zuordnung, Prüfen, Probelauf, Ausführen &
 * Kontrolle. Live nur mit Freigabe (Vier-Augen abschaltbar, E3) und im Import-Modus der Verbindung.
 */
class ImportController extends Controller
{
    public function __construct(
        private readonly ImportService $imports,
        private readonly ConnectionManager $connections,
    ) {}

    public function index(): Response
    {
        return Inertia::render('importe/index', [
            'imports' => ImportRun::query()->latest()->limit(100)->get(['id', 'api', 'title', 'target_ref', 'step', 'status', 'created_at', 'executed_at'])
                ->map(fn (ImportRun $r) => [
                    'id' => $r->id, 'api' => $r->api, 'title' => $r->title, 'targetRef' => $r->target_ref, 'step' => $r->step,
                    'status' => $r->status, 'at' => $r->created_at?->toIso8601String(), 'executedAt' => $r->executed_at?->toIso8601String(),
                ]),
            'apis' => array_keys(ImportService::FIELDS),
            'methods' => ImportRun::METHODS,
            'maxKb' => (int) config('testplattform.import_max_kb', 5120),
        ]);
    }

    public function store(Request $request): RedirectResponse
    {
        $data = $request->validate([
            'api' => ['required', 'in:'.implode(',', array_keys(ImportService::FIELDS))],
            'title' => ['required', 'string', 'max:160'],
            'target_ref' => ['nullable', 'string', 'max:80', 'regex:/^[A-Za-z0-9_-]*$/'],
            'method' => ['nullable', 'in:'.implode(',', array_keys(ImportRun::METHODS))],
            'datei' => ['required', 'file', 'max:'.(int) config('testplattform.import_max_kb', 5120), 'mimes:csv,txt,xlsx'],
        ]);
        $inhalt = ImportFile::read($request->file('datei'));
        if ($data['api'] === 'escola' && count($inhalt['rows']) > 1000) {
            throw ValidationException::withMessages(['datei' => 'Escola prüft höchstens 1000 Personen auf einmal (eine Klasse pro Datei).']);
        }
        /** @var User $user */
        $user = $request->user();
        $run = ImportRun::query()->create([
            'api' => $data['api'],
            'title' => $data['title'],
            'target_ref' => ($data['target_ref'] ?? '') !== '' ? $data['target_ref'] : null,
            'method' => $data['api'] === 'escola' ? ($data['method'] ?? 'text') : 'api',
            'file_name' => mb_substr((string) $request->file('datei')->getClientOriginalName(), 0, 200),
            'columns' => $inhalt['columns'],
            'rows' => $inhalt['rows'],
            'mapping' => ImportService::guessMapping((string) $data['api'], $inhalt['columns']),
            'step' => 2,
            'status' => 'entwurf',
            'created_by' => $user->id,
        ]);

        return redirect()->route('importe.show', $run)->with('status', count($inhalt['rows']).' Zeilen gelesen. Bitte die Spalten zuordnen.');
    }

    public function show(Request $request, ImportRun $run): Response
    {
        $c = $this->connections->get($run->api);
        /** @var User $user */
        $user = $request->user();

        return Inertia::render('importe/show', [
            'run' => [
                'id' => $run->id,
                'api' => $run->api,
                'title' => $run->title,
                'targetRef' => $run->target_ref,
                'method' => $run->method,
                'fileName' => $run->file_name,
                'step' => $run->step,
                'status' => $run->status,
                'columns' => $run->columns ?? [],
                'preview' => array_slice($run->rows ?? [], 0, 10),
                'rowCount' => count($run->rows ?? []),
                'mapping' => (object) ($run->mapping ?? []),
                'check' => $run->check_result,
                'report' => $run->report,
                'approvalRequested' => $run->approval_requested_by !== null,
                'approved' => $run->isApproved(),
                'approvedAt' => $run->approved_at?->toIso8601String(),
                'executedAt' => $run->executed_at?->toIso8601String(),
                'ownRun' => in_array($user->id, [$run->created_by, $run->approval_requested_by], true),
            ],
            'steps' => ImportRun::STEPS,
            'fields' => array_map(fn ($f) => ['label' => $f[0], 'required' => $f[1]], ImportService::FIELDS[$run->api] ?? []),
            'connection' => [
                'mode' => $c->effectiveMode(),
                'importMode' => $c->effectiveMode() === ApiConnection::LIVE_WRITE && $c->write_scope === 'import' && $c->import_run_id === $run->id,
                'writeUntil' => $c->write_until?->toIso8601String(),
                'confirmWord' => strtoupper($run->api).config('testplattform.confirm_suffix', ' LIVE'),
            ],
            'fourEyes' => (bool) config('testplattform.import_four_eyes', false),
        ]);
    }

    public function mapping(Request $request, ImportRun $run): RedirectResponse
    {
        $this->editable($run);
        $data = $request->validate(['mapping' => ['required', 'array'], 'mapping.*' => ['nullable', 'string', 'max:200']]);
        $this->imports->saveMapping($run, array_map('strval', array_filter((array) $data['mapping'], fn ($v) => $v !== null)));

        return back()->with('status', 'Zuordnung gespeichert. Jetzt prüfen.');
    }

    public function check(Request $request, ImportRun $run): RedirectResponse
    {
        $this->editable($run);
        $this->imports->check($run, $this->user($request));

        return back()->with('status', 'Prüfung abgeschlossen.');
    }

    public function dryRun(Request $request, ImportRun $run): RedirectResponse
    {
        $this->editable($run);
        $this->imports->dryRun($run, $this->user($request));

        return back()->with('status', 'Probelauf abgeschlossen.');
    }

    public function requestApproval(Request $request, ImportRun $run): RedirectResponse
    {
        $this->editable($run);
        $this->imports->requestApproval($run, $this->user($request));

        return back()->with('status', 'Freigabe bei der Projektleitung angefragt.');
    }

    public function approve(Request $request, ImportRun $run, TwoFactor $twoFactor): RedirectResponse
    {
        $data = $request->validate(['code' => ['required', 'string', 'max:20']]);
        $user = $this->user($request);
        StepUpController::verifyCode($request, $twoFactor, $user, (string) $data['code']);
        $this->imports->approve($run, $user);

        return back()->with('status', 'Import freigegeben.');
    }

    /** Import-Modus: Live schreiben für genau diesen Import (nur Projektleitung, nach Freigabe). */
    public function enableImportMode(Request $request, ImportRun $run, TwoFactor $twoFactor): RedirectResponse
    {
        [, $max] = (array) config('testplattform.live_write_minutes', [15, 30]);
        $data = $request->validate([
            'minutes' => ['required', 'integer', 'min:1', 'max:'.(int) $max],
            'confirm' => ['required', 'string', 'max:40'],
            'code' => ['required', 'string', 'max:20'],
        ]);
        ConnectionController::checkConfirmWord($run->api, (string) $data['confirm']);
        $user = $this->user($request);
        StepUpController::verifyCode($request, $twoFactor, $user, (string) $data['code']);
        $this->connections->enableWrite($run->api, $user, (int) $data['minutes'], 'Import: '.$run->title, $run);

        return back()->with('status', 'Import-Modus für '.$data['minutes'].' Minuten eingeschaltet.');
    }

    public function execute(Request $request, ImportRun $run): RedirectResponse
    {
        if ($this->connections->get($run->api)->isLive()) {
            Gate::authorize('imports.approve');
        }
        $this->imports->execute($run, $this->user($request));

        return back()->with('status', 'Import ausgeführt. Jetzt kontrollieren.');
    }

    public function control(Request $request, ImportRun $run): RedirectResponse
    {
        $this->imports->control($run, $this->user($request));

        return back()->with('status', 'Kontrolle abgeschlossen; die Personendaten der Datei sind gelöscht.');
    }

    /** Entwurf verwerfen (nur Daten der Plattform; im Fremdsystem wird nichts gelöscht). */
    public function destroy(ImportRun $run): RedirectResponse
    {
        abort_if($run->executed_at !== null, 409, 'Ein ausgeführter Import bleibt als Bericht erhalten.');
        $run->delete();

        return redirect()->route('importe.index')->with('status', 'Import-Entwurf verworfen.');
    }

    private function editable(ImportRun $run): void
    {
        abort_if($run->executed_at !== null || $run->isApproved(), 409, 'Nach der Freigabe lässt sich der Import nicht mehr ändern.');
    }

    private function user(Request $request): User
    {
        /** @var User $user */
        $user = $request->user();

        return $user;
    }
}
