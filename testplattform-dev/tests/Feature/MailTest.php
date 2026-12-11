<?php

namespace Tests\Feature;

use App\Mail\PlatformNotice;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Mail\Events\MessageSent;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Mail;
use Symfony\Component\Mime\Email;
use Tests\TestCase;

/** Mail aus eduksx/core mit DEV-Umleitung (#216). */
class MailTest extends TestCase
{
    use RefreshDatabase;

    /** @return list<Email> */
    private function sent(callable $send): array
    {
        $mails = [];
        Event::listen(MessageSent::class, function (MessageSent $e) use (&$mails): void {
            $mails[] = $e->message;
        });
        $send();

        return $mails;
    }

    public function test_fremde_empfaenger_werden_umgeleitet(): void
    {
        $mails = $this->sent(fn () => Mail::to(['lehrperson@sekbuelach.ch', 'dev@test.example'])->send(new PlatformNotice('Test', ['Zeile'])));
        $this->assertCount(1, $mails);
        $an = array_map(fn ($a) => $a->getAddress(), $mails[0]->getTo());
        $this->assertSame(['umleitung@test.example', 'dev@test.example'], $an);
        $this->assertStringStartsWith('[Testplattform DEV]', (string) $mails[0]->getSubject());
    }

    public function test_ohne_umleitung_wird_nicht_an_fremde_gesendet(): void
    {
        config(['testplattform.mail.redirect_to' => null]);
        $mails = $this->sent(fn () => Mail::to('lehrperson@sekbuelach.ch')->send(new PlatformNotice('Test', ['Zeile'])));
        $this->assertSame([], $mails);
    }

    public function test_mail_seite_und_core_endpunkte(): void
    {
        $this->signIn('admin');
        $this->get('/mail')->assertOk();
        $this->getJson('/mail/verbindungen')->assertOk();
    }

    public function test_mail_verbindungen_nur_mit_recht(): void
    {
        $this->signIn('editor');
        $this->get('/mail')->assertOk();
        $this->postJson('/mail/verbindungen', ['name' => 'x'])->assertForbidden();
    }
}
