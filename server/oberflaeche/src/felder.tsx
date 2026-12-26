import { Alert, Button, cn, Field, Input, NativeSelect, Textarea, type AlertVariant } from '@eduksx/ui';
import { useState, type ReactNode } from 'react';
import { abmelden, text, type Feld } from './dienst';

export const RECHT_KURZ: Record<string, string> = {
    dokumente: 'Dokumente',
    schreiben: 'Schreiben',
    loeschen: 'Löschen',
    versand: 'Versand',
    schuetzenswert: 'Schützenswertes',
};
/** Beschriftung, Hinweis und Feld liegen über alle Spalten auf gleicher Höhe, auch wenn nur einzelne Felder einen Hinweis haben. */
const ZEILEN = 'row-span-3 grid-rows-subgrid gap-y-0! pb-4 [&>:last-child]:row-start-3 [&>:not(:last-child)]:mb-1.5';
export const RASTER2 = '-mb-4 grid gap-x-4 sm:grid-cols-2';
export const RASTER = `${RASTER2} xl:grid-cols-3`;

/** `@eduksx/ui` 0.13 färbt Auswahl- und Dateifelder grau wie gesperrte, weil der Browser sie als «read-only» zählt. */
const WEISS = 'read-only:bg-background! read-only:hover:border-muted-foreground!';

/** Ein Feld aus der Beschreibung des Dienstes. Passwortfelder ausserhalb der Anmeldung (Startpasswort) füllt der Browser nicht mit dem eigenen. Werte bleiben im Formular und werden erst beim Senden gelesen. */
export function Eingabe({ feld: f, attribute, onChange }: { feld: Feld; attribute?: Record<string, string>; onChange?: (wert: string) => void }) {
    const hilfe = [f.hilfe, f.beispiel && `z. B. ${f.beispiel}`].filter(Boolean).join(' – ');
    const gemeinsam = { name: f.name, spellCheck: false };
    return (
        <Field label={f.label} hint={hilfe || undefined} required={f.pflicht} className={cn(ZEILEN, f.typ === 'textarea' && 'sm:col-span-full')}>
            {f.auswahl ? (
                <NativeSelect {...gemeinsam} className={WEISS} defaultValue={f.vorgabe ?? f.auswahl[0]?.wert} onChange={(e) => onChange?.(e.target.value)}>
                    {f.auswahl.map((o) => (
                        <option key={o.wert} value={o.wert}>
                            {o.label}
                        </option>
                    ))}
                </NativeSelect>
            ) : f.typ === 'textarea' ? (
                <Textarea {...gemeinsam} rows={8} defaultValue={f.vorgabe} className="font-mono text-sm" />
            ) : (
                <Input
                    {...gemeinsam}
                    type={f.typ === 'url' ? 'text' : (f.typ ?? 'text')}
                    inputMode={f.typ === 'url' ? 'url' : undefined}
                    autoComplete={f.typ === 'password' ? 'new-password' : 'off'}
                    autoCapitalize="none"
                    className={f.typ === 'file' ? cn(WEISS, 'cursor-pointer file:mr-3 file:h-6 file:cursor-pointer file:rounded-sm file:bg-secondary file:px-2 file:text-sm file:font-medium file:text-secondary-foreground') : undefined}
                    defaultValue={f.typ === 'file' ? undefined : f.vorgabe}
                    {...attribute}
                />
            )}
        </Field>
    );
}
export const feldWert = (f: HTMLFormElement, name: string) => {
    const e = f.elements.namedItem(name);
    return e instanceof HTMLInputElement || e instanceof HTMLTextAreaElement || e instanceof HTMLSelectElement ? e.value.trim() : '';
};
export const feldDateien = (f: HTMLFormElement, name: string): File[] => {
    const e = f.elements.namedItem(name);
    return e instanceof HTMLInputElement && e.files ? [...e.files] : [];
};
export const angekreuzt = (f: HTMLFormElement, name: string) => {
    const e = f.elements.namedItem(name);
    return e instanceof HTMLInputElement && e.checked;
};
/** Ausgefüllte Felder mit Namen; Passwörter ohne Kürzen. */
export function werte(f: HTMLFormElement): Record<string, string> {
    const aus: Record<string, string> = {};
    for (const e of f.elements) {
        if (!(e instanceof HTMLInputElement || e instanceof HTMLTextAreaElement || e instanceof HTMLSelectElement)) continue;
        if (!e.name || e.type === 'checkbox' || e.type === 'file') continue;
        const w = e.type === 'password' ? e.value : e.value.trim();
        if (w !== '') aus[e.name] = w;
    }
    return aus;
}

export type Meldung = { art: AlertVariant; inhalt: ReactNode } | null;
export const Hinweis = ({ meldung }: { meldung: Meldung }) =>
    meldung && (
        <Alert variant={meldung.art} announce>
            {meldung.inhalt}
        </Alert>
    );

/** Führt eine Arbeit aus: sperrt den Knopf, zeigt Fehler als Meldung. */
export function useArbeit() {
    const [laeuft, setLaeuft] = useState('');
    const [meldung, setMeldung] = useState<Meldung>(null);
    const starten = async (name: string, arbeit: () => Promise<void>) => {
        if (laeuft) return;
        setLaeuft(name);
        setMeldung(null);
        try {
            await arbeit();
        } catch (f) {
            setMeldung({ art: 'destructive', inhalt: text(f) });
        } finally {
            setLaeuft('');
        }
    };
    return { laeuft, meldung, setMeldung, starten };
}

export function RechtFehlt({ name, rechte }: { name: string; rechte: string[] }) {
    return (
        <Alert
            action={
                <Button variant="outline" size="sm" onClick={() => void abmelden(name)}>
                    Abmelden und neu anmelden
                </Button>
            }
        >
            Dafür braucht die Sitzung: {rechte.map((r) => RECHT_KURZ[r]).join(', ')}.
        </Alert>
    );
}
