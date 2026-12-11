<?php

namespace App\Http\Controllers;

use App\Connectors\CallResult;
use App\Connectors\CallService;
use App\Connectors\ConnectionManager;
use App\Connectors\PluginRegistry;
use App\Models\TestScenario;
use App\Models\User;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Http\UploadedFile;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Testseite je API (#212): Endpunkte aus der Beschreibung (plugin.json) nach Gruppen, Aufruf über die Plattform.
 * Der Browser spricht nie direkt mit einer API; Adressen und Schlüssel bleiben auf dem Server.
 */
class ApiController extends Controller
{
    /** Höchstgrösse einer Antwort, die an den Browser geht (Bytes). */
    private const MAX_BODY = 2 * 1024 * 1024;

    public function __construct(
        private readonly PluginRegistry $plugins,
        private readonly ConnectionManager $connections,
    ) {}

    public function show(Request $request, string $api): Response
    {
        $info = $this->plugins->api($api);
        abort_if($info === null, 404);
        $target = $this->connections->target($api);
        $manifest = $this->plugins->manifest($api, $target);
        $gruppen = [];
        foreach ((array) ($manifest['x-eduksx']['gruppen'] ?? []) as $g) {
            if (is_array($g) && isset($g['name'])) {
                $gruppen[(string) $g['name']] = (string) ($g['beschreibung'] ?? '');
            }
        }

        return Inertia::render('api/show', [
            'api' => $info,
            'manifestLoaded' => $manifest !== null,
            'target' => ['kind' => $target->kind, 'label' => $target->label(), 'mock' => $target->isMock()],
            'endpoints' => $this->plugins->endpoints($api, $target),
            'groupInfo' => $gruppen,
            'dataNotice' => $manifest['data_notice'] ?? $info['data_notice'],
            'testObjects' => array_values((array) config('testplattform.test_objects.'.$api, [])),
            'scenarios' => TestScenario::query()->where('api', $api)->orderBy('name')->get(['id', 'name', 'method', 'path', 'expect_status']),
            'selected' => $request->query('endpunkt'),
        ]);
    }

    /** Beschreibung neu von der API laden (nach einem Update der API). */
    public function refresh(string $api): RedirectResponse
    {
        abort_if($this->plugins->api($api) === null, 404);
        $m = $this->plugins->manifest($api, $this->connections->target($api), true);

        return back()->with($m !== null ? 'status' : 'error', $m !== null ? 'Beschreibung neu geladen.' : 'Die API antwortet nicht; es gibt auch keine gespeicherte Beschreibung.');
    }

    /** Aufruf eines Endpunkts (JSON). Multipart für Endpunkte mit Datei-Upload. */
    public function call(Request $request, string $api, CallService $calls): JsonResponse
    {
        abort_if($this->plugins->api($api) === null, 404);
        $data = $request->validate([
            'method' => ['required', 'string', 'in:GET,POST,PUT,PATCH,DELETE'],
            'path' => ['required', 'string', 'max:500', 'starts_with:/'],
            'query' => ['nullable', 'array'],
            'query.*' => ['nullable', 'string', 'max:2000'],
            'body' => ['nullable', 'string', 'max:1000000'],
            'fields' => ['nullable', 'array'],
            'fields.*' => ['nullable', 'string', 'max:100000'],
            'files' => ['nullable', 'array'],
            'files.*' => ['nullable'],
            'confirmed' => ['nullable', 'boolean'],
        ]);
        /** @var User $user */
        $user = $request->user();
        $query = array_filter(array_map(fn ($v) => (string) $v, (array) ($data['query'] ?? [])), fn ($v) => $v !== '');
        $files = [];
        foreach ((array) $request->file('files', []) as $name => $f) {
            $liste = array_values(array_filter(is_array($f) ? $f : [$f], fn ($x) => $x instanceof UploadedFile));
            if ($liste !== []) {
                $files[(string) $name] = count($liste) === 1 && ! is_array($f) ? $liste[0] : $liste;
            }
        }
        $fields = array_filter(array_map(fn ($v) => (string) $v, (array) ($data['fields'] ?? [])), fn ($v) => $v !== '');
        $body = isset($data['body']) && trim((string) $data['body']) !== '' ? (string) $data['body'] : null;
        if ($body !== null && $files === [] && json_decode($body) === null && json_last_error() !== JSON_ERROR_NONE) {
            return response()->json(['message' => 'Der Body ist kein gültiges JSON.', 'errors' => ['body' => ['Der Body ist kein gültiges JSON.']]], 422);
        }

        $aus = $calls->call($user, $api, (string) $data['method'], (string) $data['path'], $query, $body, (bool) ($data['confirmed'] ?? false), $files, $fields, $body !== null ? 'application/json' : null);

        return response()->json(self::present($aus['result'], $aus['endpoint'], $aus['target']->label()));
    }

    /**
     * Antwort für den Browser: Text bzw. JSON direkt, Dateien als Base64 (zum Herunterladen), gekürzt bei Übergrösse.
     *
     * @param  array<string, mixed>|null  $endpoint
     * @return array<string, mixed>
     */
    public static function present(CallResult $r, ?array $endpoint, string $targetLabel): array
    {
        $typ = strtolower($r->headers['content-type'] ?? '');
        $text = $typ === '' || str_contains($typ, 'json') || str_starts_with($typ, 'text/') || str_contains($typ, 'xml');
        $gross = strlen($r->body) > self::MAX_BODY;

        return [
            'status' => $r->status,
            'ok' => $r->ok(),
            'blocked' => $r->blocked,
            'code' => $r->code,
            'durationMs' => $r->durationMs,
            'contentType' => $typ !== '' ? $typ : null,
            'fileName' => self::fileName($r->headers['content-disposition'] ?? ''),
            'binary' => ! $text,
            'truncated' => $gross,
            'body' => $text ? ($gross ? substr($r->body, 0, self::MAX_BODY) : $r->body) : ($gross ? null : base64_encode($r->body)),
            'size' => strlen($r->body),
            'endpoint' => $endpoint['id'] ?? null,
            'target' => $targetLabel,
        ];
    }

    private static function fileName(string $disposition): ?string
    {
        if (preg_match('/filename\*?=(?:UTF-8\'\')?"?([^";]+)"?/i', $disposition, $m) === 1) {
            return basename(rawurldecode($m[1]));
        }

        return null;
    }
}
