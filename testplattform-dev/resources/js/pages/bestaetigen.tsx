import { Head, useForm } from '@inertiajs/react';
import {
    Button,
    Card,
    CardContent,
    CardHeader,
    Field,
    Input,
} from '@eduksx/ui';
import type { FormEvent } from 'react';
import AppShell from '@/layouts/app-shell';

/** Heikle Aktion mit dem zweiten Faktor bestätigen (#210); gilt danach 10 Minuten. */
export default function Bestaetigen() {
    const form = useForm({ code: '' });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post('/bestaetigen', { onFinish: () => form.reset('code') });
    };

    return (
        <AppShell title="Bestätigen">
            <Head title="Bestätigen" />
            <Card className="max-w-md">
                <CardHeader
                    title="Mit dem zweiten Faktor bestätigen"
                    description="Für Konten und Mail-Verbindungen braucht es eine frische Bestätigung (10 Minuten)."
                />
                <CardContent>
                    <form onSubmit={submit} className="flex flex-col gap-4">
                        <Field
                            label="Code aus der Authenticator-App"
                            error={form.errors.code}
                            required
                        >
                            <Input
                                inputMode="numeric"
                                autoComplete="one-time-code"
                                autoFocus
                                value={form.data.code}
                                onChange={(e) =>
                                    form.setData('code', e.target.value)
                                }
                            />
                        </Field>
                        <Button type="submit" loading={form.processing}>
                            Bestätigen
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </AppShell>
    );
}
