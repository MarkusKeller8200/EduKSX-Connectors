// Name eines Logins im Passwortmanager. Alle Systeme laufen unter derselben Adresse; ohne System im Namen überschreibt der
// Browser zum Beispiel das Passwort von Escola mit dem von CMI, wenn beide denselben Benutzernamen haben. Im Namen stehen
// auch die übrigen Pflichtangaben (Adresse, Mandant …), damit ein Eintrag das ganze Formular füllt. Nie Geheimes.
import type { Anmeldeweg, Feld } from './dienst';

/** Name des Felds, in das der Passwortmanager schreibt; gehört nicht zum Zugang. */
export const KENNUNG = 'username';
const TRENNER = ' | ';

/** Benutzername oder Client-ID; ohne Konto (nur Token) nichts. */
export const konto = (w: Anmeldeweg) => w.felder.find((f) => f.name === 'benutzer') ?? w.felder.find((f) => f.name === 'client_id');
/** Das eine Feld, dessen Inhalt der Passwortmanager speichert; Deepsign hat zwei geheime, dort ist es das Passwort. */
export const geheim = (w: Anmeldeweg) => w.felder.find((f) => f.name === 'passwort') ?? w.felder.find((f) => f.typ === 'password');

function teile(w: Anmeldeweg): Feld[] {
    const k = konto(w);
    const rest = w.felder.filter((f) => f.pflicht && f.typ !== 'password' && f !== k);
    return k ? [k, ...rest] : rest;
}
const kurz = (f: Feld, wert: string) => (f.typ === 'url' ? wert.replace(/^https:\/\//i, '').replace(/\/+$/, '') : wert);

/** «escola.web: name | www.schule.example». Solange Angaben fehlen nur der Anfang: Damit zeigt der Browser die Einträge dieses Systems. */
export function kennung(system: string, w: Anmeldeweg, wert: (name: string) => string): string {
    const kopf = `${system}.${w.id}:`;
    const werte = teile(w).map((f) => kurz(f, wert(f.name)));
    if (werte.length === 0) return `${kopf} ${geheim(w)?.label ?? ''}`.trim();
    return werte.every(Boolean) ? `${kopf} ${werte.join(TRENNER)}` : kopf;
}

export type Gelesen = { art: 'eigen' | 'einfach'; werte: Record<string, string> } | { art: 'fremd'; system: string };

/** Liest einen eingefüllten Eintrag: von hier, von einem anderen System oder ein gewöhnlicher Benutzername. */
export function lesen(system: string, w: Anmeldeweg, text: string): Gelesen {
    const m = /^([a-z0-9]+)\.([a-z0-9_]+):\s*(.*)$/.exec(text.trim());
    if (!m) {
        const k = konto(w);
        return { art: 'einfach', werte: k && text.trim() ? { [k.name]: text.trim() } : {} };
    }
    if (m[1] !== system || m[2] !== w.id) return { art: 'fremd', system: m[1] };
    const werte = m[3].split(TRENNER);
    const felder = teile(w);
    return { art: 'eigen', werte: werte.length === felder.length ? Object.fromEntries(felder.map((f, i) => [f.name, werte[i]])) : {} };
}
