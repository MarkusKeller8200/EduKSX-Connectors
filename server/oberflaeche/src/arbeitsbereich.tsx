import { Alert, Button, EmptyState, InlineCode, Table, TableBody, TableCell, TableHead, TableHeader, TableRow, Tabs } from '@eduksx/ui';
import { CircleCheck, Download, LogOut } from '@eduksx/ui/lucide';
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { abmelden, dateiHolen, mitSitzung, speichern, type Connector, type Dienst, type Liste, type Sitzung, type Zeile } from './dienst';
import { AlleDaten } from './alles';
import { oeffentlich } from './anmeldung';
import { alsCsv, ANSICHTEN, anzeige, NAMEN } from './dienste';
import { Endpunkte, OffizielleApi } from './endpunkte';
import { Eingabe, feldDateien, Hinweis, RASTER, RECHT_KURZ, RechtFehlt, useArbeit, werte } from './felder';

type Aktion = { text: string; tun: (z: Zeile) => Promise<void> };
export const aufgabenVon = (c: Connector) => c.basisdienste.filter((d) => ANSICHTEN[d.id]);

/** Zuletzt gewählter Reiter je System, damit er beim Wechsel zwischen Systemen bleibt; auch Ziel der Suche. */
export const reiter = new Map<string, string>();

export function Arbeitsbereich({ c, s, start }: { c: Connector; s: Sitzung; start?: string }) {
    const ohneDienste = c.anmeldung.some((a) => a.id === s.zustand.art && !a.basisdienste);
    const dienste = ohneDienste ? [] : aufgabenVon(c);
    const ids = [...dienste.map((d) => d.id), 'endpunkte', ...(c.original ? ['original'] : [])];
    const [offen, setOffen] = useState(() => (start && ids.includes(start) ? start : ids[0]));
    const [besucht, setBesucht] = useState(() => new Set([offen]));
    const [person, setPerson] = useState<{ id: string; nr: number } | null>(null);
    const oeffnen = (id: string) => {
        reiter.set(c.name, id);
        setBesucht((b) => new Set(b).add(id));
        setOffen(id);
    };
    const dokumente = dienste.find((d) => d.id === 'documents.list' && d.person && d.rechte.every((r) => s.zustand.rechte.includes(r)));
    const zuDokumenten: Aktion[] = dokumente
        ? [
              {
                  text: 'Dokumente',
                  tun: async (z) => {
                      setPerson((p) => ({ id: String(z.id), nr: (p?.nr ?? 0) + 1 }));
                      oeffnen(dokumente.id);
                  },
              },
          ]
        : [];
    const inhalt = (id: string): ReactNode => {
        if (!besucht.has(id)) return null;
        if (id === 'endpunkte') return <Endpunkte c={c} s={s} />;
        if (id === 'original') return <OffizielleApi c={c} s={s} />;
        const d = dienste.find((x) => x.id === id)!;
        const vorgabe = d === dokumente ? person : null;
        return <Aufgabe key={vorgabe?.nr ?? 0} c={c} s={s} d={d} person={vorgabe?.id} zuDokumenten={zuDokumenten} />;
    };
    const titel = (id: string) => ({ endpunkte: c.original ? 'Endpunkte' : 'Alle Endpunkte', original: 'Offizielle API' })[id] ?? dienste.find((d) => d.id === id)!.titel.replace(/ auflisten$/, '');
    return (
        <>
            {!oeffentlich(c) && (
                <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-lg border border-border bg-muted/50 px-4 py-2 text-sm">
                    <p className="flex min-w-0 items-start gap-2">
                        <CircleCheck aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-success" />
                        <span>
                            Angemeldet. Erlaubt: {['Lesen', ...s.zustand.rechte.map((r) => RECHT_KURZ[r])].join(', ')}. Endet spätestens um{' '}
                            {new Date(s.bis).toLocaleTimeString('de-CH', { hour: '2-digit', minute: '2-digit' })} Uhr.
                        </span>
                    </p>
                    <Button variant="outline" size="sm" icon={<LogOut />} onClick={() => void abmelden(c.name)}>
                        Abmelden
                    </Button>
                </div>
            )}
            <Tabs label="Aufgaben" value={offen} onValueChange={oeffnen} tabs={ids.map((id) => ({ id, title: titel(id), content: inhalt(id) }))} />
        </>
    );
}

