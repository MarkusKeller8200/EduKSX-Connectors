import { usePage } from '@inertiajs/react';
import { AppFooter } from '@eduksx/ui';
import InertiaLinks from '@/components/inertia-links';
import type { SharedProps } from '@/types/shared';

/** Fusszeile jeder Seite (MV8-O1, #299): fünf Links; ohne Adresse entfällt der Link. */
export default function PlatformFooter({
    widthClassName,
    alignClassName,
}: {
    widthClassName?: string;
    alignClassName?: string;
}) {
    const { version, links } = usePage<SharedProps>().props;

    return (
        <InertiaLinks className="contents">
            <AppFooter
                version={version.version}
                stage={version.stage}
                build={version.build ?? undefined}
                versionHref={links.version ?? undefined}
                privacyHref="/datenschutz"
                imprintHref="/impressum"
                sourceUrl={links.source ?? undefined}
                sourceLicense="alle Rechte vorbehalten"
                issuesUrl={links.issues ?? undefined}
                widthClassName={widthClassName}
                alignClassName={alignClassName}
            />
        </InertiaLinks>
    );
}
