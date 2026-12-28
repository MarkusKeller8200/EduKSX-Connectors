import OperatorDetails from '@/components/operator-details';
import type { Operator } from '@/components/operator-details';
import Public, { Abschnitt } from '@/layouts/public';

export default function Impressum({ operator }: { operator: Operator }) {
    return (
        <Public
            title="Impressum"
            description="Wer diese Testplattform betreibt."
        >
            <Abschnitt title="Betreiberin">
                <OperatorDetails operator={operator} />
            </Abschnitt>
            <Abschnitt title="Zweck">
                <p>
                    Diese Seite dient nur der Entwicklung. Entwicklerinnen und
                    Entwickler testen hier Schnittstellen. Es ist kein Angebot
                    für Schulen, Eltern oder Lernende.
                </p>
            </Abschnitt>
        </Public>
    );
}
