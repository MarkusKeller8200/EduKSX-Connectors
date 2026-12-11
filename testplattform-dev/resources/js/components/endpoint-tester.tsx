import { router } from '@inertiajs/react';
import {
    Alert,
    AlertDialog,
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    Checkbox,
    CodeBlock,
    Field,
    Input,
    NativeSelect,
    Textarea,
} from '@eduksx/ui';
import { useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import {
    download,
    exampleOf,
    fillPath,
    pathParams,
    pretty,
    writes,
} from '@/lib/endpoint';
import { MODE_LABELS } from '@/lib/format';
import { postForm } from '@/lib/http';
import type { CallResponse, Endpoint, Mode } from '@/types/shared';

type Props = {
    api: string;
    endpoint: Endpoint;
    mode: Mode;
    testObjects: string[];
    canCall: boolean;
    canSave: boolean;
};

const BLOCK_HINTS: Record<string, string> = {
    live_lesen:
        'Live lesen: Probelauf ankreuzen oder auf der Seite «Verbindungen» Live schreiben einschalten.',
    probelauf_noetig:
        'Zuerst denselben Aufruf mit «Probelauf» senden, dann ohne.',
    kein_testobjekt: 'Live schreiben ist nur mit Testobjekten erlaubt.',
    geplant: 'Dieser Endpunkt ist nur geplant.',
};

/**
 * Ein Endpunkt testen (#212): Pfad- und Abfrageparameter, JSON-Body bzw. Formular mit Dateien, Probelauf. Der Aufruf
 * geht immer über die Plattform (Schreibschutz, Protokoll); «Live schreiben» verlangt eine ausdrückliche Bestätigung.
 */
export default function EndpointTester({
    api,
    endpoint,
    mode,
    testObjects,
    canCall,
    canSave,
}: Props) {
    const schreibend = writes(endpoint);
    const pfadNamen = useMemo(() => pathParams(endpoint.path), [endpoint.path]);
    const queryParams = (endpoint.params ?? []).filter(
        (p) => p.in !== 'path' && p.in !== 'header',
    );
    const [pfad, setPfad] = useState<Record<string, string>>({});
    const [query, setQuery] = useState<Record<string, string>>({});
    const [body, setBody] = useState('');
    const [felder, setFelder] = useState<Record<string, string>>({});
    const [dateien, setDateien] = useState<Record<string, FileList | null>>({});
    const [probelauf, setProbelauf] = useState(true);
    const [laeuft, setLaeuft] = useState(false);
    const [antwort, setAntwort] = useState<CallResponse | null>(null);
    const [fehler, setFehler] = useState<string | null>(null);
    const [bestaetigen, setBestaetigen] = useState(false);
    const [testfallName, setTestfallName] = useState('');

    useEffect(() => {
        const p: Record<string, string> = {};
        for (const name of pfadNamen) {
            const param = endpoint.params?.find((x) => x.name === name);
            p[name] = exampleOf(param?.example ?? param?.default);
        }
        setPfad(p);
        const q: Record<string, string> = {};
        for (const param of queryParams) {
            if (param.default !== undefined) {
                q[param.name] = exampleOf(param.default);
            }
        }
        setQuery(q);
        setBody(
            endpoint.body !== undefined && !endpoint.form
                ? JSON.stringify(endpoint.body, null, 2)
                : '',
        );
        const f: Record<string, string> = {};
        for (const field of endpoint.form ?? []) {
            if (field.type !== 'file' && field.example !== undefined) {
                f[field.name] = exampleOf(field.example);
            }
        }
        setFelder(f);
        setDateien({});
        setAntwort(null);
        setFehler(null);
        setProbelauf(true);
        setTestfallName(endpoint.label.slice(0, 120));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [endpoint.id]);

    const fertigerPfad = fillPath(endpoint.path, pfad);
    const effektiveQuery = {
        ...query,
        ...(schreibend && endpoint.probelauf && probelauf
            ? { probelauf: 'true' }
            : {}),
    };

    const senden = async (confirmed: boolean) => {
        setLaeuft(true);
        setFehler(null);
        const data = new FormData();
        data.append('method', endpoint.method);
        data.append('path', fertigerPfad);
        for (const [k, v] of Object.entries(effektiveQuery)) {
            if (v !== '') {
                data.append(`query[${k}]`, v);
            }
        }
        if (endpoint.form) {
            for (const [k, v] of Object.entries(felder)) {
                if (v !== '') {
                    data.append(`fields[${k}]`, v);
                }
            }
            for (const [k, list] of Object.entries(dateien)) {
                for (const file of Array.from(list ?? [])) {
                    data.append(`files[${k}][]`, file);
                }
            }
        } else if (body.trim() !== '') {
            data.append('body', body);
        }
        if (confirmed) {
            data.append('confirmed', '1');
        }
        try {
            const r = await postForm<CallResponse & { message?: string }>(
                `/apis/${api}/aufruf`,
                data,
            );
            if (r.status === 419 || r.status === 401) {
                window.location.reload();

                return;
            }
            if (!r.data || r.data.status === undefined) {
                setFehler(
                    r.data?.message ??
                        `Die Plattform antwortete mit Status ${r.status}.`,
                );
                setAntwort(null);

                return;
            }
            setAntwort(r.data);
            if (r.data.blocked && r.data.code === 'bestaetigung_noetig') {
                setBestaetigen(true);
            }
        } catch {
            setFehler('Keine Antwort von der Plattform (Netzwerk).');
        } finally {
            setLaeuft(false);
        }
    };

    const submit = (event: FormEvent) => {
        event.preventDefault();
        void senden(false);
    };

    const speichern = () => {
        router.post(
            '/testfaelle',
            {
                name: testfallName || endpoint.label.slice(0, 120),
                api,
                method: endpoint.method,
                path: fertigerPfad,
                query: effektiveQuery,
                body: endpoint.form ? '' : body,
                expect_status: antwort?.status ?? 200,
            },
            { preserveScroll: true },
        );
    };

    const geplant = endpoint.status === 'planned';

    return (
        <Card>
            <CardHeader
                level={2}
                title={
                    <span className="flex flex-wrap items-center gap-2">
                        <Badge
                            variant={
                                endpoint.method === 'GET'
                                    ? 'info'
                                    : schreibend
                                      ? 'warning'
                                      : 'secondary'
                            }
                        >
                            {endpoint.method}
                        </Badge>
                        <code className="font-mono text-base break-all">
                            {endpoint.path}
                        </code>
                    </span>
                }
                description={endpoint.label}
            />
            <CardContent className="flex flex-col gap-4">
                <div className="flex flex-wrap gap-1">
                    {schreibend ? (
                        <Badge variant="warning">schreibt im Fremdsystem</Badge>
                    ) : (
                        <Badge variant="secondary">liest</Badge>
                    )}
                    {endpoint.probelauf ? (
                        <Badge variant="outline">Probelauf möglich</Badge>
                    ) : null}
                    {geplant ? (
                        <Badge variant="destructive">geplant</Badge>
                    ) : null}
                    {endpoint.status === 'partial' ? (
                        <Badge variant="outline">teilweise geprüft</Badge>
                    ) : null}
                    {endpoint.permission ? (
                        <Badge variant="outline">{endpoint.permission}</Badge>
                    ) : null}
                </div>
                {endpoint.note ? (
                    <p className="text-sm whitespace-pre-line text-muted-foreground">
                        {endpoint.note}
                    </p>
                ) : null}
                {schreibend && mode !== 'simulation' ? (
                    <Alert
                        variant={
                            mode === 'live_write' ? 'destructive' : 'warning'
                        }
                        title={MODE_LABELS[mode]}
                    >
                        {mode === 'live_write'
                            ? `Schreibt live. Nur Testobjekte (${testObjects.join(', ') || 'keine festgelegt'}), vorher derselbe Aufruf als Probelauf.`
                            : 'Schreibende Aufrufe nur als Probelauf.'}
                    </Alert>
                ) : null}
                <form onSubmit={submit} className="flex flex-col gap-4">
                    {pfadNamen.length ? (
                        <fieldset className="grid gap-3 sm:grid-cols-2">
                            <legend className="mb-2 text-sm font-semibold">
                                Pfad
                            </legend>
                            {pfadNamen.map((name) => (
                                <Field key={name} label={name} required>
                                    <Input
                                        value={pfad[name] ?? ''}
                                        onChange={(e) =>
                                            setPfad({
                                                ...pfad,
                                                [name]: e.target.value,
                                            })
                                        }
                                        list={
                                            testObjects.length
                                                ? `testobjekte-${api}`
                                                : undefined
                                        }
                                    />
                                </Field>
                            ))}
                            {testObjects.length ? (
                                <datalist id={`testobjekte-${api}`}>
                                    {testObjects.map((t) => (
                                        <option key={t} value={t} />
                                    ))}
                                </datalist>
                            ) : null}
                        </fieldset>
                    ) : null}
                    {queryParams.length ? (
                        <fieldset className="grid gap-3 sm:grid-cols-2">
                            <legend className="mb-2 text-sm font-semibold">
                                Abfrage
                            </legend>
                            {queryParams
                                .filter((p) => p.name !== 'probelauf')
                                .map((p) => (
                                    <Field
                                        key={p.name}
                                        label={p.name}
                                        hint={p.help}
                                        required={p.required}
                                    >
                                        {p.choices ? (
                                            <NativeSelect
                                                value={query[p.name] ?? ''}
                                                onChange={(e) =>
                                                    setQuery({
                                                        ...query,
                                                        [p.name]:
                                                            e.target.value,
                                                    })
                                                }
                                            >
                                                <option value="">–</option>
                                                {p.choices.map((c) => (
                                                    <option key={c} value={c}>
                                                        {c}
                                                    </option>
                                                ))}
                                            </NativeSelect>
                                        ) : (
                                            <Input
                                                value={query[p.name] ?? ''}
                                                placeholder={exampleOf(
                                                    p.example,
                                                )}
                                                onChange={(e) =>
                                                    setQuery({
                                                        ...query,
                                                        [p.name]:
                                                            e.target.value,
                                                    })
                                                }
                                            />
                                        )}
                                    </Field>
                                ))}
                        </fieldset>
                    ) : null}
                    {endpoint.form ? (
                        <fieldset className="grid gap-3 sm:grid-cols-2">
                            <legend className="mb-2 text-sm font-semibold">
                                Formular
                            </legend>
                            {endpoint.form.map((f) => (
                                <Field
                                    key={f.name}
                                    label={f.name}
                                    hint={f.help}
                                    required={f.required}
                                >
                                    {f.type === 'file' ? (
                                        <Input
                                            type="file"
                                            multiple={f.multiple}
                                            onChange={(e) =>
                                                setDateien({
                                                    ...dateien,
                                                    [f.name]: e.target.files,
                                                })
                                            }
                                        />
                                    ) : (
                                        <Input
                                            value={felder[f.name] ?? ''}
                                            onChange={(e) =>
                                                setFelder({
                                                    ...felder,
                                                    [f.name]: e.target.value,
                                                })
                                            }
                                        />
                                    )}
                                </Field>
                            ))}
                        </fieldset>
                    ) : endpoint.method !== 'GET' ? (
                        <Field
                            label="Body (JSON)"
                            hint="Nur erfundene Testdaten."
                        >
                            <Textarea
                                rows={8}
                                className="font-mono text-sm"
                                value={body}
                                onChange={(e) => setBody(e.target.value)}
                                spellCheck={false}
                            />
                        </Field>
                    ) : null}
                    {schreibend && endpoint.probelauf ? (
                        <Checkbox
                            label="Probelauf (nichts wird geschrieben)"
                            hint={
                                mode === 'live_write'
                                    ? 'Vor dem Schreiben derselbe Aufruf einmal als Probelauf.'
                                    : undefined
                            }
                            checked={probelauf}
                            onChange={(e) =>
                                setProbelauf(e.currentTarget.checked)
                            }
                        />
                    ) : null}
                    <p className="font-mono text-xs break-all text-muted-foreground">
                        {endpoint.method} {fertigerPfad}
                        {Object.keys(effektiveQuery).length
                            ? '?' +
                              new URLSearchParams(
                                  Object.entries(effektiveQuery).filter(
                                      ([, v]) => v !== '',
                                  ),
                              ).toString()
                            : ''}
                    </p>
                    <div className="flex flex-wrap gap-2">
                        <Button
                            type="submit"
                            loading={laeuft}
                            disabled={!canCall || geplant}
                        >
                            Senden
                        </Button>
                    </div>
                    {!canCall ? (
                        <p className="text-sm text-muted-foreground">
                            Ihre Rolle darf nur ansehen.
                        </p>
                    ) : null}
                </form>
                {fehler ? <Alert variant="destructive">{fehler}</Alert> : null}
                {antwort ? (
                    <section
                        aria-label="Antwort"
                        className="flex flex-col gap-3"
                        aria-live="polite"
                    >
                        <div className="flex flex-wrap items-center gap-2 text-sm">
                            <Badge
                                variant={
                                    antwort.ok
                                        ? 'success'
                                        : antwort.blocked
                                          ? 'warning'
                                          : 'destructive'
                                }
                            >
                                Status {antwort.status}
                            </Badge>
                            {antwort.blocked ? (
                                <Badge variant="outline">
                                    von der Plattform abgewiesen
                                </Badge>
                            ) : null}
                            <span className="text-muted-foreground">
                                {antwort.target} · {antwort.durationMs} ms ·{' '}
                                {antwort.size} Bytes
                            </span>
                        </div>
                        {antwort.blocked &&
                        antwort.code &&
                        BLOCK_HINTS[antwort.code] ? (
                            <Alert variant="warning">
                                {BLOCK_HINTS[antwort.code]}
                            </Alert>
                        ) : null}
                        {antwort.binary ? (
                            antwort.body ? (
                                <Button
                                    variant="outline"
                                    onClick={() =>
                                        download(
                                            antwort.body ?? '',
                                            antwort.fileName ?? 'antwort',
                                            antwort.contentType,
                                        )
                                    }
                                >
                                    Datei herunterladen ({antwort.contentType})
                                </Button>
                            ) : (
                                <Alert variant="info">
                                    Die Datei ist zu gross für die Anzeige.
                                </Alert>
                            )
                        ) : (
                            <CodeBlock
                                code={pretty(antwort.body, antwort.contentType)}
                                language="json"
                                title="Antwort"
                            />
                        )}
                        {antwort.truncated ? (
                            <p className="text-xs text-muted-foreground">
                                Gekürzt auf 2 MB.
                            </p>
                        ) : null}
                        {canSave ? (
                            <div className="flex flex-wrap items-end gap-2">
                                <Field label="Als Testfall speichern (erwarteter Status = dieser Status)">
                                    <Input
                                        value={testfallName}
                                        onChange={(e) =>
                                            setTestfallName(e.target.value)
                                        }
                                    />
                                </Field>
                                <Button variant="outline" onClick={speichern}>
                                    Speichern
                                </Button>
                            </div>
                        ) : null}
                    </section>
                ) : null}
            </CardContent>
            <AlertDialog
                open={bestaetigen}
                onOpenChange={setBestaetigen}
                title="Live schreiben bestätigen"
                description={`${endpoint.method} ${fertigerPfad} schreibt im Live-System. Nur mit Testobjekten.`}
                confirmLabel="Live schreiben"
                tone="destructive"
                onConfirm={() => senden(true)}
            />
        </Card>
    );
}
