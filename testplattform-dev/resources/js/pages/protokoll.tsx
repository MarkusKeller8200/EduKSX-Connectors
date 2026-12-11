import { Head, router, usePage } from '@inertiajs/react';
import {
    Button,
    Card,
    CardContent,
    Checkbox,
    Field,
    NativeSelect,
    PageHeader,
} from '@eduksx/ui';
import AuditTable from '@/components/audit-table';
import AppShell from '@/layouts/app-shell';
import type { AuditRow, SharedProps } from '@/types/shared';

type Props = {
    entries: AuditRow[];
    pagination: {
        current: number;
        last: number;
        total: number;
        prev: string | null;
        next: string | null;
    };
    filter: {
        api?: string;
        target?: string;
        event?: string;
        nur_schreibend?: boolean;
    };
};

/** Protokoll (#211): jeder Aufruf und jede Umschaltung, ohne Inhalte. */
export default function Protokoll({ entries, pagination, filter }: Props) {
    const { platform } = usePage<SharedProps>().props;
    const set = (key: string, value: string | boolean) => {
        const next: Record<string, string> = {};
        for (const [k, v] of Object.entries({ ...filter, [key]: value })) {
            if (v !== '' && v !== false && v !== undefined && v !== null) {
                next[k] = v === true ? '1' : String(v);
            }
        }
        router.get('/protokoll', next, {
            preserveState: true,
            preserveScroll: true,
        });
    };

    return (
        <AppShell title="Protokoll">
            <Head title="Protokoll" />
            <PageHeader
                title="Protokoll"
                description="Wer hat wann welche API mit welchem Ziel aufgerufen – nur Endpunkt-Vorlage und Status, nie Inhalte oder Zugangsdaten."
            />
            <Card>
                <CardContent className="grid gap-3 pt-4 sm:grid-cols-4 sm:items-end">
                    <Field label="API">
                        <NativeSelect
                            value={filter.api ?? ''}
                            onChange={(e) => set('api', e.target.value)}
                        >
                            <option value="">Alle</option>
                            {(platform?.apis ?? []).map((a) => (
                                <option key={a.name} value={a.name}>
                                    {a.title}
                                </option>
                            ))}
                        </NativeSelect>
                    </Field>
                    <Field label="Ziel">
                        <NativeSelect
                            value={filter.target ?? ''}
                            onChange={(e) => set('target', e.target.value)}
                        >
                            <option value="">Alle</option>
                            <option value="simulation">Simulation</option>
                            <option value="live">Live</option>
                        </NativeSelect>
                    </Field>
                    <Field label="Ereignis">
                        <NativeSelect
                            value={filter.event ?? ''}
                            onChange={(e) => set('event', e.target.value)}
                        >
                            <option value="">Alle</option>
                            <option value="call">Aufruf</option>
                            <option value="blocked">Abgewiesen</option>
                            <option value="connection">Verbindung</option>
                            <option value="import">Import</option>
                            <option value="account">Konto</option>
                        </NativeSelect>
                    </Field>
                    <Checkbox
                        label="Nur schreibende"
                        checked={Boolean(filter.nur_schreibend)}
                        onChange={(e) =>
                            set('nur_schreibend', e.currentTarget.checked)
                        }
                    />
                </CardContent>
            </Card>
            <AuditTable rows={entries} caption="Protokoll" />
            <nav
                aria-label="Seiten"
                className="flex items-center justify-between gap-2 text-sm"
            >
                <span>
                    Seite {pagination.current} von {pagination.last} ·{' '}
                    {pagination.total} Einträge
                </span>
                <span className="flex gap-2">
                    <Button
                        variant="outline"
                        size="sm"
                        disabled={!pagination.prev}
                        onClick={() =>
                            pagination.prev && router.visit(pagination.prev)
                        }
                    >
                        Zurück
                    </Button>
                    <Button
                        variant="outline"
                        size="sm"
                        disabled={!pagination.next}
                        onClick={() =>
                            pagination.next && router.visit(pagination.next)
                        }
                    >
                        Weiter
                    </Button>
                </span>
            </nav>
        </AppShell>
    );
}
