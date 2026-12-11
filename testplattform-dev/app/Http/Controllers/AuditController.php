<?php

namespace App\Http\Controllers;

use App\Models\AuditEntry;
use Illuminate\Http\Request;
use Inertia\Inertia;
use Inertia\Response;

/** Protokoll aller Aufrufe (#211): wer, wann, welche API, Ziel, Endpunkt-Vorlage, Status – ohne Inhalte. */
class AuditController extends Controller
{
    public function index(Request $request): Response
    {
        $filter = $request->validate([
            'api' => ['nullable', 'string', 'max:40'],
            'target' => ['nullable', 'in:simulation,live'],
            'event' => ['nullable', 'in:call,blocked,connection,import,account'],
            'nur_schreibend' => ['nullable', 'boolean'],
        ]);
        $q = AuditEntry::query()->with('user:id,name')->latest('id');
        foreach (['api', 'target', 'event'] as $f) {
            if (! empty($filter[$f])) {
                $q->where($f, $filter[$f]);
            }
        }
        if (! empty($filter['nur_schreibend'])) {
            $q->where('writes', true);
        }
        $seite = $q->paginate(50)->withQueryString();

        return Inertia::render('protokoll', [
            'entries' => collect($seite->items())->map(fn (AuditEntry $e) => self::row($e)),
            'pagination' => ['current' => $seite->currentPage(), 'last' => $seite->lastPage(), 'total' => $seite->total(), 'prev' => $seite->previousPageUrl(), 'next' => $seite->nextPageUrl()],
            'filter' => $filter,
        ]);
    }

    /** @return array<string, mixed> */
    public static function row(AuditEntry $e): array
    {
        return [
            'id' => $e->id,
            'at' => $e->created_at?->toIso8601String(),
            'user' => $e->user?->name,
            'api' => $e->api,
            'target' => $e->target,
            'event' => $e->event,
            'method' => $e->method,
            'endpoint' => $e->endpoint,
            'status' => $e->status,
            'dryRun' => (bool) $e->dry_run,
            'writes' => (bool) $e->writes,
            'durationMs' => $e->duration_ms,
            'note' => $e->note,
        ];
    }
}
