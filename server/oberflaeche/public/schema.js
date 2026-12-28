// Vor dem ersten Zeichnen: Farbschema, Kontrast und Erscheinungsbild wie in allen EduKSX-Modulen (gleiche Schlüssel wie @eduksx/ui), damit
// nichts aufblitzt. Eigene Datei statt colorSchemeInitScript(), weil die Content-Security-Policy keine Skripte in der
// Seite erlaubt. Danach übernehmen useColorScheme, useContrast und AppearanceButton.
(function () {
  'use strict';
  try {
    const schema = localStorage.getItem('eduksx:farbschema');
    const dunkel = schema === 'dark' || (schema !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.classList.toggle('dark', dunkel);
    if (localStorage.getItem('eduksx:kontrast') === 'an') document.documentElement.setAttribute('data-kontrast', 'an');
    for (const [schluessel, attribut, muster] of [
      ['eduksx:stil', 'data-stil', /^(campus|buehne|clay)$/],
      ['eduksx:modul-symbole', 'data-symbole', /^(klar|campus-2d|buehne-flach|clay)$/],
      ['eduksx:theme', 'data-theme', /^(blau|violett|neutral)$/],
      ['eduksx:dichte', 'data-dichte', /^(kompakt|komfortabel)$/],
      ['eduksx:bewegung', 'data-bewegung', /^aus$/],
      ['eduksx:transparenz', 'data-transparenz', /^aus$/],
    ]) {
      const wert = localStorage.getItem(schluessel)?.replace(/^campus-3d$/, 'campus-2d'); // Campus 3D ist seit @eduksx/ui 0.18 nicht mehr wählbar
      if (wert && muster.test(wert)) document.documentElement.setAttribute(attribut, wert);
    }
  } catch { /* ohne Speicher gilt die Vorgabe */ }
})();
