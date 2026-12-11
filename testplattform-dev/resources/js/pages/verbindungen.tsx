import { Head, router, useForm, usePage } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    Dialog,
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
import { useState } from 'react';
import type { FormEvent } from 'react';
import AppShell from '@/layouts/app-shell';
import { can, dateTime, MODE_BADGE, MODE_LABELS, time } from '@/lib/format';
import type { Mode, SharedProps } from '@/types/shared';

type Connection = {
    name: string;
    title: string;
    mode: Mode;
    writeUntil: string | null;
    writeReason: string | null;
    writeScope: string | null;
    simulation: string;
    liveAvailable: boolean;
    testObjects: string[];
    confirmWord: string;
};

type Props = {
    connections: Connection[];
    history: {
        id: number;
        at: string | null;
        api: string;
        note: string | null;
        user: string | null;
    }[];
    minutes: [number, number];
};

/** Verbindungen (#211): je API Simulation, Live lesen oder befristet Live schreiben. */
export default function Verbindungen({ connections, history, minutes }: Props) {
    const { auth } = usePage<SharedProps>().props;
    const [schreiben, setSchreiben] = useState<Connection | null>(null);
    const abilities = auth?.can ?? [];

    return (
        <AppShell title="Verbindungen">
            <Head title="Verbindungen" />
            <PageHeader
                title="Verbindungen"
                description="Vorgabe ist Simulation. Live startet immer lesend; Live schreiben ist befristet, braucht Grund und Code und gilt nur für Testobjekte."
            />
            <div className="grid gap-4 md:grid-cols-2">
                {connections.map((c) => (
                    <Card key={c.name}>
                        <CardHeader
                            level={2}
                            title={c.title}
                            action={
                                <Badge variant={MODE_BADGE[c.mode]}>
                                    {MODE_LABELS[c.mode]}
                                </Badge>
                            }
                            description={
                                c.mode === 'live_write'
                                    ? `bis ${time(c.writeUntil)} · ${c.writeScope === 'import' ? 'Import-Modus' : 'nur Testobjekte'} · ${c.writeReason ?? ''}`
                                    : c.mode === 'simulation'
                                      ? c.simulation
                                      : 'Lesend; schreibende Aufrufe nur als Probelauf.'
                            }
                        />
                        <CardContent className="flex flex-col gap-3">
                            <p className="text-sm text-muted-foreground">
                                Testobjekte:{' '}
                                {c.testObjects.length
                                    ? c.testObjects.join(', ')
                                    : 'keine (Schreiben nur im Import-Modus)'}
                            </p>
                            {!c.liveAvailable ? (
                                <Alert variant="info">
                                    Live ist nicht eingerichtet (
                                    {c.name.toUpperCase()}_LIVE_URL fehlt;
                                    Connector-Server noch offen).
                                </Alert>
                            ) : null}
                            <div className="flex flex-wrap gap-2">
                                <Button
                                    variant={
                                        c.mode === 'simulation'
                                            ? 'default'
                                            : 'outline'
                                    }
                                    disabled={
                                        c.mode === 'simulation' ||
                                        !can(abilities, 'apis.call')
                                    }
                                    onClick={() =>
                                        router.post(
                                            `/verbindungen/${c.name}/modus`,
                                            { mode: 'simulation' },
                                            { preserveScroll: true },
                                        )
                                    }
                                >
                                    Simulation
                                </Button>
                                <Button
                                    variant={
                                        c.mode === 'live_read'
                                            ? 'default'
                                            : 'outline'
                                    }
                                    disabled={
                                        !c.liveAvailable ||
                                        c.mode === 'live_read' ||
                                        !can(abilities, 'connections.live_read')
                                    }
                                    onClick={() =>
                                        router.post(
                                            `/verbindungen/${c.name}/modus`,
                                            { mode: 'live_read' },
                                            { preserveScroll: true },
                                        )
                                    }
                                >
                                    Live lesen
                                </Button>
                                {c.mode === 'live_write' ? (
                                    <Button
                                        variant="destructive"
                                        onClick={() =>
                                            router.post(
                                                `/verbindungen/${c.name}/beenden`,
                                                {},
                                                { preserveScroll: true },
                                            )
                                        }
                                    >
                                        Live schreiben beenden
                                    </Button>
                                ) : (
                                    <Button
                                        variant="outline"
                                        disabled={
                                            c.mode !== 'live_read' ||
                                            !can(
                                                abilities,
                                                'connections.live_write',
                                            )
                                        }
                                        onClick={() => setSchreiben(c)}
                                    >
                                        Live schreiben …
                                    </Button>
                                )}
                            </div>
                        </CardContent>
                    </Card>
                ))}
            </div>
            <Card>
                <CardHeader level={2} title="Verlauf der Umschaltungen" />
                <CardContent>
                    <Table>
                        <caption className="sr-only">
                            Verlauf der Umschaltungen
                        </caption>
                        <TableHeader>
                            <TableRow>
                                <TableHead>Zeit</TableHead>
                                <TableHead>API</TableHead>
                                <TableHead>Was</TableHead>
                                <TableHead>Person</TableHead>
                            </TableRow>
                        </TableHeader>
                        <TableBody>
                            {history.map((h) => (
                                <TableRow key={h.id}>
                                    <TableCell>{dateTime(h.at)}</TableCell>
                                    <TableCell>{h.api}</TableCell>
                                    <TableCell>{h.note}</TableCell>
                                    <TableCell>{h.user ?? 'System'}</TableCell>
                                </TableRow>
                            ))}
                        </TableBody>
                    </Table>
                </CardContent>
            </Card>
            {schreiben ? (
                <LiveWriteDialog
                    connection={schreiben}
                    minutes={minutes}
                    onClose={() => setSchreiben(null)}
                />
            ) : null}
        </AppShell>
    );
}

