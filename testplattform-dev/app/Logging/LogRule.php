<?php

namespace App\Logging;

use Illuminate\Log\Logger;
use Monolog\LogRecord;
use Throwable;

/**
 * «tap» für die Protokollkanäle (Connectors #288, Regel in docs/konventionen.md): Eine Zeile zu einer Ausnahme
 * trägt nur Art und Stelle im Code – nicht den Text der Ausnahme (er kann Adressen, Kennungen oder Antworten der
 * Fremdsysteme enthalten) und nicht die Benutzer-ID, die Laravel von sich aus anhängt.
 *
 * Trägt `CONNECTORS_FEHLERTEXT_PROTOKOLL` (config logging.fehlertext) ein gültiges Ablaufdatum `JJJJ-MM-TT`
 * (bis und mit diesem Tag, höchstens 7 Tage voraus, #291), kommt der Text für die Fehlersuche dazu:
 * maskiert (E-Mail-Adressen, GUIDs, AHV-Nummern, Daten, längere Ziffernfolgen) und auf 200 Zeichen gekürzt, wie
 * bei den Python-APIs (shared/vertrag.py). Namen erkennt die Maske nicht. Stacktrace, Vorgänger-Ausnahme und
 * Benutzer-ID fallen immer weg. Eine eigene Meldung (`Log::error('Import fehlgeschlagen', ['exception' => $e])`)
 * bleibt stehen; ersetzt wird nur die Meldung, die Laravel aus dem Text der Ausnahme bildet.
 */
final class LogRule
{
    public function __invoke(Logger $logger): void
    {
        $monolog = $logger->getLogger();
        if (! $monolog instanceof \Monolog\Logger) {
            return;
        }
        // Datum je Zeile prüfen, nicht einmal beim Aufbau: auch ein lange laufender Prozess hält den Ablauf ein
        $value = config('logging.fehlertext');
        // Am Logger selbst, nicht am Handler: läuft so vor den Prozessoren der Handler (Maskierung aus eduksx/core).
        // Sonst verändert die Maske zuerst die Meldung, sie gilt nicht mehr als Text der Ausnahme und bliebe stehen (#290).
        $monolog->pushProcessor(static fn (LogRecord $record): LogRecord => self::apply($record, self::enabled($value)));
    }

    /** Höchstens so viele Tage darf das Ablaufdatum voraus liegen (wie FEHLERTEXT_TAGE in shared/vertrag.py). */
    public const MAX_DAYS = 7;

    /** Schalter mit Ablaufdatum (#291): `1`, `true`, ein abgelaufenes oder zu fernes Datum schalten nichts ein. */
    public static function enabled(mixed $value, ?\DateTimeImmutable $today = null): bool
    {
        if (! is_string($value) || preg_match('/^\d{4}-\d{2}-\d{2}$/', $value) !== 1) {
            return false;
        }
        $until = \DateTimeImmutable::createFromFormat('!Y-m-d', $value);
        if ($until === false || $until->format('Y-m-d') !== $value) {
            return false;
        }
        $today = ($today ?? new \DateTimeImmutable)->setTime(0, 0);

        return $until >= $today && $until <= $today->modify('+'.self::MAX_DAYS.' days');
    }

    public static function apply(LogRecord $record, bool $withText = false): LogRecord
    {
        $context = $record->context;
        unset($context['userId']);
        $exception = $context['exception'] ?? null;
        if (! $exception instanceof Throwable) {
            return $record->with(context: $context);
        }
        $class = $exception::class;
        $context['exception'] = [
            'class' => $class,
            'at' => basename($exception->getFile()).':'.$exception->getLine(),
        ];
        if ($withText) {
            $context['exception']['message'] = self::masked($exception->getMessage());
        }
        // Laravel meldet eine Ausnahme mit ihrem Text als Meldung; eine eigene Meldung bleibt
        $message = $record->message === $exception->getMessage() ? $class : $record->message;

        return $record->with(message: $message, context: $context);
    }

    /** Wie `maskiert` in shared/vertrag.py: Kennungen ersetzt, Leerraum zusammengezogen, 200 Zeichen. */
    public static function masked(string $text): string
    {
        $out = trim((string) preg_replace('/\s+/u', ' ', $text));
        $out = (string) preg_replace(
            [
                '/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/u',
                '/\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b/',
                '/\b756[.\s]?\d{4}[.\s]?\d{4}[.\s]?\d{2}\b/',
                '/\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b/',
                '/\d{4,}/',
            ],
            ['‹email›', '‹guid›', '‹ahv›', '‹datum›', '‹zahl›'],
            $out,
        );

        return mb_substr($out, 0, 200);
    }
}
