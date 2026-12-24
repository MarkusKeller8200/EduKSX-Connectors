// Anmeldung mit dem Microsoft-Konto: Microsoft öffnet sich in einem eigenen Fenster und leitet dort auf RUECKWEG zurück.
// Das Fenster gibt Code und Zustand an diese Seite weiter; nur sie hat das Sitzungstoken und löst den Code ein.
import { Alert, Button, Card, CardContent } from '@eduksx/ui';
import { useEffect, useState } from 'react';
import { abmelden, aendern, mitSitzung, type Connector, type Sitzung, type Zustand } from './dienst';
import { Hinweis, useArbeit } from './felder';

export const RUECKWEG = '/anmeldung/microsoft';
export const WARTET = 'weiterleitung_erforderlich';
const KANAL = 'eduksx-connectors:microsoft';
type Rueckkehr = { zustand: string; code?: string; fehler?: string };

/** Leeres Fenster, solange der Klick noch gilt; nach der Antwort des Dienstes wäre es ein blockiertes Pop-up. */
export function fensterOeffnen(): Window | null {
    const w = window.open('about:blank', '_blank', 'popup,width=520,height=720');
    if (w) w.opener = null;
    return w;
}

export function MicrosoftSchritt({ c, s }: { c: Connector; s: Sitzung }) {
    const { laeuft, meldung, starten } = useArbeit();
    const adresse = s.zustand.weiterleitung ?? '';
    useEffect(() => {
        const erwartet = new URL(adresse).searchParams.get('state');
        const kanal = new BroadcastChannel(KANAL);
        kanal.onmessage = ({ data }: MessageEvent<Rueckkehr>) => {
            if (!data?.zustand || data.zustand !== erwartet) return;
            kanal.postMessage({ angenommen: erwartet });
            void starten('code', async () => {
                if (!data.code) {
                    throw new Error(`Microsoft hat die Anmeldung nicht abgeschlossen${data.fehler ? ` (${data.fehler})` : ''}. Bitte nochmals versuchen oder abbrechen.`);
                }
                aendern(c.name, await mitSitzung<Partial<Zustand>>(c.name, 'POST', '/api/v1/sessions/current/redirect', { json: { code: data.code, zustand: data.zustand } }));
            });
        };
        return () => kanal.close();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [adresse, c.name]);
    return (
        <Card>
            <CardContent className="grid gap-6">
                <p className="max-w-prose">Bitte im Fenster von Microsoft anmelden. Danach geht es hier von selbst weiter.</p>
                <Hinweis meldung={meldung} />
                <div className="flex flex-wrap gap-2">
                    <Button loading={laeuft === 'code'} onClick={() => fensterOeffnen()?.location.replace(adresse)}>
                        Fenster von Microsoft öffnen
                    </Button>
                    <Button variant="ghost" onClick={() => void abmelden(c.name)}>
                        Abbrechen
                    </Button>
                </div>
            </CardContent>
        </Card>
    );
}

/** Nur die Fehlernummer von Microsoft: Der übrige Text stammt aus der Adresse und könnte von irgendwem kommen. */
const fehlernummer = (p: URLSearchParams) => /AADSTS\d{1,8}/.exec(p.get('error_description') ?? '')?.[0];

// Code sofort aus Adresse und Verlauf nehmen, noch bevor etwas gezeichnet wird
const rueckkehr = location.pathname === RUECKWEG ? new URLSearchParams(location.hash.slice(1)) : null;
if (rueckkehr) history.replaceState(null, '', RUECKWEG);

/** Seite im Fenster von Microsoft nach der Anmeldung. */
export function MicrosoftRueckkehr() {
    const [stand, setStand] = useState<'wartet' | 'fertig' | 'niemand'>('wartet');
    useEffect(() => {
        const zustand = rueckkehr?.get('state');
        if (!zustand) return setStand('niemand');
        const kanal = new BroadcastChannel(KANAL);
        const uhr = setTimeout(() => setStand('niemand'), 3000);
        kanal.onmessage = ({ data }) => {
            if (data?.angenommen !== zustand) return;
            clearTimeout(uhr);
            setStand('fertig');
            window.close();
        };
        kanal.postMessage({ zustand, code: rueckkehr?.get('code') ?? undefined, fehler: rueckkehr ? fehlernummer(rueckkehr) : undefined } satisfies Rueckkehr);
        return () => {
            clearTimeout(uhr);
            kanal.close();
        };
    }, []);
    return (
        <main className="mx-auto grid max-w-prose gap-4 p-6">
            <h1 className="typo-h1">Anmeldung mit Microsoft</h1>
            {stand === 'niemand' ? (
                <Alert variant="warning" announce>
                    Zu dieser Anmeldung wartet kein Fenster von EduKSX-Connectors. Bitte dieses Fenster schliessen und die Anmeldung dort neu beginnen.
                </Alert>
            ) : (
                <p role="status">{stand === 'fertig' ? 'Dieses Fenster kann geschlossen werden.' : 'Die Anmeldung wird übergeben …'}</p>
            )}
        </main>
    );
}
