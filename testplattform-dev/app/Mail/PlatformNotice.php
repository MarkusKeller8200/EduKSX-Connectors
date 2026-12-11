<?php

namespace App\Mail;

use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Mail\Mailables\Envelope;

/**
 * Benachrichtigung der Testplattform (#216): nur Funktionsangaben (API, Endpunkt-Vorlage, Status, Zähler), nie
 * Personendaten oder Inhalte von Aufrufen.
 */
class PlatformNotice extends Mailable
{
    use Queueable;

    /** @param list<string> $lines */
    public function __construct(public readonly string $title, public readonly array $lines, public readonly ?string $link = null) {}

    public function envelope(): Envelope
    {
        return new Envelope(subject: '[Testplattform DEV] '.$this->title);
    }

    public function content(): Content
    {
        return new Content(view: 'mail.notice', text: 'mail.notice-text');
    }
}
