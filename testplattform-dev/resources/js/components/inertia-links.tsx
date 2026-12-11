import { router } from '@inertiajs/react';
import type { MouseEvent, ReactNode } from 'react';

/**
 * Links der Bausteine aus `@eduksx/ui` (gewöhnliche `<a>`) über Inertia öffnen: gleiche Herkunft, linke Maustaste,
 * ohne Zusatztaste und ohne `target`. Alles andere bleibt dem Browser.
 */
export default function InertiaLinks({
    children,
    className,
}: {
    children: ReactNode;
    className?: string;
}) {
    const onClick = (event: MouseEvent<HTMLDivElement>) => {
        if (
            event.defaultPrevented ||
            event.button !== 0 ||
            event.metaKey ||
            event.ctrlKey ||
            event.shiftKey ||
            event.altKey
        ) {
            return;
        }
        const link = (event.target as HTMLElement).closest('a');
        if (!link || link.target || link.hasAttribute('download')) {
            return;
        }
        const url = new URL(link.href, window.location.href);
        if (url.origin !== window.location.origin) {
            return;
        }
        event.preventDefault();
        router.visit(url.pathname + url.search + url.hash);
    };

    return (
        <div className={className} onClickCapture={onClick}>
            {children}
        </div>
    );
}
