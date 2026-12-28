// Modus «Alles» der Personen: liest jede Person einzeln, zeigt sie laufend an und lässt sich abbrechen.
import { Accordion, Alert, Button, EmptyState, Progress, Switch, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@eduksx/ui';
import { Download } from '@eduksx/ui/lucide';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { mitSitzung, speichern, text, type Liste, type Zeile } from './dienst';
import { alsCsv, anzeige, NAMEN } from './dienste';

type Wert = { name: string; label: string; wert: unknown; text?: string };
type Alles = Record<string, unknown> & {
    abschnitte: Record<string, { titel: string; felder: Wert[] }>;
    ausgeblendet?: string[];
    nicht_gelesen?: string[];
    fehler?: Record<string, string>;
};
type Person = Zeile & { alles: Alles | null; fehler?: string };

/** Personen je Aufruf: klein, damit der Fortschritt sichtbar bleibt und kein Aufruf lange dauert. */
const SCHRITT = 3;
const TEILE: Record<string, string> = {
    klasse: 'Klasse', rollen: 'Rollen', bezugspersonen: 'Bezugspersonen', geschwister: 'Geschwister', kinder: 'Kinder', schullaufbahn: 'Schullaufbahn',
    arbeitsgruppen: 'Arbeitsgruppen', absenzen: 'Absenzen', app: 'Escola-App',
    erreichbarkeit: 'Erreichbarkeit', geraete: 'Angemeldete Geräte', passkeys: 'Passkeys', dokumente: 'Dokumente', zeugnisse: 'Zeugnisse',
};
const SPALTEN: Record<string, string> = {
    ...NAMEN, klasse: 'Klasse', klasse_id: 'Klassen-ID', schulhaus: 'Schulhaus', funktion: 'Funktion', sorgerecht: 'Sorgerecht',
    abholberechtigt: 'Abholberechtigt', gleiche_adresse: 'Gleiche Adresse', rollen: 'Rollen', person_id: 'Personen-ID', schuljahr_text: 'Schuljahr',
    schuljahr: 'Beginn Schuljahr', modul: 'Modul', titel: 'Titel', felder: 'Angaben', semester: 'Semester', kategorie: 'Kategorie', dauer_text: 'Dauer',
    bemerkung: 'Bemerkung', erstellt: 'Erstellt', erstellt_von: 'Erstellt von', bestaetigt_am: 'Bestätigt am', bestaetigt_von: 'Bestätigt von',
    von_eltern: 'Von Eltern', definitiv: 'Definitiv', datei: 'Datei', extension: 'Dateityp', app_aktiviert: 'Freigeschaltet',
    app_eingeloggt: 'Schon angemeldet', app_manuell: 'Von Hand freigeschaltet', app_schaltbar: 'Schaltbar', anzahl_logins: 'Anzahl Logins', letzter_login: 'Letzter Login',
    beziehung: 'Beziehung', alter: 'Alter', bezugspersonen: 'Bezugspersonen',
    abwesenheiten: 'Abwesenheiten', zeitplaene: 'Zeitpläne für Benachrichtigungen', von: 'Von', bis: 'Bis', tage: 'Tage', aktiv: 'Aktiv',
    sichtbar_mitarbeitende: 'Sichtbar für Mitarbeitende', sichtbar_schueler_eltern: 'Sichtbar für Schüler:innen und Eltern', typ: 'Typ', system: 'System',
    programm: 'Programm', version: 'Version', zuletzt_aktiv: 'Letzte Aktivität', gerade_aktiv: 'Gerade aktiv', anzahl_nutzungen: 'Anzahl Nutzungen',
    zuletzt_benutzt: 'Zuletzt benutzt',
};
/** Reiter, die Escola zeigt, die Schnittstelle aber nicht ausliest. */
const REITER: Record<string, string> = {
    classesAndGroups: 'Klassen/Gruppen', specialStudentAccess: 'Spezial-Zugriff', sync: 'Export',
};
/** Technische Angaben: nur in der JSON-Datei. */
const TECHNISCH = new Set(['aenderbar', 'zugewiesen', 'edit_id', 'beziehung_id', 'funktion_id', 'schueler_id', 'ordner_id', 'folderFileId']);

const leer = (v: unknown): boolean =>
    v === null || v === undefined || v === '' || (Array.isArray(v) && !v.length) || (typeof v === 'object' && !Object.values(v).some((x) => !leer(x)));
function lesbar(k: string, v: unknown): string {
    if (Array.isArray(v)) return v.map((x) => lesbar(k, x)).join('; ');
    if (v && typeof v === 'object')
        return Object.entries(v).filter(([n, x]) => !leer(x) && !TECHNISCH.has(n)).map(([n, x]) => `${SPALTEN[n] ?? n}: ${lesbar(n, x)}`).join(', ');
    return anzeige(k, v);
}
const feldwert = (f: Wert) => lesbar(f.name, f.text ?? f.wert);
const personName = (p: Person) => String(p.anzeige || p.id);

export function AlleDaten({ connector, abfrage }: { connector: string; abfrage: [string, unknown][] }) {
    const [personen, setPersonen] = useState<Person[]>([]);
    const [anzahl, setAnzahl] = useState<number | null>(null);
    const [stand, setStand] = useState<'laeuft' | 'fertig' | 'abgebrochen'>('laeuft');
    const [fehler, setFehler] = useState('');
    const [leereZeigen, setLeereZeigen] = useState(false);
    const halt = useRef(false);

    useEffect(() => {
        let aktiv = true;
        halt.current = false;
        void (async () => {
            try {
                for (let ab = 0; ; ab += SCHRITT) {
                    const r = await mitSitzung<Liste>(connector, 'GET', '/api/v1/services/users', { abfrage: [...abfrage, ['ab', ab], ['limit', SCHRITT]] });
                    if (!aktiv) return;
                    setAnzahl(r.anzahl);
                    setPersonen((p) => [...p, ...(r.personen as Person[])]);
                    if (!r.gekuerzt) return setStand('fertig');
                    if (halt.current) return setStand('abgebrochen');
                }
            } catch (f) {
                if (!aktiv) return;
                setFehler(text(f));
                setStand('abgebrochen');
            }
        })();
        return () => {
            aktiv = false;
        };
        // Neue Suche = neues Element (key), darum nur einmal starten
    }, []);

    const csv = () => {
        const zeilen = personen.map((p) => {
            const z: Record<string, unknown> = { id: p.id, vorname: p.vorname, nachname: p.nachname, art: p.art };
            for (const a of Object.values(p.alles?.abschnitte ?? {})) for (const f of a.felder) z[`${a.titel}: ${f.label} (${f.name})`] = feldwert(f);
            for (const [k, titel] of Object.entries(TEILE)) if (!leer(p.alles?.[k])) z[titel] = lesbar(k, p.alles![k]);
            const nicht = [p.fehler, ...Object.keys(p.alles?.fehler ?? {}).map((k) => TEILE[k] ?? k)].filter(Boolean).join(', ');
            if (nicht) z['Nicht gelesen'] = nicht;
            return z;
        });
        const spalten = [...new Set(zeilen.flatMap((z) => Object.keys(z)))];
        speichern(new Blob([`\ufeff${alsCsv(spalten, zeilen)}`], { type: 'text/csv;charset=utf-8' }), `${connector}-personen-alles.csv`);
    };
    const json = () => speichern(new Blob([JSON.stringify(personen, null, 2)], { type: 'application/json' }), `${connector}-personen-alles.json`);
    const ausgeblendet = [...new Set(personen.flatMap((p) => p.alles?.ausgeblendet ?? []))];

    if (stand === 'fertig' && !personen.length) return <EmptyState title="Keine Einträge gefunden" description="Die Suche anpassen oder leer lassen." />;
    return (
        <>
            {stand === 'laeuft' && (
                <div className="flex flex-wrap items-end gap-4">
                    <Progress
                        className="min-w-60 flex-1"
                        label={anzahl === null ? 'Die Liste wird gelesen' : `${personen.length} von ${anzahl} Personen gelesen`}
                        value={anzahl === null ? null : personen.length}
                        max={anzahl ?? undefined}
                        hint="Jede Person wird einzeln gelesen. Die Suche grenzt die Liste ein."
                    />
                    <Button variant="outline" size="sm" onClick={() => (halt.current = true)}>
                        Abbrechen
                    </Button>
                </div>
            )}
            {fehler && (
                <Alert variant="destructive" announce>
                    {fehler}
                </Alert>
            )}
            {ausgeblendet.length > 0 && (
                <Alert>Ausgeblendet, weil das Recht in dieser Sitzung fehlt: {ausgeblendet.join(', ')}. Dafür neu anmelden und «Schützenswertes» bzw. «Dokumente» wählen.</Alert>
            )}
            {personen.length > 0 && (
                <>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <p role="status" className="text-sm text-muted-foreground">
                            {stand === 'laeuft' ? '' : stand === 'fertig' ? `${personen.length} ${personen.length === 1 ? 'Person' : 'Personen'}` : `Abgebrochen: ${personen.length} von ${anzahl} Personen gelesen`}
                        </p>
                        <div className="flex flex-wrap items-center gap-2">
                            <Switch checked={leereZeigen} onCheckedChange={setLeereZeigen} label="Leere Felder zeigen" />
                            <Button variant="outline" size="sm" icon={<Download />} disabled={stand === 'laeuft'} onClick={csv}>
                                Als CSV speichern
                            </Button>
                            <Button variant="outline" size="sm" icon={<Download />} disabled={stand === 'laeuft'} onClick={json}>
                                Als JSON speichern
                            </Button>
                        </div>
                    </div>
                    <Accordion
                        multiple
                        level={2}
                        items={personen.map((p) => ({
                            id: String(p.id),
                            title: [personName(p), p.gruppe, `ID ${p.id}`].filter(Boolean).join(' · '),
                            content: <PersonAlles p={p} leereZeigen={leereZeigen} />,
                        }))}
                    />
                </>
            )}
        </>
    );
}

function PersonAlles({ p, leereZeigen }: { p: Person; leereZeigen: boolean }) {
    if (!p.alles) return <Alert variant="destructive">{p.fehler}</Alert>;
    const a = p.alles;
    const fehlt = Object.keys(a.fehler ?? {}).map((k) => TEILE[k] ?? k);
    return (
        <div className="grid gap-6">
            {fehlt.length > 0 && <Alert variant="warning">Escola hat nicht geliefert: {fehlt.join(', ')}.</Alert>}
            {Object.entries(a.abschnitte).map(([id, x]) => {
                const felder = x.felder.filter((f) => leereZeigen || !leer(f.text ?? f.wert));
                return (
                    felder.length > 0 && (
                        <Teil key={id} titel={x.titel}>
                            <Angaben werte={felder.map((f) => [f.name, f.label || f.name, feldwert(f)])} />
                        </Teil>
                    )
                );
            })}
            {Object.entries(TEILE).map(([k, titel]) => {
                const v = a[k];
                if (leer(v)) return leereZeigen && k in a && !(a.fehler && k in a.fehler) ? <Teil key={k} titel={titel}>Keine Einträge</Teil> : null;
                return (
                    <Teil key={k} titel={titel}>
                        {Array.isArray(v) ? (
                            <Eintraege titel={titel} zeilen={v as Zeile[]} />
                        ) : (
                            <Angaben werte={Object.entries(v as object).filter(([n, w]) => n !== 'person_id' && (leereZeigen || !leer(w))).map(([n, w]) => [n, SPALTEN[n] ?? n, lesbar(n, w)])} />
                        )}
                    </Teil>
                );
            })}
            {!!a.nicht_gelesen?.length && (
                <p className="text-sm text-muted-foreground">Nur in Escola sichtbar, hier nicht ausgelesen: {a.nicht_gelesen.map((r) => REITER[r] ?? r).join(', ')}.</p>
            )}
        </div>
    );
}

const Teil = ({ titel, children }: { titel: string; children: ReactNode }) => (
    <section className="grid gap-2">
        <h3 className="text-sm font-semibold text-foreground">{titel}</h3>
        {children}
    </section>
);

const Angaben = ({ werte }: { werte: [string, string, string][] }) => (
    <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2 xl:grid-cols-3">
        {werte.map(([k, label, wert]) => (
            <div key={k} className="min-w-0">
                <dt className="text-muted-foreground">{label}</dt>
                <dd className="text-foreground break-words whitespace-pre-line">{wert || '–'}</dd>
            </div>
        ))}
    </dl>
);

function Eintraege({ titel, zeilen }: { titel: string; zeilen: Zeile[] }) {
    const spalten = [...new Set(zeilen.flatMap((z) => Object.keys(z)))].filter((k) => !TECHNISCH.has(k) && zeilen.some((z) => !leer(z[k])));
    return (
        <Table scrollLabel={titel}>
            <TableHeader>
                <TableRow>
                    {spalten.map((k) => (
                        <TableHead key={k}>{SPALTEN[k] ?? k}</TableHead>
                    ))}
                </TableRow>
            </TableHeader>
            <TableBody>
                {zeilen.map((z, i) => (
                    <TableRow key={i}>
                        {spalten.map((k) => (
                            <TableCell key={k}>{lesbar(k, z[k])}</TableCell>
                        ))}
                    </TableRow>
                ))}
            </TableBody>
        </Table>
    );
}
