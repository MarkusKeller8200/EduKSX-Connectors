import { Head, router, useForm, usePage } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    CodeBlock,
    ColumnMapping,
    DeleteButton,
    Field,
    Input,
    NativeSelect,
    PageHeader,
    Stepper,
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@eduksx/ui';
import type { ColumnMap, ImportTarget } from '@eduksx/ui';
import { useState } from 'react';
import type { FormEvent } from 'react';
import AppShell from '@/layouts/app-shell';
import { can, dateTime, MODE_LABELS, STATUS_LABELS, time } from '@/lib/format';
import type { Mode, SharedProps } from '@/types/shared';

type CheckRow = {
    zeile: number;
    name: string;
    art: string;
    status: string;
    fehler: string[];
    duplikate: string[];
};

type Props = {
    run: {
        id: string;
        api: 'escola' | 'cmi';
        method: 'text' | 'api';
        title: string;
        targetRef: string | null;
        fileName: string | null;
        step: number;
        status: string;
        columns: string[];
        preview: string[][];
        rowCount: number;
        mapping: Record<string, string>;
        check: {
            rows?: CheckRow[];
            counts?: Record<string, number>;
            at?: string;
        } | null;
        report: {
            einfuegen?: string;
            einfuegen_zeilen?: number;
            plan?: {
                schueler: number;
                bezugspersonen: number;
                uebersprungen: number;
            };
            angelegt?: {
                schueler: number;
                bezugspersonen: number;
                duplikate: number;
                fehler: string[];
            };
            probelauf?: unknown;
            ausgefuehrt?: unknown;
            kontrolle?: {
                zaehler: Record<string, number>;
                fehlend: number;
                at: string;
            };
        } | null;
        approvalRequested: boolean;
        approved: boolean;
        approvedAt: string | null;
        executedAt: string | null;
        ownRun: boolean;
    };
    steps: Record<string, string>;
    fields: Record<string, { label: string; required: boolean }>;
    connection: {
        mode: Mode;
        importMode: boolean;
        writeUntil: string | null;
        confirmWord: string;
    };
    fourEyes: boolean;
};

const STATUS_BADGE: Record<
    string,
    'success' | 'warning' | 'destructive' | 'secondary'
> = {
    neu: 'success',
    vorhanden: 'secondary',
    moegliche_duplikate: 'warning',
    fehler: 'destructive',
};

