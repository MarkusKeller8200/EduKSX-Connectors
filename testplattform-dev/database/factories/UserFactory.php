<?php

namespace Database\Factories;

use App\Models\User;
use EduKSX\Core\Auth\Totp;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/** @extends Factory<User> */
class UserFactory extends Factory
{
    protected $model = User::class;

    public function definition(): array
    {
        return [
            'name' => fake()->name(),
            'email' => Str::lower(Str::random(10)).'@test.example',
            'password' => 'Passwort-fuer-Tests-123',
            'role' => 'editor',
        ];
    }

    public function role(string $role): static
    {
        return $this->state(fn () => ['role' => $role]);
    }

    public function withTwoFactor(?string $secret = null): static
    {
        return $this->afterMaking(function (User $user) use ($secret): void {
            $user->forceFill([
                'two_factor_secret' => $secret ?? Totp::secret(),
                'two_factor_recovery_codes' => [],
                'two_factor_confirmed_at' => now(),
            ]);
        });
    }
}
