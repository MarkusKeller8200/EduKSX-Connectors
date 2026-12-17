<?php

namespace Tests\Feature;

use App\Logging\LogRule;
use Monolog\Level;
use Monolog\LogRecord;
use RuntimeException;
use Tests\TestCase;

/** Protokollregel (Connectors #288): Ausnahmen ohne Text und ohne Benutzer-ID. */
class LogRuleTest extends TestCase
{
    private function record(array $context, string $message = 'x'): LogRecord
    {
        return new LogRecord(new \DateTimeImmutable, 'test', Level::Error, $message, $context);
    }

    public function test_exception_is_reduced_to_class_and_place(): void
    {
        $e = new RuntimeException('https://fremd.example/personen/4711 Muster Beispiel');
        $out = LogRule::apply($this->record(['exception' => $e, 'userId' => 7], $e->getMessage()));

        $this->assertSame(RuntimeException::class, $out->message);
        $this->assertSame(RuntimeException::class, $out->context['exception']['class']);
        $this->assertStringStartsWith('LogRuleTest.php:', $out->context['exception']['at']);
        $this->assertArrayNotHasKey('userId', $out->context);
        $this->assertStringNotContainsString('Muster', json_encode($out->toArray(), JSON_THROW_ON_ERROR));
    }

    public function test_switch_keeps_the_text_but_never_the_user_id(): void
    {
        $e = new RuntimeException('Muster Beispiel');
        $out = LogRule::apply($this->record(['exception' => $e, 'userId' => 7], $e->getMessage()), true);

        $this->assertSame('Muster Beispiel', $out->message);
        $this->assertSame($e, $out->context['exception']);
        $this->assertArrayNotHasKey('userId', $out->context);
    }

    public function test_lines_without_exception_stay_as_they_are(): void
    {
        $out = LogRule::apply($this->record(['art' => 'Notice'], 'Benachrichtigung nicht gesendet'));

        $this->assertSame('Benachrichtigung nicht gesendet', $out->message);
        $this->assertSame(['art' => 'Notice'], $out->context);
    }

    public function test_channels_of_the_container_use_the_rule(): void
    {
        foreach (['stack', 'single', 'daily', 'stderr'] as $channel) {
            $this->assertContains(LogRule::class, config("logging.channels.$channel.tap"), $channel);
        }
        $this->assertFalse(config('logging.fehlertext'));
        $this->assertSame(30, (int) config('logging.channels.daily.max_files'));
    }
}
