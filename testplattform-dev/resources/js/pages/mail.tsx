import { Head, usePage } from '@inertiajs/react';
import {
    Alert,
    Badge,
    Card,
    CardContent,
    CardHeader,
    EmptyState,
    MailConnections,
    PageHeader,
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@eduksx/ui';
import { useMemo } from 'react';
import AppShell from '@/layouts/app-shell';
import { can, dateTime } from '@/lib/format';
import { createPlatformMailClient } from '@/lib/mail-client';
import type { SharedProps } from '@/types/shared';

type Props = {
    endpoint: string;
    log: {
        id: number;
        at: string;
        kind: string;
        recipient: string;
        status: string;
        mailer: string;
        error: string | null;
    }[];
    redirect: { allowed: string[]; to: string | null; lead: string | null };
};

/** Mail (#216): Verbindungen aus eduksx/core (MailConnections aus @eduksx/ui), DEV-Umleitung, Protokoll ohne Inhalt. */
export default function Mail({ endpoint, log, redirect }: Props) {
    const { auth } = usePage<SharedProps>().props;
    const client = useMemo(
        () => createPlatformMailClient(endpoint),
        [endpoint],
    );

    return (
        <AppShell title="Mail">
            <Head title="Mail" />
            <PageHeader
                title="Mail"
                description="Versand über die Mail-Integration aus CORE (eduksx/core): Verbindungen, Testmail, Protokoll ohne Inhalt."
            />
            <Alert variant="warning" title="Umleitung auf DEV">
                Mails gehen nur an Adressen mit {redirect.allowed.join(', ')}.
                Alle anderen Empfänger{' '}
                {redirect.to
                    ? `werden an ${redirect.to} umgeleitet`
                    : 'entfallen (keine Umleitungsadresse gesetzt)'}
                . Benachrichtigungen an die Projektleitung:{' '}
                {redirect.lead ?? 'nicht eingerichtet'}.
            </Alert>
            {can(auth?.can, 'mail.manage') ? (
                <MailConnections
                    client={client}
                    title="Mail-Verbindungen"
                    testRecipient="testplattform@sekbuelach.example"
                />
            ) : (
                <Alert variant="info">
                    Mail-Verbindungen verwaltet die Projektleitung.
                </Alert>
            )}
            <Card>
                <CardHeader
                    level={2}
                    title="Mail-Protokoll"
                    description="Letzte 50 Mails: Zeit, Art, maskierte Adresse, Ergebnis."
                />
                <CardContent>
                    {log.length === 0 ? (
                        <EmptyState title="Noch keine Mails" />
                    ) : (
                        <Table>
                            <caption className="sr-only">
                                Mail-Protokoll
                            </caption>
                            <TableHeader>
                                <TableRow>
                                    <TableHead>Zeit</TableHead>
                                    <TableHead>Art</TableHead>
                                    <TableHead>Empfänger</TableHead>
                                    <TableHead>Ergebnis</TableHead>
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {log.map((m) => (
                                    <TableRow key={m.id}>
                                        <TableCell>{dateTime(m.at)}</TableCell>
                                        <TableCell>{m.kind}</TableCell>
                                        <TableCell>{m.recipient}</TableCell>
                                        <TableCell>
                                            <Badge
                                                variant={
                                                    m.status === 'sent'
                                                        ? 'success'
                                                        : 'destructive'
                                                }
                                            >
                                                {m.status === 'sent'
                                                    ? 'gesendet'
                                                    : 'fehlgeschlagen'}
                                            </Badge>
                                            {m.error ? (
                                                <span className="block text-xs text-muted-foreground">
                                                    {m.error}
                                                </span>
                                            ) : null}
                                        </TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    )}
                </CardContent>
            </Card>
        </AppShell>
    );
}
