// Basisdienste: welche Felder jede Aufgabe braucht und wie Werte angezeigt werden.
import type { Dienst, Feld } from './dienst';

const q: Feld = { name: 'q', label: 'Suche' };
const organisation: Feld = { name: 'organisation', label: 'Organisations-ID', pflicht: true };
const person = (d: Dienst): Feld[] => (d.person ? [{ name: 'person', label: d.person, pflicht: true }] : []);

function personFelder(c: string): Feld[] {
    const f = (name: string, label: string, mehr: Partial<Feld> = {}): Feld => ({ name, label, pflicht: true, ...mehr });
    const art = f('art', 'Art', { auswahl: [{ wert: 'schueler', label: 'Schüler:in' }, { wert: 'person', label: 'Mitarbeitende oder andere Person' }] });
    const eigene: Record<string, Feld[]> = {
        escola: [
            art,
            f('geschlecht', 'Geschlecht', { auswahl: [{ wert: 'w', label: 'weiblich' }, { wert: 'm', label: 'männlich' }, { wert: 'd', label: 'divers' }] }),
            f('schulhaus', 'Schulhaus'),
            f('klasse_id', 'Klassen-ID', { pflicht: false, typ: 'number', hilfe: 'nur Schüler:innen; leer = ohne Klasse' }),
            f('rolle', 'Rolle', { pflicht: false, hilfe: 'Pflicht ausser bei Schüler:innen', beispiel: 'lehrperson' }),
        ],
        cmi: [f('fremdkey', 'Fremdschlüssel', { hilfe: 'ID im Quellsystem' }), f('email', 'E-Mail', { pflicht: false })],
        entra: [
            f('email', 'Anmeldename (E-Mail)'),
            f('startpasswort', 'Startpasswort', { typ: 'password', pflicht: false, hilfe: 'leer = wird erzeugt und einmal angezeigt' }),
        ],
        clicktime: [f('nummer', 'Personalnummer', { typ: 'number' }), f('email', 'E-Mail'), f('abteilung', 'Nummer der Abteilung')],
        lmvz: [organisation, f('email', 'E-Mail'), art],
    };
    return [f('vorname', 'Vorname'), f('nachname', 'Nachname'), ...(eigene[c] ?? [])];
}

function ablageFelder(c: string, d: Dienst): Feld[] {
    const ordner: Feld[] =
        c === 'deepsign'
            ? []
            : c === 'confluence'
              ? [{ name: 'ordner', label: 'Seiten-ID', pflicht: true, hilfe: 'aus der Ansicht «Dokumente»' }]
              : [{ name: 'ordner', label: 'Ordner', hilfe: c === 'cmi' ? 'Pfad oder GUID' : 'leer = oberster Ordner' }];
    return [
        ...person(d),
        { name: 'datei', label: 'Datei', typ: 'file', pflicht: true },
        ...ordner,
        ...(c === 'escola' || c === 'confluence' ? [] : [{ name: 'titel', label: 'Titel' }]),
    ];
}
const ORDNER: Record<string, Feld> = {
    escola: { name: 'ordner', label: 'Ordner', hilfe: 'leer = oberster Ordner' },
    epost: { name: 'ordner', label: 'Ordner', hilfe: 'leer = oberster Ordner' },
    confluence: { name: 'ordner', label: 'Seiten-ID', hilfe: 'leer = alle Bereiche' },
    cmi: { name: 'ordner', label: 'Dossier', hilfe: 'nur bei Kontakten mit mehreren Dossiers' },
};

type Ansicht = { liste?: string; schreiben?: string; felder: (c: string, d: Dienst) => Feld[] };
export const ANSICHTEN: Record<string, Ansicht> = {
    'users.list': {
        liste: 'personen',
        felder: (c, d) => [
            ...(c === 'lmvz' ? [organisation] : []),
            c === 'cmi' ? { name: 'q', label: 'Nachname', pflicht: true, hilfe: 'Nachname, Nachname Vorname oder E-Mail' } : q,
            ...(c === 'escola'
                ? [{ name: 'art', label: 'Art', auswahl: [{ wert: '', label: 'Alle' }, { wert: 'schueler', label: 'Schüler:innen' }, { wert: 'mitarbeitende', label: 'Lehrpersonen' }] }]
                : []),
            ...(d.umfang?.includes('alles')
                ? [{ name: 'umfang', label: 'Umfang', auswahl: [{ wert: '', label: 'Einfache Liste' }, { wert: 'alles', label: 'Alles (sämtliche Daten je Person)' }] }]
                : []),
        ],
    },
    'users.create': { schreiben: 'Anlegen', felder: personFelder },
    'groups.list': { liste: 'gruppen', felder: (c) => (c === 'lmvz' ? [organisation, q] : [q]) },
    'documents.list': { liste: 'dokumente', felder: (c, d) => [...person(d), ...(ORDNER[c] ? [ORDNER[c]] : [])] },
    'documents.upload': { schreiben: 'Hochladen', felder: ablageFelder },
    'devices.list': { liste: 'geraete', felder: () => [q] },
    'connections.list': {
        liste: 'verbindungen',
        felder: () => [
            { name: 'von', label: 'Von', pflicht: true, beispiel: 'Bülach' },
            { name: 'nach', label: 'Nach', pflicht: true, beispiel: 'Zürich HB' },
            { name: 'datum', label: 'Datum', typ: 'date' },
            { name: 'zeit', label: 'Zeit', typ: 'time' },
        ],
    },
    'holidays.list': {
        liste: 'termine',
        felder: () => [
            { name: 'kanton', label: 'Kanton', pflicht: true, vorgabe: 'ZH' },
            { name: 'jahr', label: 'Jahr', typ: 'number', pflicht: true, vorgabe: String(new Date().getFullYear()) },
        ],
    },
    'addresses.list': { liste: 'adressen', felder: () => [{ ...q, pflicht: true, label: 'Adresse oder Ort' }] },
    'terms.list': { liste: 'begriffe', felder: () => [{ ...q, label: 'Begriff' }] },
};

