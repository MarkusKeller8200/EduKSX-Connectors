import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Oberfläche des öffentlichen Dienstes (#339): gebaut als statische Dateien nach server/dienst/seite, ausgeliefert vom
// Dienst selbst. Für die Entwicklung: Dienst auf 8096 starten, dann «npm run dev».
const DIENST = process.env.DIENST_URL ?? 'http://127.0.0.1:8096';

export default defineConfig({
    plugins: [react(), tailwindcss()],
    build: {
        outDir: '../dienst/seite',
        emptyOutDir: true,
        assetsInlineLimit: 0, // keine data:-Adressen, die Content-Security-Policy erlaubt nur eigene Dateien
        chunkSizeWarningLimit: 900,
    },
    server: { proxy: { '^/(api/|openapi\\.json)': DIENST, '^/[a-z0-9]+/api/': DIENST } },
});
