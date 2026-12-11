<?php

namespace App\Http\Controllers;

use App\Models\AuditEntry;
use App\Models\ImportRun;
use App\Models\TestRun;
use Inertia\Inertia;
use Inertia\Response;

/** Übersicht (#209): Zustand der APIs (aus den geteilten Angaben), letzte Testläufe, offene Importe, letzte Aufrufe. */
class DashboardController extends Controller
{
    public function __invoke(): Response
    {
        return Inertia::render('uebersicht', [
            'runs' => TestRun::query()->latest()->limit(5)->get(['id', 'api', 'target', 'passed', 'failed', 'created_at'])
                ->map(fn (TestRun $r) => ['id' => $r->id, 'api' => $r->api, 'target' => $r->target, 'passed' => $r->passed, 'failed' => $r->failed, 'at' => $r->created_at?->toIso8601String()]),
            'imports' => ImportRun::query()->whereNot('status', 'abgeschlossen')->latest()->limit(5)->get(['id', 'api', 'title', 'step', 'status'])
                ->map(fn (ImportRun $r) => ['id' => $r->id, 'api' => $r->api, 'title' => $r->title, 'step' => $r->step, 'status' => $r->status]),
            'calls' => AuditEntry::query()->with('user:id,name')->latest('id')->limit(8)->get()
                ->map(fn (AuditEntry $e) => AuditController::row($e)),
            'today' => [
                'calls' => AuditEntry::query()->whereIn('event', ['call', 'blocked'])->where('created_at', '>=', today())->count(),
                'blocked' => AuditEntry::query()->where('event', 'blocked')->where('created_at', '>=', today())->count(),
                'liveWrites' => AuditEntry::query()->where('event', 'call')->where('target', 'live')->where('writes', true)->where('dry_run', false)->where('created_at', '>=', today())->count(),
            ],
        ]);
    }
}
