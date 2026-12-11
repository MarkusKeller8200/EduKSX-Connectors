import { AuthLayout } from '@eduksx/ui';
import type { ReactNode } from 'react';

/** Anmeldeseiten: Gerüst aus @eduksx/ui in `<main>`, Hinweis «nur DEV». */
export default function Auth({
    title,
    children,
}: {
    title: string;
    children: ReactNode;
}) {
    return (
        <main className="min-h-dvh">
            <AuthLayout
                title={title}
                brand="education"
                suffix="Connectors"
                footer={
                    <p className="text-xs text-muted-foreground">
                        EduKSX-Connectors · Testplattform DEV · nur für
                        Entwicklerinnen und Entwickler
                    </p>
                }
            >
                {children}
            </AuthLayout>
        </main>
    );
}
