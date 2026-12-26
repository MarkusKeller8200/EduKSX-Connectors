// Aufrufe an den Dienst und die Sitzungen. Sitzungstoken leben nur in dieser Seite, nie im Browser-Speicher; beim
// Schliessen der Seite meldet sie alle Sitzungen ab.
import { useSyncExternalStore } from 'react';

export type Auswahl = { wert: string; label: string };
export type Feld = {
    name: string;
    label: string;
    typ?: string;
    pflicht?: boolean;
    hilfe?: string;
    beispiel?: string;
    vorgabe?: string;
    auswahl?: Auswahl[];
};
export type Anmeldeweg = { id: string; titel: string; felder: Feld[]; hinweis?: string; basisdienste?: boolean };
export type Dienst = { id: string; titel: string; pfad: string; rechte: string[]; person?: string; umfang?: string[] };
export type Connector = {
    name: string;
    titel: string;
    beschreibung: string;
    hinweis?: string;
    anmeldung: Anmeldeweg[];
    rechte: { id: string; text: string }[];
    basisdienste: Dienst[];
    original?: unknown;
};
export type Uebersicht = {
    dienst: string;
    stufe: string;
    links: Record<string, string | undefined>;
    betrieb: { betreiber: string | null; kontakt: string | null };
    connectors: Connector[];
};
export type Zustand = {
    status: string;
    art: string;
    modus: string;
    rechte: string[];
    geprueft?: boolean;
    spaetestens_in: number;
    methode?: string;
    weiterleitung?: string;
    methoden?: { id?: string; label?: string; name?: string }[];
};
export type Sitzung = { token: string; zustand: Zustand; bis: number };
export type Zeile = Record<string, unknown> & { id?: string; name?: string; anzeige?: string };
export type Liste = Record<string, unknown> & { connector: string; anzahl: number; gekuerzt?: boolean };

export class Fehler extends Error {
    constructor(
        readonly status: number,
        text: string,
    ) {
        super(text);
    }
}
export const text = (f: unknown) => (f instanceof Error ? f.message : 'Unbekannter Fehler');

function fehlertext(d: any, status: number): string {
    const t = d?.detail;
    if (typeof t === 'string') return t;
    if (Array.isArray(t)) return t.map((x) => `${(x.loc ?? []).filter((l: unknown) => l !== 'body' && l !== 'query').join('.')}: ${x.msg}`).join(' / ');
    if (t && typeof t === 'object') return [t.meldung, ...(t.fehler ?? []).map(String)].filter(Boolean).join(' ');
    return d?.meldung || d?.title || `Die Schnittstelle meldet ${status}.`;
}

export type Mehr = { json?: unknown; inhalt?: BodyInit; abfrage?: [string, unknown][] };

export async function rufen(methode: string, pfad: string, { json, inhalt, abfrage }: Mehr = {}, token?: string): Promise<Response> {
    const url = new URL(pfad, location.origin);
    if (url.origin !== location.origin) throw new Fehler(0, 'Ungültiger Pfad');
    for (const [k, v] of abfrage ?? []) if (v !== '' && v !== null && v !== undefined) url.searchParams.append(k, String(v));
    const kopf: Record<string, string> = {};
    if (token) kopf.Authorization = `Bearer ${token}`;
    if (json !== undefined) kopf['Content-Type'] = 'application/json';
    try {
        return await fetch(url, {
            method: methode,
            headers: kopf,
            body: json !== undefined ? JSON.stringify(json) : inhalt,
            credentials: 'omit',
            cache: 'no-store',
            redirect: 'error',
        });
    } catch {
        throw new Fehler(0, 'Der Dienst ist nicht erreichbar. Bitte die Verbindung prüfen und erneut versuchen.');
    }
}
async function auswerten<T>(r: Response): Promise<T> {
    if (r.status === 204) return null as T;
    const d = await r.json().catch(() => null);
    if (!r.ok) throw new Fehler(r.status, fehlertext(d, r.status));
    return d as T;
}
export const holen = async <T>(pfad: string, abfrage?: Mehr['abfrage']) => auswerten<T>(await rufen('GET', pfad, { abfrage }));

