import { router } from '@inertiajs/react';
import { createCoreMailClient, MailProblem } from '@eduksx/ui';
import type { MailClient, MailConnectionInput } from '@eduksx/ui';

/**
 * Pfad ohne Schrägstrich am Ende: `createCoreMailClient` ruft Übersicht und Anlegen als `…/` auf; ein Webserver
 * könnte das mit 301 umleiten, und aus POST würde GET. Ohne Regex.
 */
export function withoutTrailingSlash(url: string): string {
    const cut = [url.indexOf('?'), url.indexOf('#')]
        .filter((i) => i >= 0)
        .reduce((a, b) => Math.min(a, b), url.length);
    let path = url.slice(0, cut);
    while (path.length > 1 && path.endsWith('/')) {
        path = path.slice(0, -1);
    }

    return path + url.slice(cut);
}

const mailFetch: typeof fetch = (input, init) =>
    fetch(
        typeof input === 'string' ? withoutTrailingSlash(input) : input,
        init,
    );

/**
 * Client für die Mail-Verbindungen aus eduksx/core (#216): 423 (zweiter Faktor nicht frisch) führt zur Bestätigung,
 * 401/419 lädt die Seite neu. Der Fehler geht trotzdem weiter, damit die Komponente ihn zeigt.
 */
export function createPlatformMailClient(endpoint: string): MailClient {
    const inner = createCoreMailClient(endpoint, { fetch: mailFetch });

    function guard<A extends unknown[], R>(
        call: (...args: A) => Promise<R>,
    ): (...args: A) => Promise<R> {
        return async (...args: A) => {
            try {
                return await call(...args);
            } catch (error) {
                if (error instanceof MailProblem) {
                    if (error.status === 423) {
                        router.visit('/bestaetigen');
                        throw new MailProblem(
                            423,
                            'Bitte die Aktion mit dem Code aus der Authenticator-App bestätigen und danach wiederholen.',
                            'step_up',
                        );
                    }
                    if (error.status === 401 || error.status === 419) {
                        window.location.reload();
                    }
                }
                throw error;
            }
        };
    }

    return {
        overview: guard(() => inner.overview()),
        create: guard((input: MailConnectionInput) => inner.create(input)),
        update: guard((id: string, input: MailConnectionInput) =>
            inner.update(id, input),
        ),
        remove: guard((id: string) => inner.remove(id)),
        makeDefault: guard((id: string) => inner.makeDefault(id)),
        setActive: guard((id: string, active: boolean) =>
            inner.setActive(id, active),
        ),
        test: guard((id: string, to: string) => inner.test(id, to)),
    };
}
