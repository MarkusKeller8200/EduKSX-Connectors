<?php

namespace Tests\Feature;

use App\Logging\LogRule;
use App\Models\AuditEntry;
use EduKSX\Core\Logging\UseEduksxFormat;
use EduKSX\Core\RequestId;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Facades\Log;
use RuntimeException;
use Tests\TestCase;

/** Protokollkanäle, request_id und Frist der Prüfspur (Connectors #290). */
class LogChannelsTest extends TestCase
{
    use RefreshDatabase;

    public function test_every_channel_carries_the_rule(): void
    {
        foreach ((array) config('logging.channels') as $name => $channel) {
            if ($name === 'null') {
                continue;
            }
            $this->assertContains(LogRule::class, (array) ($channel['tap'] ?? []), 'Kanal ohne Protokollregel: '.$name);
        }
        $this->assertArrayHasKey((string) config('logging.default'), (array) config('logging.channels'));
    }

    public function test_line_of_a_real_channel_has_request_id_and_no_text(): void
    {
        $file = tempnam(sys_get_temp_dir(), 'log');
        config(['logging.channels.probe' => [
            'driver' => 'single', 'path' => $file, 'level' => 'debug',
            'tap' => [LogRule::class, UseEduksxFormat::class],
        ]]);
        Context::add(RequestId::CONTEXT_KEY, 'probe-anfrage-1');
        $e = new RuntimeException('Muster Beispiel max.muster@schule.example');

        Log::channel('probe')->error($e->getMessage(), ['exception' => $e, 'userId' => 7]);

        $line = (string) file_get_contents($file);
        unlink($file);
        $this->assertJson(trim($line));
        $this->assertStringContainsString('probe-anfrage-1', $line);
        $this->assertStringContainsString('RuntimeException', $line);
        $this->assertStringNotContainsString('Muster', $line);
        $this->assertStringNotContainsString('schule.example', $line);
        $this->assertStringNotContainsString('maskiert', $line);
        $this->assertStringNotContainsString('userId', $line);
    }

    public function test_every_response_carries_a_request_id(): void
    {
        $this->get('/up')->assertHeader(RequestId::HEADER);
    }

    public function test_audit_entries_are_deleted_after_the_retention_period(): void
    {
        config(['testplattform.audit.retention_days' => 90]);
        $old = AuditEntry::query()->create(['api' => 'escola', 'target' => 'simulation', 'event' => 'call']);
        $old->forceFill(['created_at' => now()->subDays(91)])->save();
        $new = AuditEntry::query()->create(['api' => 'escola', 'target' => 'simulation', 'event' => 'call']);
        $new->forceFill(['created_at' => now()->subDays(89)])->save();

        $this->artisan('testplattform:pruefspur-aufraeumen')->assertSuccessful();

        $this->assertNull(AuditEntry::query()->find($old->id));
        $this->assertNotNull(AuditEntry::query()->find($new->id));
    }

    public function test_cleanup_refuses_a_missing_retention_period(): void
    {
        config(['testplattform.audit.retention_days' => 0]);
        AuditEntry::query()->create(['api' => 'escola', 'target' => 'simulation', 'event' => 'call']);

        $this->artisan('testplattform:pruefspur-aufraeumen')->assertFailed();

        $this->assertSame(1, AuditEntry::query()->count());
    }

    public function test_cleanup_is_scheduled(): void
    {
        $this->artisan('schedule:list')->expectsOutputToContain('testplattform:pruefspur-aufraeumen');
    }
}
