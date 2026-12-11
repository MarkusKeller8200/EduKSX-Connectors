<?php

namespace App\Http\Controllers;

use App\Models\AuditEntry;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Illuminate\Validation\Rule;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Konten (#210, nur Projektleitung, frische 2FA): anlegen mit Startpasswort, Rolle ändern, sperren, 2FA zurücksetzen.
 * Löschen gibt es nicht (Protokoll bleibt nachvollziehbar); gesperrte Konten können sich nicht anmelden.
 */
class UserController extends Controller
{
    public function index(): Response
    {
        return Inertia::render('benutzer', [
            'users' => User::query()->orderBy('name')->get()->map(fn (User $u) => [
                'id' => $u->id, 'name' => $u->name, 'email' => $u->email, 'role' => $u->role, 'roleLabel' => $u->roleLabel(),
                'twoFactor' => $u->hasTwoFactor(), 'active' => $u->isActive(), 'lastLogin' => $u->last_login_on?->toDateString(),
            ]),
            'roles' => array_map(fn ($r) => ['value' => $r, 'label' => User::ROLE_LABELS[$r]], User::ROLES),
        ]);
    }

    public function store(Request $request): RedirectResponse
    {
        $data = $request->validate([
            'name' => ['required', 'string', 'max:120'],
            'email' => ['required', 'email', 'max:254', Rule::unique('users', 'email')],
            'role' => ['required', Rule::in(User::ROLES)],
        ]);
        $passwort = Str::password(20);
        $user = User::query()->create([
            'name' => $data['name'],
            'email' => Str::lower((string) $data['email']),
            'role' => $data['role'],
            'password' => Hash::make($passwort),
        ]);
        $this->audit($request, 'Konto angelegt: '.$user->name.' ('.$user->roleLabel().')');

        return back()->with('status', 'Konto angelegt. Startpasswort (nur jetzt sichtbar): '.$passwort);
    }

    public function update(Request $request, User $user): RedirectResponse
    {
        $data = $request->validate([
            'role' => ['required', Rule::in(User::ROLES)],
            'active' => ['required', 'boolean'],
        ]);
        if ($user->is($request->user()) && ($data['role'] !== 'admin' || ! $data['active'])) {
            throw ValidationException::withMessages(['role' => 'Die eigene Rolle bzw. das eigene Konto lässt sich hier nicht herabsetzen.']);
        }
        $user->forceFill(['role' => $data['role'], 'disabled_at' => $data['active'] ? null : ($user->disabled_at ?? now())])->save();
        $this->audit($request, 'Konto geändert: '.$user->name.' → '.$user->roleLabel().($data['active'] ? '' : ', gesperrt'));

        return back()->with('status', 'Konto gespeichert.');
    }

    public function resetTwoFactor(Request $request, User $user): RedirectResponse
    {
        abort_if($user->is($request->user()), 409, 'Den eigenen zweiten Faktor nicht hier zurücksetzen.');
        $passwort = Str::password(20);
        $user->forceFill([
            'two_factor_secret' => null, 'two_factor_recovery_codes' => null, 'two_factor_confirmed_at' => null,
            'password' => Hash::make($passwort),
        ])->save();
        $this->audit($request, 'Zweiter Faktor zurückgesetzt: '.$user->name);

        return back()->with('status', 'Zweiter Faktor zurückgesetzt. Neues Startpasswort (nur jetzt sichtbar): '.$passwort);
    }

    private function audit(Request $request, string $note): void
    {
        AuditEntry::query()->create(['user_id' => $request->user()?->getAuthIdentifier(), 'api' => '-', 'target' => 'simulation', 'event' => 'account', 'note' => mb_substr($note, 0, 300)]);
    }
}
