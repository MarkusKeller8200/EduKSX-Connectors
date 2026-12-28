import { router, usePage } from '@inertiajs/react';
// EDX-UI:menue – erweitertes Sidebar-Menü aus @eduksx/ui (KONZEPT-BAUSTEINE 2.17a)
import {
    Alert,
    AppearanceButton,
    Badge,
    BrandWordmark,
    Breadcrumbs,
    cn,
    ColorSchemeToggle,
    ContrastToggle,
    SidebarLayout,
    SideNav,
    SideNavHeader,
    SideNavUser,
    SideNavVersion,
    useColorScheme,
    useContrast,
    useSidebar,
    useViewAlign,
    viewAlignClass,
} from '@eduksx/ui';
import type { NavGroup, NavLink } from '@eduksx/ui';
import {
    Activity,
    Cable,
    FlaskConical,
    LayoutDashboard,
    Mail,
    ScrollText,
    Upload,
    Users,
} from '@eduksx/ui/lucide';
import type { ReactNode } from 'react';
import EnvironmentBand from '@/components/environment-band';
import InertiaLinks from '@/components/inertia-links';
import PlatformFooter from '@/components/platform-footer';
import { can } from '@/lib/format';
import type { PlatformApi, SharedProps } from '@/types/shared';

const API_COLORS = [
    'var(--chart-1)',
    'var(--chart-2)',
    'var(--chart-3)',
    'var(--chart-5)',
];

/** Menü: Übersicht, je API die Gruppen der Endpunkte, Abläufe & Tests, Importe, Betrieb, System – je nach Recht. */
export function buildNav(apis: PlatformApi[], abilities: string[]): NavGroup[] {
    const groups: NavGroup[] = [
        {
            id: 'home',
            label: 'Übersicht',
            href: '/',
            icon: <LayoutDashboard aria-hidden size={18} />,
        },
    ];
    apis.forEach((api, index) => {
        const items: NavLink[] = [
            {
                id: `api-${api.name}`,
                label: 'Alle Endpunkte',
                href: `/apis/${api.name}`,
            },
            ...api.groups.map((g) => ({
                id: `api-${api.name}-${g.name}`,
                label: `${g.name} (${g.count})`,
                href: `/apis/${api.name}?gruppe=${encodeURIComponent(g.name)}`,
            })),
        ];
        groups.push({
            id: `apigroup-${api.name}`,
            label:
                api.mode === 'simulation'
                    ? api.title
                    : `${api.title} · ${api.mode === 'live_write' ? 'SCHREIBT' : 'Live'}`,
            short: api.title.replace(/-API$/, ''),
            color: API_COLORS[index % API_COLORS.length],
            icon: <Cable aria-hidden size={18} />,
            items,
        });
    });
    groups.push({
        id: 'tests',
        label: 'Abläufe & Tests',
        short: 'Tests',
        icon: <FlaskConical aria-hidden size={18} />,
        items: [
            { id: 'testfaelle', label: 'Testfälle', href: '/testfaelle' },
            { id: 'testlaeufe', label: 'Testläufe', href: '/testlaeufe' },
        ],
    });
    if (can(abilities, 'imports.write')) {
        groups.push({
            id: 'importe',
            label: 'Importe',
            icon: <Upload aria-hidden size={18} />,
            items: [
                {
                    id: 'importe-liste',
                    label: 'Alle Importe',
                    href: '/importe',
                },
                {
                    id: 'importe-escola',
                    label: 'Initialimport Escola',
                    href: '/importe?neu=escola',
                },
                {
                    id: 'importe-cmi',
                    label: 'Initialimport CMI',
                    href: '/importe?neu=cmi',
                },
            ],
        });
    }
    const betrieb: NavLink[] = [
        { id: 'verbindungen', label: 'Verbindungen', href: '/verbindungen' },
    ];
    if (can(abilities, 'audit.read')) {
        betrieb.push({
            id: 'protokoll',
            label: 'Protokoll',
            href: '/protokoll',
        });
    }
    groups.push({
        id: 'betrieb',
        label: 'Verbindungen & Protokoll',
        short: 'Betrieb',
        icon: <Activity aria-hidden size={18} />,
        items: betrieb,
    });
    const system: NavLink[] = [];
    if (can(abilities, 'mail.view')) {
        system.push({
            id: 'mail',
            label: 'Mail',
            href: '/mail',
            icon: <Mail aria-hidden size={16} />,
        });
    }
    if (can(abilities, 'users.manage')) {
        system.push({
            id: 'benutzer',
            label: 'Konten',
            href: '/benutzer',
            icon: <Users aria-hidden size={16} />,
        });
    }
    if (system.length) {
        groups.push({
            id: 'system',
            label: 'System',
            icon: <ScrollText aria-hidden size={18} />,
            items: system,
        });
    }

    return groups;
}

/** Eintrag zur aktuellen Adresse: genau (mit Abfrage), sonst längster passender Pfad. */
export function matchNav(
    groups: NavGroup[],
    url: string,
): { id: string; trail: { label: string; href?: string }[] } | null {
    const path = url.split('?')[0];
    let best: {
        id: string;
        trail: { label: string; href?: string }[];
        score: number;
    } | null = null;
    const visit = (
        items: NavLink[] | undefined,
        trail: { label: string; href?: string }[],
    ) => {
        for (const item of items ?? []) {
            const t = [...trail, { label: item.label, href: item.href }];
            if (item.href) {
                const exact = item.href === url ? 1000 : 0;
                // Einträge mit Abfrage (z. B. ?gruppe=) nur bei genauer Übereinstimmung
                const base = item.href.split('?')[0];
                const prefix =
                    (item.href.includes('?') && !exact) ||
                    !(path === base || path.startsWith(base + '/'))
                        ? -1
                        : base.length;
                const score = exact + prefix;
                if (prefix >= 0 && (!best || score > best.score)) {
                    best = { id: item.id, trail: t, score };
                }
            }
            visit(item.items, t);
        }
    };
    for (const g of groups) {
        if (g.href) {
            visit([{ id: g.id, label: g.label, href: g.href }], []);
        }
        visit(g.items, [{ label: g.label }]);
    }

    return best;
}

