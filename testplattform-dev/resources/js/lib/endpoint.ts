import type { Endpoint } from '@/types/shared';

/** Schreibt der Endpunkt im Fremdsystem? Gleiche Regel wie PluginRegistry::writes auf dem Server. */
export function writes(e: Endpoint): boolean {
    if (e.effect === 'read') {
        return false;
    }
    if (e.danger !== undefined) {
        return Boolean(e.danger);
    }

    return e.method !== 'GET';
}

export function pathParams(path: string): string[] {
    return [...path.matchAll(/\{([^}]+)\}/g)].map((m) => m[1]);
}

/** Pfad mit eingesetzten Werten (kodiert); fehlende Werte bleiben als {name}. */
export function fillPath(path: string, values: Record<string, string>): string {
    return path.replace(/\{([^}]+)\}/g, (all, name: string) =>
        values[name] ? encodeURIComponent(values[name]) : all,
    );
}

export function exampleOf(v: unknown): string {
    if (v === undefined || v === null) {
        return '';
    }

    return typeof v === 'string' ? v : JSON.stringify(v);
}

/** Antwort hübsch: JSON eingerückt, sonst wie geliefert. */
export function pretty(
    body: string | null,
    contentType: string | null,
): string {
    if (body === null) {
        return '';
    }
    if (contentType?.includes('json')) {
        try {
            return JSON.stringify(JSON.parse(body), null, 2);
        } catch {
            return body;
        }
    }

    return body;
}

export function download(
    base64: string,
    name: string,
    type: string | null,
): void {
    const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
    const url = URL.createObjectURL(
        new Blob([bytes], { type: type ?? 'application/octet-stream' }),
    );
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.click();
    URL.revokeObjectURL(url);
}
