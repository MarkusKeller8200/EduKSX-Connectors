import OperatorDetails from '@/components/operator-details';
import type { Operator } from '@/components/operator-details';
import Public, { Abschnitt } from '@/layouts/public';

/** Stimmt mit docs/DATENSCHUTZ.md überein; bei jeder Änderung an einer Bearbeitung im selben Pull Request nachführen. */
export default function Datenschutz({
    operator,
    auditDays,
    testRunDays,
}: {
    operator: Operator;
    auditDays: number;
    testRunDays: number;
}) {
    return (
        <Public
            title="Datenschutz"
            description="Welche Daten diese Testplattform speichert und wie lange."
        >
            <Abschnitt title="Kurz gesagt">
                <p>
                    Diese Testplattform ist nur für Entwicklerinnen und
                    Entwickler. Getestet wird mit erfundenen Personen. Wer kein
                    Konto hat, kann nur die Anmeldung, den Datenschutz und das
                    Impressum lesen.
                </p>
            </Abschnitt>
            <Abschnitt title="Was wir speichern">
                <ul className="list-disc space-y-2 pl-5">
                    <li>
                        <strong>Konto:</strong> Name, E-Mail-Adresse, Rolle und
                        die Angaben für die Anmeldung mit zwei Schritten.
                    </li>
                    <li>
                        <strong>Sitzung:</strong> Ein notwendiges Cookie hält
                        Sie angemeldet. Dazu speichern wir die IP-Adresse und
                        die Kennung des Browsers. Ohne Aktivität endet die
                        Sitzung.
                    </li>
                    <li>
                        <strong>Prüfspur:</strong> Wer wann welche Schnittstelle
                        aufgerufen hat, ohne den Inhalt. Wir löschen die
                        Einträge nach {auditDays} Tagen.
                    </li>
                    <li>
                        <strong>Sicherheitsprotokoll:</strong> zum Beispiel
                        Anmeldungen. Wir löschen es nach 365 Tagen.
                    </li>
                    <li>
                        <strong>Mailprotokoll:</strong> Empfänger, Zeit und
                        Ergebnis, ohne den Inhalt. Wir löschen es nach 90 Tagen.
                    </li>
                    <li>
                        <strong>Testfälle, Testläufe und Importe:</strong> Sie
                        enthalten erfundene Testdaten. Testläufe löschen wir
                        nach {testRunDays} Tagen, Testfälle bleiben, bis jemand
                        sie löscht. Importe sind verschlüsselt gespeichert.
                    </li>
                </ul>
            </Abschnitt>
            <Abschnitt title="Was wir nicht tun">
                <p>
                    Wir werten Ihr Verhalten nicht aus. Die Seite lädt nichts
                    von fremden Servern. Links auf GitHub öffnen sich erst, wenn
                    Sie darauf klicken.
                </p>
            </Abschnitt>
            <Abschnitt title="Ihre Rechte">
                <p>
                    Sie können fragen, welche Daten über Sie gespeichert sind,
                    und falsche Angaben berichtigen lassen. Wenden Sie sich an
                    den Kontakt für den Datenschutz. Es gilt das Gesetz über die
                    Information und den Datenschutz (IDG) des Kantons Zürich.
                </p>
            </Abschnitt>
            <Abschnitt title="Verantwortlich">
                <OperatorDetails operator={operator} />
            </Abschnitt>
        </Public>
    );
}