function LiveWriteDialog({
    connection,
    minutes,
    onClose,
}: {
    connection: Connection;
    minutes: [number, number];
    onClose: () => void;
}) {
    const form = useForm({
        minutes: String(minutes[0]),
        reason: '',
        confirm: '',
        code: '',
    });
    const submit = (event: FormEvent) => {
        event.preventDefault();
        form.post(`/verbindungen/${connection.name}/live-schreiben`, {
            preserveScroll: true,
            onSuccess: onClose,
            onFinish: () => form.reset('code'),
        });
    };

    return (
        <Dialog
            open
            onOpenChange={(open) => (!open ? onClose() : undefined)}
            title={`Live schreiben: ${connection.title}`}
            description="Befristet, nur Testobjekte, jeder schreibende Aufruf vorher als Probelauf. Die Projektleitung erhält eine Mail."
        >
            <form onSubmit={submit} className="flex flex-col gap-4">
                <Field label="Dauer" error={form.errors.minutes} required>
                    <NativeSelect
                        value={form.data.minutes}
                        onChange={(e) =>
                            form.setData('minutes', e.target.value)
                        }
                    >
                        {[5, 10, 15, 20, 30]
                            .filter((m) => m <= minutes[1])
                            .map((m) => (
                                <option key={m} value={m}>
                                    {m} Minuten
                                </option>
                            ))}
                    </NativeSelect>
                </Field>
                <Field
                    label="Grund"
                    hint="z. B. «Abnahme #212 mit TEST TEST (649)»"
                    error={form.errors.reason}
                    required
                >
                    <Input
                        value={form.data.reason}
                        onChange={(e) => form.setData('reason', e.target.value)}
                    />
                </Field>
                <Field
                    label={`Zur Bestätigung «${connection.confirmWord}» eingeben`}
                    error={form.errors.confirm}
                    required
                >
                    <Input
                        autoComplete="off"
                        value={form.data.confirm}
                        onChange={(e) =>
                            form.setData('confirm', e.target.value)
                        }
                    />
                </Field>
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
                <div className="flex justify-end gap-2">
                    <Button variant="outline" type="button" onClick={onClose}>
                        Abbrechen
                    </Button>
                    <Button
                        variant="destructive"
                        type="submit"
                        loading={form.processing}
                    >
                        Live schreiben einschalten
                    </Button>
                </div>
            </form>
        </Dialog>
    );
}
