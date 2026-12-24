// Wege innerhalb der Oberfläche. Ein Seitenwechsel lädt nie neu, sonst gingen die Sitzungstoken verloren.
import { useSyncExternalStore } from 'react';

const EIGENE = /^\/(?:$|systeme\/[a-z0-9]+$|sitemap$|datenschutz$|rechtliches$)/;
const abo = (z: () => void) => {
    window.addEventListener('popstate', z);
    return () => window.removeEventListener('popstate', z);
};
export const usePfad = () => useSyncExternalStore(abo, () => location.pathname);
export const systemPfad = (name: string) => `/systeme/${name}`;

export function gehen(pfad: string) {
    if (pfad === location.pathname) return;
    history.pushState(null, '', pfad);
    window.dispatchEvent(new PopStateEvent('popstate'));
    window.scrollTo(0, 0);
    document.getElementById('inhalt')?.focus({ preventScroll: true });
}

/** Alle Links (auch in Kopf- und Fusszeile aus @eduksx/ui) auf eigene Seiten ohne Neuladen öffnen. */
document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target instanceof Element ? e.target.closest('a') : null;
    if (!a || a.target === '_blank' || a.hasAttribute('download') || a.origin !== location.origin || a.hash || !EIGENE.test(a.pathname)) return;
    e.preventDefault();
    gehen(a.pathname);
});
