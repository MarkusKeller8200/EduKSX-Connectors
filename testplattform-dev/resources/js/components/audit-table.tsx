import {
    Badge,
    Table,
    TableBody,
    TableCell,
    TableEmpty,
    TableHead,
    TableHeader,
    TableRow,
} from '@eduksx/ui';
import { dateTime } from '@/lib/format';
import type { AuditRow } from '@/types/shared';

const EVENT_LABELS: Record<string, string> = {
    call: 'Aufruf',
    blocked: 'Abgewiesen',
    connection: 'Verbindung',
    import: 'Import',
    account: 'Konto',
};

/** Protokollzeilen (ohne Inhalte): Zeit, Person, API, Ziel, Endpunkt-Vorlage, Status. */
export default function AuditTable({
    rows,
    caption,
}: {
    rows: AuditRow[];
    caption: string;
}) {
    return (
        <Table>
            <caption className="sr-only">{caption}</caption>
            <TableHeader>
                <TableRow>
                    <TableHead>Zeit</TableHead>
                    <TableHead>Person</TableHead>
                    <TableHead>API</TableHead>
                    <TableHead>Ziel</TableHead>
                    <TableHead>Ereignis</TableHead>
                    <TableHead>Endpunkt</TableHead>
                    <TableHead>Status</TableHead>
                </TableRow>
            </TableHeader>
            <TableBody>
                {rows.length === 0 ? (
                    <TableEmpty colSpan={7}>Noch keine Einträge.</TableEmpty>
                ) : null}
                {rows.map((r) => (
                    <TableRow key={r.id}>
                        <TableCell className="whitespace-nowrap">
                            {dateTime(r.at)}
                        </TableCell>
                        <TableCell>{r.user ?? 'System'}</TableCell>
                        <TableCell>{r.api}</TableCell>
                        <TableCell>
                            <Badge
                                variant={
                                    r.target === 'live' ? 'warning' : 'info'
                                }
                            >
                                {r.target === 'live' ? 'Live' : 'Simulation'}
                            </Badge>
                        </TableCell>
                        <TableCell>
                            <span className="flex flex-wrap gap-1">
                                <Badge
                                    variant={
                                        r.event === 'blocked'
                                            ? 'destructive'
                                            : 'secondary'
                                    }
                                >
                                    {EVENT_LABELS[r.event] ?? r.event}
                                </Badge>
                                {r.dryRun ? (
                                    <Badge variant="outline">Probelauf</Badge>
                                ) : null}
                                {r.writes && !r.dryRun && r.event === 'call' ? (
                                    <Badge variant="warning">schreibend</Badge>
                                ) : null}
                            </span>
                        </TableCell>
                        <TableCell className="font-mono text-xs break-all">
                            {r.method
                                ? `${r.method} ${r.endpoint ?? ''}`
                                : (r.note ?? '')}
                            {r.method && r.note ? (
                                <span className="block text-muted-foreground">
                                    {r.note}
                                </span>
                            ) : null}
                        </TableCell>
                        <TableCell>
                            {r.status ?? '–'}
                            {r.durationMs != null ? (
                                <span className="block text-xs text-muted-foreground">
                                    {r.durationMs} ms
                                </span>
                            ) : null}
                        </TableCell>
                    </TableRow>
                ))}
            </TableBody>
        </Table>
    );
}
