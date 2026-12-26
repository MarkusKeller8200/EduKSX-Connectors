import { Alert, buildSitemap, Item, ItemList, Lead, Sitemap as Baum, type NavGroup, type SitemapPage } from '@eduksx/ui';
import type { ReactNode } from 'react';
import type { Connector, Uebersicht } from './dienst';
import { KURZ } from './dienste';
import { systemPfad } from './wege';

const LINK = 'underline underline-offset-4';
const Seite = ({ titel, lead, children }: { titel: string; lead: string; children: ReactNode }) => (
    <>
        <div className="grid gap-2">
            <h1 className="typo-h1">{titel}</h1>
            <Lead className="max-w-prose">{lead}</Lead>
        </div>
        {children}
    </>
);

type Gruppen = [string, Connector[]][];
const Systeme = ({ gruppen }: { gruppen: Gruppen }) =>
    gruppen.map(([titel, liste]) => (
        <section key={titel} className="grid gap-3">
            <h2 className="typo-h3">{titel}</h2>
            <ItemList label={titel}>
                {liste.map((c) => (
                    <Item key={c.name} title={c.titel} description={<span className="whitespace-normal">{KURZ[c.name] ?? c.beschreibung}</span>} href={systemPfad(c.name)} />
                ))}
            </ItemList>
        </section>
    ));

export function Start({ gruppen }: { gruppen: Gruppen }) {
    return (
        <Seite
            titel="Ein Zugang für alle Schulsysteme"
            lead="Ein System wählen und mit dem eigenen Konto anmelden. Danach lassen sich Personen, Gruppen und Dokumente überall gleich verwenden, oder jeder einzelne Endpunkt."
        >
            <Alert>
                Hier wird nichts gespeichert. Passwörter gehen einmal an das gewählte System, die Sitzung endet mit dem Abmelden, beim Schliessen dieser Seite oder nach 30 Minuten ohne
                Aktivität.{' '}
                <a className={LINK} href="/datenschutz">
                    Was mit den Daten geschieht
                </a>
            </Alert>
            <Systeme gruppen={gruppen} />
            <p>
                Für eigene Programme:{' '}
                <a className={LINK} href="/openapi.json">
                    Beschreibung der Schnittstelle (OpenAPI)
                </a>
            </p>
        </Seite>
    );
}

/** Seiten ohne Menüpunkt; das Menü selbst kommt aus der Seitenleiste. */
const OHNE_MENUE: SitemapPage[] = [
    { path: '/datenschutz', label: 'Datenschutz', reach: 'link', via: 'Fusszeile' },
    { path: '/rechtliches', label: 'Rechtliches', reach: 'link', via: 'Fusszeile' },
    { path: '/openapi.json', label: 'Beschreibung der Schnittstelle (OpenAPI)', reach: 'link', via: 'Fusszeile' },
];
export function Sitemap({ menue }: { menue: NavGroup[] }) {
    return (
        <Seite titel="Sitemap" lead="Alle Seiten auf einen Blick.">
            <Baum sections={buildSitemap(menue, { '/': OHNE_MENUE })} />
        </Seite>
    );
}

type Betrieb = Uebersicht['betrieb'];
const Punkt = ({ titel, children }: { titel: string; children: ReactNode }) => (
    <section className="grid max-w-prose gap-1">
        <h2 className="typo-h3">{titel}</h2>
        {children}
    </section>
);
/** Ohne Angabe der Betreiberin sind die beiden Texte ein Entwurf und werden so bezeichnet. */
const Betreiberin = ({ b }: { b: Betrieb }) => (
    <>
        {!b.betreiber && <Alert variant="warning">Entwurf: Die Betreiberin ist noch nicht eingetragen, der Text ist noch nicht freigegeben.</Alert>}
        <Punkt titel="Betreiberin und Kontakt">
            <p>{b.betreiber || 'Noch nicht festgelegt.'}</p>
            {b.kontakt && <p>Kontakt: {b.kontakt}</p>}
        </Punkt>
    </>
);
const Punkte = ({ liste }: { liste: [string, string][] }) =>
    liste.map(([titel, inhalt]) => (
        <Punkt key={titel} titel={titel}>
            <p>{inhalt}</p>
        </Punkt>
    ));

