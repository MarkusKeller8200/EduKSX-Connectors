import { Head, Link, useForm, usePage } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    EmptyState,
    Field,
    FieldRow,
    FileDrop,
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
import { dateTime, STATUS_LABELS } from '@/lib/format';
import type { SharedProps } from '@/types/shared';

type Run = {
    id: string;
    api: string;
    title: string;
    targetRef: string | null;
    step: number;
    status: string;
    at: string | null;
    executedAt: string | null;
};

/** Importe (#214, #215): Liste und neuer Import aus CSV oder Excel. */
export default function ImporteIndex({
    imports,
    apis,
    methods,
    maxKb,
}: {
    imports: Run[];
    apis: string[];
    methods: Record<string, string>;
    maxKb: number;
}) {
    const page = usePage<SharedProps>();
    const neu = new URLSearchParams(page.url.split('?')[1] ?? '').get('neu');
    const form = useForm<{
        api: string;
        title: string;
        target_ref: string;
        method: string;
        datei: File | null;
    }>({
        api: neu && apis.includes(neu) ? neu : (apis[0] ?? 'escola'),
        title: '',
        target_ref: '',
        method: 'text',
        datei: null,
    });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post('/importe', { forceFormData: true });
    };

    return (
        <AppShell title="Importe">
            <Head title="Importe" />
            <PageHeader
                title="Importe"
                description="Initialimporte nach Escola und CMI in fünf Schritten: Datei, Zuordnung, Prüfen, Probelauf, Ausführen & Kontrolle. Live nur mit Freigabe der Projektleitung."
            />
            <Card>
                <CardHeader level={2} title="Neuer Import" />
                <CardContent>
                    <form
                        onSubmit={submit}
                        className="grid gap-4 sm:grid-cols-2"
                    >
                        <FieldRow className="sm:col-span-2">
                            <Field
                                label="Ziel"
                                error={form.errors.api}
                                required
                            >
                                <NativeSelect
                                    value={form.data.api}
                                    onChange={(e) =>
                                        form.setData('api', e.target.value)
                                    }
                                >
                                    {apis.map((a) => (
                                        <option key={a} value={a}>
                                            {a === 'escola'
                                                ? 'Escola (Personen einer Klasse)'
                                                : a === 'cmi'
                                                  ? 'CMI (Kontakte)'
                                                  : a}
                                        </option>
                                    ))}
                                </NativeSelect>
                            </Field>
                            <Field
                                label="Titel"
                                hint="z. B. «Klasse 1a Schuljahr 2027/28»"
                                error={form.errors.title}
                                required
                            >
                                <Input
                                    value={form.data.title}
                                    onChange={(e) =>
                                        form.setData('title', e.target.value)
                                    }
                                />
                            </Field>
                            {form.data.api === 'escola' ? (
                                <Field
                                    label="Klassen-ID in Escola (optional)"
                                    hint="Für Klassenbeginn und Kontrolle, z. B. 120 (TEST_A1a)."
                                    error={form.errors.target_ref}
                                >
                                    <Input
                                        inputMode="numeric"
                                        value={form.data.target_ref}
                                        onChange={(e) =>
                                            form.setData(
                                                'target_ref',
                                                e.target.value,
                                            )
                                        }
                                    />
                                </Field>
                            ) : null}
                            {form.data.api === 'escola' ? (
                                <Field
                                    label="Weg"
                                    hint="Text: Escola importiert selbst (Text einfügen). Per API: der Assistent legt Schüler:innen und Eltern einzeln an (Schulhaus nötig, Eltern-Zeilen direkt unter dem Kind)."
                                    error={form.errors.method}
                                    required
                                >
                                    <NativeSelect
                                        value={form.data.method}
                                        onChange={(e) =>
                                            form.setData(
                                                'method',
                                                e.target.value,
                                            )
                                        }
                                    >
                                        {Object.entries(methods).map(
                                            ([key, label]) => (
                                                <option key={key} value={key}>
                                                    {label}
                                                </option>
                                            ),
                                        )}
                                    </NativeSelect>
                                </Field>
                            ) : null}
                        </FieldRow>
                        <div className="sm:col-span-2">
                            <FileDrop
                                files={form.data.datei ? [form.data.datei] : []}
                                onFilesChange={(files) =>
                                    form.setData('datei', files[0] ?? null)
                                }
                                label="Importdatei"
                                accept=".csv,.xlsx,.txt"
                                typeLabel="CSV oder Excel (erste Zeile = Spaltennamen)"
                                maxSize={maxKb * 1024}
                            />
                            {form.errors.datei ? (
                                <p className="mt-1 text-sm text-destructive">
                                    {form.errors.datei}
                                </p>
                            ) : null}
                        </div>
                        <Alert variant="info" className="sm:col-span-2">
                            Nur Dateien, die die Schule aufbereitet hat (eine
                            Klasse pro Datei). Die Personendaten werden
                            verschlüsselt gespeichert und nach der Kontrolle
                            gelöscht.
                        </Alert>
                        <div>
                            <Button
                                type="submit"
                                loading={form.processing}
                                disabled={!form.data.datei}
                            >
                                Datei lesen
                            </Button>
                        </div>
                    </form>
                </CardContent>
            </Card>
            {imports.length === 0 ? (
                <EmptyState title="Noch keine Importe" />
            ) : (
                <Table>
                    <caption className="sr-only">Importe</caption>
                    <TableHeader>
                        <TableRow>
                            <TableHead>Titel</TableHead>
                            <TableHead>Ziel</TableHead>
                            <TableHead>Schritt</TableHead>
                            <TableHead>Status</TableHead>
                            <TableHead>Angelegt</TableHead>
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        {imports.map((r) => (
                            <TableRow key={r.id}>
                                <TableCell>
                                    <Link
                                        href={`/importe/${r.id}`}
                                        className="underline underline-offset-4"
                                    >
                                        {r.title}
                                    </Link>
                                </TableCell>
                                <TableCell>
                                    {r.api}
                                    {r.targetRef
                                        ? ` · Klasse ${r.targetRef}`
                                        : ''}
                                </TableCell>
                                <TableCell>{r.step} von 5</TableCell>
                                <TableCell>
                                    <Badge
                                        variant={
                                            r.status === 'abgeschlossen'
                                                ? 'success'
                                                : 'secondary'
                                        }
                                    >
                                        {STATUS_LABELS[r.status] ?? r.status}
                                    </Badge>
                                </TableCell>
                                <TableCell>{dateTime(r.at)}</TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            )}
        </AppShell>
    );
}