function Aufgabe({ c, s, d, person, zuDokumenten }: { c: Connector; s: Sitzung; d: Dienst; person?: string; zuDokumenten: Aktion[] }) {
    const a = ANSICHTEN[d.id];
    const { laeuft, meldung, setMeldung, starten } = useArbeit();
    const [ergebnis, setErgebnis] = useState<ReactNode>(null);
    const formular = useRef<HTMLFormElement>(null);
    useEffect(() => {
        if (person) formular.current?.requestSubmit();
    }, [person]);
    const fehlt = d.rechte.filter((r) => !s.zustand.rechte.includes(r));
    if (fehlt.length) return <RechtFehlt name={c.name} rechte={fehlt} />;

    const lesen = async (f: HTMLFormElement) => {
        const w = werte(f);
        if (w.umfang === 'alles') return setErgebnis(<AlleDaten key={Date.now()} connector={c.name} abfrage={Object.entries(w)} />);
        const r = await mitSitzung<Liste>(c.name, 'GET', d.pfad, { abfrage: Object.entries(w) });
        const kann = (id: string) => c.basisdienste.some((x) => x.id === id);
        const aktionen: Aktion[] = d.id === 'users.list' ? [...zuDokumenten] : [];
        if (d.id === 'groups.list' && kann('groups.members')) {
            aktionen.push({
                text: 'Mitglieder',
                tun: async (z) => {
                    const m = await mitSitzung<Liste>(c.name, 'GET', `/api/v1/services/groups/${encodeURIComponent(String(z.id))}/members`);
                    setErgebnis(<Tabelle titel={String(z.name || z.id)} r={m} liste="personen" aktionen={zuDokumenten} />);
                },
            });
        }
        if (d.id === 'documents.list' && kann('documents.download')) {
            aktionen.push({
                text: 'Herunterladen',
                tun: (z) => dateiHolen(c.name, `/api/v1/services/documents/${encodeURIComponent(String(z.id))}/content`, [['person', w.person]], String(z.name || 'dokument')),
            });
        }
        const ordner = r.ordner as { pfad?: string } | null | undefined;
        const unter = (r.unterordner ?? []) as { id: string; name: string }[];
        const leer = !((r.dokumente ?? []) as unknown[]).length;
        setErgebnis(
            <>
                {ordner?.pfad && <p>Ordner: {ordner.pfad}</p>}
                {unter.length > 0 && (
                    <div role="group" aria-label={{ cmi: 'Dossiers', confluence: 'Bereiche und Seiten' }[c.name] ?? 'Unterordner'} className="flex flex-wrap gap-2">
                        {unter.map((u) => (
                            <Button
                                key={u.id}
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                    const feld = f.elements.namedItem('ordner');
                                    if (feld instanceof HTMLInputElement) feld.value = u.id;
                                    f.requestSubmit();
                                }}
                            >
                                {u.name}
                            </Button>
                        ))}
                    </div>
                )}
                {unter.length > 0 && leer ? (
                    c.name === 'cmi' && <Alert>Zu diesem Kontakt gibt es mehrere Dossiers. Bitte eines wählen.</Alert>
                ) : (
                    <Tabelle r={r} liste={a.liste!} aktionen={aktionen} />
                )}
            </>,
        );
    };
    const schreiben = async (f: HTMLFormElement, probelauf: boolean) => {
        const w: Record<string, unknown> = werte(f);
        const ablage = d.id === 'documents.upload';
        let r: Record<string, any>;
        if (ablage) {
            const daten = new FormData();
            daten.append('datei', feldDateien(f, 'datei')[0]);
            r = await mitSitzung(c.name, 'POST', d.pfad, { inhalt: daten, abfrage: [...Object.entries(w), ['probelauf', probelauf]] });
        } else {
            for (const k of ['klasse_id', 'nummer']) if (k in w) w[k] = Number(w[k]);
            r = await mitSitzung(c.name, 'POST', d.pfad, { json: w, abfrage: [['probelauf', probelauf]] });
        }
        if (probelauf) return setMeldung({ art: 'info', inhalt: r.hinweis || 'Geprüft, nichts geändert. Die Angaben sind vollständig.' });
        setMeldung({
            art: 'success',
            inhalt: (
                <>
                    {ablage ? `«${r.name}» ist hochgeladen` : `${r.vorname} ${r.nachname} ist angelegt`}
                    {r.id ? ` (ID ${r.id})` : ''}.
                    {r.startpasswort && (
                        <span className="mt-1 block">
                            Startpasswort, nur jetzt sichtbar: <InlineCode>{r.startpasswort}</InlineCode>
                        </span>
                    )}
                </>
            ),
        });
    };
    const ausfuehren = (f: HTMLFormElement, probelauf: boolean) =>
        starten(probelauf ? 'probe' : 'los', async () => {
            setErgebnis(null);
            await (a.schreiben ? schreiben(f, probelauf) : lesen(f));
        });
    return (
        <div className="grid gap-6">
            <form
                ref={formular}
                className="grid gap-4"
                onSubmit={(e: FormEvent<HTMLFormElement>) => {
                    e.preventDefault();
                    void ausfuehren(e.currentTarget, false);
                }}
            >
                <div className={RASTER}>
                    {a.felder(c.name, d).map((f) => (
                        <Eingabe key={f.name} feld={f.name === 'person' && person ? { ...f, vorgabe: person } : f} />
                    ))}
                </div>
                <div className="flex flex-wrap gap-2">
                    <Button type="submit" loading={laeuft === 'los'}>
                        {a.schreiben ?? 'Anzeigen'}
                    </Button>
                    {a.schreiben && (
                        <Button variant="outline" loading={laeuft === 'probe'} onClick={() => formular.current?.reportValidity() && void ausfuehren(formular.current, true)}>
                            Nur prüfen
                        </Button>
                    )}
                </div>
            </form>
            <Hinweis meldung={meldung} />
            {ergebnis && <div className="grid gap-4">{ergebnis}</div>}
        </div>
    );
}

