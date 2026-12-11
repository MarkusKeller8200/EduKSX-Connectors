import { Head, Link, usePage } from '@inertiajs/react';
import {
    Badge,
    buttonClasses,
    Card,
    CardContent,
    CardHeader,
    EmptyState,
    Metric,
    PageHeader,
} from '@eduksx/ui';
import AuditTable from '@/components/audit-table';
import AppShell from '@/layouts/app-shell';
import { dateTime, MODE_BADGE, MODE_LABELS } from '@/lib/format';
import type { AuditRow, SharedProps } from '@/types/shared';

type Props = {
    runs: {
        id: string;
        api: string;
        target: string;
        passed: number;
        failed: number;
        at: string | null;
    }[];
    imports: {
        id: string;
        api: string;
        title: string;
        step: number;
        status: string;
    }[];
    calls: AuditRow[];
    today: { calls: number; blocked: number; liveWrites: number };
};

/** Übersicht (#209): Zustand je API, Zahlen von heute, letzte Testläufe, offene Importe, letzte Aufrufe. */
export default function Uebersicht({ runs, imports, calls, today }: Props) {
    const { platform } = usePage<SharedProps>().props;
    const apis = platform?.apis ?? [];

    return (
        <AppShell title="Übersicht">
            <Head title="Übersicht" />
            <PageHeader
                title="Übersicht"
                description="Alle APIs als Plugins, Verbindung je API umschaltbar. Vorgabe ist Simulation."
            />
            <section
                aria-labelledby="apis-titel"
                className="flex flex-col gap-3"
            >
                <h2 id="apis-titel" className="text-lg font-semibold">
                    APIs
                </h2>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    {apis.map((api) => (
                        <Card key={api.name}>
                            <CardHeader
                                title={api.title}
                                description={`Version ${api.version} · ${api.groups.reduce((n, g) => n + g.count, 0)} Endpunkte`}
                                level={3}
                            />
                            <CardContent className="flex flex-col gap-3">
                                <div className="flex flex-wrap gap-1">
                                    <Badge variant={MODE_BADGE[api.mode]}>
                                        {MODE_LABELS[api.mode]}
                                    </Badge>
                                    {api.mode === 'simulation' && api.mock ? (
                                        <Badge variant="outline">
                                            Attrappe
                                        </Badge>
                                    ) : null}
                                    {!api.liveAvailable ? (
                                        <Badge variant="outline">
                                            Live nicht eingerichtet
                                        </Badge>
                                    ) : null}
                                    {api.needsSession ? (
                                        <Badge
                                            variant={
                                                api.sessionSince
                                                    ? 'success'
                                                    : 'outline'
                                            }
                                        >
                                            {api.sessionSince
                                                ? 'angemeldet'
                                                : 'nicht angemeldet'}
                                        </Badge>
                                    ) : null}
                                </div>
                                <Link
                                    href={`/apis/${api.name}`}
                                    className={buttonClasses({
                                        variant: 'outline',
                                        size: 'sm',
                                    })}
                                >
                                    Testseite öffnen
                                </Link>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            </section>
            <section aria-label="Heute" className="grid gap-4 sm:grid-cols-3">
                <Metric label="Aufrufe heute" value={String(today.calls)} />
                <Metric
                    label="Abgewiesen heute"
                    value={String(today.blocked)}
                />
                <Metric
                    label="Schreibend live heute"
                    value={String(today.liveWrites)}
                />
            </section>
            <div className="grid gap-4 lg:grid-cols-2">
                <Card>
                    <CardHeader title="Letzte Testläufe" level={2} />
                    <CardContent>
                        {runs.length === 0 ? (
                            <EmptyState
                                title="Noch keine Testläufe"
                                description="Testfälle anlegen und je API starten."
                            />
                        ) : (
                            <ul className="flex flex-col gap-2 text-sm">
                                {runs.map((r) => (
                                    <li
                                        key={r.id}
                                        className="flex items-center justify-between gap-2"
                                    >
                                        <Link
                                            href={`/testlaeufe/${r.id}`}
                                            className="underline underline-offset-4"
                                        >
                                            {r.api} · {dateTime(r.at)}
                                        </Link>
                                        <Badge
                                            variant={
                                                r.failed
                                                    ? 'destructive'
                                                    : 'success'
                                            }
                                        >
                                            {r.passed} ok · {r.failed}{' '}
                                            fehlgeschlagen
                                        </Badge>
                                    </li>
                                ))}
                            </ul>
                        )}
                    </CardContent>
                </Card>
                <Card>
                    <CardHeader title="Offene Importe" level={2} />
                    <CardContent>
                        {imports.length === 0 ? (
                            <EmptyState title="Keine offenen Importe" />
                        ) : (
                            <ul className="flex flex-col gap-2 text-sm">
                                {imports.map((i) => (
                                    <li
                                        key={i.id}
                                        className="flex items-center justify-between gap-2"
                                    >
                                        <Link
                                            href={`/importe/${i.id}`}
                                            className="underline underline-offset-4"
                                        >
                                            {i.title}
                                        </Link>
                                        <Badge variant="secondary">
                                            {i.api} · Schritt {i.step} von 5
                                        </Badge>
                                    </li>
                                ))}
                            </ul>
                        )}
                    </CardContent>
                </Card>
            </div>
            <Card>
                <CardHeader title="Letzte Aufrufe" level={2} />
                <CardContent>
                    <AuditTable rows={calls} caption="Letzte Aufrufe" />
                </CardContent>
            </Card>
        </AppShell>
    );
}
