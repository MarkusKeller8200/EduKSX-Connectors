import { Alert, Badge, Button, Checkbox, cn, CodeBlock, SearchField, Spinner } from '@eduksx/ui';
import { useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { aendern, dateiname, Fehler, holen, mitSitzung, rohMitSitzung, speichern, text, type Connector, type Feld, type Mehr, type Sitzung, type Zustand } from './dienst';
import { angekreuzt, Eingabe, feldDateien, feldWert, Hinweis, RechtFehlt, useArbeit, type Meldung } from './felder';

type Parameter = { name: string; in?: string; required?: boolean; help?: string; example?: string; default?: unknown; choices?: unknown[] };
type Inhalt = { art: string; felder: { name: string; pflicht?: boolean }[] };
type Endpunkt = {
    method: string;
    path: string;
    label: string;
    group?: string;
    effect?: string;
    status?: string;
    note?: string;
    params?: Parameter[];
    form?: { name: string; type?: string; required?: boolean; help?: string }[];
    body?: unknown;
};
type Aufruf = {
    methode: string;
    pfad: string;
    aufruf: string;
    titel?: string;
    rechte: string[];
    inhalt: string;
    felder: { name: string; pflicht?: boolean }[];
    parameter: { name: string; pflicht?: boolean }[];
};
/** Angaben, die nur für offizielle Aufrufe gelten. */
type Offiziell = { probelauf: boolean; inhalt: Inhalt | null; fehlt: string[] };

const ohneMarken = (t: string) => t.replaceAll('`', '').replaceAll('**', '');
const zahl = (n: number) => n.toLocaleString('de-CH');

function Erweitern({ c, children }: { c: Connector; children: ReactNode }) {
    const { laeuft, meldung, starten } = useArbeit();
    return (
        <div className="grid justify-items-start gap-4">
            <p className="max-w-prose">{children}</p>
            <Hinweis meldung={meldung} />
            <Button
                loading={Boolean(laeuft)}
                onClick={() =>
                    void starten('modus', async () => aendern(c.name, await mitSitzung<Partial<Zustand>>(c.name, 'PATCH', '/api/v1/sessions/current', { json: { modus: 'erweitert' } })))
                }
            >
                Erweiterten Modus einschalten
            </Button>
        </div>
    );
}

/** Links Suche und Trefferliste, rechts der gewählte Aufruf; auf schmalen Bildschirmen untereinander. */
function Auswahl({ label, suche, onSuche, children, detail, gewaehlt }: { label: string; suche: string; onSuche: (t: string) => void; children: ReactNode; detail: ReactNode; gewaehlt?: string }) {
    const rechts = useRef<HTMLDivElement>(null);
    useEffect(() => {
        if (gewaehlt && !matchMedia('(min-width: 64rem)').matches) rechts.current?.scrollIntoView({ block: 'start' });
    }, [gewaehlt]);
    return (
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(16rem,22rem)_minmax(0,1fr)]">
            <div className="grid gap-3">
                <SearchField aria-label={label} placeholder={label} value={suche} onValueChange={onSuche} />
                <div className="max-h-96 overflow-y-auto rounded-md border border-border p-2 lg:max-h-[70dvh]" role="region" aria-label="Endpunkte" tabIndex={0}>
                    {children}
                </div>
            </div>
            <div ref={rechts} className="min-w-0 scroll-mt-16">
                {detail ?? <p className="text-muted-foreground">Zuerst einen Endpunkt aus der Liste wählen.</p>}
            </div>
        </div>
    );
}
function Treffer({ methode, titel, pfad, aktiv, onClick }: { methode: string; titel: string; pfad?: string; aktiv: boolean; onClick: () => void }) {
    return (
        <li>
            <button
                type="button"
                aria-current={aktiv || undefined}
                onClick={onClick}
                className={cn('grid w-full grid-cols-[4rem_minmax(0,1fr)] items-start gap-2 rounded-md px-2 py-1.5 text-left text-sm hover:bg-accent', aktiv && 'bg-accent font-medium')}
            >
                <Badge variant="outline" className="justify-self-start font-mono">
                    {methode}
                </Badge>
                <span className="min-w-0 break-words">
                    {titel}
                    {pfad && <span className="block font-mono text-xs break-all text-muted-foreground">{pfad}</span>}
                </span>
            </button>
        </li>
    );
}
const Leer = () => <p className="p-2 text-sm text-muted-foreground">Kein Endpunkt passt zur Suche.</p>;

