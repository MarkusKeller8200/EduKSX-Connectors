<?php

namespace Tests\Feature;

use App\Auth\TwoFactor;
use App\Models\User;
use EduKSX\Core\Auth\Totp;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/** Anmeldung mit TOTP-Pflicht und Rollen (#210). */
class AuthTest extends TestCase
{
    use RefreshDatabase;

    public function test_gaeste_werden_zur_anmeldung_geleitet(): void
    {
        $this->get('/')->assertRedirect('/anmelden');
        $this->get('/anmelden')->assertOk();
    }

    public function test_anmeldung_mit_passwort_und_code(): void
    {
        $secret = Totp::secret();
        $user = User::factory()->withTwoFactor($secret)->create(['email' => 'lea@test.example']);

        $this->post('/anmelden', ['email' => 'lea@test.example', 'password' => 'Passwort-fuer-Tests-123'])
            ->assertRedirect(route('login.code'));
        $this->assertGuest();

        $this->post('/anmelden/code', ['code' => Totp::code($secret)])->assertRedirect('/');
        $this->assertAuthenticatedAs($user);
        $this->get('/')->assertOk();
    }

    public function test_falsches_passwort_und_falscher_code(): void
    {
        $secret = Totp::secret();
        User::factory()->withTwoFactor($secret)->create(['email' => 'lea@test.example']);

        $this->post('/anmelden', ['email' => 'lea@test.example', 'password' => 'falsch'])->assertSessionHasErrors('email');
        $this->post('/anmelden', ['email' => 'lea@test.example', 'password' => 'Passwort-fuer-Tests-123']);
        $this->post('/anmelden/code', ['code' => '000000'])->assertSessionHasErrors('code');
        $this->assertGuest();
    }

    public function test_erstes_anmelden_richtet_den_zweiten_faktor_ein(): void
    {
        User::factory()->create(['email' => 'neu@test.example']);
        $this->post('/anmelden', ['email' => 'neu@test.example', 'password' => 'Passwort-fuer-Tests-123'])
            ->assertRedirect(route('two-factor.setup'));
        $this->get('/anmelden/einrichten')->assertOk();
        $secret = (string) User::query()->where('email', 'neu@test.example')->firstOrFail()->two_factor_secret;
        $this->assertNotSame('', $secret);
        $this->post('/anmelden/einrichten', ['code' => Totp::code($secret)])->assertRedirect(route('two-factor.codes'));
        $this->assertAuthenticated();
    }

    public function test_ohne_bestaetigten_zweiten_faktor_kein_zugang(): void
    {
        $user = User::factory()->withTwoFactor()->create();
        $this->actingAs($user)->get('/')->assertRedirect('/anmelden');
    }

    public function test_gesperrtes_konto_kann_sich_nicht_anmelden(): void
    {
        User::factory()->withTwoFactor()->create(['email' => 'weg@test.example'])->forceFill(['disabled_at' => now()])->save();
        $this->post('/anmelden', ['email' => 'weg@test.example', 'password' => 'Passwort-fuer-Tests-123'])->assertSessionHasErrors('email');
    }

    public function test_rollen_begrenzen_den_zugang(): void
    {
        $this->signIn('reader');
        $this->get('/')->assertOk();
        $this->get('/verbindungen')->assertOk();
        $this->get('/importe')->assertForbidden();
        $this->get('/benutzer')->assertForbidden();
        $this->postJson('/apis/escola/aufruf', ['method' => 'GET', 'path' => '/api/v1/status'])->assertForbidden();
    }

    public function test_konten_brauchen_frische_bestaetigung(): void
    {
        $this->signIn('admin');
        $this->travel(11)->minutes();
        $this->withSession([TwoFactor::SESSION_CONFIRMED => now()->subMinutes(11)->getTimestamp()])
            ->get('/benutzer')->assertRedirect(route('step-up'));
    }
}
