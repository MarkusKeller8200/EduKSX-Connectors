<?php

namespace App\Console\Commands;

use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Support\Str;

/** Konto anlegen (#210), z. B. das erste Konto der Projektleitung. Startpasswort wird einmal angezeigt. */
class CreateAccount extends Command
{
    protected $signature = 'testplattform:konto-anlegen {email} {name} {--rolle=editor : reader, editor oder admin}';

    protected $description = 'Konto der Testplattform anlegen (2FA wird beim ersten Anmelden eingerichtet)';

    public function handle(): int
    {
        $rolle = (string) $this->option('rolle');
        if (! in_array($rolle, User::ROLES, true)) {
            $this->error('Rolle: '.implode(', ', User::ROLES));

            return self::FAILURE;
        }
        $email = Str::lower(trim((string) $this->argument('email')));
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false || User::query()->where('email', $email)->exists()) {
            $this->error('E-Mail ungültig oder schon vorhanden.');

            return self::FAILURE;
        }
        $passwort = Str::password(20);
        User::query()->create(['name' => (string) $this->argument('name'), 'email' => $email, 'role' => $rolle, 'password' => $passwort]);
        $this->info('Konto angelegt ('.User::ROLE_LABELS[$rolle].'). Startpasswort: '.$passwort);
        $this->line('Beim ersten Anmelden wird die Authenticator-App eingerichtet.');

        return self::SUCCESS;
    }
}
