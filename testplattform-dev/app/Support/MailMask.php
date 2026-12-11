<?php

namespace App\Support;

/** Adresse für Anzeige und Kopfzeilen kürzen: l***@s***.ch (keine vollständige fremde Adresse in umgeleiteten Mails). */
final class MailMask
{
    public static function mask(string $address): string
    {
        [$lokal, $domain] = array_pad(explode('@', $address, 2), 2, '');

        return mb_substr($lokal, 0, 1).'***@'.mb_substr($domain, 0, 1).'***'.(str_contains($domain, '.') ? substr($domain, (int) strrpos($domain, '.')) : '');
    }
}
