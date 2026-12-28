import { Head, router, useForm } from '@inertiajs/react';
import {
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    Field,
    Input,
    NativeSelect,
    PageHeader,
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@eduksx/ui';
import type { FormEvent } from 'react';
import AppShell from '@/layouts/app-shell';

type User = {
    id: string;
    name: string;
    email: string;
    role: string;
    roleLabel: string;
    twoFactor: boolean;
    active: boolean;
    lastLogin: string | null;
};

/** Konten (#210): nur Projektleitung, mit frischer Bestätigung. Rollen nach RO1. */
export default function Benutzer({
    users,
    roles,
}: {
    users: User[];
    roles: { value: string; label: string }[];
}) {
    const form = useForm({ name: '', email: '', role: 'editor' });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post('/benutzer', {
            preserveScroll: true,
            onSuccess: () => form.reset(),
        });
    };
    const update = (u: User, data: { role?: string; active?: boolean }) =>
        router.put(
            `/benutzer/${u.id}`,
            { role: data.role ?? u.role, active: data.active ?? u.active },
            { preserveScroll: true },
        );

    return (
        <AppShell title="Konten">
            <Head title="Konten" />
            <PageHeader
                title="Konten"
                description="Leserin/Leser: ansehen · Entwicklung: testen, Live lesen, Live schreiben mit Testobjekten, Importe vorbereiten · Projektleitung: zusätzlich Importe freigeben, Mail, Konten."
            />
            <Table>
                <caption className="sr-only">Konten</caption>
                <TableHeader>
                    <TableRow>
                        <TableHead>Name</TableHead>
                        <TableHead>E-Mail</TableHead>
                        <TableHead>Rolle</TableHead>
                        <TableHead>Zweiter Faktor</TableHead>
                        <TableHead>Zuletzt</TableHead>
                        <TableHead>
                            <span className="sr-only">Aktionen</span>
                        </TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {users.map((u) => (
                        <TableRow key={u.id}>
                            <TableCell>
                                {u.name}{' '}
                                {!u.active ? (
                                    <Badge variant="destructive">
                                        gesperrt
                                    </Badge>
                                ) : null}
                            </TableCell>
                            <TableCell className="break-all">
                                {u.email}
                            </TableCell>
                            <TableCell>
                                <NativeSelect
                                    aria-label={`Rolle von ${u.name}`}
                                    className="min-w-44"
                                    value={u.role}
                                    onChange={(e) =>
                                        update(u, { role: e.target.value })
                                    }
                                >
                                    {roles.map((r) => (
                                        <option key={r.value} value={r.value}>
                                            {r.label}
                                        </option>
                                    ))}
                                </NativeSelect>
                            </TableCell>
                            <TableCell>
                                <Badge
                                    variant={
                                        u.twoFactor ? 'success' : 'outline'
                                    }
                                >
                                    {u.twoFactor ? 'eingerichtet' : 'offen'}
                                </Badge>
                            </TableCell>
                            <TableCell>{u.lastLogin ?? '–'}</TableCell>
                            <TableCell className="flex flex-wrap justify-end gap-2">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() =>
                                        update(u, { active: !u.active })
                                    }
                                >
                                    {u.active ? 'Sperren' : 'Entsperren'}
                                </Button>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() =>
                                        router.post(
                                            `/benutzer/${u.id}/zweiter-faktor`,
                                            {},
                                            { preserveScroll: true },
                                        )
                                    }
                                >
                                    2FA zurücksetzen
                                </Button>
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Card>
                <CardHeader
                    level={2}
                    title="Konto anlegen"
                    description="Das Startpasswort erscheint einmal; beim ersten Anmelden wird die Authenticator-App eingerichtet."
                />
                <CardContent>
                    <form
                        onSubmit={submit}
                        className="grid gap-3 sm:grid-cols-4 sm:items-end"
                    >
                        <Field label="Name" error={form.errors.name} required>
                            <Input
                                value={form.data.name}
                                onChange={(e) =>
                                    form.setData('name', e.target.value)
                                }
                            />
                        </Field>
                        <Field
                            label="E-Mail"
                            error={form.errors.email}
                            required
                        >
                            <Input
                                type="email"
                                value={form.data.email}
                                onChange={(e) =>
                                    form.setData('email', e.target.value)
                                }
                            />
                        </Field>
                        <Field label="Rolle" error={form.errors.role} required>
                            <NativeSelect
                                value={form.data.role}
                                onChange={(e) =>
                                    form.setData('role', e.target.value)
                                }
                            >
                                {roles.map((r) => (
                                    <option key={r.value} value={r.value}>
                                        {r.label}
                                    </option>
                                ))}
                            </NativeSelect>
                        </Field>
                        <Button type="submit" loading={form.processing}>
                            Anlegen
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </AppShell>
    );
}
