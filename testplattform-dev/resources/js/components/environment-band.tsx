import { Link } from '@inertiajs/react';
import { cn } from '@eduksx/ui';
import { time } from '@/lib/format';
import type { PlatformApi } from '@/types/shared';

/**
 * Band über jeder Seite (#211): blau = alles in Simulation, orange = mindestens eine API live lesend, rot = Live
 * schreiben aktiv (mit API, Umfang und Ende). Farbe nie allein: der Text sagt dasselbe (WCAG 1.4.1).
 */
export default function EnvironmentBand({ apis }: { apis: PlatformApi[] }) {
    const writing = apis.filter((a) => a.mode === 'live_write');
    const reading = apis.filter((a) => a.mode === 'live_read');
    const tone = writing.length
        ? 'bg-destructive text-white'
        : reading.length
          ? 'border-b border-(--warning) bg-(--warning-soft) text-foreground'
          : 'border-b border-(--info) bg-(--info-soft) text-foreground';
    let text: string;
    if (writing.length) {
        text =
            'Live schreiben aktiv: ' +
            writing
                .map(
                    (a) =>
                        `${a.title} bis ${time(a.writeUntil)} (${a.writeScope === 'import' ? 'Import-Modus' : 'nur Testobjekte'})`,
                )
                .join(' · ');
    } else if (reading.length) {
        text =
            'Live lesen: ' +
            reading.map((a) => a.title).join(', ') +
            ' – schreibende Aufrufe nur als Probelauf.';
    } else {
        text = 'Simulation – keine Verbindung zu den Live-Systemen.';
    }

    return (
        <div
            role="status"
            className={cn(
                'flex flex-wrap items-center justify-between gap-2 px-4 py-1.5 text-sm font-medium',
                tone,
            )}
        >
            <span>
                <span className="mr-2 rounded-sm bg-foreground/10 px-1.5 py-0.5 text-xs tracking-wide">
                    DEV
                </span>
                {text}
            </span>
            <Link
                href="/verbindungen"
                className="underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2"
            >
                Verbindungen
            </Link>
        </div>
    );
}
