import { router } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    Field,
    Input,
} from '@eduksx/ui';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { postForm } from '@/lib/http';
import type { CallResponse } from '@/types/shared';

/**
 * Anmeldung bei einer API mit eigener Sitzung (Escola, #212, Entscheid #22: Mensch meldet sich mit 2FA an).
 * Benutzername und Passwort gehen nur durch an die API; den Sitzungsschlüssel behält die Plattform in der eigenen
 * Sitzung (nie im Browser), er geht beim Abmelden bzw. mit der Sitzung verloren.
 */
export default function SessionLogin({
    api,
    title,
    since,
    canCall,
}: {
    api: string;
    title: string;
    since: number | null;
    canCall: boolean;
}) {
    const [schritt, setSchritt] = useState<'login' | 'code'>('login');
    const [benutzer, setBenutzer] = useState('');
    const [passwort, setPasswort] = useState('');
    const [code, setCode] = useState('');
    const [laeuft, setLaeuft] = useState(false);
    const [meldung, setMeldung] = useState<{
        variant: 'info' | 'destructive' | 'success';
        text: string;
    } | null>(null);

    const text = (v: unknown, fallback: string): string =>
        typeof v === 'string' && v !== '' ? v : fallback;

    const aufruf = async (
        path: string,
        body: Record<string, string> | null,
    ) => {
        const data = new FormData();
        data.append('method', 'POST');
        data.append('path', path);
        if (body) {
            data.append('body', JSON.stringify(body));
        }
        const r = await postForm<CallResponse>(`/apis/${api}/aufruf`, data);
        let inhalt: Record<string, unknown> = {};
        try {
            inhalt = r.data?.body
                ? (JSON.parse(r.data.body) as Record<string, unknown>)
                : {};
        } catch {
            inhalt = {};
        }

        return { status: r.data?.status ?? r.status, inhalt };
    };

    const anmelden = async (event: FormEvent) => {
        event.preventDefault();
        setLaeuft(true);
        setMeldung(null);
        try {
            const r = await aufruf('/api/v1/auth/login', {
                benutzername: benutzer,
                passwort,
            });
            setPasswort('');
            if (r.status >= 300) {
                setMeldung({
                    variant: 'destructive',
                    text: text(
                        r.inhalt.detail ?? r.inhalt.meldung,
                        `Anmeldung fehlgeschlagen (Status ${r.status}).`,
                    ),
                });
            } else if (r.inhalt.status === '2fa_erforderlich') {
                setSchritt('code');
                setMeldung({
                    variant: 'info',
                    text: 'Escola verlangt den zweiten Faktor.',
                });
            } else {
                setMeldung({ variant: 'success', text: 'Angemeldet.' });
                router.reload();
            }
        } finally {
            setLaeuft(false);
        }
    };

    const bestaetigen = async (event: FormEvent) => {
        event.preventDefault();
        setLaeuft(true);
        try {
            const r = await aufruf('/api/v1/auth/2fa', { code });
            setCode('');
            if (r.status >= 300) {
                setMeldung({
                    variant: 'destructive',
                    text: text(
                        r.inhalt.detail,
                        `Code abgelehnt (Status ${r.status}).`,
                    ),
                });
            } else {
                setSchritt('login');
                setMeldung({ variant: 'success', text: 'Angemeldet.' });
                router.reload();
            }
        } finally {
            setLaeuft(false);
        }
    };

    const abmelden = async () => {
        setLaeuft(true);
        try {
            await aufruf('/api/v1/auth/logout', null);
            router.reload();
        } finally {
            setLaeuft(false);
        }
    };

    return (
        <Card>
            <CardHeader
                level={2}
                title={`Anmeldung bei ${title}`}
                description="Ein Mensch meldet sich mit 2FA an (Entscheid #22). Zugangsdaten werden nicht gespeichert."
                action={
                    since ? (
                        <Badge variant="success">angemeldet</Badge>
                    ) : (
                        <Badge variant="outline">nicht angemeldet</Badge>
                    )
                }
            />
            <CardContent className="flex flex-col gap-3">
                {meldung ? (
                    <Alert variant={meldung.variant}>{meldung.text}</Alert>
                ) : null}
                {since ? (
                    <Button
                        variant="outline"
                        onClick={() => void abmelden()}
                        loading={laeuft}
                        disabled={!canCall}
                    >
                        Abmelden
                    </Button>
                ) : schritt === 'login' ? (
                    <form
                        onSubmit={(e) => void anmelden(e)}
                        className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
                    >
                        <Field label="Benutzername" required>
                            <Input
                                autoComplete="off"
                                value={benutzer}
                                onChange={(e) => setBenutzer(e.target.value)}
                            />
                        </Field>
                        <Field label="Passwort" required>
                            <Input
                                type="password"
                                autoComplete="off"
                                value={passwort}
                                onChange={(e) => setPasswort(e.target.value)}
                            />
                        </Field>
                        <Button
                            type="submit"
                            loading={laeuft}
                            disabled={!canCall}
                        >
                            Anmelden
                        </Button>
                    </form>
                ) : (
                    <form
                        onSubmit={(e) => void bestaetigen(e)}
                        className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end"
                    >
                        <Field label="2FA-Code" required>
                            <Input
                                inputMode="numeric"
                                autoComplete="one-time-code"
                                autoFocus
                                value={code}
                                onChange={(e) => setCode(e.target.value)}
                            />
                        </Field>
                        <Button type="submit" loading={laeuft}>
                            Bestätigen
                        </Button>
                    </form>
                )}
            </CardContent>
        </Card>
    );
}