// ----------------------------------------------------------------------------------------------- Sitzungen
let sitzungen: ReadonlyMap<string, Sitzung> = new Map();
const zuhoerer = new Set<() => void>();
/** Hinweis, der nach dem Ende einer Sitzung über der Anmeldung steht. */
export const hinweise = new Map<string, { art: 'success' | 'warning'; text: string }>();

function setzen(name: string, s: Sitzung | null) {
    const neu = new Map(sitzungen);
    if (s) neu.set(name, s);
    else neu.delete(name);
    sitzungen = neu;
    zuhoerer.forEach((z) => z());
}
export function useSitzungen() {
    return useSyncExternalStore(
        (z) => {
            zuhoerer.add(z);
            return () => zuhoerer.delete(z);
        },
        () => sitzungen,
    );
}

export async function anmelden(name: string, angaben: { art: string; zugang: Record<string, string>; rechte: string[] }) {
    const { token, ...zustand } = await auswerten<Zustand & { token: string }>(
        await rufen('POST', '/api/v1/sessions', { json: { connector: name, ...angaben } }),
    );
    hinweise.delete(name);
    setzen(name, { token, zustand, bis: Date.now() + zustand.spaetestens_in * 1000 });
    return zustand;
}
export function aendern(name: string, teil: Partial<Zustand>) {
    const s = sitzungen.get(name);
    if (!s) return;
    const zustand = { ...s.zustand, ...teil };
    setzen(name, { ...s, zustand, bis: teil.spaetestens_in ? Date.now() + teil.spaetestens_in * 1000 : s.bis });
}
export async function abmelden(name: string) {
    const s = sitzungen.get(name);
    if (!s) return;
    if (s.zustand.status === 'angemeldet') hinweise.set(name, { art: 'success', text: 'Abgemeldet.' });
    setzen(name, null);
    await rufen('DELETE', '/api/v1/sessions/current', {}, s.token).catch(() => undefined);
}
/** Räumt die Sitzung weg, wenn der Dienst sie nicht mehr kennt; ein 401 kann auch vom Fremdsystem stammen. */
async function nachsehen(name: string, s: Sitzung) {
    const r = await rufen('GET', '/api/v1/sessions/current', {}, s.token).catch(() => null);
    if (r?.status === 401 && sitzungen.get(name)?.token === s.token) {
        hinweise.set(name, { art: 'warning', text: 'Die Sitzung ist abgelaufen. Bitte neu anmelden.' });
        setzen(name, null);
    }
}
/** Rohe Antwort mit der Sitzung eines Systems. */
export async function rohMitSitzung(name: string, methode: string, pfad: string, mehr: Mehr = {}): Promise<Response> {
    const s = sitzungen.get(name);
    if (!s) throw new Fehler(401, 'Die Sitzung ist beendet. Bitte neu anmelden.');
    const r = await rufen(methode, pfad, mehr, s.token);
    if (r.status === 401) await nachsehen(name, s);
    return r;
}
export const mitSitzung = async <T>(name: string, methode: string, pfad: string, mehr?: Mehr) =>
    auswerten<T>(await rohMitSitzung(name, methode, pfad, mehr));

window.addEventListener('pagehide', (e) => {
    if (e.persisted) return;
    for (const s of sitzungen.values()) {
        void fetch('/api/v1/sessions/current', { method: 'DELETE', headers: { Authorization: `Bearer ${s.token}` }, keepalive: true }).catch(() => undefined);
    }
});

// ----------------------------------------------------------------------------------------------- Dateien
export function speichern(blob: Blob, name: string) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
}
export function dateiname(r: Response, vorgabe: string): string {
    const cd = r.headers.get('content-disposition') ?? '';
    const sauber = (t: string) => t.replace(/[/\\]/g, '_');
    const stern = /filename\*=UTF-8''([^;]+)/i.exec(cd);
    if (stern) {
        try {
            return sauber(decodeURIComponent(stern[1]));
        } catch {
            /* Vorgabe */
        }
    }
    return sauber(/filename="?([^";]+)"?/i.exec(cd)?.[1] ?? vorgabe);
}
export async function dateiHolen(name: string, pfad: string, abfrage: Mehr['abfrage'], vorgabe: string) {
    const r = await rohMitSitzung(name, 'GET', pfad, { abfrage });
    if (!r.ok) await auswerten(r);
    speichern(await r.blob(), dateiname(r, vorgabe));
}
