import { Head, useForm } from '@inertiajs/react';
import { Alert, Button, Field, Input } from '@eduksx/ui';
import type { FormEvent } from 'react';
import Auth from '@/layouts/auth';
import type { SharedProps } from '@/types/shared';
import { usePage } from '@inertiajs/react';

/** Anmeldung mit lokalem Konto (#210). Danach folgt immer der zweite Faktor. Konten legt die Projektleitung an. */
export default function Login() {
    const { flash } = usePage<SharedProps>().props;
    const form = useForm({ email: '', password: '' });

    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post('/anmelden', { onFinish: () => form.reset('password') });
    };

    return (
        <Auth title="Anmelden">
            <Head title="Anmelden" />
            {flash.status ? <Alert variant="info">{flash.status}</Alert> : null}
            <p className="text-sm text-muted-foreground">
                Testplattform für Entwicklerinnen und Entwickler. Nach dem
                Passwort folgt der Code aus der Authenticator-App.
            </p>
            <form onSubmit={submit} className="flex flex-col gap-4" noValidate>
                <Field label="E-Mail" error={form.errors.email} required>
                    <Input
                        type="email"
                        autoComplete="username"
                        autoFocus
                        value={form.data.email}
                        onChange={(e) => form.setData('email', e.target.value)}
                    />
                </Field>
                <Field label="Passwort" error={form.errors.password} required>
                    <Input
                        type="password"
                        autoComplete="current-password"
                        value={form.data.password}
                        onChange={(e) =>
                            form.setData('password', e.target.value)
                        }
                    />
                </Field>
                <Button type="submit" loading={form.processing}>
                    Anmelden
                </Button>
            </form>
        </Auth>
    );
}
