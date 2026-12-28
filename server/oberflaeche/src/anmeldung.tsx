import { Alert, Button, Card, CardContent, Checkbox, Collapsible, FieldGroup, Spinner } from '@eduksx/ui';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { flushSync } from 'react-dom';
import { abmelden, aendern, anmelden, hinweise, mitSitzung, text, type Anmeldeweg, type Connector, type Feld, type Sitzung, type Zustand } from './dienst';
import { angekreuzt, Eingabe, feldWert, Hinweis, RASTER, RASTER2, useArbeit, werte } from './felder';
import { BUENDEL, buendeln, entbuendeln, geheim, geheime, kennung, KENNUNG, konto, lesen } from './kennung';
import { fensterOeffnen } from './microsoft';

const anfang = (system: string, w: Anmeldeweg) => kennung(system, w, (n) => w.felder.find((f) => f.name === n)?.vorgabe ?? '');

export function Anmeldung({ c }: { c: Connector }) {
    const [wegId, setWegId] = useState(c.anmeldung[0].id);
    const weg = c.anmeldung.find((a) => a.id === wegId) ?? c.anmeldung[0];
    const { laeuft, meldung, setMeldung, starten } = useArbeit();
    const speicherbar = geheim(weg);
    const mehrere = geheime(weg).length > 1;
    const [buendelNr, setBuendelNr] = useState(0);
    const gebuendelt = useRef('');
    /** Neues Element statt neuer Wert, wenn der alte vom Browser kam: Sonst speichert Chrome weiterhin den alten Namen. */
    const [eintrag, setEintrag] = useState(() => ({ nr: 0, wert: anfang(c.name, weg) }));
    const erzeugt = useRef(eintrag.wert);
    const fremd = (system: string) => `Dieser Eintrag gehört zu «${system === c.name ? 'einem anderen Anmeldeweg' : system}». Bitte den passenden wählen oder das Feld leeren.`;
    /** Hält die geheimen Felder und ihr gemeinsames Feld für den Passwortmanager gleich. Der Wert steht nie im React-Zustand oder als Attribut. */
    const geheimesAbgleichen = (f: HTMLFormElement, ziel: EventTarget) => {
        const feld = f.elements.namedItem(BUENDEL);
        if (!mehrere || !(feld instanceof HTMLInputElement) || !(ziel instanceof HTMLInputElement)) return;
        if (ziel === feld) {
            for (const [name, wert] of Object.entries(entbuendeln(c.name, weg, feld.value))) {
                const z = f.elements.namedItem(name);
                if (z instanceof HTMLInputElement) z.value = wert;
            }
            return;
        }
        if (!geheime(weg).some((g) => g.name === ziel.name)) return;
        const alle = werte(f);
        const neu = buendeln(c.name, weg, (n) => alle[n] ?? '');
        if (neu === feld.value) return;
        if (feld.value !== gebuendelt.current) flushSync(() => setBuendelNr((n) => n + 1));
        const aktuell = f.elements.namedItem(BUENDEL);
        if (aktuell instanceof HTMLInputElement) aktuell.value = neu;
        gebuendelt.current = neu;
    };
    /** Hält den Namen im Passwortmanager und die übrigen Felder gleich, in beide Richtungen. */
    const abgleichen = (e: FormEvent<HTMLFormElement>) => {
        const f = e.currentTarget;
        const ziel = e.target;
        geheimesAbgleichen(f, ziel);
        const feld = f.elements.namedItem(KENNUNG);
        if (!(feld instanceof HTMLInputElement) || !(ziel instanceof HTMLInputElement || ziel instanceof HTMLSelectElement)) return;
        // Manche Passwortmanager schreiben ins Feld «Benutzername» statt in das dafür vorgesehene
        if (ziel === feld || (ziel.name === konto(weg)?.name && lesen(c.name, weg, ziel.value).art !== 'einfach')) {
            const g = lesen(c.name, weg, ziel.value);
            if (g.art === 'fremd') {
                if (ziel !== feld) ziel.value = '';
                setMeldung({ art: 'warning', inhalt: fremd(g.system) });
                return;
            }
            setMeldung(null);
            for (const [name, wert] of Object.entries(g.werte)) {
                const z = f.elements.namedItem(name);
                if (z instanceof HTMLInputElement || z instanceof HTMLSelectElement) z.value = wert;
            }
            if (ziel === feld) return;
        }
        // Ein selbst gewählter Eintrag ohne System (z. B. aus Bitwarden) behält seinen Namen
        const bisher = feld.value;
        if (bisher && bisher !== erzeugt.current && lesen(c.name, weg, bisher).art !== 'eigen') return;
        const neu = kennung(c.name, weg, (n) => feldWert(f, n));
        if (neu === bisher) return;
        if (bisher === erzeugt.current) feld.value = neu;
        else setEintrag((v) => ({ nr: v.nr + 1, wert: neu }));
        erzeugt.current = neu;
    };
    const wechseln = (id: string) => {
        erzeugt.current = anfang(c.name, c.anmeldung.find((a) => a.id === id) ?? weg);
        setEintrag((v) => ({ nr: v.nr + 1, wert: erzeugt.current }));
        gebuendelt.current = '';
        setMeldung(null);
        setWegId(id);
    };
    const feldVon = (f: Feld) => <Eingabe key={f.name} feld={f} attribute={f.typ === 'password' ? { autoComplete: f === speicherbar && !mehrere ? 'current-password' : 'off' } : undefined} />;
    const ende = hinweise.get(c.name);
    const senden = (e: FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        const f = e.currentTarget;
        const feld = f.elements.namedItem(KENNUNG);
        if (feld instanceof HTMLInputElement && !feld.value.trim()) feld.value = kennung(c.name, weg, (n) => feldWert(f, n));
        const fenster = weg.id === 'microsoft' ? fensterOeffnen() : null;
        void starten('anmelden', async () => {
            try {
                const { [KENNUNG]: name = '', ...zugang } = werte(f);
                if (mehrere) delete zugang[BUENDEL];
                const g = lesen(c.name, weg, name);
                if (g.art === 'fremd') throw new Error(fremd(g.system));
                const { weiterleitung } = await anmelden(c.name, { art: weg.id, zugang, rechte: c.rechte.map((r) => r.id).filter((r) => angekreuzt(f, `recht-${r}`)) });
                if (weiterleitung) fenster?.location.replace(weiterleitung);
            } catch (fehler) {
                fenster?.close();
                f.querySelectorAll<HTMLInputElement>('input[type=password]').forEach((p) => (p.value = ''));
                gebuendelt.current = '';
                throw fehler;
            }
        });
    };
    const frei = weg.felder.filter((f) => !f.pflicht);
    return (
        <>
            {ende && !meldung && <Hinweis meldung={{ art: ende.art, inhalt: ende.text }} />}
            <Card>
                <CardContent>
                    <form onSubmit={senden} onInput={abgleichen} className="grid gap-6">
                        {c.hinweis && <p className="max-w-prose">{c.hinweis}</p>}
                        {c.anmeldung.length > 1 && (
                            <div className={RASTER}>
                                <Eingabe feld={{ name: '', label: 'Anmeldeweg', auswahl: c.anmeldung.map((a) => ({ wert: a.id, label: a.titel })) }} onChange={wechseln} />
                            </div>
                        )}
                        <div key={weg.id} className="grid gap-4">
                            {speicherbar && (
                                <div className={mehrere ? RASTER2 : 'grid max-w-xl'}>
                                    <Eingabe
                                        key={eintrag.nr}
                                        feld={{ name: KENNUNG, label: 'Eintrag im Passwortmanager', hilfe: 'Gespeicherten Eintrag wählen, er füllt die Felder darunter. Beim ersten Mal nichts eintragen.', vorgabe: eintrag.wert }}
                                        attribute={{ autoComplete: 'username' }}
                                    />
                                    {mehrere && (
                                        <Eingabe
                                            key={`geheim-${buendelNr}`}
                                            feld={{ name: BUENDEL, label: `${geheime(weg).map((f) => f.label).reverse().join(' und ')} aus dem Eintrag`, typ: 'password', hilfe: 'Kommt mit dem Eintrag. Beim ersten Mal nichts eintragen.' }}
                                            attribute={{ autoComplete: 'current-password' }}
                                        />
                                    )}
                                </div>
                            )}
                            {weg.felder.length > frei.length && (
                                <div className={RASTER}>
                                    {weg.felder.filter((f) => f.pflicht).map(feldVon)}
                                </div>
                            )}
                            {frei.length > 0 && (
                                <Collapsible title="Weitere Angaben">
                                    <div className={`${RASTER} pt-3`}>
                                        {frei.map(feldVon)}
                                    </div>
                                </Collapsible>
                            )}
                            {weg.hinweis && <p className="max-w-prose text-sm text-muted-foreground">{weg.hinweis}</p>}
                        </div>
                        {c.rechte.length > 0 && (
                            <FieldGroup title="Was die Sitzung ausser Lesen darf">
                                {c.rechte.map((r) => (
                                    <Checkbox key={r.id} name={`recht-${r.id}`} label={r.text} />
                                ))}
                            </FieldGroup>
                        )}
                        <Hinweis meldung={meldung} />
                        <div>
                            <Button type="submit" loading={Boolean(laeuft)}>
                                {weg.id === 'microsoft' ? 'Bei Microsoft anmelden' : weg.felder.length ? 'Anmelden' : 'Sitzung öffnen'}
                            </Button>
                        </div>
                    </form>
                </CardContent>
            </Card>
        </>
    );
}