function Tabelle({ r, liste, aktionen, titel }: { r: Liste; liste: string; aktionen: Aktion[]; titel?: string }) {
    const { laeuft, meldung, starten } = useArbeit();
    const zeilen = (r[liste] ?? []) as Zeile[];
    const kopf = titel && <h2 className="typo-h3">{titel}</h2>;
    if (!zeilen.length) {
        return (
            <>
                {kopf}
                <EmptyState title="Keine Einträge gefunden" description="Die Suche anpassen oder leer lassen." />
            </>
        );
    }
    const gefuellt = (v: unknown) => v !== null && v !== undefined && v !== '' && !(Array.isArray(v) && !v.length);
    const spalten = Object.keys(zeilen[0]).filter((k) => k !== 'url' && zeilen.some((z) => gefuellt(z[k])));
    const csv = () => speichern(new Blob([`\ufeff${alsCsv(spalten, zeilen)}`], { type: 'text/csv;charset=utf-8' }), `${r.connector}-${liste}.csv`);
    return (
        <>
            {kopf}
            <div className="flex flex-wrap items-center justify-between gap-2">
                <p role="status" className="text-sm text-muted-foreground">
                    {r.gekuerzt
                        ? `${zeilen.length} von ${r.anzahl} Einträgen. Die Suche eingrenzen, um den Rest zu sehen.`
                        : `${r.anzahl} ${r.anzahl === 1 ? 'Eintrag' : 'Einträge'}`}
                </p>
                <Button variant="outline" size="sm" icon={<Download />} onClick={csv}>
                    Als CSV speichern
                </Button>
            </div>
            <Hinweis meldung={meldung} />
            <Table scrollLabel="Ergebnis">
                <TableHeader>
                    <TableRow>
                        {spalten.map((k) => (
                            <TableHead key={k}>{NAMEN[k] ?? k}</TableHead>
                        ))}
                        {aktionen.length > 0 && <TableHead>Aktion</TableHead>}
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {zeilen.map((z, i) => (
                        <TableRow key={`${z.id ?? ''}-${i}`}>
                            {spalten.map((k) => (
                                <TableCell key={k}>{anzeige(k, z[k])}</TableCell>
                            ))}
                            {aktionen.length > 0 && (
                                <TableCell>
                                    {aktionen.map((a) => (
                                        <Button
                                            key={a.text}
                                            variant="link"
                                            size="sm"
                                            loading={laeuft === `${a.text}-${i}`}
                                            aria-label={`${a.text}: ${z.name || z.anzeige || z.id}`}
                                            onClick={() => void starten(`${a.text}-${i}`, () => a.tun(z))}
                                        >
                                            {a.text}
                                        </Button>
                                    ))}
                                </TableCell>
                            )}
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
        </>
    );
}