const verzeichnis = new Map<string, Endpunkt[]>();

export function Endpunkte({ c, s }: { c: Connector; s: Sitzung }) {
    const erweitert = s.zustand.modus === 'erweitert';
    const [alle, setAlle] = useState(() => verzeichnis.get(c.name));
    const [fehler, setFehler] = useState('');
    const [suche, setSuche] = useState('');
    const [aktiv, setAktiv] = useState<Endpunkt>();
    useEffect(() => {
        if (!erweitert || alle) return;
        holen<{ endpunkte: Endpunkt[] }>(`/api/v1/connectors/${c.name}/endpoints`)
            .then((d) => {
                const liste = d.endpunkte.filter((e) => !e.path.includes('/api/v1/original'));
                verzeichnis.set(c.name, liste);
                setAlle(liste);
            })
            .catch((f) => setFehler(text(f)));
    }, [erweitert, alle, c.name]);
    const gruppen = useMemo(() => {
        const worte = suche.toLowerCase().split(/\s+/).filter(Boolean);
        const aus = new Map<string, Endpunkt[]>();
        for (const e of alle ?? []) {
            const t = `${e.method} ${e.path} ${e.label} ${e.group ?? ''}`.toLowerCase();
            if (!worte.every((w) => t.includes(w))) continue;
            const g = e.group || 'Weitere';
            aus.set(g, [...(aus.get(g) ?? []), e]);
        }
        return [...aus];
    }, [alle, suche]);
    if (!erweitert) return <Erweitern c={c}>Im erweiterten Modus steht jeder Endpunkt von {c.titel} zur Verfügung. Es gelten dieselben Rechte wie bei der Anmeldung.</Erweitern>;
    if (fehler) return <Alert variant="destructive">{fehler}</Alert>;
    if (!alle) return <Spinner showLabel label="Wird geladen …" />;
    const schluessel = aktiv && `${aktiv.method} ${aktiv.path}`;
    return (
        <Auswahl label={`Suche in ${alle.length} Endpunkten`} suche={suche} onSuche={setSuche} gewaehlt={schluessel} detail={aktiv && <Formular key={schluessel} c={c} e={aktiv} />}>
            {gruppen.length === 0 && <Leer />}
            {gruppen.map(([g, liste]) => (
                <section key={g} className="mb-3 last:mb-0">
                    <h2 className="px-2 py-1 text-xs font-medium text-muted-foreground">{g}</h2>
                    <ul>
                        {liste.map((e) => (
                            <Treffer key={`${e.method} ${e.path}`} methode={e.method} titel={ohneMarken(e.label)} aktiv={e === aktiv} onClick={() => setAktiv(e)} />
                        ))}
                    </ul>
                </section>
            ))}
        </Auswahl>
    );
}

type Seite = { gesamt: number; treffer: number; aufrufe: Aufruf[] };

