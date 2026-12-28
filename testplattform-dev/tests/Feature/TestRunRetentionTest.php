<?php

namespace Tests\Feature;

use App\Models\TestRun;
use App\Models\TestScenario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/** Frist der Testläufe (#367): 90 Tage, Testszenarien bleiben. */
class TestRunRetentionTest extends TestCase
{
    use RefreshDatabase;

    private function runFromDaysAgo(int $days): TestRun
    {
        $run = TestRun::query()->create(['api' => 'escola', 'target' => 'simulation', 'passed' => 1, 'failed' => 0, 'duration_ms' => 5, 'results' => []]);
        $run->forceFill(['created_at' => now()->subDays($days)])->save();

        return $run;
    }

    public function test_old_runs_are_deleted_and_scenarios_stay_usable(): void
    {
        $this->signIn('editor');
        $scenario = TestScenario::query()->create(['name' => 'Status', 'api' => 'escola', 'method' => 'GET', 'path' => '/api/v1/status', 'expect_status' => 200]);
        $scenario->forceFill(['created_at' => now()->subDays(200)])->save();
        $old = $this->runFromDaysAgo(91);
        $new = $this->runFromDaysAgo(89);

        $this->artisan('testplattform:testlaeufe-aufraeumen')->assertSuccessful();

        $this->assertNull(TestRun::query()->find($old->id));
        $this->assertNotNull(TestRun::query()->find($new->id));
        $this->assertNotNull(TestScenario::query()->find($scenario->id));
        $this->post('/testlaeufe/escola')->assertRedirect();
        $this->assertSame(2, TestRun::query()->count());
    }

    public function test_cleanup_refuses_a_missing_retention_period(): void
    {
        config(['testplattform.test_runs.retention_days' => 0]);
        $this->runFromDaysAgo(400);

        $this->artisan('testplattform:testlaeufe-aufraeumen')->assertFailed();

        $this->assertSame(1, TestRun::query()->count());
    }

    public function test_cleanup_is_scheduled(): void
    {
        $this->artisan('schedule:list')->expectsOutputToContain('testplattform:testlaeufe-aufraeumen');
    }
}
