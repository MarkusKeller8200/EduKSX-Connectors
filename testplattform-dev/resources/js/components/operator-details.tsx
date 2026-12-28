import { Alert } from '@eduksx/ui';

export type Operator = {
    name: string | null;
    address: string[];
    contact: string | null;
    privacyContact: string | null;
};

/** Angaben zur Betreiberin aus der Umgebung; was fehlt, steht als Hinweis statt als leeres Feld. */
export default function OperatorDetails({ operator }: { operator: Operator }) {
    const zeilen: [string, string[]][] = [
        ['Name', operator.name ? [operator.name] : []],
        ['Anschrift', operator.address],
        ['Kontakt', operator.contact ? [operator.contact] : []],
        [
            'Kontakt für den Datenschutz',
            operator.privacyContact ? [operator.privacyContact] : [],
        ],
    ];
    const vorhanden = zeilen.filter(([, werte]) => werte.length > 0);
    const fehlend = zeilen
        .filter(([, werte]) => werte.length === 0)
        .map(([name]) => name);

    return (
        <>
            {vorhanden.length > 0 ? (
                <dl className="grid gap-3 sm:grid-cols-[14rem_1fr]">
                    {vorhanden.map(([name, werte]) => (
                        <div key={name} className="contents">
                            <dt className="font-medium">{name}</dt>
                            <dd>
                                {werte.map((wert) => (
                                    <span key={wert} className="block">
                                        {wert}
                                    </span>
                                ))}
                            </dd>
                        </div>
                    ))}
                </dl>
            ) : null}
            {fehlend.length > 0 ? (
                <Alert variant="warning" title="Angaben fehlen">
                    Noch nicht eingetragen: {fehlend.join(', ')}. Die Angaben
                    trägt ein, wer diese Testplattform betreibt.
                </Alert>
            ) : null}
        </>
    );
}