const DATENSCHUTZ: [string, string][] = [
    [
        'Wozu Daten bearbeitet werden',
        'Der Dienst verbindet eine Person mit einem Schulsystem, für das sie bereits ein Konto hat. Er bearbeitet Daten nur, um diese Anfragen auszuführen und den Dienst vor Missbrauch zu schützen.',
    ],
    [
        'Zugangsdaten',
        'Bei Escola, CMI und dem SL-Planer gehen Benutzername und Passwort einmal an das System und werden danach verworfen. Bei Systemen mit offizieller API bleiben die Angaben zur Anmeldung, auch Passwörter und Schlüssel, bis zum Ende der Sitzung im Arbeitsspeicher, um das Zugriffstoken zu erneuern. Mit dem Microsoft-Konto gibt man das Passwort nur bei Microsoft ein; hier liegen bis zum Ende der Sitzung einzig die Zugriffstoken.',
    ],
    [
        'Inhalte',
        'Der Dienst reicht Anfragen, Antworten und Dateien durch. Er hat keine Datenbank und schreibt keine Dateien. Listen aus Escola bleiben bis zu 10 Minuten im Arbeitsspeicher der eigenen Sitzung, damit Seiten schneller laden.',
    ],
    [
        'Dauer',
        'Eine Sitzung endet mit dem Abmelden, nach einer Zeit ohne Aktivität (üblich sind 30 Minuten), nach der Höchstdauer (üblich sind 8 Stunden) oder mit einem Neustart. Danach sind Zugang und Inhalte im Dienst gelöscht.',
    ],
    [
        'Protokoll',
        'Festgehalten werden Zeit, Methode, Muster des Pfads und Statuscode, vorgesehen sind 30 Tage. Namen, Kennungen und Inhalte gehören nicht ins Protokoll. Die Internetadresse liegt nur im Arbeitsspeicher, um zu viele Anfragen zu bremsen.',
    ],
    [
        'Wer Daten erhält',
        'Das gewählte System erhält die Anfragen und bearbeitet sie nach seinen eigenen Regeln. Einzelne Systeme haben ihren Sitz oder ihre Server im Ausland, zum Beispiel Microsoft, Jamf und Atlassian. Der Server dieses Dienstes steht bei Infomaniak in der Schweiz. Es gibt keine Werbung, keine Statistikdienste und keine Weitergabe an KI-Dienste.',
    ],
    [
        'Dieser Browser',
        'Das Sitzungstoken steht nur in dieser Seite, es gibt keine Cookies. Gemerkt werden einzig Einstellungen der Anzeige: Farbschema, Kontrast, Erscheinungsbild, Ansichtsbreite und Menü. Logindaten speichert nur der Passwortmanager, und nur, wenn man es dort bestätigt; der Eintrag enthält neben dem Benutzernamen auch das System und die Adresse der Schule.',
    ],
    [
        'Rechte',
        'Auskunft, Berichtigung und Löschung verlangt man bei der Stelle, die das jeweilige System führt, denn dieser Dienst hat keinen eigenen Bestand. Fragen zum Dienst gehen an den Kontakt oben. Für öffentliche Organe im Kanton Zürich gilt das Gesetz über die Information und den Datenschutz (IDG); Aufsicht ist die Datenschutzbeauftragte des Kantons Zürich.',
    ],
];
const RECHTLICHES: [string, string][] = [
    [
        'Wer den Dienst nutzen darf',
        'Systeme mit Personendaten stehen nur freigegebenen Schulen offen. Verwendet werden darf nur ein Konto, für das man selbst berechtigt ist.',
    ],
    [
        'Was erlaubt ist',
        'Es gilt, was das Konto im jeweiligen System darf, und die Bedingungen dieses Systems. Daten dürfen nur für den dienstlichen Zweck abgerufen werden. Wer etwas ändert, löscht oder versendet, ist dafür verantwortlich.',
    ],
    [
        'Schutz vor Missbrauch',
        'Der Dienst begrenzt die Zahl der Anfragen und Anmeldeversuche. Zugänge können jederzeit eingeschränkt oder beendet werden.',
    ],
    [
        'Verfügbarkeit und Haftung',
        'Der Dienst wird ohne Zusicherung der Verfügbarkeit bereitgestellt. Massgebend sind die Daten im jeweiligen System. Soweit das Gesetz es zulässt, ist die Haftung für Schäden aus der Nutzung ausgeschlossen.',
    ],
    [
        'Marken und Rechte an den Daten',
        'Escola, CMI, Microsoft, Jamf, Deepsign, ePost, SBB und weitere Namen gehören ihren Inhaberinnen. Der Dienst ist kein Angebot dieser Firmen. Für offene Daten gelten die Bedingungen der jeweiligen Quelle.',
    ],
    [
        'Quellcode',
        'Der Quellcode ist einsehbar, alle Rechte bleiben vorbehalten.',
    ],
    [
        'Anwendbares Recht',
        'Es gilt Schweizer Recht.',
    ],
];

export const Datenschutz = ({ b }: { b: Betrieb }) => (
    <Seite titel="Datenschutz" lead="Was mit den Daten geschieht, wenn jemand diesen Dienst verwendet.">
        <Betreiberin b={b} />
        <Punkte liste={DATENSCHUTZ} />
    </Seite>
);
export const Rechtliches = ({ b }: { b: Betrieb }) => (
    <Seite titel="Rechtliches" lead="Bedingungen für die Nutzung dieses Dienstes.">
        <Betreiberin b={b} />
        <Punkte liste={RECHTLICHES} />
    </Seite>
);
