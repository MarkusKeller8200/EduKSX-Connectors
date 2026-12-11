import type { Mode } from '@/types/shared';

export const MODE_LABELS: Record<Mode, string> = {
    simulation: 'Simulation',
    live_read: 'Live lesen',
    live_write: 'Live schreiben',
};

export const MODE_BADGE: Record<Mode, 'info' | 'warning' | 'destructive'> = {
    simulation: 'info',
    live_read: 'warning',
    live_write: 'destructive',
};

/** Datum und Zeit in Zürcher Zeit, z. B. «11.12.2026, 20:15». */
export function dateTime(iso: string | null | undefined): string {
    if (!iso) {
        return '–';
    }
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) {
        return iso;
    }

    return date.toLocaleString('de-CH', {
        timeZone: 'Europe/Zurich',
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    });
}

export function time(iso: string | null | undefined): string {
    if (!iso) {
        return '–';
    }

    return new Date(iso).toLocaleTimeString('de-CH', {
        timeZone: 'Europe/Zurich',
        hour: '2-digit',
        minute: '2-digit',
    });
}

export function can(abilities: string[] | undefined, ability: string): boolean {
    return (abilities ?? []).includes(ability);
}

/** Status eines Imports (#214, #215) */
export const STATUS_LABELS: Record<string, string> = {
    entwurf: 'Entwurf',
    geprueft: 'geprüft',
    freigabe_angefragt: 'Freigabe angefragt',
    freigegeben: 'freigegeben',
    ausgefuehrt: 'ausgeführt',
    abgeschlossen: 'abgeschlossen',
};