/** Jeder offizielle Aufruf des Herstellers unter seinem Originalpfad; gesucht wird im Dienst, weil die Listen gross sind. */
export function OffizielleApi({ c, s }: { c: Connector; s: Sitzung }) {
    const erweitert = s.zustand.modus === 'erweitert';
    const [suche, setSuche] = useState('');
    const [seite, setSeite] = useState<Seite>();
    const [fehler, setFehler] = useState('');
    const [aktiv, setAktiv] = useState<Aufruf>();
    const lauf = useRef(0);
    const laden = async (bisher: Aufruf[]) => {
        const nr = lauf.current;
        try {
            const d = await holen<Seite>(`/api/v1/connectors/${c.name}/original`, [['suche', suche.trim()], ['ab', bisher.length], ['anzahl', 60]]);
            if (nr !== lauf.current) return;
            setSeite({ ...d, aufrufe: [...bisher, ...d.aufrufe] });
            setFehler('');
        } catch (f) {
            if (nr === lauf.current) setFehler(text(f));
        }
    };
    useEffect(() => {
        if (!erweitert) return;
        lauf.current += 1;
        const warte = setTimeout(() => void laden([]), suche ? 250 : 0);
        return () => clearTimeout(warte);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [erweitert, suche, c.name]);
    if (!erweitert) return <Erweitern c={c}>Im erweiterten Modus steht jeder offizielle Aufruf von {c.titel} zur Verfügung. Es gelten dieselben Rechte wie bei der Anmeldung.</Erweitern>;
    if (!seite) return fehler ? <Alert variant="destructive">{fehler}</Alert> : <Spinner showLabel label="Wird geladen …" />;
    const rest = seite.treffer - seite.aufrufe.length;
    return (
        <Auswahl
            label={`Suche in ${zahl(seite.gesamt)} offiziellen Aufrufen`}
            suche={suche}
            onSuche={setSuche}
            gewaehlt={aktiv?.aufruf && `${aktiv.methode} ${aktiv.aufruf}`}
            detail={aktiv && <Offizieller key={`${aktiv.methode} ${aktiv.aufruf}`} c={c} s={s} a={aktiv} />}
        >
            {fehler && <Alert variant="destructive">{fehler}</Alert>}
            {seite.aufrufe.length === 0 ? (
                <Leer />
            ) : (
                <>
                    <h2 className="px-2 py-1 text-xs font-medium text-muted-foreground">{zahl(seite.treffer)} Treffer</h2>
                    <ul>
                        {seite.aufrufe.map((a) => (
                            <Treffer key={`${a.methode} ${a.aufruf}`} methode={a.methode} titel={a.titel || a.pfad} pfad={a.pfad} aktiv={a === aktiv} onClick={() => setAktiv(a)} />
                        ))}
                    </ul>
                    {rest > 0 && (
                        <Button variant="ghost" size="sm" className="mt-1 w-full" onClick={() => void laden(seite.aufrufe)}>
                            Weitere anzeigen (noch {zahl(rest)})
                        </Button>
                    )}
                </>
            )}
        </Auswahl>
    );
}
function Offizieller({ c, s, a }: { c: Connector; s: Sitzung; a: Aufruf }) {
    if (a.rechte.includes('gesperrt')) {
        return (
            <div className="grid gap-4">
                <Titel titel="Gesperrter Aufruf" pfad={`${a.methode} ${a.pfad}`} />
                <Alert>{a.titel}</Alert>
            </div>
        );
    }
    const schreibt = a.rechte.some((r) => ['schreiben', 'loeschen', 'versand'].includes(r));
    const hatInhalt = a.methode !== 'GET' && (a.methode !== 'DELETE' || a.felder.length > 0 || a.inhalt !== 'json');
    return (
        <Formular
            c={c}
            e={{
                method: a.methode,
                path: a.aufruf,
                label: a.titel || a.pfad,
                effect: schreibt ? 'write' : 'read',
                params: a.parameter.map((p) => ({ name: p.name, in: 'query', required: p.pflicht })),
            }}
            offiziell={{
                probelauf: schreibt,
                inhalt: hatInhalt ? { art: a.inhalt, felder: a.felder } : null,
                fehlt: a.rechte.filter((r) => r !== 'lesen' && !s.zustand.rechte.includes(r)),
            }}
        />
    );
}

const Titel = ({ titel, pfad }: { titel: string; pfad: string }) => (
    <div>
        <h2 className="typo-h3">{titel}</h2>
        <p className="font-mono text-sm break-all text-muted-foreground">{pfad}</p>
    </div>
);

const INHALTE: Record<string, [string, string]> = {
    json: ['JSON', 'application/json'],
    xml: ['XML', 'application/xml'],
    formular: ['Formular (name=wert, eine Angabe pro Zeile)', 'application/x-www-form-urlencoded'],
    datei: ['Datei', ''],
};
/** Felder für den Inhalt; die Beschreibungen der Hersteller nennen die Art nicht immer richtig, darum wählbar. */
function InhaltsFelder({ i }: { i: Inhalt }) {
    const [art, setArt] = useState(i.art);
    const pflicht = i.felder.filter((f) => f.pflicht).map((f) => f.name);
    const namen = i.felder.map((f) => f.name + (f.pflicht ? '*' : '')).join(', ');
    const vorlage: Record<string, string> = {
        json: pflicht.length ? JSON.stringify(Object.fromEntries(pflicht.map((n) => [n, ''])), null, 2) : '',
        formular: pflicht.map((n) => `${n}=`).join('\n'),
    };
    return (
        <>
            <Eingabe
                feld={{ name: 'inhalt-art', label: 'Art des Inhalts', vorgabe: i.art, auswahl: Object.entries(INHALTE).map(([wert, [label]]) => ({ wert, label })) }}
                onChange={setArt}
            />
            {art === 'datei' ? (
                <>
                    <Eingabe feld={{ name: 'inhalt-datei', label: 'Datei', typ: 'file' }} />
                    <Eingabe
                        feld={{ name: 'inhalt-teil', label: 'Name des Formularteils', vorgabe: i.felder.find((f) => /file/i.test(f.name))?.name, hilfe: 'leer = Datei ohne Formular senden' }}
                    />
                </>
            ) : (
                <Eingabe feld={{ name: 'inhalt', label: 'Inhalt', typ: 'textarea', vorgabe: vorlage[i.art], hilfe: namen && `Felder (* Pflicht): ${namen}` }} />
            )}
        </>
    );
}
function alsJson(t: string): unknown {
    try {
        return JSON.parse(t);
    } catch {
        throw new Fehler(0, 'Der Inhalt ist kein gültiges JSON.');
    }
}
function inhaltLesen(f: HTMLFormElement): Mehr {
    const art = feldWert(f, 'inhalt-art');
    if (art === 'datei') {
        const [d] = feldDateien(f, 'inhalt-datei');
        const teil = feldWert(f, 'inhalt-teil');
        if (!d || !teil) return d ? { inhalt: d } : {};
        const daten = new FormData();
        daten.append(teil, d);
        return { inhalt: daten };
    }
    const t = feldWert(f, 'inhalt');
    if (!t) return {};
    if (art === 'json') return { json: alsJson(t) };
    if (art === 'formular') {
        const paare = t.split('\n').filter((z) => z.trim()).map((z) => {
            const n = z.indexOf('=');
            return n < 0 ? [z.trim(), ''] : [z.slice(0, n).trim(), z.slice(n + 1).trim()];
        });
        return { inhalt: new URLSearchParams(paare) };
    }
    return { inhalt: new Blob([t], { type: INHALTE[art][1] }) };
}
function werteliste(p: Parameter): Feld['auswahl'] {
    const w = p.choices ?? (typeof p.default === 'boolean' || p.default === 'true' || p.default === 'false' ? ['true', 'false'] : null);
    return w ? [...(p.required || p.default !== undefined ? [] : [{ wert: '', label: '–' }]), ...w.map((x) => ({ wert: String(x), label: String(x) }))] : undefined;
}

function Formular({ c, e, offiziell }: { c: Connector; e: Endpunkt; offiziell?: Offiziell }) {
    const { laeuft, meldung, starten } = useArbeit();
    const [antwort, setAntwort] = useState<Antwort | null>(null);
    const inPfad = [...e.path.matchAll(/\{([^}]+)\}/g)].map((m) => m[1]);
    const params: Parameter[] = [
        ...inPfad.filter((n) => !e.params?.some((p) => p.name === n)).map((name) => ({ name, in: 'path', required: true })),
        ...(e.params ?? []).filter((p) => p.in !== 'header'),
    ];
    const mitBody = !offiziell && e.body !== undefined;
    const mitDatei = !offiziell && !mitBody && !e.form && ['POST', 'PUT', 'PATCH'].includes(e.method);

    const senden = async (f: HTMLFormElement) => {
        setAntwort(null);
        let pfad = e.path;
        const abfrage: [string, unknown][] = [];
        for (const p of params) {
            const w = feldWert(f, `p:${p.name}`);
            if (inPfad.includes(p.name)) pfad = pfad.replace(`{${p.name}}`, encodeURIComponent(w));
            else if (w !== '') abfrage.push([p.name, w]);
        }
        let mehr: Mehr = {};
        if (offiziell) {
            abfrage.push(...new URLSearchParams(feldWert(f, 'weitere').replace(/^\?/, '')));
            if (offiziell.probelauf) abfrage.push(['probelauf', angekreuzt(f, 'probelauf')]);
            if (offiziell.inhalt) mehr = inhaltLesen(f);
        } else if (e.form) {
            const daten = new FormData();
            for (const t of e.form) {
                if (t.type === 'file') for (const d of feldDateien(f, `t:${t.name}`)) daten.append(t.name, d);
                else if (feldWert(f, `t:${t.name}`)) daten.append(t.name, feldWert(f, `t:${t.name}`));
            }
            mehr = { inhalt: daten };
        } else if (mitBody && feldWert(f, 'body')) mehr = { json: alsJson(feldWert(f, 'body')) };
        else if (mitDatei && feldDateien(f, 'roh')[0]) mehr = { inhalt: feldDateien(f, 'roh')[0] };
        const start = performance.now();
        const r = await rohMitSitzung(c.name, e.method, pfad, { ...mehr, abfrage });
        setAntwort(await antwortLesen(r, Math.round(performance.now() - start)));
    };
    return (
        <div className="grid gap-4">
            <Titel titel={ohneMarken(e.label)} pfad={`${e.method} ${e.path}`} />
            {e.note && <p className="max-w-prose">{ohneMarken(e.note)}</p>}
            {offiziell && offiziell.fehlt.length > 0 && <RechtFehlt name={c.name} rechte={offiziell.fehlt} />}
            {e.status === 'planned' && <Alert variant="warning">Das System bietet diesen Endpunkt noch nicht an oder er ist nicht geprüft.</Alert>}
            {e.method !== 'GET' && e.effect !== 'read' && <Alert variant="warning">Dieser Aufruf ändert Daten im System.</Alert>}
            <form
                className="grid gap-4"
                onSubmit={(ev: FormEvent<HTMLFormElement>) => {
                    ev.preventDefault();
                    const f = ev.currentTarget;
                    void starten('senden', () => senden(f));
                }}
            >
                <div className="grid gap-4 sm:grid-cols-2">
                    {params.map((p) => (
                        <Eingabe
                            key={p.name}
                            feld={{
                                name: `p:${p.name}`,
                                label: p.name,
                                pflicht: p.required,
                                hilfe: p.help,
                                beispiel: p.example,
                                vorgabe: p.default === undefined || p.default === null ? undefined : String(p.default),
                                auswahl: werteliste(p),
                            }}
                        />
                    ))}
                    {offiziell && <Eingabe feld={{ name: 'weitere', label: 'Weitere Parameter', hilfe: 'wie in der Adresse: name=wert&name=wert' }} />}
                    {offiziell?.inhalt && <InhaltsFelder i={offiziell.inhalt} />}
                    {!offiziell &&
                        e.form?.map((t) => <Eingabe key={t.name} feld={{ name: `t:${t.name}`, label: t.name, typ: t.type === 'file' ? 'file' : 'text', pflicht: t.required, hilfe: t.help }} />)}
                    {mitBody && <Eingabe feld={{ name: 'body', label: 'Inhalt (JSON)', typ: 'textarea', vorgabe: JSON.stringify(e.body, null, 2) }} />}
                    {mitDatei && <Eingabe feld={{ name: 'roh', label: 'Datei als Inhalt', typ: 'file' }} />}
                </div>
                {offiziell?.probelauf && <Checkbox name="probelauf" label="Probelauf" hint="Zeigt nur, was geschehen würde." defaultChecked />}
                <div>
                    <Button type="submit" loading={Boolean(laeuft)}>
                        Senden
                    </Button>
                </div>
            </form>
            <Hinweis meldung={meldung} />
            {antwort && <AntwortZeigen a={antwort} />}
        </div>
    );
}

