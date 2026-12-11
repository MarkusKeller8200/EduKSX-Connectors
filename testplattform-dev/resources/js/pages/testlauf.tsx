import { Head, Link } from '@inertiajs/react';
import {
    Badge,
    buttonClasses,
    PageHeader,
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@eduksx/ui';
import AppShell from '@/layouts/app-shell';
import { dateTime } from '@/lib/format';

type Result = {
    scenario: string;
    name: string;
    method: string;
    path: string;
    expected: number;
    got: number;
    ok: boolean;
    blocked: boolean;
    code: string | null;
    durationMs: number;
};

type Props = {
    run: {
        id: string;
        api: string;
        target: string;
        passed: number;
        failed: number;
        durationMs: number;
        at: string | null;
        user: string | null;
        results: Result[];
    };
};

/** Ergebnis eines Testlaufs (#213). */
export default function Testlauf({ run }: Props) {
    return (
        <AppShell title={`Testlauf ${run.api}`}>
            <Head title={`Testlauf ${run.api}`} />
            <PageHeader
                title={`Testlauf ${run.api}`}
                description={`${dateTime(run.at)} · ${run.target === 'live' ? 'Live' : 'Simulation'} · ${run.user ?? ''} · ${run.durationMs} ms`}
                actions={
                    <Link
                        href="/testlaeufe"
                        className={buttonClasses({
                            variant: 'outline',
                            size: 'sm',
                        })}
                    >
                        Alle Testläufe
                    </Link>
                }
            />
            <p>
                <Badge variant={run.failed ? 'destructive' : 'success'}>
                    {run.passed} von {run.passed + run.failed} bestanden
                </Badge>
            </p>
            <Table>
                <caption className="sr-only">Ergebnisse</caption>
                <TableHeader>
                    <TableRow>
                        <TableHead>Testfall</TableHead>
                        <TableHead>Aufruf</TableHead>
                        <TableHead>Erwartet</TableHead>
                        <TableHead>Erhalten</TableHead>
                        <TableHead>Ergebnis</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {run.results.map((r) => (
                        <TableRow key={r.scenario}>
                            <TableCell>{r.name}</TableCell>
                            <TableCell className="font-mono text-xs break-all">
                                {r.method} {r.path}
                            </TableCell>
                            <TableCell>{r.expected}</TableCell>
                            <TableCell>
                                {r.got}
                                {r.blocked ? (
                                    <span className="block text-xs text-muted-foreground">
                                        abgewiesen: {r.code}
                                    </span>
                                ) : null}
                            </TableCell>
                            <TableCell>
                                <Badge
                                    variant={r.ok ? 'success' : 'destructive'}
                                >
                                    {r.ok ? 'bestanden' : 'fehlgeschlagen'}
                                </Badge>
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
        </AppShell>
    );
}
