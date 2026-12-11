/**
 * Anfragen ausserhalb von Inertia (Aufruf eines Endpunkts, #212): gleiche Herkunft, CSRF über das Cookie XSRF-TOKEN
 * von Laravel, Antwort nie aus dem Zwischenspeicher.
 */
export function xsrfToken(): string {
    const match = document.cookie
        .split('; ')
        .find((part) => part.startsWith('XSRF-TOKEN='));

    return match ? decodeURIComponent(match.slice('XSRF-TOKEN='.length)) : '';
}

export type JsonResult<T> = { status: number; ok: boolean; data: T | null };

export async function postForm<T>(
    url: string,
    body: FormData,
): Promise<JsonResult<T>> {
    const response = await fetch(url, {
        method: 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: {
            Accept: 'application/json',
            'X-Requested-With': 'XMLHttpRequest',
            'X-XSRF-TOKEN': xsrfToken(),
        },
        body,
    });
    let data: T | null = null;
    try {
        data = (await response.json()) as T;
    } catch {
        data = null;
    }

    return { status: response.status, ok: response.ok, data };
}