/** Rahmen aller angemeldeten Seiten: Seitenleiste aus @eduksx/ui, Umgebungsband, Pfad, Meldungen. */
export default function AppShell({
    title,
    children,
}: {
    title: string;
    children: ReactNode;
}) {
    const page = usePage<SharedProps>();
    const [scheme, setScheme] = useColorScheme();
    const [contrast, setContrast] = useContrast();
    const [align] = useViewAlign();
    const { auth, flash, version, links, platform, errors } = page.props;
    const fehler = errors?.import ?? errors?.mode;
    const apis = platform?.apis ?? [];
    const groups = buildNav(apis, auth?.can ?? []);
    const match = matchNav(groups, page.url);
    const live = apis.some((a) => a.mode !== 'simulation');

    return (
        <>
            <a
                href="#inhalt"
                className="sr-only bg-background text-sm focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:px-3 focus:py-2 focus:shadow-md"
            >
                Zum Inhalt springen
            </a>
            <SidebarLayout
                sheetTitle="Menü"
                header={
                    <InertiaLinks>
                        <SideNavHeader
                            brand={
                                <BrandWordmark
                                    brand="education"
                                    suffix="Connectors"
                                />
                            }
                            module="connect"
                            organization="Testplattform DEV"
                            homeHref="/"
                        />
                    </InertiaLinks>
                }
                nav={
                    <InertiaLinks>
                        <SideNav
                            groups={groups}
                            current={match?.id}
                            variant="flaeche"
                            storageKey="testplattform"
                        />
                    </InertiaLinks>
                }
                footer={
                    <>
                        {links.version ? (
                            <SideNavVersion
                                version={version.version}
                                build={version.build ?? undefined}
                                stage="DEV"
                                href={links.version}
                            />
                        ) : null}
                        {auth ? (
                            <SideNavUser
                                name={auth.user.name}
                                detail={auth.user.roleLabel}
                                items={[
                                    {
                                        id: 'abmelden',
                                        label: 'Abmelden',
                                        onSelect: () =>
                                            router.post('/abmelden'),
                                    },
                                ]}
                            />
                        ) : null}
                    </>
                }
                topbar={
                    <div className="flex min-h-9 items-center justify-between gap-2">
                        <InertiaLinks className="min-w-0">
                            <Trail trail={match?.trail ?? []} title={title} />
                        </InertiaLinks>
                        <div className="flex shrink-0 items-center gap-2">
                            {/* Auf dem Handy sagt es das Umgebungsband darunter */}
                            <Badge
                                variant={live ? 'warning' : 'info'}
                                className="max-sm:hidden"
                            >
                                {live ? 'Live verbunden' : 'Simulation'}
                            </Badge>
                            <ColorSchemeToggle
                                value={scheme}
                                onChange={setScheme}
                            />
                            <ContrastToggle
                                value={contrast}
                                onChange={setContrast}
                            />
                            <AppearanceButton />
                        </div>
                    </div>
                }
            >
                <div className="flex min-h-[calc(100dvh-3.25rem)] flex-col">
                    <EnvironmentBand apis={apis} />
                    <main
                        id="inhalt"
                        className={cn(
                            'flex w-full max-w-7xl flex-1 flex-col gap-6 p-4 sm:p-6',
                            viewAlignClass(align, true),
                        )}
                    >
                        {flash.status ? (
                            <Alert variant="success" announce>
                                {flash.status}
                            </Alert>
                        ) : null}
                        {flash.error ? (
                            <Alert variant="destructive" announce>
                                {flash.error}
                            </Alert>
                        ) : null}
                        {fehler ? (
                            <Alert variant="destructive" announce>
                                {fehler}
                            </Alert>
                        ) : null}
                        {children}
                    </main>
                    <p className="px-4 pb-3 text-xs text-muted-foreground sm:px-6">
                        Nur für Entwicklung · nur erfundene Testdaten und
                        Testobjekte
                    </p>
                    <PlatformFooter
                        widthClassName="max-w-7xl"
                        alignClassName={viewAlignClass(align, true)}
                    />
                </div>
            </SidebarLayout>
        </>
    );
}

function Trail({
    trail,
    title,
}: {
    trail: { label: string; href?: string }[];
    title: string;
}) {
    const sidebar = useSidebar();
    const url = usePage().url;
    const items = [...trail];
    const last = items[items.length - 1];
    // Seitentitel nur anhängen, wenn die Adresse nicht genau der letzte Eintrag ist
    if (!last || (last.label !== title && last.href !== url)) {
        items.push({ label: title });
    }

    return (
        <Breadcrumbs
            // Auf dem Handy nur die aktuelle Seite, sonst fehlt der Platz
            items={sidebar?.sheet ? items.slice(-1) : items}
            onMenu={
                sidebar
                    ? () =>
                          sidebar.sheet
                              ? sidebar.setOpenSheet(true)
                              : sidebar.toggle()
                    : undefined
            }
        />
    );
}
