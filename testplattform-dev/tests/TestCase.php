<?php

namespace Tests;

use App\Auth\TwoFactor;
use App\Models\User;
use Illuminate\Foundation\Testing\TestCase as BaseTestCase;

abstract class TestCase extends BaseTestCase
{
    /** Erfundene Live-Adresse (nie erreichbar; Aufrufe nur mit Http::fake). */
    protected const LIVE_URL = 'https://escola-live.test.example';

    protected function setUp(): void
    {
        parent::setUp();
        $this->withoutVite();
        // Beschreibungen aus tests/fixtures (keine laufende API nötig)
        config(['testplattform.manifest_path' => base_path('tests/fixtures/manifeste')]);
        foreach (['escola', 'cmi', 'slplaner', 'deepsign'] as $api) {
            config(["testplattform.targets.$api" => ['sim_url' => null, 'sim_api_key' => null, 'live_url' => null, 'live_api_key' => null]]);
        }
    }

    /** Angemeldet mit bestätigtem zweitem Faktor (erfundenes Konto). */
    protected function signIn(string $role = 'admin'): User
    {
        $user = User::factory()->role($role)->withTwoFactor()->create();
        $this->actingAs($user)->withSession([TwoFactor::SESSION_CONFIRMED => now()->getTimestamp()]);

        return $user;
    }

    /** Live-Ziel für eine API einrichten (Adresse erfunden). */
    protected function enableLiveTarget(string $api = 'escola'): void
    {
        config(["testplattform.targets.$api.live_url" => str_replace('escola', $api, self::LIVE_URL), "testplattform.targets.$api.live_api_key" => 'test-key']);
    }
}
