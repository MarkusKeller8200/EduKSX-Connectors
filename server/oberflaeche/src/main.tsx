import {
    Alert, APPEARANCE_COMMAND, AppearanceButton, AppFooter, BrandWordmark, Breadcrumbs, cn, ColorSchemeToggle, CommandPaletteButton, ContrastToggle, FullscreenButton, SideNav, SideNavHeader, SidebarLayout, Spinner,
    useColorScheme, useContrast, useViewAlign, useViewWidth, viewAlignClass, ViewWidthToggle, viewWidthClass, type CommandItem, type NavGroup,
} from '@eduksx/ui';
import { CircleCheck, FileText, Globe, House, Laptop, Layers, LogOut, Map as Karte, Plug, Scale, School, ShieldCheck, Users } from '@eduksx/ui/lucide';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { Anmeldung, oeffentlich, Oeffnen, ZweiterSchritt } from './anmeldung';
import './app.css';
import { Arbeitsbereich, aufgabenVon, reiter } from './arbeitsbereich';
import { abmelden, holen, text, useSitzungen, type Connector, type Uebersicht } from './dienst';
import { KURZ } from './dienste';
import { MicrosoftRueckkehr, MicrosoftSchritt, RUECKWEG, WARTET } from './microsoft';
import { Datenschutz, Rechtliches, Sitemap, Start } from './texte';
import { gehen, systemPfad, usePfad } from './wege';

const GRUPPEN: [string, ReactNode, string[]][] = [
    ['Schulverwaltung', <School />, ['escola', 'cmi', 'slplaner', 'lmvz']],
    ['Personal und Konten', <Users />, ['clicktime', 'entra', 'ida']],
    ['Dokumente und Post', <FileText />, ['confluence', 'deepsign', 'epost']],
    ['Geräte', <Laptop />, ['jamf', 'inventory360']],
    ['Öffentliche Daten', <Globe />, ['sbb', 'schulferien', 'geoadmin', 'glossary']],
];
function gruppieren(alle: Connector[]): [string, ReactNode, Connector[]][] {
    const bekannt = new Set(GRUPPEN.flatMap(([, , n]) => n));
    const rest = alle.filter((c) => !bekannt.has(c.name)).map((c) => c.name);
    return [...GRUPPEN, ['Weitere', <Layers />, rest] as (typeof GRUPPEN)[number]]
        .map(([titel, symbol, namen]) => [titel, symbol, namen.flatMap((n) => alle.find((c) => c.name === n) ?? [])] as [string, ReactNode, Connector[]])
        .filter(([, , liste]) => liste.length > 0);
}
const SEITEN: Record<string, string> = { '/': 'Start', '/sitemap': 'Sitemap', '/datenschutz': 'Datenschutz', '/rechtliches': 'Rechtliches' };

