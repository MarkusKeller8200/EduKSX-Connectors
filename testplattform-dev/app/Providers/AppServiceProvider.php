<?php

namespace App\Providers;

use App\Connectors\SessionStore;
use App\Logging\LogRule;
use App\Models\User;
use App\Support\MailRedirect;
use EduKSX\Core\Access\Abilities;
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Mail\Events\MessageSending;
use Illuminate\Session\ArraySessionHandler;
use Illuminate\Session\Store;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\Facades\Vite;
use Illuminate\Support\ServiceProvider;
use RuntimeException;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        // Protokollregel auf jedem Kanal (#290): Laravel mischt seine eigenen Vorlagen (monthly, slack, syslog …) in
        // config/logging.php; auch sie bekommen die Regel, damit LOG_CHANNEL nie auf einen Kanal ohne sie zeigt.
        foreach ((array) config('logging.channels') as $name => $channel) {
            $tap = is_array($channel) ? (array) ($channel['tap'] ?? []) : [];
            if ($name !== 'null' && is_array($channel) && ! in_array(LogRule::class, $tap, true)) {
                config(['logging.channels.'.$name.'.tap' => [LogRule::class, ...$tap]]);
            }
        }

        // Sitzung der APIs (Escola) liegt in der Sitzung der Plattform; ausserhalb einer Anfrage eine leere Sitzung
        $this->app->bind(SessionStore::class, function ($app): SessionStore {
            $request = $app->make('request');

            return new SessionStore($request->hasSession() ? $request->session() : new Store('cli', new ArraySessionHandler(1)));
        });
    }

    public function boot(): void
    {
        // Nur Entwicklung (DEV) und lokale Tests – nie Produktion (#209)
        if ($this->app->environment('production')) {
            throw new RuntimeException('Die Testplattform DEV darf nicht mit APP_ENV=production laufen.');
        }

        // Rechte aus config/eduksx.php (access), Rolle aus users.role
        Abilities::registerGates(fn (mixed $user): array => $user instanceof User ? $user->roleNames() : []);

        // Mail-Umleitung (#216): jede Mail, auch über Verbindungen aus eduksx/core; false bricht den Versand ab
        Event::listen(fn (MessageSending $event): ?bool => app(MailRedirect::class)->handle($event) ? null : false);

        // Aufrufe an die APIs: je Konto 120 je Minute; Importdateien 20 je Stunde
        RateLimiter::for('api-call', fn (Request $request): Limit => Limit::perMinute(120)->by('call:'.($request->user()?->getAuthIdentifier() ?? $request->ip())));
        RateLimiter::for('import-upload', fn (Request $request): Limit => Limit::perHour(20)->by('upload:'.($request->user()?->getAuthIdentifier() ?? $request->ip())));

        Vite::prefetch(concurrency: 3);
    }
}