type Antwort = { kopf: Meldung; json?: string; datei?: { blob: Blob; name: string; art: string } };
async function antwortLesen(r: Response, ms: number): Promise<Antwort> {
    const kopf: Meldung = { art: r.ok ? 'success' : 'destructive', inhalt: `${r.status} nach ${zahl(ms)} ms` };
    const art = r.headers.get('content-type') ?? '';
    if (r.status === 204) return { kopf };
    if (art.includes('json')) return { kopf, json: JSON.stringify(await r.json(), null, 2) };
    return { kopf, datei: { blob: await r.blob(), name: dateiname(r, 'datei'), art: art.split(';')[0] || 'unbekannt' } };
}
const GRENZE = 200_000;
function AntwortZeigen({ a }: { a: Antwort }) {
    const { json, datei } = a;
    return (
        <div className="grid min-w-0 gap-3">
            <Hinweis meldung={a.kopf} />
            {json !== undefined && (
                <>
                    <div>
                        <Button variant="outline" size="sm" onClick={() => speichern(new Blob([json], { type: 'application/json' }), 'antwort.json')}>
                            Als JSON speichern
                        </Button>
                    </div>
                    <CodeBlock title="Antwort" language="json" code={json.length > GRENZE ? `${json.slice(0, GRENZE)}\n… gekürzt, vollständig in der Datei` : json} className="max-h-[70dvh] overflow-auto" />
                </>
            )}
            {datei && (
                <div className="flex flex-wrap items-center gap-3">
                    <p>
                        Datei, {zahl(Math.max(1, Math.round(datei.blob.size / 1024)))} KB ({datei.art})
                    </p>
                    <Button variant="outline" size="sm" onClick={() => speichern(datei.blob, datei.name)}>
                        Datei speichern
                    </Button>
                </div>
            )}
        </div>
    );
}
