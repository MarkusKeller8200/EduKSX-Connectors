<?php

namespace App\Logging;

use Illuminate\Log\Logger;
use Monolog\Handler\ProcessableHandlerInterface;
use Monolog\LogRecord;
use Throwable;

/**
 * «tap» für die Protokollkanäle (Connectors #288, Regel in docs/konventionen.md): Eine Zeile zu einer Ausnahme
 * trägt nur Art und Stelle im Code – nicht den Text der Ausnahme (er kann Adressen, Kennungen oder Antworten der
 * Fremdsysteme enthalten) und nicht die Benutzer-ID, die Laravel von sich aus anhängt.
 *
 * Mit `CONNECTORS_FEHLERTEXT_PROTOKOLL=1` (config logging.fehlertext) bleibt der Text für die Fehlersuche
 * stehen; die Maskierung aus eduksx/core (UseEduksxFormat) gilt dann weiter. Die Benutzer-ID fällt immer weg.
 */
final class LogRule
{
    public function __invoke(Logger $logger): void
    {
        $monolog = $logger->getLogger();
        if (! $monolog instanceof \Monolog\Logger) {
            return;
        }
        $withText = (bool) config('logging.fehlertext', false);
        foreach ($monolog->getHandlers() as $handler) {
            if ($handler instanceof ProcessableHandlerInterface) {
                $handler->pushProcessor(static fn (LogRecord $record): LogRecord => self::apply($record, $withText));
            }
        }
    }

    public static function apply(LogRecord $record, bool $withText = false): LogRecord
    {
        $context = $record->context;
        unset($context['userId']);
        $exception = $context['exception'] ?? null;
        if (! $exception instanceof Throwable || $withText) {
            return $record->with(context: $context);
        }
        $class = $exception::class;
        $context['exception'] = [
            'class' => $class,
            'at' => basename($exception->getFile()).':'.$exception->getLine(),
        ];

        return $record->with(message: $class, context: $context);
    }
}
