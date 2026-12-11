<?php

namespace App\Http\Middleware;

use App\Auth\TwoFactor;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Frische Bestätigung mit dem zweiten Faktor (höchstens 10 Minuten alt) vor heiklen Aktionen (#210): Mail-Verbindungen
 * ändern, Konten. JSON-Anfragen erhalten 423, Seiten führen zur Bestätigung und danach zurück.
 */
final class EnsureRecentTwoFactor
{
    public function handle(Request $request, Closure $next): Response
    {
        if (TwoFactor::isFresh($request, max(1, (int) config('eduksx.auth.step_up_minutes', 10)))) {
            return $next($request);
        }
        $request->session()->put('url.intended', $request->isMethod('GET') ? $request->fullUrl() : url()->previous());

        if ($request->expectsJson() && ! $request->header('X-Inertia')) {
            return response()->json(['message' => 'Bitte mit dem zweiten Faktor bestätigen.'], 423);
        }

        return redirect()->route('step-up')
            ->with('status', 'Bitte bestätigen Sie diese Aktion mit dem Code aus der Authenticator-App und wiederholen Sie sie danach.');
    }
}