/** Import-Assistent (#214, #215). */
export default function ImportShow({
    run,
    steps,
    fields,
    connection,
    fourEyes,
}: Props) {
    const { auth } = usePage<SharedProps>().props;
    const abilities = auth?.can ?? [];
    const gesperrt = run.approved || run.executedAt !== null;
    const aktuell =
        run.status === 'abgeschlossen' ? 5 : Math.max(0, run.step - 1);
    const post = (pfad: string) =>
        router.post(`/importe/${run.id}/${pfad}`, {}, { preserveScroll: true });
    const targets: ImportTarget[] = Object.entries(fields).map(([key, f]) => ({
        key,
        label: f.label,
        required: f.required,
    }));
    const [mapping, setMapping] = useState<ColumnMap>(() =>
        Object.fromEntries(
            targets.map((t) => [
                t.key,
                run.mapping[t.key]
                    ? run.columns.indexOf(run.mapping[t.key])
                    : null,
            ]),
        ),
    );
    const live = connection.mode !== 'simulation';

    const saveMapping = () => {
        const daten: Record<string, string> = {};
        for (const [key, index] of Object.entries(mapping)) {
            daten[key] = index === null || index < 0 ? '' : run.columns[index];
        }
        router.post(
            `/importe/${run.id}/zuordnung`,
            { mapping: daten },
            { preserveScroll: true },
        );
    };

    return (
        <AppShell title={run.title}>
            <Head title={run.title} />
            <PageHeader
                title={run.title}
                description={`${run.api === 'escola' ? 'Escola' : 'CMI'} · ${run.fileName ?? ''} · ${run.rowCount} Zeilen · ${MODE_LABELS[connection.mode]}`}
                actions={
                    <div className="flex items-center gap-2">
                        <Badge variant="secondary">
                            {STATUS_LABELS[run.status] ?? run.status}
                        </Badge>
                        {!run.executedAt ? (
                            <DeleteButton
                                itemName={run.title}
                                itemKind="Import-Entwurf"
                                size="sm"
                                onDelete={() =>
                                    router.delete(`/importe/${run.id}`)
                                }
                            />
                        ) : null}
                    </div>
                }
            />
            <Stepper
                steps={Object.entries(steps).map(([id, title]) => ({
                    id,
                    title,
                }))}
                current={aktuell}
                label="Schritte des Imports"
            />

            {run.status !== 'abgeschlossen' ? (
                <Card>
                    <CardHeader
                        level={2}
                        title="2 · Zuordnung"
                        description="Welche Spalte der Datei gehört zu welchem Feld?"
                    />
                    <CardContent className="flex flex-col gap-3">
                        <ColumnMapping
                            headers={run.columns}
                            targets={targets}
                            mapping={mapping}
                            onMappingChange={setMapping}
                            sample={run.preview[0]}
                            caption="Zuordnung der Spalten"
                        />
                        <div>
                            <Button onClick={saveMapping} disabled={gesperrt}>
                                Zuordnung speichern
                            </Button>
                        </div>
                    </CardContent>
                </Card>
            ) : null}

            {run.step >= 3 && run.status !== 'abgeschlossen' ? (
                <Card>
                    <CardHeader
                        level={2}
                        title="3 · Prüfen"
                        description={
                            run.api === 'escola'
                                ? 'Escola prüft Pflichtfelder und mögliche Duplikate (POST /import/pruefen, legt nichts an).'
                                : 'Pflichtfelder, doppelte Fremdschlüssel und vorhandene Kontakte in CMI.'
                        }
                        action={
                            <Button
                                onClick={() => post('pruefen')}
                                disabled={gesperrt}
                            >
                                {run.check ? 'Erneut prüfen' : 'Prüfen'}
                            </Button>
                        }
                    />
                    <CardContent className="flex flex-col gap-3">
                        {run.check?.counts ? (
                            <div className="flex flex-wrap gap-2">
                                {Object.entries(run.check.counts).map(
                                    ([k, v]) => (
                                        <Badge
                                            key={k}
                                            variant={
                                                STATUS_BADGE[k] ?? 'outline'
                                            }
                                        >
                                            {k.replace('_', ' ')}: {v}
                                        </Badge>
                                    ),
                                )}
                                <span className="text-sm text-muted-foreground">
                                    geprüft {dateTime(run.check.at)}
                                </span>
                            </div>
                        ) : null}
                        {run.check?.rows?.length ? (
                            <Table>
                                <caption className="sr-only">
                                    Ergebnis der Prüfung
                                </caption>
                                <TableHeader>
                                    <TableRow>
                                        <TableHead>Zeile</TableHead>
                                        <TableHead>Name</TableHead>
                                        <TableHead>Art</TableHead>
                                        <TableHead>Status</TableHead>
                                        <TableHead>Hinweise</TableHead>
                                    </TableRow>
                                </TableHeader>
                                <TableBody>
                                    {run.check.rows.map((r) => (
                                        <TableRow key={r.zeile}>
                                            <TableCell>{r.zeile}</TableCell>
                                            <TableCell>{r.name}</TableCell>
                                            <TableCell>{r.art}</TableCell>
                                            <TableCell>
                                                <Badge
                                                    variant={
                                                        STATUS_BADGE[
                                                            r.status
                                                        ] ?? 'outline'
                                                    }
                                                >
                                                    {r.status.replace('_', ' ')}
                                                </Badge>
                                            </TableCell>
                                            <TableCell className="text-sm">
                                                {[
                                                    ...r.fehler,
                                                    ...r.duplikate.map(
                                                        (d) => `Duplikat? ${d}`,
                                                    ),
                                                ].join(' · ')}
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        ) : null}
                    </CardContent>
                </Card>
            ) : null}

            {run.check && run.status !== 'abgeschlossen' ? (
                <Card>
                    <CardHeader
                        level={2}
                        title="4 · Probelauf"
                        description={
                            run.api === 'escola'
                                ? run.method === 'api'
                                    ? 'Plant das Anlegen per API (Zeilen mit Fehler, vorhandene und mögliche Duplikate entfallen) und prüft den Klassenbeginn als Probelauf.'
                                    : 'Erzeugt den Text für den Escola-Import (Zeilen mit Fehler entfallen) und prüft den Klassenbeginn als Probelauf.'
                                : 'POST /kontakte/sync als Probelauf: zeigt, was CMI anlegen bzw. ändern würde.'
                        }
                        action={
                            <Button
                                onClick={() => post('probelauf')}
                                disabled={gesperrt}
                            >
                                Probelauf
                            </Button>
                        }
                    />
                    <CardContent className="flex flex-col gap-3">
                        {run.report?.einfuegen ? (
                            <>
                                <Alert variant="info" title="Import in Escola">
                                    Den Massenimport macht Escola selbst: in
                                    Escola unter Personen › Import «Text
                                    einfügen» wählen und diesen Text einfügen (
                                    {run.report.einfuegen_zeilen} Zeilen). Erst
                                    nach der Freigabe in Escola importieren.
                                </Alert>
                                <CodeBlock
                                    code={run.report.einfuegen}
                                    title="Text für den Escola-Import"
                                />
                            </>
                        ) : null}
                        {run.report?.plan ? (
                            <Alert variant="info" title="Anlegen per API">
                                {run.report.plan.schueler} Schüler:innen und{' '}
                                {run.report.plan.bezugspersonen} Eltern werden
                                einzeln angelegt;{' '}
                                {run.report.plan.uebersprungen} Zeilen werden
                                übersprungen. Ausführen erst nach der Freigabe.
                            </Alert>
                        ) : null}
                        {run.report?.probelauf !== undefined ? (
                            <CodeBlock
                                code={JSON.stringify(
                                    run.report.probelauf,
                                    null,
                                    2,
                                )}
                                language="json"
                                title="Antwort Probelauf"
                            />
                        ) : null}
                    </CardContent>
                </Card>
            ) : null}

            {run.step >= 4 && run.status !== 'abgeschlossen' ? (
                <Card>
                    <CardHeader
                        level={2}
                        title="Freigabe"
                        description={
                            fourEyes
                                ? 'Vier-Augen-Prinzip: freigeben muss eine andere Person der Projektleitung.'
                                : 'Freigabe durch die Projektleitung.'
                        }
                    />
                    <CardContent className="flex flex-col gap-3">
                        {run.approved ? (
                            <Alert variant="success">
                                Freigegeben {dateTime(run.approvedAt)}.
                            </Alert>
                        ) : run.approvalRequested ? (
                            <>
                                <Alert variant="info">
                                    Freigabe angefragt.
                                </Alert>
                                {can(abilities, 'imports.approve') &&
                                !(fourEyes && run.ownRun) ? (
                                    <ApproveForm id={run.id} />
                                ) : null}
                            </>
                        ) : (
                            <div>
                                <Button
                                    onClick={() => post('freigabe-anfragen')}
                                >
                                    Freigabe anfragen
                                </Button>
                            </div>
                        )}
                    </CardContent>
                </Card>
            ) : null}

            {run.approved ? (
                <Card>
                    <CardHeader level={2} title="5 · Ausführen & Kontrolle" />
                    <CardContent className="flex flex-col gap-4">
                        {live && !connection.importMode && !run.executedAt ? (
                            can(abilities, 'imports.approve') ? (
                                <ImportModeForm
                                    id={run.id}
                                    confirmWord={connection.confirmWord}
                                />
                            ) : (
                                <Alert variant="warning">
                                    Live: Die Projektleitung muss den
                                    Import-Modus einschalten.
                                </Alert>
                            )
                        ) : null}
                        {connection.importMode ? (
                            <Alert
                                variant="destructive"
                                title="Import-Modus aktiv"
                            >
                                Live schreiben für diesen Import bis{' '}
                                {time(connection.writeUntil)}.
                            </Alert>
                        ) : null}
                        {!live ? (
                            <Alert variant="info">
                                Simulation: Ausführen schreibt nichts in ein
                                Live-System.
                            </Alert>
                        ) : null}
                        <div className="flex flex-wrap gap-2">
                            <Button
                                variant={live ? 'destructive' : 'default'}
                                disabled={
                                    run.executedAt !== null ||
                                    (live && !connection.importMode)
                                }
                                onClick={() => post('ausfuehren')}
                            >
                                {run.api === 'escola'
                                    ? run.method === 'api'
                                        ? 'Per API anlegen und Klassenbeginn setzen'
                                        : 'Klassenbeginn setzen'
                                    : 'Kontakte synchronisieren'}
                            </Button>
                            <Button
                                variant="outline"
                                disabled={
                                    run.executedAt === null ||
                                    run.status === 'abgeschlossen'
                                }
                                onClick={() => post('kontrolle')}
                            >
                                Kontrolle
                            </Button>
                        </div>
                        {run.report?.angelegt ? (
                            <Alert
                                variant={
                                    run.report.angelegt.fehler.length > 0
                                        ? 'warning'
                                        : 'success'
                                }
                                title="Per API angelegt"
                            >
                                {run.report.angelegt.schueler} Schüler:innen,{' '}
                                {run.report.angelegt.bezugspersonen} Eltern,{' '}
                                {run.report.angelegt.duplikate} als Duplikat
                                abgelehnt
                                {run.report.angelegt.fehler.length > 0
                                    ? `; Fehler: ${run.report.angelegt.fehler.join(', ')}`
                                    : ''}
                                .
                            </Alert>
                        ) : null}
                        {run.report?.kontrolle ? (
                            <div className="flex flex-col gap-2">
                                <h3 className="font-semibold">Bericht</h3>
                                <ul className="flex flex-wrap gap-2">
                                    {Object.entries(
                                        run.report.kontrolle.zaehler,
                                    ).map(([k, v]) => (
                                        <li key={k}>
                                            <Badge variant="secondary">
                                                {k}: {v}
                                            </Badge>
                                        </li>
                                    ))}
                                </ul>
                                <p className="text-sm text-muted-foreground">
                                    Kontrolliert{' '}
                                    {dateTime(run.report.kontrolle.at)}. Die
                                    Personendaten der Datei sind gelöscht.
                                </p>
                            </div>
                        ) : null}
                    </CardContent>
                </Card>
            ) : null}
        </AppShell>
    );
}

function ApproveForm({ id }: { id: string }) {
    const form = useForm({ code: '' });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post(`/importe/${id}/freigeben`, {
            preserveScroll: true,
            onFinish: () => form.reset('code'),
        });
    };

    return (
        <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
            <Field
                label="Code aus der Authenticator-App"
                error={form.errors.code}
                required
            >
                <Input
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    value={form.data.code}
                    onChange={(e) => form.setData('code', e.target.value)}
                />
            </Field>
            <Button type="submit" loading={form.processing}>
                Freigeben
            </Button>
        </form>
    );
}

function ImportModeForm({
    id,
    confirmWord,
}: {
    id: string;
    confirmWord: string;
}) {
    const form = useForm({ minutes: '15', confirm: '', code: '' });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post(`/importe/${id}/import-modus`, {
            preserveScroll: true,
            onFinish: () => form.reset('code'),
        });
    };

    return (
        <form
            onSubmit={submit}
            className="grid gap-3 sm:grid-cols-4 sm:items-end"
        >
            <Field label="Dauer" error={form.errors.minutes} required>
                <NativeSelect
                    value={form.data.minutes}
                    onChange={(e) => form.setData('minutes', e.target.value)}
                >
                    {[10, 15, 20, 30].map((m) => (
                        <option key={m} value={m}>
                            {m} Minuten
                        </option>
                    ))}
                </NativeSelect>
            </Field>
            <Field
                label={`«${confirmWord}» eingeben`}
                error={form.errors.confirm}
                required
            >
                <Input
                    autoComplete="off"
                    value={form.data.confirm}
                    onChange={(e) => form.setData('confirm', e.target.value)}
                />
            </Field>
            <Field label="Code" error={form.errors.code} required>
                <Input
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    value={form.data.code}
                    onChange={(e) => form.setData('code', e.target.value)}
                />
            </Field>
            <Button
                type="submit"
                variant="destructive"
                loading={form.processing}
            >
                Import-Modus einschalten
            </Button>
        </form>
    );
}
