<?php

namespace App\Support;

use App\Mail\PlatformNotice;
use App\Models\ApiConnection;
use App\Models\ImportRun;
use App\Models\TestRun;
use App\Models\User;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Mail;
use Throwable;

/**
 * Benachrichtigungen per Mail aus eduksx/core (#216). Versand über die Standard-Verbindung; auf DEV leitet
 * MailRedirect fremde Empfänger um. Ein Fehler beim Versand bricht den Aufruf nie ab (nur Protokoll).
 */
class Notifier
{
    public function liveWriteEnabled(string $api, User $user, ApiConnection $c): void
    {
        $this->send([$user->email, $this->lead()], 'Live schreiben eingeschaltet: '.$api, [
            'Wer: '.$user->name,
            'API: '.$api.' · Umfang: '.($c->write_scope === 'import' ? 'Import-Modus' : 'nur Testobjekte'),
            'Bis: '.$c->write_until?->timezone('Europe/Zurich')->format('d.m.Y H:i'),
            'Grund: '.$c->write_reason,
        ], url('/verbindungen'));
    }

    public function liveWrite(string $api, User $user, string $method, string $endpoint, int $status): void
    {
        $this->send([$user->email], 'Schreibender Live-Aufruf: '.$api, [
            $method.' '.$endpoint.' → Status '.$status,
            'Wer: '.$user->name,
        ], url('/protokoll'));
    }

    public function importApprovalRequested(ImportRun $run, User $user): void
    {
        $this->send([$this->lead()], 'Freigabe angefragt: '.$run->title, [
            $user->name.' bittet um Freigabe des Import-Modus für '.$run->api.'.',
            'Zeilen: '.count($run->rows ?? []),
        ], url('/importe/'.$run->id));
    }

    public function importApproved(ImportRun $run, User $approver, ?User $requester): void
    {
        $this->send([$requester?->email, $this->lead()], 'Import freigegeben: '.$run->title, [
            'Freigegeben von: '.$approver->name,
        ], url('/importe/'.$run->id));
    }

    /** @param array<string, int> $counts */
    public function importFinished(ImportRun $run, User $user, array $counts): void
    {
        $zeilen = [];
        foreach ($counts as $k => $v) {
            $zeilen[] = $k.': '.$v;
        }
        $this->send([$user->email, $this->lead()], 'Import abgeschlossen: '.$run->title, $zeilen, url('/importe/'.$run->id));
    }

    public function testRunFailed(TestRun $run, ?User $user): void
    {
        $this->send([$user?->email], 'Testlauf mit Fehlern: '.$run->api, [
            $run->passed.' ok · '.$run->failed.' Fehler · Ziel '.$run->target,
        ], url('/testlaeufe/'.$run->id));
    }

    private function lead(): ?string
    {
        $lead = config('testplattform.mail.lead');

        return is_string($lead) && $lead !== '' ? $lead : null;
    }

    /**
     * @param  list<string|null>  $to
     * @param  list<string>  $lines
     */
    private function send(array $to, string $title, array $lines, ?string $link): void
    {
        $to = array_values(array_unique(array_filter($to, fn ($a) => is_string($a) && $a !== '')));
        if ($to === []) {
            return;
        }
        try {
            Mail::to($to)->send(new PlatformNotice($title, $lines, $link));
        } catch (Throwable $e) {
            Log::warning('Benachrichtigung nicht gesendet', ['art' => class_basename($e)]);
        }
    }
}
