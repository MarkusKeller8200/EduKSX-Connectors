<?php

use App\Http\Middleware\EnsureRecentTwoFactor;
use App\Http\Middleware\EnsureTwoFactorConfirmed;
use App\Http\Middleware\HandleInertiaRequests;
use EduKSX\Core\Http\Middleware\SessionTimeout;
use EduKSX\Core\Http\Problem;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Middleware\AddLinkHeadersForPreloadedAssets;
use Illuminate\Http\Request;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        // Hinter einem Reverse Proxy: HTTPS und Client-IP aus den Proxy-Headern übernehmen
        $middleware->trustProxies(at: '*');

        $middleware->web(append: [
            // Sitzungsdauer: 30 Minuten Leerlauf für alle Seiten (eduksx.auth.admin_paths = *)
            SessionTimeout::class,
            HandleInertiaRequests::class,
            AddLinkHeadersForPreloadedAssets::class,
        ]);

        // Anmeldung nur mit bestätigtem zweitem Faktor (#210); frische Bestätigung vor heiklen Aktionen
        $middleware->alias([
            'two-factor' => EnsureTwoFactorConfirmed::class,
            'two-factor.fresh' => EnsureRecentTwoFactor::class,
        ]);
        $middleware->redirectGuestsTo('/anmelden');
        $middleware->redirectUsersTo('/');
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        // Codes und Passwörter nie als «old input» in der Sitzung
        $exceptions->dontFlash(['code', 'password', 'passwort', 'confirm']);
        $exceptions->shouldRenderJsonWhen(
            fn (Request $request) => $request->is('api/*') || ($request->expectsJson() && ! $request->header('X-Inertia')),
        );
        Problem::register($exceptions);
    })->create();
