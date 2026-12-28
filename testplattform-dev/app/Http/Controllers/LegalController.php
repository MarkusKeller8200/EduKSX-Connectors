<?php

namespace App\Http\Controllers;

use Inertia\Inertia;
use Inertia\Response;

/**
 * Datenschutz und Impressum (MV8-O1, #299), ohne Anmeldung lesbar. Angaben zur Betreiberin nur aus der Umgebung.
 */
class LegalController extends Controller
{
    public function privacy(): Response
    {
        return Inertia::render('datenschutz', [
            'operator' => $this->operator(),
            'auditDays' => (int) config('testplattform.audit.retention_days'),
            'testRunDays' => (int) config('testplattform.test_runs.retention_days'),
        ]);
    }

    public function imprint(): Response
    {
        return Inertia::render('impressum', ['operator' => $this->operator()]);
    }

    /** @return array{name: string|null, address: list<string>, contact: string|null, privacyContact: string|null} */
    private function operator(): array
    {
        $text = function (string $feld): ?string {
            $wert = config("testplattform.operator.$feld");

            return is_string($wert) && trim($wert) !== '' ? trim($wert) : null;
        };

        return [
            'name' => $text('name'),
            'address' => array_values(array_filter(array_map('trim', explode('|', $text('address') ?? '')), fn (string $z): bool => $z !== '')),
            'contact' => $text('contact'),
            'privacyContact' => $text('privacy_contact'),
        ];
    }
}
