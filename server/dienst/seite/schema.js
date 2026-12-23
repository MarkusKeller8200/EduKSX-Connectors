// Vor dem ersten Zeichnen: Farbschema und Kontrast wie in allen EduKSX-Modulen (gleiche Schlüssel wie @eduksx/ui).
(function () {
  'use strict';
  const wurzel = document.documentElement;
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  function lesen(schluessel) {
    try { return window.localStorage.getItem(schluessel); } catch { return null; }
  }
  function schreiben(schluessel, wert) {
    try {
      if (wert === null) window.localStorage.removeItem(schluessel);
      else window.localStorage.setItem(schluessel, wert);
    } catch { /* gilt dann nur für diese Seite */ }
  }
  let schema = lesen('eduksx:farbschema');
  if (schema !== 'light' && schema !== 'dark') schema = 'system';
  let kontrast = lesen('eduksx:kontrast') === 'an';
  function anwenden() {
    const dunkel = schema === 'dark' || (schema === 'system' && system.matches);
    wurzel.classList.toggle('dark', dunkel);
    wurzel.classList.toggle('hell', !dunkel);
    if (kontrast) wurzel.setAttribute('data-kontrast', 'an');
    else wurzel.removeAttribute('data-kontrast');
  }
  anwenden();
  system.addEventListener('change', anwenden);
  window.eduksxDarstellung = {
    get schema() { return schema; },
    get kontrast() { return kontrast; },
    setzeSchema(s) { schema = s; schreiben('eduksx:farbschema', s); anwenden(); },
    setzeKontrast(k) { kontrast = k; schreiben('eduksx:kontrast', k ? 'an' : null); anwenden(); },
  };
})();
