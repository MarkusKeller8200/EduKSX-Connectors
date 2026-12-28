import { Head, usePage } from '@inertiajs/react';
import { BrandWordmark, PageHeader } from '@eduksx/ui';
import type { ReactNode } from 'react';
import InertiaLinks from '@/components/inertia-links';
import PlatformFooter from '@/components/platform-footer';
import type { SharedProps } from '@/types/shared';

/** Seiten, die ohne Anmeldung lesbar sind (#299). */
export default function Public({
    title,
    description,
    children,
}: {
    title: string;
    description?: string;
    children: ReactNode;
}) {
    const { auth } = usePage<SharedProps>().props;

    return (
        <div className="flex min-h-dvh flex-col">
            <Head title={title} />
            <header className="border-b border-border">
                <InertiaLinks className="mx-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
                    <BrandWordmark brand="education" suffix="Connectors" />
                    <a
                        href={auth ? '/' : '/anmelden'}
                        className="text-sm underline underline-offset-4"
                    >
                        {auth ? 'Zur Übersicht' : 'Zur Anmeldung'}
                    </a>
                </InertiaLinks>
            </header>
            <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 p-4 sm:p-6">
                <PageHeader title={title} description={description} />
                {children}
            </main>
            <PlatformFooter widthClassName="max-w-3xl" />
        </div>
    );
}

export function Abschnitt({
    title,
    children,
}: {
    title: string;
    children: ReactNode;
}) {
    return (
        <section className="flex flex-col gap-2">
            <h2 className="text-lg font-semibold">{title}</h2>
            {children}
        </section>
    );
}