/** Kurze Beschreibung für Start, Sitemap und Seitenkopf; die ausführliche steht in der Schnittstelle. */
export const KURZ: Record<string, string> = {
    escola: 'Schüler:innen, Personen, Klassen, Stundenplan und Zeugnisse',
    cmi: 'Kontakte, Dossiers, Klassen und Dokumente',
    slplaner: 'Pensen, Einheiten und Personaldossiers, nur lesend',
    lmvz: 'Lizenzen, Benutzer und Gruppen von LMVZ Digital, Artikel im Webshop',
    clicktime: 'Zeiterfassung mit Buchungen, Salden, Spesen und Genehmigungen',
    entra: 'Konten, Gruppen und Mitglieder bei Microsoft',
    ida: 'Personen, Geräte und Lizenzen',
    confluence: 'Bereiche, Seiten und Anhänge des Wikis',
    deepsign: 'PDF hochladen, unterschreiben lassen und wieder abholen',
    epost: 'Briefkasten, Briefversand und Versandstatus',
    jamf: 'iPads und Macs der Schule',
    inventory360: 'Hardware, Software, Verträge und Standorte',
    sbb: 'Verbindungen, Haltestellen und Abfahrten im öffentlichen Verkehr',
    schulferien: 'Schulferien und Feiertage je Kanton',
    geoadmin: 'Adressen, Orte und Gemeinden aus den Geodaten des Bundes',
    glossary: 'Begriffe und Abkürzungen der Bildung',
};

export const NAMEN: Record<string, string> = {
    id: 'ID', vorname: 'Vorname', nachname: 'Nachname', anzeige: 'Anzeigename', email: 'E-Mail', gruppe: 'Gruppe', art: 'Art', aktiv: 'Aktiv',
    name: 'Name', ort: 'Ort', ordner: 'Ordner', datum: 'Datum', status: 'Status', seriennummer: 'Seriennummer', modell: 'Modell',
    inventarnummer: 'Inventarnummer', zuletzt: 'Zuletzt gesehen', von: 'Von', ab: 'Ab', gleis: 'Gleis', nach: 'Nach', an: 'An', dauer: 'Dauer',
    umsteigen: 'Umsteigen', linien: 'Linien', bis: 'Bis', breite: 'Breite', laenge: 'Länge', abkuerzung: 'Abkürzung', beschreibung: 'Beschreibung',
};
const ARTEN: Record<string, string> = { schueler: 'Schüler:in', mitarbeitende: 'Mitarbeitende', person: 'Person', address: 'Adresse', zipcode: 'Ort', gg25: 'Gemeinde' };

export function anzeige(k: string, v: unknown): string {
    if (v === null || v === undefined || v === '') return '';
    if (typeof v === 'boolean') return v ? 'Ja' : 'Nein';
    if (Array.isArray(v)) return v.join(', ');
    const t = String(v);
    if (k === 'art' && ARTEN[t]) return ARTEN[t];
    if (/^\d{4}-\d{2}-\d{2}T/.test(t)) {
        return new Date(t.replace(/([+-]\d{2})(\d{2})$/, '$1:$2')).toLocaleString('de-CH', { dateStyle: 'short', timeStyle: 'short' });
    }
    if (/^\d{4}-\d{2}-\d{2}$/.test(t)) return t.split('-').reverse().join('.');
    const dauer = k === 'dauer' && /^(\d+)d(\d+):(\d+):/.exec(t);
    return dauer ? `${Number(dauer[1]) * 24 + Number(dauer[2])} h ${dauer[3]} min` : t;
}

/** CSV für Excel; Zellen, die Excel als Formel lesen würde, erhalten ein Hochkomma. */
export function alsCsv(spalten: string[], zeilen: Record<string, unknown>[]): string {
    const zelle = (t: string) => `"${(/^[=+\-@\t]/.test(t) ? `'${t}` : t).replaceAll('"', '""')}"`;
    return [spalten.map((k) => zelle(NAMEN[k] ?? k)), ...zeilen.map((z) => spalten.map((k) => zelle(anzeige(k, z[k]))))].map((x) => x.join(';')).join('\r\n');
}
