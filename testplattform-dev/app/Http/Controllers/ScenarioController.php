<?php

namespace App\Http\Controllers;

use App\Connectors\PluginRegistry;
use App\Models\TestScenario;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/** Testfälle (#213): gespeicherte Aufrufe mit erwartetem Status, je API als Testlauf ausführbar. */
class ScenarioController extends Controller
{
    public function __construct(private readonly PluginRegistry $plugins) {}

    public function index(): Response
    {
        return Inertia::render('testfaelle', [
            'scenarios' => TestScenario::query()->orderBy('api')->orderBy('name')->get()
                ->map(fn (TestScenario $s) => [
                    'id' => $s->id, 'name' => $s->name, 'api' => $s->api, 'method' => $s->method, 'path' => $s->path,
                    'query' => $s->query ?? [], 'body' => $s->body, 'expectStatus' => $s->expect_status,
                ]),
            'apis' => array_values(array_map(fn ($a) => ['name' => $a['name'], 'title' => $a['title']], $this->plugins->apis())),
        ]);
    }

    public function store(Request $request): RedirectResponse
    {
        $data = $request->validate([
            'name' => ['required', 'string', 'max:160'],
            'api' => ['required', 'string', 'max:40'],
            'method' => ['required', 'in:GET,POST,PUT,PATCH,DELETE'],
            'path' => ['required', 'string', 'max:300', 'starts_with:/'],
            'query' => ['nullable', 'array'],
            'query.*' => ['nullable', 'string', 'max:2000'],
            'body' => ['nullable', 'string', 'max:100000'],
            'expect_status' => ['required', 'integer', 'min:100', 'max:599'],
        ]);
        abort_if($this->plugins->api((string) $data['api']) === null, 404);
        $body = null;
        if (isset($data['body']) && trim((string) $data['body']) !== '') {
            $body = json_decode((string) $data['body'], true);
            if (! is_array($body)) {
                throw ValidationException::withMessages(['body' => 'Der Body ist kein gültiges JSON-Objekt.']);
            }
        }
        /** @var User $user */
        $user = $request->user();
        TestScenario::query()->create([
            'name' => $data['name'],
            'api' => $data['api'],
            'method' => $data['method'],
            'path' => $data['path'],
            'query' => array_filter((array) ($data['query'] ?? []), fn ($v) => $v !== null && $v !== ''),
            'body' => $body,
            'expect_status' => (int) $data['expect_status'],
            'created_by' => $user->id,
        ]);

        return back()->with('status', 'Testfall «'.$data['name'].'» gespeichert.');
    }

    public function destroy(TestScenario $scenario): RedirectResponse
    {
        $name = $scenario->name;
        $scenario->delete();

        return back()->with('status', 'Testfall «'.$name.'» entfernt.');
    }
}
