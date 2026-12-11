import { Head, Link } from '@inertiajs/react';
import {
    Badge,
    EmptyState,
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

type Run = {
    id: string;
    api: string;
    target: string;
    passed: number;
    failed: number;
    durationMs: number;
    at: string | null;
    user: string | null;
};

/** Testläufe (#213): Ergebnis je Lauf, neueste zuerst. */
export default function Testlaeufe({ runs }: { runs: Run[] }) {
    return (
        <AppShell title="Testläufe">
            <Head title="Testläufe" />
            <PageHeader
                title="Testläufe"
                description="Starten auf der Seite «Testfälle». Gespeichert werden nur Status und Dauer, keine Antwortinhalte."
            />
            {runs.length === 0 ? (
                <EmptyState title="Noch keine Testläufe" />
            ) : (
                <Table>
                    <caption className="sr-only">Testläufe</caption>
                    <TableHeader>
                        <TableRow>
                            <TableHead>Zeit</TableHead>
                            <TableHead>API</TableHead>
                            <TableHead>Ziel</TableHead>
                            <TableHead>Ergebnis</TableHead>
                            <TableHead>Dauer</TableHead>
                            <TableHead>Person</TableHead>
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        {runs.map((r) => (
                            <TableRow key={r.id}>
                                <TableCell>
                                    <Link
                                        href={`/testlaeufe/${r.id}`}
                                        className="underline underline-offset-4"
                                    >
                                        {dateTime(r.at)}
                                    </Link>
                                </TableCell>
                                <TableCell>{r.api}</TableCell>
                                <TableCell>
                                    {r.target === 'live'
                                        ? 'Live'
                                        : 'Simulation'}
                                </TableCell>
                                <TableCell>
                                    <Badge
                                        variant={
                                            r.failed ? 'destructive' : 'success'
                                        }
                                    >
                                        {r.passed} ok · {r.failed}{' '}
                                        fehlgeschlagen
                                    </Badge>
                                </TableCell>
                                <TableCell>{r.durationMs} ms</TableCell>
                                <TableCell>{r.user ?? '–'}</TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            )}
        </AppShell>
    );
}
