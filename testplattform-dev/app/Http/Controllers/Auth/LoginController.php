<?php

namespace App\Http\Controllers\Auth;

use App\Auth\TwoFactor;
use App\Http\Controllers\Controller;
use App\Models\User;
use EduKSX\Core\Auth\LocalLogin;
use EduKSX\Core\Auth\LoginThrottle;
use EduKSX\Core\Auth\PasswordRules;
use EduKSX\Core\Data\Actor;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Anmeldung mit lokalem Konto (#210, Muster EduKSX-Registry): Schritt 1 Passwort, Schritt 2 TOTP bzw. beim ersten Mal
 * die Einrichtung. Versuche begrenzt, Texte generisch, Ereignisse im Sicherheitsprotokoll (nur IDs). Konten per
 * `php artisan testplattform:konto-anlegen`.
 */
class LoginController extends Controller
{
    public function create(): Response
    {
        return Inertia::render('auth/login');
    }

    public function store(Request $request): RedirectResponse
    {
        $data = $request->validate([
            'email' => ['required', 'string', 'email', 'max:254'],
            'password' => ['required', 'string', 'max:'.PasswordRules::MAX],
        ]);
        $email = Str::lower(trim((string) $data['email']));
        $address = $request->ip();

        $wait = LoginThrottle::blockedFor($email, $address);
        if ($wait > 0) {
            LocalLogin::log('login.locked', null, null, ['wait_seconds' => $wait]);

            throw ValidationException::withMessages(['email' => "Zu viele Versuche. Bitte in {$wait} Sekunden nochmals."]);
        }

        $user = User::query()->where('email', $email)->first();
        $passwordOk = Hash::check((string) $data['password'], $user->password ?? self::dummyHash());
        if ($user === null || ! $passwordOk || ! $user->isActive()) {
            LoginThrottle::hit($email, $address);
            LocalLogin::log('login.failed', null, $user !== null ? new Actor('user', $user->id) : null, ['step' => 'password']);

            throw ValidationException::withMessages(['email' => 'E-Mail oder Passwort stimmt nicht.']);
        }
        LoginThrottle::clear($email, $address);

        $request->session()->regenerate();
        $request->session()->put([TwoFactor::SESSION_PENDING_ID => $user->id, TwoFactor::SESSION_PENDING_AT => now()->getTimestamp()]);

        return $user->hasTwoFactor()
            ? redirect()->route('login.code')
            : redirect()->route('two-factor.setup');
    }

    private static function dummyHash(): string
    {
        static $hash = null;

        return $hash ??= Hash::make(bin2hex(random_bytes(16)));
    }

    public function destroy(Request $request): RedirectResponse
    {
        $user = $request->user();
        Auth::guard('web')->logout();
        $request->session()->invalidate();
        $request->session()->regenerateToken();
        if ($user instanceof User) {
            LocalLogin::log('session.logout', null, new Actor('user', $user->id));
        }

        return redirect()->route('login')->with('status', 'Sie sind abgemeldet.');
    }
}
