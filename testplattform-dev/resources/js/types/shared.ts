/** Gemeinsame Angaben aller Seiten (App\Http\Middleware\HandleInertiaRequests). */
export type Mode = 'simulation' | 'live_read' | 'live_write';

export type PlatformApi = {
    name: string;
    title: string;
    version: string;
    mode: Mode;
    writeUntil: string | null;
    writeScope: 'test_objects' | 'import' | null;
    writeReason: string | null;
    liveAvailable: boolean;
    mock: boolean;
    groups: { name: string; count: number }[];
    needsSession: boolean;
    sessionSince: number | null;
};

export type SharedProps = {
    name: string;
    auth: {
        user: { name: string; role: string; roleLabel: string };
        can: string[];
    } | null;
    flash: { status: string | null; error: string | null };
    version: { version: string; stage: string; build: string | null };
    links: {
        version: string | null;
        source: string | null;
        issues: string | null;
    };
    platform: { apis: PlatformApi[] } | null;
    errors: Record<string, string>;
};

export type Endpoint = {
    id: string;
    method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
    path: string;
    label: string;
    status?: 'full' | 'partial' | 'planned';
    group?: string;
    note?: string;
    effect?: string;
    danger?: boolean;
    probelauf?: boolean;
    permission?: string;
    params?: {
        name: string;
        in?: 'path' | 'query' | 'header';
        required?: boolean;
        example?: string | number | boolean;
        default?: string | number | boolean;
        help?: string;
        choices?: string[];
    }[];
    body?: unknown;
    fields?: {
        name: string;
        type?: string;
        required?: boolean;
        example?: unknown;
        help?: string;
    }[];
    form?: {
        name: string;
        type?: string;
        required?: boolean;
        multiple?: boolean;
        example?: unknown;
        help?: string;
    }[];
};

export type CallResponse = {
    status: number;
    ok: boolean;
    blocked: boolean;
    code: string | null;
    durationMs: number;
    contentType: string | null;
    fileName: string | null;
    binary: boolean;
    truncated: boolean;
    body: string | null;
    size: number;
    endpoint: string | null;
    target: string;
};

export type AuditRow = {
    id: number;
    at: string | null;
    user: string | null;
    api: string;
    target: string;
    event: string;
    method: string | null;
    endpoint: string | null;
    status: number | null;
    dryRun: boolean;
    writes: boolean;
    durationMs: number | null;
    note: string | null;
};
