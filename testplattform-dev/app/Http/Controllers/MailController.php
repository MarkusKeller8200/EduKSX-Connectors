<?php

namespace App\Http\Controllers;

use App\Support\MailMask;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Mail (#216): Verbindungen mit dem Baustein aus eduksx/core (Endpunkte unter /mail/verbindungen), Mail-Protokoll ohne
 * Inhalt und die Regel der DEV-Umleitung.
 */
class MailController extends Controller
{
    public function __invoke(): Response
    {
        $log = Schema::hasTable('mail_log')
            ? DB::table('mail_log')->orderByDesc('id')->limit(50)->get()->map(fn ($r) => [
                'id' => $r->id, 'at' => $r->created_at, 'kind' => $r->kind, 'recipient' => $r->recipient,
                'status' => $r->status, 'mailer' => $r->mailer, 'error' => $r->error,
            ])
            : collect();
        $umleitung = config('testplattform.mail.redirect_to');
        $lead = config('testplattform.mail.lead');

        return Inertia::render('mail', [
            'endpoint' => url('/'.trim((string) config('eduksx.mail.path', 'mail/verbindungen'), '/')),
            'log' => $log,
            'redirect' => [
                'allowed' => array_values((array) config('testplattform.mail.allowed_suffixes', ['.example'])),
                'to' => is_string($umleitung) && $umleitung !== '' ? MailMask::mask($umleitung) : null,
                'lead' => is_string($lead) && $lead !== '' ? MailMask::mask($lead) : null,
            ],
        ]);
    }
}
