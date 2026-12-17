import { Head, router, useForm, usePage } from '@inertiajs/react';
import {
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    DeleteButton,
    EmptyState,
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
    Textarea,
} from '@eduksx/ui';
import type { FormEvent } from 'react';
import AppShell from '@/layouts/app-shell';
import { can } from '@/lib/format';
import type { SharedProps } from '@/types/shared';

type Scenario = {
    id: string;
    name: string;
    api: string;
    method: string;
    path: string;
    query: Record<string, string>;
    body: unknown;
    expectStatus: number;
};

/** Testfälle (#213): gespeicherte Aufrufe mit erwartetem Status; je API als Testlauf ausführbar. */
export default function Testfaelle({
    scenarios,
    apis,
}: {
    scenarios: Scenario[];
    apis: { name: string; title: string }[];
}) {
    const { auth } = usePage<SharedProps>().props;
    const darf = can(auth?.can, 'tests.write');
    const form = useForm({
        name: '',
        api: apis[0]?.name ?? '',
        method: 'GET',
        path: '/api/v1/status',
        body: '',
        expect_status: '200',
    });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post('/testfaelle', {
            preserveScroll: true,
            onSuccess: () => form.reset('name', 'body'),
        });
    };

    return (
        <AppShell title="Testfälle">
            <Head title="Testfälle" />
            <PageHeader
                title="Testfälle"
                description="Ein Testfall ist ein gespeicherter Aufruf mit erwartetem Status. Schreibende Testfälle laufen nie bestätigt: live greift der Schreibschutz."
            />
            {apis.map((api) => {
                const eigene = scenarios.filter((s) => s.api === api.name);

                return (
                    <Card key={api.name}>
                        <CardHeader
                            level={2}
                            title={api.title}
                            description={`${eigene.length} Testfälle`}
                            action={
                                darf && eigene.length ? (
                                    <Button
                                        size="sm"
                                        onClick={() =>
                                            router.post(
                                                `/testlaeufe/${api.name}`,
                                            )
                                        }
                                    >
                                        Testlauf starten
                                    </Button>
                                ) : undefined
                            }
                        />
                        <CardContent>
                            {eigene.length === 0 ? (
                                <EmptyState
                                    title="Noch keine Testfälle"
                                    description="Auf der Testseite einen Aufruf senden und als Testfall speichern."
                                />
                            ) : (
                                <Table>
                                    <caption className="sr-only">
                                        Testfälle {api.title}
                                    </caption>
                                    <TableHeader>
                                        <TableRow>
                                            <TableHead>Name</TableHead>
                                            <TableHead>Aufruf</TableHead>
                                            <TableHead>Erwartet</TableHead>
                                            <TableHead>
                                                <span className="sr-only">
                                                    Aktionen
                                                </span>
                                            </TableHead>
                                        </TableRow>
                                    </TableHeader>
                                    <TableBody>
                                        {eigene.map((s) => (
                                            <TableRow key={s.id}>
                                                <TableCell>{s.name}</TableCell>
                                                <TableCell className="font-mono text-xs break-all">
                                                    {s.method} {s.path}
                                                    {Object.keys(s.query).length
                                                        ? '?' +
                                                          new URLSearchParams(
                                                              s.query,
                                                          ).toString()
                                                        : ''}
                                                </TableCell>
                                                <TableCell>
                                                    <Badge variant="secondary">
                                                        {s.expectStatus}
                                                    </Badge>
                                                </TableCell>
                                                <TableCell className="text-right">
                                                    {darf ? (
                                                        <DeleteButton
                                                            itemName={s.name}
                                                            itemKind="Testfall"
                                                            iconOnly
                                                            size="sm"
                                                            onDelete={() =>
                                                                router.delete(
                                                                    `/testfaelle/${s.id}`,
                                                                    {
                                                                        preserveScroll: true,
                                                                    },
                                                                )
                                                            }
                                                        />
                                                    ) : null}
                                                </TableCell>
                                            </TableRow>
                                        ))}
                                    </TableBody>
                                </Table>
                            )}
                        </CardContent>
                    </Card>
                );
            })}
            {darf ? (
                <Card>
                    <CardHeader level={2} title="Testfall von Hand anlegen" />
                    <CardContent>
                        <form
                            onSubmit={submit}
                            className="grid gap-3 sm:grid-cols-2"
                        >
                            <Field
                                label="Name"
                                error={form.errors.name}
                                required
                            >
                                <Input
                                    value={form.data.name}
                                    onChange={(e) =>
                                        form.setData('name', e.target.value)
                                    }
                                />
                            </Field>
                            <Field label="API" error={form.errors.api} required>
                                <NativeSelect
                                    value={form.data.api}
                                    onChange={(e) =>
                                        form.setData('api', e.target.value)
                                    }
                                >
                                    {apis.map((a) => (
                                        <option key={a.name} value={a.name}>
                                            {a.title}
                                        </option>
                                    ))}
                                </NativeSelect>
                            </Field>
                            <Field label="Methode" required>
                                <NativeSelect
                                    value={form.data.method}
                                    onChange={(e) =>
                                        form.setData('method', e.target.value)
                                    }
                                >
                                    {[
                                        'GET',
                                        'POST',
                                        'PUT',
                                        'PATCH',
                                        'DELETE',
                                    ].map((m) => (
                                        <option key={m}>{m}</option>
                                    ))}
                                </NativeSelect>
                            </Field>
                            <Field
                                label="Pfad (mit Werten, z. B. /api/v1/students/650)"
                                error={form.errors.path}
                                required
                            >
                                <Input
                                    value={form.data.path}
                                    onChange={(e) =>
                                        form.setData('path', e.target.value)
                                    }
                                />
                            </Field>
                            <Field
                                label="Erwarteter Status"
                                error={form.errors.expect_status}
                                required
                            >
                                <Input
                                    inputMode="numeric"
                                    value={form.data.expect_status}
                                    onChange={(e) =>
                                        form.setData(
                                            'expect_status',
                                            e.target.value,
                                        )
                                    }
                                />
                            </Field>
                            <Field
                                label="Body (JSON, optional)"
                                error={form.errors.body}
                            >
                                <Textarea
                                    rows={3}
                                    className="font-mono text-sm"
                                    value={form.data.body}
                                    onChange={(e) =>
                                        form.setData('body', e.target.value)
                                    }
                                />
                            </Field>
                            <div>
                                <Button type="submit" loading={form.processing}>
                                    Testfall speichern
                                </Button>
                            </div>
                        </form>
                    </CardContent>
                </Card>
            ) : null}
        </AppShell>
    );
}
