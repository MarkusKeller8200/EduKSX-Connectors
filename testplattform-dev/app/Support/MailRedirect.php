<?php

namespace App\Support;

use Illuminate\Mail\Events\MessageSending;
use Symfony\Component\Mime\Address;
use Symfony\Component\Mime\Email;

/**
 * Mail-Umleitung auf DEV (#216, AGENTS.md «Testdaten»): Empfänger ausserhalb der erlaubten Domains (Vorgabe
 * `.example`) gehen an TESTPLATTFORM_MAIL_REDIRECT; ohne Umleitungsadresse entfallen sie. Bleibt niemand übrig, wird
 * nicht gesendet. Gilt für jede Mail der Plattform, auch die Testmail aus eduksx/core.
 */
class MailRedirect
{
    public function handle(MessageSending $event): bool
    {
        $message = $event->message;
        if (! $message instanceof Email) {
            return true;
        }
        $umleitung = config('testplattform.mail.redirect_to');
        $umleitung = is_string($umleitung) && $umleitung !== '' ? $umleitung : null;
        $geaendert = false;

        $neu = function (array $adressen) use ($umleitung, &$geaendert): array {
            $aus = [];
            foreach ($adressen as $a) {
                /** @var Address $a */
                if (self::allowed($a->getAddress())) {
                    $aus[] = $a;
                } else {
                    $geaendert = true;
                    if ($umleitung !== null) {
                        $aus[] = new Address($umleitung, 'Umgeleitet: '.MailMask::mask($a->getAddress()));
                    }
                }
            }

            return $aus;
        };
        $to = $neu($message->getTo());
        $cc = $neu($message->getCc());
        $bcc = $neu($message->getBcc());
        if ($to === [] && $cc === [] && $bcc === []) {
            return false;
        }
        if ($geaendert) {
            $message->to(...$to)->cc(...$cc)->bcc(...$bcc);
            $message->getHeaders()->addTextHeader('X-Testplattform-Umgeleitet', 'ja');
        }

        return true;
    }

    public static function allowed(string $address): bool
    {
        $address = strtolower(trim($address));
        $erlaubt = array_map('strtolower', (array) config('testplattform.mail.allowed_suffixes', ['.example']));
        $umleitung = strtolower((string) config('testplattform.mail.redirect_to', ''));
        if ($umleitung !== '' && $address === $umleitung) {
            return true;
        }
        foreach ($erlaubt as $suffix) {
            if ($suffix !== '' && str_ends_with($address, $suffix)) {
                return true;
            }
        }

        return false;
    }
}
