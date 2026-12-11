<?php

namespace App\Http\Controllers;

use App\Auth\TwoFactor;
use App\Models\User;
use EduKSX\Core\Auth\LocalLogin;
use EduKSX\Core\Data\Actor;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Bestätigung mit dem zweiten Faktor vor heiklen Aktionen (#210). Auch direkt nutzbar: `verifyCode` prüft einen Code
 * im selben Formular (Live schreiben, Freigabe eines Imports).
 */
class StepUpController extends Controller
{
    private const ATTEMPTS = 5;

    public function show(): Response
    {
        return Inertia::render('bestaetigen');
    }

    public function verify(Request $request, TwoFactor $twoFactor): RedirectResponse
    {
        $data = $request->validate(['code' => ['required', 'string', 'max:20']]);
        /** @var User $user */
        $user = $request->user();
        self::verifyCode($request, $twoFactor, $user, (string) $data['code']);

        return redirect()->intended('/')->with('status', 'Bestätigt. Sie können die Aktion jetzt ausführen.');
    }

    /** Code prüfen, Versuche begrenzen; bei Erfolg gilt die Bestätigung als frisch. */
    public static function verifyCode(Request $request, TwoFactor $twoFactor, User $user, string $code, string $field = 'code'): void
    {
        $key = 'testplattform-step-up:'.$user->id;
        if (RateLimiter::tooManyAttempts($key, self::ATTEMPTS)) {
            LocalLogin::log('login.locked', null, new Actor('user', $user->id), ['step' => 'step_up']);

            throw ValidationException::withMessages([$field => 'Zu viele Versuche. Bitte in '.RateLimiter::availableIn($key).' Sekunden nochmals.']);
        }
        if (! $twoFactor->check($user, $code)) {
            RateLimiter::hit($key, 300);
            LocalLogin::log('login.failed', null, new Actor('user', $user->id), ['step' => 'step_up']);

            throw ValidationException::withMessages([$field => 'Der Code stimmt nicht.']);
        }
        RateLimiter::clear($key);
        $request->session()->put(TwoFactor::SESSION_STEP_UP, now()->getTimestamp());
        LocalLogin::log('mfa.step_up', null, new Actor('user', $user->id));
    }
}
