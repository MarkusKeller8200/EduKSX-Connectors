// Vor dem ersten Zeichnen: Farbschema und Kontrast wie in allen EduKSX-Modulen (gleiche Schlüssel wie @eduksx/ui), damit
// nichts aufblitzt. Eigene Datei statt colorSchemeInitScript(), weil die Content-Security-Policy keine Skripte in der
// Seite erlaubt. Danach übernehmen useColorScheme und useContrast.
(function () {
  'use strict';
  try {
    const schema = localStorage.getItem('eduksx:farbschema');
    const dunkel = schema === 'dark' || (schema !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.classList.toggle('dark', dunkel);
    if (localStorage.getItem('eduksx:kontrast') === 'an') document.documentElement.setAttribute('data-kontrast', 'an');
  } catch { /* ohne Speicher gilt die Vorgabe */ }
})();
