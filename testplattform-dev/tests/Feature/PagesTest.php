<?php

namespace Tests\Feature;

use App\Models\TestRun;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Inertia\Testing\AssertableInertia;
use Tests\TestCase;

/** Seiten und Testläufe (#209, #212, #213). */
class PagesTest extends TestCase
{
    use RefreshDatabase;

    public function test_alle_seiten_oeffnen(): void
    {
        $this->signIn('admin');
        foreach (['/', '/apis/escola', '/apis/cmi', '/verbindungen', '/protokoll', '/testfaelle', '/testlaeufe', '/importe', '/mail', '/benutzer'] as $pfad) {
            $this->get($pfad)->assertOk();
        }
        $this->get('/apis/gibtsnicht')->assertNotFound();
    }

    public function test_seitenleiste_bekommt_apis_mit_gruppen(): void
    {
        $this->signIn('editor');
        $this->get('/')->assertInertia(fn (AssertableInertia $page) => $page
            ->component('uebersicht')
            ->where('platform.apis.1.name', 'cmi')
            ->where('platform.apis.1.mode', 'simulation')
            ->where('platform.apis.5.name', 'escola')
            ->has('platform.apis.5.groups', 6)
            ->where('platform.apis.5.needsSession', true));
    }

    public function test_testfall_speichern_und_testlauf(): void
    {
        $this->signIn('editor');
        $this->post('/testfaelle', ['name' => 'Status', 'api' => 'escola', 'method' => 'GET', 'path' => '/api/v1/status', 'expect_status' => 200])->assertSessionHasNoErrors();
        $this->post('/testfaelle', ['name' => 'Fehlt', 'api' => 'escola', 'method' => 'GET', 'path' => '/gibtsnicht', 'expect_status' => 200]);
        $this->post('/testlaeufe/escola')->assertRedirect();
        $lauf = TestRun::query()->firstOrFail();
        $this->assertSame(1, $lauf->passed);
        $this->assertSame(1, $lauf->failed);
        $this->get("/testlaeufe/{$lauf->id}")->assertOk();
    }

    public function test_konten_anlegen_und_aendern(): void
    {
        $this->signIn('admin');
        $this->post('/benutzer', ['name' => 'Neu Person', 'email' => 'neu@test.example', 'role' => 'reader'])->assertSessionHas('status');
        $this->assertDatabaseHas('users', ['email' => 'neu@test.example', 'role' => 'reader']);
    }
}
