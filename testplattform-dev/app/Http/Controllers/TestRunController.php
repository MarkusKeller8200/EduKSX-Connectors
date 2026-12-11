<?php

namespace App\Http\Controllers;

use App\Connectors\CallService;
use App\Connectors\ConnectionManager;
use App\Connectors\PluginRegistry;
use App\Models\TestRun;
use App\Models\TestScenario;
use App\Models\User;
use App\Support\Notifier;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Testläufe (#213): alle Testfälle einer API gegen die aktuelle Verbindung. Schreibende Testfälle laufen nie bestätigt –
 * in «Live lesen» und «Live schreiben» greift der Schreibschutz (Probelauf bzw. 423/428), was als Ergebnis zählt.
 */
class TestRunController extends Controller
{
    public function index(): Response
    {
        return Inertia::render('testlaeufe', [
            'runs' => TestRun::query()->with('starter:id,name')->latest()->limit(100)->get()
                ->map(fn (TestRun $r) => [
                    'id' => $r->id, 'api' => $r->api, 'target' => $r->target, 'passed' => $r->passed, 'failed' => $r->failed,
                    'durationMs' => $r->duration_ms, 'at' => $r->created_at?->toIso8601String(), 'user' => $r->starter?->name,
                ]),
        ]);
    }

    public function show(TestRun $run): Response
    {
        $run->load('starter:id,name');

        return Inertia::render('testlauf', [
            'run' => [
                'id' => $run->id, 'api' => $run->api, 'target' => $run->target, 'passed' => $run->passed, 'failed' => $run->failed,
                'durationMs' => $run->duration_ms, 'at' => $run->created_at?->toIso8601String(), 'user' => $run->starter?->name,
                'results' => $run->results,
            ],
        ]);
    }

    public function run(Request $request, string $api, PluginRegistry $plugins, CallService $calls, ConnectionManager $connections, Notifier $notifier): RedirectResponse
    {
        abort_if($plugins->api($api) === null, 404);
        $faelle = TestScenario::query()->where('api', $api)->orderBy('name')->get();
        if ($faelle->isEmpty()) {
            return back()->with('error', 'Für diese API gibt es noch keine Testfälle.');
        }
        /** @var User $user */
        $user = $request->user();
        $target = $connections->target($api);
        $ergebnisse = [];
        $ok = 0;
        $start = hrtime(true);
        foreach ($faelle as $f) {
            $aus = $calls->call($user, $api, $f->method, $f->path, array_map('strval', $f->query ?? []), $f->body !== null ? (string) json_encode($f->body, JSON_UNESCAPED_UNICODE) : null);
            $r = $aus['result'];
            $bestanden = $r->status === $f->expect_status;
            $ok += $bestanden ? 1 : 0;
            $ergebnisse[] = [
                'scenario' => $f->id, 'name' => $f->name, 'method' => $f->method, 'path' => $f->path,
                'expected' => $f->expect_status, 'got' => $r->status, 'ok' => $bestanden, 'blocked' => $r->blocked,
                'code' => $r->code, 'durationMs' => $r->durationMs,
            ];
        }
        $lauf = TestRun::query()->create([
            'api' => $api,
            'target' => $target->kind,
            'passed' => $ok,
            'failed' => count($ergebnisse) - $ok,
            'duration_ms' => (int) ((hrtime(true) - $start) / 1_000_000),
            'results' => $ergebnisse,
            'started_by' => $user->id,
        ]);
        if ($lauf->failed > 0) {
            $notifier->testRunFailed($lauf, $user);
        }

        return redirect()->route('testlaeufe.show', $lauf)->with($lauf->failed > 0 ? 'error' : 'status', $ok.' von '.count($ergebnisse).' Testfällen bestanden.');
    }
}
