<?php

namespace Tests\Feature;

use App\Connectors\ConnectionManager;
use App\Connectors\PluginRegistry;
use App\Connectors\Target;
use App\Models\AuditEntry;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;

/** Verbindungen und Schreibschutz (#211, #212): Simulation, Live lesen, Live schreiben nur mit Testobjekten. */
class WriteGuardTest extends TestCase
{
    use RefreshDatabase;

    private function aufruf(string $method, string $path, array $extra = [])
    {
        return $this->postJson('/apis/escola/aufruf', ['method' => $method, 'path' => $path] + $extra);
    }

    public function test_vorgabe_ist_simulation_mit_attrappe(): void
    {
        $this->signIn('editor');
        Http::fake();
        $this->aufruf('GET', '/api/v1/students/650')->assertOk()->assertJsonPath('status', 200)->assertJsonPath('target', 'Simulation (Attrappe)');
        $r = $this->aufruf('PUT', '/api/v1/students/1234', ['body' => '{"vorname":"Lea"}'])->assertOk();
        $this->assertSame(200, $r->json('status'));
        $this->assertStringContainsString('"simulation":true', (string) $r->json('body'));
        Http::assertNothingSent();
    }

    public function test_unbekannte_und_geplante_endpunkte(): void
    {
        $this->signIn('editor');
        $this->aufruf('GET', '/gibt-es-nicht')->assertJsonPath('status', 404)->assertJsonPath('blocked', true);
        $this->aufruf('POST', '/api/v1/future')->assertJsonPath('status', 409)->assertJsonPath('code', 'geplant');
        $this->aufruf('GET', '/../etc/passwd')->assertJsonPath('status', 400);
    }

    public function test_live_lesen_braucht_live_adresse(): void
    {
        $this->signIn('editor');
        $this->post('/verbindungen/escola/modus', ['mode' => 'live_read'])->assertSessionHasErrors('mode');
        $this->enableLiveTarget();
        $this->post('/verbindungen/escola/modus', ['mode' => 'live_read'])->assertSessionHasNoErrors();
        $this->assertSame('live_read', app(ConnectionManager::class)->get('escola')->effectiveMode());
    }

    public function test_live_lesen_schreibt_nur_als_probelauf(): void
    {
        $this->signIn('editor');
        $this->enableLiveTarget();
        Http::fake(['escola-live.test.example/*' => Http::response(['ok' => true, 'probelauf' => true])]);
        $this->post('/verbindungen/escola/modus', ['mode' => 'live_read']);

        $this->aufruf('GET', '/api/v1/students/650')->assertJsonPath('status', 200)->assertJsonPath('target', 'Live');
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{}'])->assertJsonPath('status', 423)->assertJsonPath('code', 'live_lesen');
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{}', 'query' => ['probelauf' => 'true']])->assertJsonPath('status', 200);

        Http::assertSent(fn ($r) => $r->hasHeader('X-API-Key', 'test-key') && str_contains($r->url(), 'probelauf=true'));
    }

    public function test_live_schreiben_einschalten_braucht_wort_grund_und_code(): void
    {
        $this->signIn('editor');
        $this->enableLiveTarget();
        $this->post('/verbindungen/escola/modus', ['mode' => 'live_read']);
        $this->post('/verbindungen/escola/live-schreiben', ['minutes' => 15, 'reason' => 'Abnahme #212', 'confirm' => 'escola live', 'code' => '000000'])
            ->assertSessionHasErrors('confirm');
        $this->post('/verbindungen/escola/live-schreiben', ['minutes' => 15, 'reason' => 'Abnahme #212', 'confirm' => 'ESCOLA LIVE', 'code' => '000000'])
            ->assertSessionHasErrors('code');
        $this->post('/verbindungen/escola/live-schreiben', ['minutes' => 60, 'reason' => 'Abnahme #212', 'confirm' => 'ESCOLA LIVE', 'code' => '000000'])
            ->assertSessionHasErrors('minutes');
        $this->assertSame('live_read', app(ConnectionManager::class)->get('escola')->effectiveMode());
    }