function App({ u }: { u: Uebersicht }) {
    const pfad = usePfad();
    const sitzungen = useSitzungen();
    const [schema, setSchema] = useColorScheme();
    const [kontrast, setKontrast] = useContrast();
    const [ansicht, setAnsicht] = useViewWidth();
    const [ausrichtung] = useViewAlign();
    const [sprung, setSprung] = useState(0);
    const gruppen = useMemo(() => gruppieren(u.connectors), [u]);
    const c = pfad.startsWith('/systeme/') ? u.connectors.find((x) => systemPfad(x.name) === pfad) : undefined;
    const s = c && sitzungen.get(c.name);
    const titel = c?.titel ?? SEITEN[pfad] ?? 'Seite nicht gefunden';
    useEffect(() => {
        document.title = `${titel} – EduKSX-Connectors`;
    }, [titel]);

    const offen = (x: Connector) => !oeffentlich(x) && sitzungen.get(x.name)?.zustand.status === 'angemeldet';
    const menue: NavGroup[] = [
        { id: '/', label: 'Start', icon: <House />, href: '/' },
        ...gruppen.map(([label, icon, liste]) => ({
            id: label,
            label,
            icon,
            items: liste.map((x) => ({ id: systemPfad(x.name), href: systemPfad(x.name), label: offen(x) ? `${x.titel} (angemeldet)` : x.titel, icon: offen(x) ? <CircleCheck /> : <Plug /> })),
        })),
        { id: '/sitemap', label: 'Sitemap', icon: <Karte />, href: '/sitemap' },
    ];
    const befehle: CommandItem[] = [
        ...u.connectors.map((x) => ({ id: x.name, group: 'Systeme', label: x.titel, keywords: `${x.name} ${x.beschreibung}`, icon: <Plug />, suggested: true, onSelect: () => gehen(systemPfad(x.name)) })),
        ...u.connectors.flatMap((x) =>
            aufgabenVon(x).map((d) => ({
                id: `${x.name}:${d.id}`,
                group: 'Aufgaben',
                label: d.titel,
                hint: x.titel,
                onSelect: () => {
                    reiter.set(x.name, d.id);
                    setSprung((n) => n + 1);
                    gehen(systemPfad(x.name));
                },
            })),
        ),
        ...u.connectors.filter(offen).map((x) => ({ id: `ab:${x.name}`, group: 'Aktionen', label: `Abmelden von ${x.titel}`, icon: <LogOut />, suggested: true, onSelect: () => void abmelden(x.name) })),
        APPEARANCE_COMMAND,
        ...Object.entries(SEITEN).map(([p, label]) => ({ id: p, group: 'Seiten', label, icon: p === '/datenschutz' ? <ShieldCheck /> : p === '/rechtliches' ? <Scale /> : p === '/' ? <House /> : <Karte />, onSelect: () => gehen(p) })),
    ];
    const breite = viewWidthClass(ansicht);
    const rand = viewAlignClass(ausrichtung, true);

    const listen = gruppen.map(([t, , liste]): [string, Connector[]] => [t, liste]);

    let seite: ReactNode;
    if (c) {
        seite = (
            <>
                <div className="grid gap-2">
                    <h1 className="typo-h1">{c.titel}</h1>
                    <p className="max-w-prose text-muted-foreground">{KURZ[c.name] ?? c.beschreibung}</p>
                </div>
                {!s && oeffentlich(c) ? (
                    <Oeffnen key={c.name} c={c} />
                ) : !s ? (
                    <Anmeldung key={c.name} c={c} />
                ) : s.zustand.status === WARTET ? (
                    <MicrosoftSchritt key={c.name} c={c} s={s} />
                ) : s.zustand.status !== 'angemeldet' ? (
                    <ZweiterSchritt key={c.name} c={c} s={s} />
                ) : (
                    <>
                        {s.zustand.geprueft === false && <Alert variant="warning">Die Angaben liessen sich noch nicht prüfen. Ob sie stimmen, zeigt der erste Aufruf.</Alert>}
                        <Arbeitsbereich key={`${c.name}-${sprung}`} c={c} s={s} start={reiter.get(c.name)} />
                    </>
                )}
            </>
        );
    } else if (pfad === '/') seite = <Start gruppen={listen} />;
    else if (pfad === '/sitemap') seite = <Sitemap menue={menue} />;
    else if (pfad === '/datenschutz') seite = <Datenschutz b={u.betrieb} />;
    else if (pfad === '/rechtliches') seite = <Rechtliches b={u.betrieb} />;
    else {
        seite = (
            <>
                <h1 className="typo-h1">Seite nicht gefunden</h1>
                <p>
                    Dieses System gibt es hier nicht. Alle Seiten stehen in der{' '}
                    <a className="underline underline-offset-4" href="/sitemap">
                        Sitemap
                    </a>
                    .
                </p>
            </>
        );
    }
    return (
        <>
            <button
                type="button"
                onClick={() => document.getElementById('inhalt')?.focus()}
                className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-(--layer-tooltip) focus:rounded-md focus:bg-background focus:p-2"
            >
                Zum Inhalt springen
            </button>
            <SidebarLayout
                header={<SideNavHeader brand={<BrandWordmark suffix="Connectors" />} mark={<img src="/icon.svg" alt="" width={28} height={28} />} />}
                nav={<SideNav groups={menue} current={pfad} storageKey="connectors" label="Systeme" />}
                sheetTitle="Systeme"
                topbar={
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                            <a href="/" aria-label="Zur Startseite" className="desk:hidden">
                                <img src="/icon.svg" alt="" width={28} height={28} />
                            </a>
                            <Breadcrumbs className="hidden desk:block" items={pfad === '/' ? [{ label: 'Start' }] : [{ label: 'Start', href: '/' }, { label: titel }]} />
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                            <CommandPaletteButton items={befehle} placeholder="System, Aufgabe oder Seite suchen" />
                            <span className="hidden items-center gap-2 desk:flex">
                                <ViewWidthToggle value={ansicht} onChange={setAnsicht} />
                                <FullscreenButton />
                            </span>
                            <ColorSchemeToggle value={schema} onChange={setSchema} />
                            {/* Tooltips am rechten Rand rechtsbündig, sonst ragen sie aus dem Fenster */}
                            <span className="flex items-center gap-2 **:data-[slot=tooltip]:right-0 **:data-[slot=tooltip]:left-auto **:data-[slot=tooltip]:translate-x-0">
                                <ContrastToggle value={kontrast} onChange={setKontrast} />
                                <AppearanceButton />
                            </span>
                        </div>
                    </div>
                }
            >
                <div className="flex min-h-[calc(100dvh-3.25rem)] flex-col">
                    <main id="inhalt" tabIndex={-1} className={cn('grid w-full flex-1 content-start gap-6 p-4 outline-none sm:p-6 lg:p-8', breite, rand)}>
                        {seite}
                    </main>
                    <AppFooter
                        version={u.dienst}
                        stage={u.stufe}
                        versionHref={u.links.versionen}
                        helpHref={u.links.hilfe}
                        privacyHref={u.links.datenschutz ?? '/datenschutz'}
                        legalHref={u.links.rechtliches ?? '/rechtliches'}
                        links={[{ label: 'API', href: '/openapi.json' }, { label: 'Sitemap', href: '/sitemap' }]}
                        sourceUrl={u.links.quellcode}
                        sourceLicense="alle Rechte vorbehalten"
                        issuesUrl={u.links.fehler}
                        widthClassName={breite}
                        alignClassName={cn(rand, 'sm:px-6 lg:px-8')}
                    />
                </div>
            </SidebarLayout>
        </>
    );
}

function Laden() {
    const [u, setU] = useState<Uebersicht>();
    const [fehler, setFehler] = useState('');
    useEffect(() => {
        holen<Uebersicht>('/api/v1/connectors')
            .then((d) => {
                // frühere Adressen «/#escola»
                const alt = location.hash.slice(1);
                if (location.pathname === '/' && d.connectors.some((c) => c.name === alt)) history.replaceState(null, '', systemPfad(alt));
                setU(d);
            })
            .catch((f) => setFehler(text(f)));
    }, []);
    if (u) return <App u={u} />;
    return <main className="p-6">{fehler ? <Alert variant="destructive">{fehler}</Alert> : <Spinner showLabel label="Wird geladen …" />}</main>;
}

createRoot(document.getElementById('wurzel')!).render(location.pathname === RUECKWEG ? <MicrosoftRueckkehr /> : <Laden />);
