<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Inertia\Testing\AssertableInertia;
use Tests\TestCase;

/** Fusszeile, Datenschutz und Impressum (MV8-O1, #299). */
class LegalTest extends TestCase
{
    use RefreshDatabase;

    public function test_ohne_anmeldung_lesbar(): void
    {
        $this->get('/datenschutz')->assertOk()->assertInertia(fn (AssertableInertia $page) => $page
            ->component('datenschutz')->where('auditDays', 90)->where('testRunDays', 90)->where('auth', null)->where('platform', null));
        $this->get('/impressum')->assertOk()->assertInertia(fn (AssertableInertia $page) => $page->component('impressum'));
    }

    public function test_angemeldet_lesbar(): void
    {
        $this->signIn('editor');
        $this->get('/datenschutz')->assertOk();
        $this->get('/impressum')->assertOk();
    }

    public function test_angaben_zur_betreiberin_aus_der_umgebung(): void
    {
        $this->get('/impressum')->assertInertia(fn (AssertableInertia $page) => $page
            ->where('operator.name', null)->where('operator.address', [])->where('operator.contact', null));

        config(['testplattform.operator' => ['name' => 'Muster AG', 'address' => 'Musterweg 1 | 8000 Musterstadt |', 'contact' => ' info@muster.example ', 'privacy_contact' => '']]);
        $this->get('/impressum')->assertInertia(fn (AssertableInertia $page) => $page
            ->where('operator.name', 'Muster AG')
            ->where('operator.address', ['Musterweg 1', '8000 Musterstadt'])
            ->where('operator.contact', 'info@muster.example')
            ->where('operator.privacyContact', null));
    }

    public function test_link_ohne_adresse_entfaellt(): void
    {
        $this->get('/anmelden')->assertInertia(fn (AssertableInertia $page) => $page
            ->where('links.version', fn (string $v): bool => str_starts_with($v, 'https://'))
            ->where('links.source', fn (string $v): bool => str_starts_with($v, 'https://'))
            ->where('links.issues', fn (string $v): bool => str_starts_with($v, 'https://')));

        config(['testplattform.links.issues' => '']);
        $this->get('/anmelden')->assertInertia(fn (AssertableInertia $page) => $page->where('links.issues', null));
    }
}