    public function test_live_schreiben_nur_bestaetigt_nach_probelauf_und_mit_testobjekt(): void
    {
        $user = $this->signIn('editor');
        $this->enableLiveTarget();
        Http::fake(['escola-live.test.example/*' => Http::response(['ok' => true])]);
        app(ConnectionManager::class)->enableWrite('escola', $user, 15, 'Test');

        // ohne Bestätigung
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}'])->assertJsonPath('status', 428)->assertJsonPath('code', 'bestaetigung_noetig');
        // bestätigt, aber ohne Probelauf
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}', 'confirmed' => true])->assertJsonPath('code', 'probelauf_noetig');
        // Probelauf, dann derselbe Aufruf
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}', 'query' => ['probelauf' => 'true']])->assertJsonPath('status', 200);
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}', 'confirmed' => true])->assertJsonPath('status', 200)->assertJsonPath('blocked', false);
        // anderer Inhalt braucht einen eigenen Probelauf
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"Anders"}', 'confirmed' => true])->assertJsonPath('code', 'probelauf_noetig');
        // fremdes Objekt
        $this->aufruf('PUT', '/api/v1/students/1234', ['body' => '{}', 'query' => ['probelauf' => 'true']]);
        $this->aufruf('PUT', '/api/v1/students/1234', ['body' => '{}', 'confirmed' => true])->assertJsonPath('status', 403)->assertJsonPath('code', 'kein_testobjekt');
        // Anlegen ohne Objekt-ID: nur im Import-Modus
        $this->aufruf('POST', '/api/v1/students', ['body' => '{"nachname":"Neu"}', 'query' => ['probelauf' => 'true']]);
        $this->aufruf('POST', '/api/v1/students', ['body' => '{"nachname":"Neu"}', 'confirmed' => true])->assertJsonPath('status', 403);

        Http::assertSent(fn ($r) => $r->method() === 'PUT' && $r->url() === self::LIVE_URL.'/api/v1/students/650');
    }

    public function test_probelauf_aus_der_simulation_zaehlt_nicht_fuer_live_schreiben(): void
    {
        $user = $this->signIn('editor');
        // Probelauf in der Simulation (Attrappe)
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}', 'query' => ['probelauf' => 'true']])->assertJsonPath('status', 200);
        $this->enableLiveTarget();
        Http::fake(['escola-live.test.example/*' => Http::response(['ok' => true])]);
        app(ConnectionManager::class)->enableWrite('escola', $user, 15, 'Test');
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"SuS"}', 'confirmed' => true])->assertJsonPath('code', 'probelauf_noetig');
        Http::assertNotSent(fn ($r) => $r->method() === 'PUT');
    }

    public function test_live_schreiben_laeuft_ab(): void
    {
        $user = $this->signIn('editor');
        $this->enableLiveTarget();
        app(ConnectionManager::class)->enableWrite('escola', $user, 15, 'Test');
        $this->travel(16)->minutes();
        $this->assertSame('live_read', app(ConnectionManager::class)->get('escola')->mode);
        $this->assertTrue(AuditEntry::query()->where('note', 'Live schreiben abgelaufen')->exists());
    }

    public function test_protokoll_ohne_inhalte(): void
    {
        $user = $this->signIn('editor');
        $this->aufruf('PUT', '/api/v1/students/650', ['body' => '{"vorname":"Geheimer Wert"}']);
        $e = AuditEntry::query()->where('user_id', $user->id)->firstOrFail();
        $this->assertSame('/api/v1/students/{pid}', $e->endpoint);
        $this->assertSame('simulation', $e->target);
        $this->assertTrue($e->writes);
        $this->assertStringNotContainsString('Geheim', (string) json_encode(AuditEntry::query()->get()->toArray()));
        $this->get('/protokoll')->assertOk();
    }

    public function test_escola_sitzung_bleibt_auf_dem_server(): void
    {
        $this->signIn('editor');
        config(['testplattform.targets.escola.sim_url' => 'https://escola-sim.test.example']);
        Http::fake([
            'escola-sim.test.example/plugin.json' => Http::response([], 404),
            'escola-sim.test.example/api/v1/auth/login' => Http::response(['status' => 'angemeldet', 'session' => 'geheimer-sitzungsschluessel']),
            'escola-sim.test.example/*' => Http::response(['ok' => true]),
        ]);
        $r = $this->aufruf('POST', '/api/v1/auth/login', ['body' => '{"benutzername":"x","passwort":"y"}']);
        $this->assertStringNotContainsString('geheimer-sitzungsschluessel', (string) $r->getContent());
        $this->aufruf('GET', '/api/v1/students/650');
        Http::assertSent(fn ($req) => str_ends_with($req->url(), '/api/v1/students/650') && $req->hasHeader('X-Escola-Session', 'geheimer-sitzungsschluessel'));
        $this->assertNull(User::query()->first()?->getAttribute('session'));
    }

    /** #298: Der API-Key geht nie über eine Weiterleitung an einen anderen Server. */
    public function test_beschreibung_laden_folgt_keiner_weiterleitung(): void
    {
        $this->signIn('editor');
        $this->enableLiveTarget();
        $optionen = [];
        Http::fake(function ($request, array $options) use (&$optionen) {
            $optionen[] = $options['allow_redirects'] ?? null;

            return Http::response('', 302, ['Location' => 'https://fremd.example/plugin.json']);
        });
        app(PluginRegistry::class)->manifest('escola', Target::for('escola', Target::LIVE), true);
        $this->assertSame([false], $optionen);
    }
}