/** Systeme ohne Zugang und ohne Rechte öffnen ihre Sitzung selbst; eine Anmeldung gäbe es dort nicht. */
export const oeffentlich = (c: Connector) => c.rechte.length === 0 && c.anmeldung.length === 1 && c.anmeldung[0].felder.length === 0;
export function Oeffnen({ c }: { c: Connector }) {
    const [fehler, setFehler] = useState('');
    const [versuch, setVersuch] = useState(0);
    useEffect(() => {
        setFehler('');
        anmelden(c.name, { art: c.anmeldung[0].id, zugang: {}, rechte: [] }).catch((f) => setFehler(text(f)));
    }, [c, versuch]);
    if (!fehler) return <Spinner showLabel label="Wird geöffnet …" />;
    return (
        <Alert
            variant="destructive"
            announce
            action={
                <Button variant="outline" size="sm" onClick={() => setVersuch((n) => n + 1)}>
                    Erneut versuchen
                </Button>
            }
        >
            {fehler}
        </Alert>
    );
}

const ZWEI = '/api/v1/sessions/current/2fa';
const warten = (ms: number) => new Promise((r) => setTimeout(r, ms));

export function ZweiterSchritt({ c, s }: { c: Connector; s: Sitzung }) {
    const { laeuft, meldung, setMeldung, starten } = useArbeit();
    const da = useRef(true);
    useEffect(() => {
        da.current = true;
        return () => void (da.current = false);
    }, []);
    const schritt = async (methode: string, pfad: string, json?: unknown) => {
        const d = await mitSitzung<Partial<Zustand>>(c.name, methode, `${ZWEI}${pfad}`, { json });
        aendern(c.name, d);
        return d;
    };
    /** Wartet im Hintergrund auf die Bestätigung; der Code lässt sich weiterhin eingeben. */
    const lauf = useRef(0);
    const warteAufApp = async () => {
        const nr = ++lauf.current;
        try {
            for (let i = 0; i < 40; i += 1) {
                await warten(3000);
                if (!da.current || nr !== lauf.current) return;
                if ((await schritt('GET', '/app')).status === 'angemeldet') return;
            }
            setMeldung({ art: 'warning', inhalt: 'Noch keine Bestätigung erhalten. Bitte erneut anfordern oder den Code eingeben.' });
        } catch (f) {
            if (da.current) setMeldung({ art: 'destructive', inhalt: text(f) });
        }
    };
    const inApp = async () => {
        await schritt('POST', '/app');
        setMeldung({ art: 'info', inhalt: 'Bitte die Anmeldung jetzt in der Escola-App bestätigen.' });
        void warteAufApp();
    };
    const methoden = (s.zustand.methoden ?? []).filter((m) => m.id);
    return (
        <Card>
            <CardContent>
                <form
                    className="grid gap-6"
                    onSubmit={(e) => {
                        e.preventDefault();
                        const code = feldWert(e.currentTarget, 'code');
                        void starten('code', async () => void (await schritt('POST', '', { code })));
                    }}
                >
                    <p>{c.titel} verlangt einen zweiten Schritt.</p>
                    <div className={RASTER}>
                        {methoden.length > 1 && (
                            <Eingabe
                                feld={{ name: 'methode', label: 'Methode', vorgabe: s.zustand.methode, auswahl: methoden.map((m) => ({ wert: m.id!, label: m.label || m.name || m.id! })) }}
                                onChange={(methode) => void starten('methode', async () => void (await schritt('POST', '/method', { methode })))}
                            />
                        )}
                        <Eingabe
                            feld={{ name: 'code', label: 'Code', pflicht: true, hilfe: 'aus der Authentifizierungs-App oder per SMS' }}
                            attribute={{ autoComplete: 'one-time-code', inputMode: 'numeric', pattern: '[0-9 ]{4,12}' }}
                        />
                    </div>
                    <Hinweis meldung={meldung} />
                    <div className="flex flex-wrap gap-2">
                        <Button type="submit" loading={laeuft === 'code'}>
                            Bestätigen
                        </Button>
                        <Button variant="outline" loading={laeuft === 'app'} onClick={() => void starten('app', inApp)}>
                            In der Escola-App bestätigen
                        </Button>
                        <Button
                            variant="outline"
                            loading={laeuft === 'erneut'}
                            onClick={() =>
                                void starten('erneut', async () => {
                                    await schritt('POST', '/resend');
                                    setMeldung({ art: 'success', inhalt: 'Der Code wurde erneut gesendet.' });
                                })
                            }
                        >
                            Code erneut senden
                        </Button>
                        <Button variant="ghost" onClick={() => void abmelden(c.name)}>
                            Abbrechen
                        </Button>
                    </div>
                </form>
            </CardContent>
        </Card>
    );
}
