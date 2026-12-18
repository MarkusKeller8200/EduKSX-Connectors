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

        $this->assertSame(RuntimeException::class, $out->message);
        $this->assertSame('Muster Beispiel', $out->context['exception']['message']);
        $this->assertArrayNotHasKey('userId', $out->context);
    }

    public function test_text_is_masked_and_cut(): void
    {
        $text = "Person 4711123 max.muster@schule.example  geb. 01.02.2010,\n AHV 756.1234.5678.97 ".str_repeat('x', 400);
        $out = LogRule::masked($text);

        foreach (['4711123', 'max.muster', '01.02.2010', '756.1234'] as $value) {
            $this->assertStringNotContainsString($value, $out);
        }
        $this->assertStringContainsString('‹email›', $out);
        $this->assertStringContainsString('‹ahv›', $out);
        $this->assertSame(200, mb_strlen($out));
    }

    public function test_switch_needs_an_expiry_date_within_seven_days(): void
    {
        $today = new \DateTimeImmutable('2026-12-18 15:30');
        $cases = ['2026-12-18' => true, '2026-12-25' => true, '2026-12-26' => false, '2026-12-17' => false,
            '1' => false, 'true' => false, '2026-13-40' => false, '' => false];
        foreach ($cases as $value => $expected) {
            $this->assertSame($expected, LogRule::enabled((string) $value, $today), (string) $value);
        }
        $this->assertFalse(LogRule::enabled(true, $today));
        $this->assertFalse(LogRule::enabled(null, $today));
    }

    public function test_own_message_stays(): void
    {
        $e = new RuntimeException('Muster Beispiel');
        $out = LogRule::apply($this->record(['exception' => $e], 'Import fehlgeschlagen'));

        $this->assertSame('Import fehlgeschlagen', $out->message);
        $this->assertArrayNotHasKey('message', $out->context['exception']);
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
        $this->assertFalse(LogRule::enabled(config('logging.fehlertext')));
        $this->assertSame(30, (int) config('logging.channels.daily.max_files'));
    }
}
