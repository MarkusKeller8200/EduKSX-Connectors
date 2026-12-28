import { Head, router, usePage } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Button,
    cn,
    EmptyState,
    NativeSelect,
    PageHeader,
    SearchField,
} from '@eduksx/ui';
import { useEffect, useMemo, useState } from 'react';
import EndpointTester from '@/components/endpoint-tester';
import SessionLogin from '@/components/session-login';
import AppShell from '@/layouts/app-shell';
import { writes } from '@/lib/endpoint';
import { can, MODE_BADGE, MODE_LABELS } from '@/lib/format';
import type { Endpoint, SharedProps } from '@/types/shared';

type Props = {
    api: { name: string; title: string; version: string; description: string };
    manifestLoaded: boolean;
    target: { kind: string; label: string; mock: boolean };
    endpoints: Endpoint[];
    groupInfo: Record<string, string>;
    dataNotice: string | null;
    testObjects: string[];
    scenarios: {
        id: string;
        name: string;
        method: string;
        path: string;
        expect_status: number;
    }[];
    selected: string | null;
};

/** Testseite einer API (#212): Endpunkte nach Gruppen links, Tester rechts. */
export default function ApiShow({
    api,
    manifestLoaded,
    target,
    endpoints,
    groupInfo,
    dataNotice,
    testObjects,
    selected,
}: Props) {
    const page = usePage<SharedProps>();
    const { auth, platform } = page.props;
    const info = platform?.apis.find((a) => a.name === api.name);
    const mode = info?.mode ?? 'simulation';
    const params = new URLSearchParams(page.url.split('?')[1] ?? '');
    const [gruppe, setGruppe] = useState(params.get('gruppe') ?? '');
    const [suche, setSuche] = useState('');
    const gruppeAusUrl = params.get('gruppe') ?? '';
    useEffect(() => setGruppe(gruppeAusUrl), [gruppeAusUrl]);
    const [aktiv, setAktiv] = useState<string | null>(selected);
    const gruppen = useMemo(
        () => [...new Set(endpoints.map((e) => e.group ?? 'Allgemein'))],
        [endpoints],
    );
    const liste = endpoints.filter((e) => {
        if (gruppe && (e.group ?? 'Allgemein') !== gruppe) {
            return false;
        }
        const s = suche.trim().toLowerCase();

        return (
            !s || `${e.method} ${e.path} ${e.label}`.toLowerCase().includes(s)
        );
    });
    const endpoint = endpoints.find((e) => e.id === aktiv) ?? liste[0] ?? null;
    const canCall = can(auth?.can, 'apis.call');

    return (
        <AppShell title={api.title}>
            <Head title={api.title} />
            <PageHeader
                title={api.title}
                description={api.description || `Version ${api.version}`}
                actions={
                    <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={MODE_BADGE[mode]}>
                            {MODE_LABELS[mode]}
                        </Badge>
                        <Badge variant="outline">{target.label}</Badge>
                        {canCall ? (
                            <Button
                                variant="outline"
                                size="sm"
                                onClick={() =>
                                    router.post(
                                        `/apis/${api.name}/beschreibung`,
                                    )
                                }
                            >
                                Beschreibung neu laden
                            </Button>
                        ) : null}
                    </div>
                }
            />
            {!manifestLoaded ? (
                <Alert variant="warning" title="Keine Beschreibung">
                    Die API antwortet nicht und es gibt keine gespeicherte
                    Beschreibung. Auf dem Server einmal «php artisan
                    testplattform:manifeste» ausführen oder die API starten.
                </Alert>
            ) : null}
            {dataNotice ? (
                <Alert variant="info" title="Datenschutz">
                    {dataNotice}
                </Alert>
            ) : null}
            {info?.needsSession ? (
                <SessionLogin
                    api={api.name}
                    title={api.title}
                    since={info.sessionSince}
                    canCall={canCall}
                />
            ) : null}
            <div className="grid gap-6 lg:grid-cols-[minmax(16rem,22rem)_1fr]">
                <section aria-label="Endpunkte" className="flex flex-col gap-3">
                    <SearchField
                        value={suche}
                        onValueChange={setSuche}
                        placeholder="Endpunkt suchen"
                        aria-label="Endpunkt suchen"
                    />
                    <NativeSelect
                        value={gruppe}
                        onChange={(e) => setGruppe(e.target.value)}
                        aria-label="Gruppe"
                    >
                        <option value="">
                            Alle Gruppen ({endpoints.length})
                        </option>
                        {gruppen.map((g) => (
                            <option key={g} value={g}>
                                {g}
                            </option>
                        ))}
                    </NativeSelect>
                    {gruppe && groupInfo[gruppe] ? (
                        <p className="text-sm text-muted-foreground">
                            {groupInfo[gruppe]}
                        </p>
                    ) : null}
                    <ul className="flex flex-col gap-1">
                        {liste.map((e) => (
                            <li key={e.id}>
                                <button
                                    type="button"
                                    onClick={() => setAktiv(e.id)}
                                    aria-current={
                                        endpoint?.id === e.id
                                            ? 'true'
                                            : undefined
                                    }
                                    className={cn(
                                        'flex w-full flex-col items-start gap-0.5 rounded-md border border-border px-3 py-2 text-left text-sm hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2',
                                        endpoint?.id === e.id &&
                                            'border-primary-mark bg-muted',
                                        e.status === 'planned' && 'opacity-60',
                                    )}
                                >
                                    <span className="flex items-center gap-2">
                                        <span
                                            className={cn(
                                                'font-mono text-xs font-semibold',
                                                writes(e)
                                                    ? 'text-destructive'
                                                    : 'text-muted-foreground',
                                            )}
                                        >
                                            {e.method}
                                        </span>
                                        <span className="font-mono text-xs break-all">
                                            {e.path}
                                        </span>
                                    </span>
                                    <span className="text-muted-foreground">
                                        {e.label}
                                    </span>
                                </button>
                            </li>
                        ))}
                    </ul>
                    {liste.length === 0 ? (
                        <EmptyState
                            title="Keine Endpunkte"
                            description="Suche oder Gruppe anpassen."
                        />
                    ) : null}
                </section>
                <section aria-label="Tester">
                    {endpoint ? (
                        <EndpointTester
                            api={api.name}
                            endpoint={endpoint}
                            mode={mode}
                            testObjects={testObjects}
                            canCall={canCall}
                            canSave={can(auth?.can, 'tests.write')}
                        />
                    ) : null}
                </section>
            </div>
        </AppShell>
    );
}
