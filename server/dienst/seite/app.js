// Oberfläche des öffentlichen Dienstes. Sitzungstoken leben nur in dieser Seite (nie im Browser-Speicher); beim
// Schliessen der Seite meldet sie alle Sitzungen ab. Inhalte kommen nur als Text in die Seite, nie als HTML.
'use strict';

const $ = (id) => document.getElementById(id);
const zustand = { connectors: [], betrieb: {}, gewaehlt: null, sitzungen: new Map(), endpunkte: new Map(), links: {} };

// --------------------------------------------------------------------------------------------- Bausteine
function h(name, eigenschaften, ...kinder) {
  const e = document.createElement(name);
  for (const [k, v] of Object.entries(eigenschaften || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'value' || k === 'checked') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kinder.flat().filter((x) => x !== null && x !== undefined && x !== false));
  return e;
}

const SYMBOLE = { // Lucide (ISC): circle-check, circle-x, triangle-alert, info
  erfolg: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20', 'm9 12 2 2 4-4'],
  fehler: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20', 'm15 9-6 6', 'm9 9 6 6'],
  warnung: ['m21.7 18-8-14a2 2 0 0 0-3.5 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3', 'M12 9v4', 'M12 17h.01'],
  info: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20', 'M12 16v-4', 'M12 8h.01'],
};
function symbol(art) {
  const ns = 'http://www.w3.org/2000/svg';
  const s = document.createElementNS(ns, 'svg');
  for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '2',
    'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v);
  for (const d of SYMBOLE[art]) {
    const p = document.createElementNS(ns, 'path');
    p.setAttribute('d', d);
    s.append(p);
  }
  return s;
}
const meldung = (art, ...inhalt) =>
  h('div', { class: `meldung ${art}`, role: art === 'fehler' ? 'alert' : 'status' }, symbol(art), h('div', {}, ...inhalt));

let laufend = 0;
function eingabe(f, wert) {
  const id = `f${++laufend}`;
  const hilfe = [f.hilfe, f.beispiel && `z. B. ${f.beispiel}`].filter(Boolean).join(' – ');
  const gemeinsam = { id, name: f.name, class: 'feld', required: f.pflicht, 'aria-describedby': hilfe ? `${id}h` : null };
  let feld;
  if (f.auswahl) feld = h('select', gemeinsam, f.auswahl.map((o) => h('option', { value: o.wert }, o.label)));
  else if (f.typ === 'textarea') feld = h('textarea', { ...gemeinsam, spellcheck: 'false' });
  else {
    feld = h('input', { ...gemeinsam, type: f.typ === 'url' ? 'text' : f.typ || 'text', inputmode: f.typ === 'url' ? 'url' : null,
      autocomplete: f.typ === 'password' ? 'current-password' : f.name === 'benutzer' ? 'username' : 'off', spellcheck: 'false',
      autocapitalize: 'none' });
  }
  if (f.typ !== 'file') feld.value = wert ?? f.vorgabe ?? (f.auswahl ? f.auswahl[0].wert : '');
  return h('div', { class: f.typ === 'textarea' ? 'eingabe breit' : 'eingabe' },
    h('label', { for: id }, f.label, f.pflicht ? '' : h('span', { class: 'gedaempft' }, ' (freiwillig)')),
    feld, hilfe && h('small', { id: `${id}h` }, hilfe));
}
function haken(name, text, hilfe, an) {
  const id = `f${++laufend}`;
  return h('div', { class: 'haken' }, h('input', { type: 'checkbox', id, name, checked: Boolean(an) }),
    h('label', { for: id }, text), hilfe && h('small', {}, hilfe));
}
const werte = (formular) => {
  const aus = {};
  for (const e of formular.elements) {
    if (!e.name || e.type === 'checkbox' || e.type === 'file') continue;
    const w = e.type === 'password' ? e.value : e.value.trim();
    if (w !== '') aus[e.name] = w;
  }
  return aus;
};
async function beschaeftigt(knopf, arbeit) {
  if (knopf.getAttribute('aria-disabled') === 'true') return;
  knopf.setAttribute('aria-disabled', 'true');
  try { await arbeit(); } finally { knopf.removeAttribute('aria-disabled'); }
}

// --------------------------------------------------------------------------------------------- Aufrufe
class Fehler extends Error {
  constructor(status, text) { super(text); this.status = status; }
}
function fehlertext(d, status) {
  const t = d && d.detail;
  if (typeof t === 'string') return t;
  if (Array.isArray(t)) return t.map((x) => `${(x.loc || []).filter((l) => l !== 'body' && l !== 'query').join('.')}: ${x.msg}`).join(' / ');
  if (t && typeof t === 'object') return [t.meldung, ...(t.fehler || []).map(String)].filter(Boolean).join(' ');
  return (d && (d.meldung || d.title)) || `Die Schnittstelle meldet ${status}.`;
}
async function senden(methode, pfad, { token, json, inhalt, abfrage, roh } = {}) {
  const url = new URL(pfad, location.origin);
  if (url.origin !== location.origin) throw new Fehler(0, 'Ungültiger Pfad');
  for (const [k, v] of abfrage || []) if (v !== '' && v !== null && v !== undefined) url.searchParams.append(k, v);
  const kopf = {};
  if (token) kopf.Authorization = `Bearer ${token}`;
  if (json !== undefined) kopf['Content-Type'] = 'application/json';
  let r;
  try {
    r = await fetch(url, { method: methode, headers: kopf, body: json !== undefined ? JSON.stringify(json) : inhalt,
      credentials: 'omit', cache: 'no-store', redirect: 'error' });
  } catch { throw new Fehler(0, 'Der Dienst ist nicht erreichbar. Bitte die Verbindung prüfen und erneut versuchen.'); }
  if (roh) return r;
  if (r.status === 204) return null;
  const d = await r.json().catch(() => null);
  if (!r.ok) throw new Fehler(r.status, fehlertext(d, r.status));
  return d;
}
/** Aufruf mit der Sitzung des gewählten Systems; räumt eine abgelaufene Sitzung weg. */
async function mitSitzung(methode, pfad, mehr = {}) {
  const name = zustand.gewaehlt;
  const s = zustand.sitzungen.get(name);
  try {
    return await senden(methode, pfad, { ...mehr, token: s.token });
  } catch (e) {
    if (e.status === 401) await nachsehen(name, s);
    throw e;
  }
}
async function nachsehen(name, s) {
  const r = await senden('GET', '/api/v1/sessions/current', { token: s.token, roh: true }).catch(() => null);
  if (r && r.status === 401 && zustand.sitzungen.get(name) === s) {
    zustand.sitzungen.delete(name);
    systemeZeigen();
    if (zustand.gewaehlt === name) systemZeigen(meldung('warnung', 'Die Sitzung ist abgelaufen. Bitte neu anmelden.'));
  }
}
function speichern(blob, name) {
  const url = URL.createObjectURL(blob);
  h('a', { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
function dateiname(r, vorgabe) {
  const cd = r.headers.get('content-disposition') || '';
  const stern = /filename\*=UTF-8''([^;]+)/i.exec(cd);
  if (stern) try { return decodeURIComponent(stern[1]).replace(/[/\\]/g, '_'); } catch { /* Vorgabe */ }
  const einfach = /filename="?([^";]+)"?/i.exec(cd);
  return (einfach ? einfach[1] : vorgabe).replace(/[/\\]/g, '_');
}

// --------------------------------------------------------------------------------------------- Systeme
const GRUPPEN = [
  ['Schulverwaltung', ['escola', 'cmi', 'slplaner', 'lmvz']],
  ['Personal und Konten', ['clicktime', 'entra', 'ida']],
  ['Dokumente und Post', ['confluence', 'deepsign', 'epost']],
  ['Geräte', ['jamf', 'inventory360']],
  ['Öffentliche Daten', ['sbb', 'schulferien', 'geoadmin', 'glossary']],
];
const connector = (name) => zustand.connectors.find((c) => c.name === name);

function systemeZeigen() {
  const bekannt = new Set(GRUPPEN.flatMap(([, n]) => n));
  const rest = zustand.connectors.map((c) => c.name).filter((n) => !bekannt.has(n));
  const teile = [];
  for (const [titel, namen] of [...GRUPPEN, ['Weitere', rest]]) {
    const da = namen.map(connector).filter(Boolean);
    if (!da.length) continue;
    teile.push(h('h2', {}, titel), h('ul', {}, da.map((c) => h('li', {}, h('button', {
      type: 'button', 'aria-current': zustand.gewaehlt === c.name ? 'true' : null,
      onclick: () => { location.hash = c.name; } }, c.titel,
    zustand.sitzungen.get(c.name)?.zustand.status === 'angemeldet' && h('span', { class: 'verbunden' }, symbol('erfolg'), 'Angemeldet'))))));
  }
  $('systeme').replaceChildren(...teile);
  $('systemwahl').textContent = zustand.gewaehlt ? `System: ${connector(zustand.gewaehlt).titel}` : 'System wählen';
}
/** Auf schmalen Bildschirmen ist die Liste der Systeme eingeklappt, bis jemand sie öffnet. */
function navigation(offen) {
  $('systeme').classList.toggle('offen', offen);
  $('systemwahl').setAttribute('aria-expanded', String(offen));
}
function waehlen() {
  const name = location.hash.slice(1);
  if (name === 'inhalt') return;
  zustand.gewaehlt = connector(name) ? name : null;
  navigation(false);
  systemeZeigen();
  if (zustand.gewaehlt) systemZeigen();
  else if (name === 'datenschutz') datenschutzZeigen();
  else if (name === 'rechtliches') rechtlichesZeigen();
  else startZeigen();
  $('inhalt').focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function titel(text, ...unter) { document.title = `${text} – EduKSX-Connectors`; return h('div', { class: 'titel' }, h('h1', {}, text), ...unter); }

function startZeigen() {
  $('inhalt').replaceChildren(
    titel('Ein Zugang für alle Schulsysteme', h('p', {}, 'Links ein System wählen und mit dem eigenen Konto anmelden. '
      + 'Danach lassen sich Personen, Gruppen und Dokumente überall gleich verwenden, oder jeder einzelne Endpunkt.')),
    meldung('info', 'Hier wird nichts gespeichert. Passwörter gehen einmal an das gewählte System, die Sitzung endet mit dem '
      + 'Abmelden, beim Schliessen dieser Seite oder nach 30 Minuten ohne Aktivität. ', h('a', { href: '#datenschutz' }, 'Was mit den Daten geschieht')),
    h('p', {}, 'Für eigene Programme: ', h('a', { href: '/openapi.json' }, 'Beschreibung der Schnittstelle (OpenAPI)')));
}
const punkt = (t, ...d) => h('div', { class: 'titel' }, h('h2', {}, t), ...d.map((x) => h('p', {}, x)));
/** Ohne Angabe der Betreiberin sind die beiden Texte ein Entwurf und werden so bezeichnet. */
const entwurf = () => !zustand.betrieb.betreiber
  && meldung('warnung', 'Entwurf: Die Betreiberin ist noch nicht eingetragen, der Text ist noch nicht freigegeben.');
const betreiberin = () => punkt('Betreiberin und Kontakt', zustand.betrieb.betreiber || 'Noch nicht festgelegt.',
  ...(zustand.betrieb.kontakt ? [`Kontakt: ${zustand.betrieb.kontakt}`] : []));

function datenschutzZeigen() {
  $('inhalt').replaceChildren(...[titel('Datenschutz', h('p', {}, 'Was mit den Daten geschieht, wenn jemand diesen Dienst verwendet.')), entwurf(),
    betreiberin(),
    punkt('Wozu Daten bearbeitet werden', 'Der Dienst verbindet eine Person mit einem Schulsystem, für das sie bereits ein Konto hat. '
      + 'Er bearbeitet Daten nur, um diese Anfragen auszuführen und den Dienst vor Missbrauch zu schützen.'),
    punkt('Zugangsdaten', 'Bei Escola, CMI und dem SL-Planer gehen Benutzername und Passwort einmal an das System und werden danach verworfen. '
      + 'Bei Systemen mit offizieller API bleiben die Angaben zur Anmeldung, auch Passwörter und Schlüssel, bis zum Ende der Sitzung im Arbeitsspeicher, um das Zugriffstoken zu erneuern.'),
    punkt('Inhalte', 'Der Dienst reicht Anfragen, Antworten und Dateien durch. Er hat keine Datenbank und schreibt keine Dateien. '
      + 'Listen aus Escola bleiben bis zu 10 Minuten im Arbeitsspeicher der eigenen Sitzung, damit Seiten schneller laden.'),
    punkt('Dauer', 'Eine Sitzung endet mit dem Abmelden, nach einer Zeit ohne Aktivität (üblich sind 30 Minuten), nach der Höchstdauer (üblich sind 8 Stunden) oder mit einem Neustart. '
      + 'Danach sind Zugang und Inhalte im Dienst gelöscht.'),
    punkt('Protokoll', 'Festgehalten werden Zeit, Methode, Muster des Pfads und Statuscode, vorgesehen sind 30 Tage. Namen, Kennungen und Inhalte gehören nicht ins Protokoll. '
      + 'Die Internetadresse liegt nur im Arbeitsspeicher, um zu viele Anfragen zu bremsen.'),
    punkt('Wer Daten erhält', 'Das gewählte System erhält die Anfragen und bearbeitet sie nach seinen eigenen Regeln. Einzelne Systeme haben ihren Sitz oder ihre Server im Ausland, '
      + 'zum Beispiel Microsoft, Jamf und Atlassian. Der Server dieses Dienstes steht bei Infomaniak in der Schweiz. Es gibt keine Werbung, keine Statistikdienste und keine Weitergabe an KI-Dienste.'),
    punkt('Dieser Browser', 'Das Sitzungstoken steht nur in dieser Seite, es gibt keine Cookies. Gemerkt werden einzig Farbschema und Kontrast.'),
    punkt('Rechte', 'Auskunft, Berichtigung und Löschung verlangt man bei der Stelle, die das jeweilige System führt, denn dieser Dienst hat keinen eigenen Bestand. '
      + 'Fragen zum Dienst gehen an den Kontakt oben. Für öffentliche Organe im Kanton Zürich gilt das Gesetz über die Information und den Datenschutz (IDG); '
      + 'Aufsicht ist die Datenschutzbeauftragte des Kantons Zürich.')].filter(Boolean));
}

function rechtlichesZeigen() {
  $('inhalt').replaceChildren(...[titel('Rechtliches', h('p', {}, 'Bedingungen für die Nutzung dieses Dienstes.')), entwurf(),
    betreiberin(),
    punkt('Wer den Dienst nutzen darf', 'Systeme mit Personendaten stehen nur freigegebenen Schulen offen. Verwendet werden darf nur ein Konto, für das man selbst berechtigt ist.'),
    punkt('Was erlaubt ist', 'Es gilt, was das Konto im jeweiligen System darf, und die Bedingungen dieses Systems. Daten dürfen nur für den dienstlichen Zweck abgerufen werden. '
      + 'Wer etwas ändert, löscht oder versendet, ist dafür verantwortlich.'),
    punkt('Schutz vor Missbrauch', 'Der Dienst begrenzt die Zahl der Anfragen und Anmeldeversuche. Zugänge können jederzeit eingeschränkt oder beendet werden.'),
    punkt('Verfügbarkeit und Haftung', 'Der Dienst wird ohne Zusicherung der Verfügbarkeit bereitgestellt. Massgebend sind die Daten im jeweiligen System. '
      + 'Soweit das Gesetz es zulässt, ist die Haftung für Schäden aus der Nutzung ausgeschlossen.'),
    punkt('Marken und Rechte an den Daten', 'Escola, CMI, Microsoft, Jamf, Deepsign, ePost, SBB und weitere Namen gehören ihren Inhaberinnen. Der Dienst ist kein Angebot dieser Firmen. '
      + 'Für offene Daten gelten die Bedingungen der jeweiligen Quelle.'),
    punkt('Quellcode', 'Der Quellcode ist einsehbar, alle Rechte bleiben vorbehalten.'),
    punkt('Anwendbares Recht', 'Es gilt Schweizer Recht.')].filter(Boolean));
}

function systemZeigen(hinweis) {
  const c = connector(zustand.gewaehlt);
  const s = zustand.sitzungen.get(c.name);
  const kopf = titel(c.titel, h('p', {}, c.beschreibung));
  if (!s) $('inhalt').replaceChildren(kopf, ...[hinweis, anmeldeformular(c)].filter(Boolean));
  else if (s.zustand.status !== 'angemeldet') $('inhalt').replaceChildren(kopf, zweiterSchritt(c, s));
  else $('inhalt').replaceChildren(kopf, ...[hinweis].filter(Boolean), ...arbeitsbereich(c, s));
}

// --------------------------------------------------------------------------------------------- Anmeldung
function anmeldeformular(c) {
  const fehler = h('div', {});
  const felder = h('div', { class: 'stapel' });
  let art = c.anmeldung[0];
  const formular = h('form', { class: 'anmelden' });
  const zeigen = () => {
    const pflicht = art.felder.filter((f) => f.pflicht);
    const frei = art.felder.filter((f) => !f.pflicht);
    felder.replaceChildren(...[
      pflicht.length > 0 && h('div', { class: 'eingaben' }, pflicht.map((f) => eingabe(f))),
      frei.length > 0 && h('details', {}, h('summary', {}, 'Weitere Angaben'), h('div', { class: 'eingaben' }, frei.map((f) => eingabe(f)))),
      art.hinweis && h('p', { class: 'gedaempft' }, art.hinweis)].filter(Boolean));
  };
  const wahl = c.anmeldung.length > 1 && eingabe({ name: '', label: 'Anmeldeweg', pflicht: true,
    auswahl: c.anmeldung.map((a) => ({ wert: a.id, label: a.titel })) });
  if (wahl) wahl.querySelector('select').addEventListener('change', (e) => { art = c.anmeldung.find((a) => a.id === e.target.value); zeigen(); });
  zeigen();
  const knopf = h('button', { class: 'knopf' }, art.felder.length ? 'Anmelden' : 'Sitzung öffnen');
  formular.append(...[c.hinweis && h('p', {}, c.hinweis), wahl && h('div', { class: 'eingaben' }, wahl), felder,
    c.rechte.length > 0 && h('fieldset', {}, h('legend', {}, 'Was die Sitzung ausser Lesen darf'),
      c.rechte.map((r) => haken(`recht-${r.id}`, r.text))),
    fehler, h('div', { class: 'knoepfe' }, knopf)].filter(Boolean));
  formular.addEventListener('submit', (e) => {
    e.preventDefault();
    beschaeftigt(knopf, async () => {
      fehler.replaceChildren();
      const rechte = c.rechte.map((r) => r.id).filter((r) => formular.elements[`recht-${r}`].checked);
      try {
        const { token, ...rest } = await senden('POST', '/api/v1/sessions', { json: { connector: c.name, art: art.id, zugang: werte(formular), rechte } });
        zustand.sitzungen.set(c.name, { token, zustand: rest });
        systemeZeigen();
        if (zustand.gewaehlt === c.name) {
          systemZeigen(rest.status === 'angemeldet' && rest.geprueft === false && meldung('warnung',
            'Die Angaben liessen sich noch nicht prüfen. Ob sie stimmen, zeigt der erste Aufruf.'));
        }
      } catch (f) {
        fehler.replaceChildren(meldung('fehler', f.message));
        formular.querySelectorAll('input[type=password]').forEach((p) => { p.value = ''; });
      }
    });
  });
  return formular;
}

function zweiterSchritt(c, s) {
  const fehler = h('div', {});
  const methoden = (s.zustand.methoden || []).filter((m) => m.id);
  const formular = h('form', { class: 'anmelden' });
  const fertig = (d) => {
    s.zustand = { ...s.zustand, ...d };
    if (d.status === 'angemeldet') { systemeZeigen(); if (zustand.gewaehlt === c.name) systemZeigen(); }
  };
  const schritt = (knopf, methode, pfad, json, danach) => beschaeftigt(knopf, async () => {
    fehler.replaceChildren();
    try {
      fertig(await mitSitzung(methode, `/api/v1/sessions/current/2fa${pfad}`, { json }));
      if (danach) await danach();
    } catch (f) { if (zustand.sitzungen.has(c.name)) fehler.replaceChildren(meldung('fehler', f.message)); }
  });
  const ok = h('button', { class: 'knopf' }, 'Bestätigen');
  const code = eingabe({ name: 'code', label: 'Code', pflicht: true, hilfe: 'aus der Authentifizierungs-App oder per SMS' });
  Object.entries({ autocomplete: 'one-time-code', inputmode: 'numeric', pattern: '[0-9 ]{4,12}' }).forEach(([k, v]) => code.querySelector('input').setAttribute(k, v));
  const erneut = h('button', { type: 'button', class: 'knopf umriss', onclick: () => schritt(erneut, 'POST', '/resend', undefined,
    () => fehler.replaceChildren(meldung('erfolg', 'Der Code wurde erneut gesendet.'))) }, 'Code erneut senden');
  const app = h('button', { type: 'button', class: 'knopf umriss', onclick: () => schritt(app, 'POST', '/app', undefined, async () => {
    fehler.replaceChildren(meldung('info', 'Bitte die Anmeldung jetzt in der Escola-App bestätigen.'));
    for (let i = 0; i < 40 && app.isConnected; i += 1) {
      await new Promise((r) => { setTimeout(r, 3000); });
      if (!app.isConnected) return;
      const d = await mitSitzung('GET', '/api/v1/sessions/current/2fa/app');
      if (d.status === 'angemeldet') { fertig(d); return; }
    }
    if (app.isConnected) fehler.replaceChildren(meldung('warnung', 'Noch keine Bestätigung erhalten. Bitte erneut anfordern oder den Code eingeben.'));
  }) }, 'In der Escola-App bestätigen');
  const wahl = methoden.length > 1 && eingabe({ name: '', label: 'Methode', pflicht: true,
    auswahl: methoden.map((m) => ({ wert: m.id, label: m.label || m.name || m.id })) }, s.zustand.methode);
  if (wahl) wahl.querySelector('select').addEventListener('change', (e) => schritt(ok, 'POST', '/method', { methode: e.target.value }));
  formular.append(...[h('p', {}, `${c.titel} verlangt einen zweiten Schritt.`), h('div', { class: 'eingaben' }, ...[wahl, code].filter(Boolean)), fehler,
    h('div', { class: 'knoepfe' }, h('button', { type: 'button', class: 'knopf umriss', onclick: () => abmelden(c.name) }, 'Abbrechen'), erneut, app, ok)].filter(Boolean));
  formular.addEventListener('submit', (e) => { e.preventDefault(); schritt(ok, 'POST', '', { code: werte(formular).code }); });
  return formular;
}

async function abmelden(name) {
  const s = zustand.sitzungen.get(name);
  zustand.sitzungen.delete(name);
  systemeZeigen();
  if (zustand.gewaehlt === name) systemZeigen(s.zustand.status === 'angemeldet' && meldung('erfolg', 'Abgemeldet.'));
  await senden('DELETE', '/api/v1/sessions/current', { token: s.token }).catch(() => {});
}
window.addEventListener('pagehide', (e) => {
  if (e.persisted) return;
  for (const s of zustand.sitzungen.values()) {
    fetch('/api/v1/sessions/current', { method: 'DELETE', headers: { Authorization: `Bearer ${s.token}` }, keepalive: true }).catch(() => {});
  }
});

// --------------------------------------------------------------------------------------------- Arbeitsbereich
const RECHT_KURZ = { dokumente: 'Dokumente', schreiben: 'Schreiben', loeschen: 'Löschen', versand: 'Versand', schuetzenswert: 'Schützenswertes' };
function arbeitsbereich(c, s) {
  const rechte = ['Lesen', ...(s.zustand.rechte || []).map((r) => RECHT_KURZ[r])].join(', ');
  const spaetestens = new Date(Date.now() + s.zustand.spaetestens_in * 1000).toLocaleTimeString('de-CH', { hour: '2-digit', minute: '2-digit' });
  const leiste = h('div', { class: 'sitzung' },
    h('p', {}, symbol('erfolg'), `Angemeldet. Erlaubt: ${rechte}. Endet spätestens um ${spaetestens} Uhr.`),
    h('button', { type: 'button', class: 'knopf umriss', onclick: () => abmelden(c.name) }, 'Abmelden'));
  const flaeche = h('div', { class: 'stapel', role: 'tabpanel', id: 'flaeche', tabindex: '-1' });
  const ohneDienste = c.anmeldung.some((a) => a.id === s.zustand.art && !a.basisdienste);
  const dienste = ohneDienste ? [] : c.basisdienste.filter((d) => ANSICHTEN[d.id]);
  const reiter = [...dienste.map((d) => [d.titel, () => dienstAnsicht(c, s, d)]), [c.original ? 'Endpunkte' : 'Alle Endpunkte', () => endpunktAnsicht(c, s)],
    ...(c.original ? [['Offizielle API', () => originalAnsicht(c, s)]] : [])];
  const knoepfe = reiter.map(([text], i) => h('button', { type: 'button', role: 'tab', 'aria-controls': 'flaeche',
    onclick: () => oeffnen(i), onkeydown: (e) => {
      const ziel = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: reiter.length - 1 }[e.key];
      if (ziel === undefined) return;
      e.preventDefault();
      const n = (ziel + reiter.length) % reiter.length;
      oeffnen(n);
      knoepfe[n].focus();
    } }, text));
  async function oeffnen(i) {
    s.reiter = i;
    knoepfe.forEach((k, n) => { k.setAttribute('aria-selected', String(n === i)); k.tabIndex = n === i ? 0 : -1; });
    flaeche.replaceChildren(h('p', { class: 'gedaempft' }, 'Wird geladen …'));
    try { flaeche.replaceChildren(await reiter[i][1]()); } catch (f) { flaeche.replaceChildren(meldung('fehler', f.message)); }
  }
  oeffnen(Math.min(s.reiter || 0, reiter.length - 1));
  return [leiste, h('div', { class: 'reiter', role: 'tablist', 'aria-label': 'Aufgaben' }, knoepfe), flaeche];
}

const q = { name: 'q', label: 'Suche' };
const organisation = { name: 'organisation', label: 'Organisations-ID', pflicht: true };
const NAMEN = { id: 'ID', vorname: 'Vorname', nachname: 'Nachname', anzeige: 'Anzeigename', email: 'E-Mail', gruppe: 'Gruppe', art: 'Art', aktiv: 'Aktiv', name: 'Name',
  ort: 'Ort', ordner: 'Ordner', datum: 'Datum', status: 'Status', seriennummer: 'Seriennummer', modell: 'Modell', inventarnummer: 'Inventarnummer', zuletzt: 'Zuletzt gesehen',
  von: 'Von', ab: 'Ab', gleis: 'Gleis', nach: 'Nach', an: 'An', dauer: 'Dauer', umsteigen: 'Umsteigen', linien: 'Linien', bis: 'Bis', breite: 'Breite', laenge: 'Länge',
  abkuerzung: 'Abkürzung', beschreibung: 'Beschreibung' };
const ANSICHTEN = {
  'users.list': { liste: 'personen', felder: (c) => [...(c === 'lmvz' ? [organisation] : []), c === 'cmi' ? { name: 'q', label: 'Nachname', pflicht: true, hilfe: 'Nachname, Nachname Vorname oder E-Mail' } : q,
    ...(c === 'escola' ? [{ name: 'art', label: 'Art', auswahl: [{ wert: '', label: 'Alle' }, { wert: 'schueler', label: 'Schüler:innen' }, { wert: 'mitarbeitende', label: 'Lehrpersonen' }] }] : [])] },
  'users.create': { schreiben: 'Anlegen', felder: personFelder },
  'groups.list': { liste: 'gruppen', felder: (c) => (c === 'lmvz' ? [organisation, q] : [q]) },
  'documents.list': { liste: 'dokumente', felder: (c, d) => [...(d.person ? [{ name: 'person', label: d.person, pflicht: true }] : []),
    ...(c === 'escola' || c === 'epost' ? [{ name: 'ordner', label: 'Ordner', hilfe: 'leer = oberster Ordner' }] : []),
    ...(c === 'confluence' ? [{ name: 'ordner', label: 'Seiten-ID', hilfe: 'leer = alle Bereiche' }] : []),
    ...(c === 'cmi' ? [{ name: 'ordner', label: 'Dossier', hilfe: 'nur bei Kontakten mit mehreren Dossiers' }] : [])] },
  'documents.upload': { schreiben: 'Hochladen', felder: (c, d) => [...(d.person ? [{ name: 'person', label: d.person, pflicht: true }] : []), { name: 'datei', label: 'Datei', typ: 'file', pflicht: true },
    ...(c === 'deepsign' ? [] : c === 'confluence' ? [{ name: 'ordner', label: 'Seiten-ID', pflicht: true, hilfe: 'aus der Ansicht «Dokumente auflisten»' }] : [{ name: 'ordner', label: 'Ordner', hilfe: c === 'cmi' ? 'Pfad oder GUID' : 'leer = oberster Ordner' }]), ...(c === 'escola' || c === 'confluence' ? [] : [{ name: 'titel', label: 'Titel' }])] },
  'devices.list': { liste: 'geraete', felder: () => [q] },
  'connections.list': { liste: 'verbindungen', felder: () => [{ name: 'von', label: 'Von', pflicht: true, beispiel: 'Bülach' }, { name: 'nach', label: 'Nach', pflicht: true, beispiel: 'Zürich HB' },
    { name: 'datum', label: 'Datum', typ: 'date' }, { name: 'zeit', label: 'Zeit', typ: 'time' }] },
  'holidays.list': { liste: 'termine', felder: () => [{ name: 'kanton', label: 'Kanton', pflicht: true, vorgabe: 'ZH' }, { name: 'jahr', label: 'Jahr', typ: 'number', pflicht: true, vorgabe: String(new Date().getFullYear()) }] },
  'addresses.list': { liste: 'adressen', felder: () => [{ ...q, pflicht: true, label: 'Adresse oder Ort' }] },
  'terms.list': { liste: 'begriffe', felder: () => [{ ...q, label: 'Begriff' }] },
};
function personFelder(c) {
  const f = (name, label, mehr) => ({ name, label, pflicht: true, ...mehr });
  const art = f('art', 'Art', { auswahl: [{ wert: 'schueler', label: 'Schüler:in' }, { wert: 'person', label: 'Mitarbeitende oder andere Person' }] });
  const eigene = {
    escola: [art, f('geschlecht', 'Geschlecht', { auswahl: [{ wert: 'w', label: 'weiblich' }, { wert: 'm', label: 'männlich' }, { wert: 'd', label: 'divers' }] }), f('schulhaus', 'Schulhaus'),
      f('klasse_id', 'Klassen-ID', { pflicht: false, typ: 'number', hilfe: 'nur Schüler:innen; leer = ohne Klasse' }), f('rolle', 'Rolle', { pflicht: false, hilfe: 'Pflicht ausser bei Schüler:innen', beispiel: 'lehrperson' })],
    cmi: [f('fremdkey', 'Fremdschlüssel', { hilfe: 'ID im Quellsystem' }), f('email', 'E-Mail', { pflicht: false })],
    entra: [f('email', 'Anmeldename (E-Mail)'), f('startpasswort', 'Startpasswort', { typ: 'password', pflicht: false, hilfe: 'leer = wird erzeugt und einmal angezeigt' })],
    clicktime: [f('nummer', 'Personalnummer', { typ: 'number' }), f('email', 'E-Mail'), f('abteilung', 'Nummer der Abteilung')],
    lmvz: [organisation, f('email', 'E-Mail'), art],
  };
  return [f('vorname', 'Vorname'), f('nachname', 'Nachname'), ...(eigene[c] || [])];
}

function dienstAnsicht(c, s, d) {
  const a = ANSICHTEN[d.id];
  if (!d.rechte.every((r) => s.zustand.rechte.includes(r))) {
    return meldung('info', `Dafür braucht die Sitzung: ${d.rechte.map((r) => RECHT_KURZ[r]).join(', ')}. `,
      h('button', { type: 'button', class: 'knopf link', onclick: () => abmelden(c.name) }, 'Abmelden und neu anmelden'));
  }
  const ergebnis = h('div', { class: 'stapel', 'aria-live': 'polite' });
  const formular = h('form', {});
  const los = h('button', { class: 'knopf' }, a.schreiben || 'Anzeigen');
  const probe = a.schreiben && h('button', { type: 'button', class: 'knopf umriss', onclick: () => { if (formular.reportValidity()) ausfuehren(probe, true); } }, 'Nur prüfen');
  const ausfuehren = (knopf, probelauf) => beschaeftigt(knopf, async () => {
    ergebnis.replaceChildren(h('p', { class: 'gedaempft' }, 'Wird geladen …'));
    try {
      ergebnis.replaceChildren(...(a.schreiben ? await schreiben(c, d, formular, probelauf) : await lesen(c, d, a, formular, ergebnis)));
    } catch (f) { ergebnis.replaceChildren(meldung('fehler', f.message)); }
  });
  formular.append(h('div', { class: 'eingaben' }, a.felder(c.name, d).map((f) => eingabe(f))), h('div', { class: 'knoepfe' }, ...[probe, los].filter(Boolean)));
  formular.addEventListener('submit', (e) => { e.preventDefault(); ausfuehren(los, false); });
  return h('div', { class: 'stapel' }, formular, ergebnis);
}
async function schreiben(c, d, formular, probelauf) {
  const w = werte(formular);
  let r;
  if (d.id === 'documents.upload') {
    const daten = new FormData();
    daten.append('datei', formular.elements.datei.files[0]);
    r = await mitSitzung('POST', d.pfad, { inhalt: daten, abfrage: [...Object.entries(w), ['probelauf', probelauf]] });
  } else {
    for (const k of ['klasse_id', 'nummer']) if (k in w) w[k] = Number(w[k]);
    r = await mitSitzung('POST', d.pfad, { json: w, abfrage: [['probelauf', probelauf]] });
  }
  if (probelauf) return [meldung('info', r.hinweis || 'Geprüft, nichts geändert. Die Angaben sind vollständig.')];
  const was = d.id === 'documents.upload' ? `«${r.name}» ist hochgeladen` : `${r.vorname} ${r.nachname} ist angelegt`;
  return [meldung('erfolg', `${was}${r.id ? ` (ID ${r.id})` : ''}.`, ...(r.startpasswort ? [h('br'), 'Startpasswort, nur jetzt sichtbar: ', h('code', {}, r.startpasswort)] : []))];
}
/** Aktion «Dokumente» in einer Personenliste, sofern System und Rechte der Sitzung es zulassen. */
function dokumentAktion(c) {
  const dienst = c.basisdienste.find((x) => x.id === 'documents.list' && x.person);
  if (!dienst || !dienst.rechte.every((x) => zustand.sitzungen.get(c.name).zustand.rechte.includes(x))) return [];
  return [['Dokumente', async (z) => {
    document.querySelectorAll('[role=tab]')[c.basisdienste.filter((x) => ANSICHTEN[x.id]).indexOf(dienst)].click();
    await new Promise((ok) => { setTimeout(ok); });
    const f = document.querySelector('#flaeche form');
    f.elements.person.value = z.id;
    f.requestSubmit();
  }]];
}
async function lesen(c, d, a, formular, ziel) {
  const w = werte(formular);
  const r = await mitSitzung('GET', d.pfad, { abfrage: Object.entries(w) });
  const aktionen = [];
  if (d.id === 'groups.list' && c.basisdienste.some((x) => x.id === 'groups.members')) {
    aktionen.push(['Mitglieder', async (z) => {
      const m = await mitSitzung('GET', `/api/v1/services/groups/${encodeURIComponent(z.id)}/members`);
      ziel.replaceChildren(h('h2', {}, z.name || z.id), ...tabelle(m, 'personen', dokumentAktion(c)));
    }]);
  }
  if (d.id === 'documents.list' && c.basisdienste.some((x) => x.id === 'documents.download')) {
    aktionen.push(['Herunterladen', async (z) => {
      const antwort = await mitSitzung('GET', `/api/v1/services/documents/${encodeURIComponent(z.id)}/content`, { abfrage: [['person', w.person]], roh: true });
      if (!antwort.ok) throw new Fehler(antwort.status, fehlertext(await antwort.json().catch(() => null), antwort.status));
      speichern(await antwort.blob(), dateiname(antwort, z.name || 'dokument'));
    }]);
  }
  if (d.id === 'users.list') aktionen.push(...dokumentAktion(c));
  const ordner = (r.unterordner || []).map((u) => h('button', { type: 'button', class: 'knopf umriss', onclick: () => { formular.elements.ordner.value = u.id; formular.requestSubmit(); } }, u.name));
  return [...(r.ordner && r.ordner.pfad ? [h('p', {}, `Ordner: ${r.ordner.pfad}`)] : []), ...(ordner.length ? [h('div', { class: 'knoepfe', role: 'group', 'aria-label': ({ cmi: 'Dossiers', confluence: 'Bereiche und Seiten' })[c.name] || 'Unterordner' }, ordner)] : []),
    ...(ordner.length && !(r.dokumente || []).length ? c.name !== 'cmi' ? [] : [meldung('info', 'Zu diesem Kontakt gibt es mehrere Dossiers. Bitte eines wählen.')] : tabelle(r, a.liste, aktionen))];
}

const ARTEN = { schueler: 'Schüler:in', mitarbeitende: 'Mitarbeitende', person: 'Person', address: 'Adresse', zipcode: 'Ort', gg25: 'Gemeinde' };
function anzeige(k, v) {
  if (v === null || v === undefined || v === '') return '';
  if (typeof v === 'boolean') return v ? 'Ja' : 'Nein';
  if (Array.isArray(v)) return v.join(', ');
  if (k === 'art' && ARTEN[v]) return ARTEN[v];
  const t = String(v);
  if (/^\d{4}-\d{2}-\d{2}T/.test(t)) return new Date(t.replace(/([+-]\d{2})(\d{2})$/, '$1:$2')).toLocaleString('de-CH', { dateStyle: 'short', timeStyle: 'short' });
  if (/^\d{4}-\d{2}-\d{2}$/.test(t)) return t.split('-').reverse().join('.');
  const dauer = k === 'dauer' && /^(\d+)d(\d+):(\d+):/.exec(t);
  if (dauer) return `${Number(dauer[1]) * 24 + Number(dauer[2])} h ${dauer[3]} min`;
  return t;
}
function tabelle(r, name, aktionen = []) {
  const zeilen = r[name] || [];
  if (!zeilen.length) return [meldung('info', 'Keine Einträge gefunden. Die Suche anpassen oder leer lassen.')];
  const spalten = Object.keys(zeilen[0]).filter((k) => k !== 'url' && zeilen.some((z) => z[k] !== null && z[k] !== '' && !(Array.isArray(z[k]) && !z[k].length)));
  const csv = () => {
    const feld = (v, k = '') => { const t = anzeige(k, v); return `"${(/^[=+\-@\t]/.test(t) ? `'${t}` : t).replaceAll('"', '""')}"`; };
    const text = [spalten.map((k) => feld(NAMEN[k] || k)), ...zeilen.map((z) => spalten.map((k) => feld(z[k], k)))].map((x) => x.join(';')).join('\r\n');
    speichern(new Blob([`\ufeff${text}`], { type: 'text/csv;charset=utf-8' }), `${r.connector}-${name}.csv`);
  };
  const melden = h('div', { role: 'status' });
  return [h('div', { class: 'ergebnis-kopf' },
    h('p', {}, r.gekuerzt ? `${zeilen.length} von ${r.anzahl} Einträgen. Die Suche eingrenzen, um den Rest zu sehen.` : `${r.anzahl} ${r.anzahl === 1 ? 'Eintrag' : 'Einträge'}`),
    h('button', { type: 'button', class: 'knopf umriss', onclick: csv }, 'Als CSV speichern')), melden,
  h('div', { class: 'tabelle', tabindex: '0', role: 'region', 'aria-label': 'Ergebnis' }, h('table', {},
    h('thead', {}, h('tr', {}, spalten.map((k) => h('th', { scope: 'col' }, NAMEN[k] || k)), aktionen.length > 0 && h('th', { scope: 'col' }, 'Aktion'))),
    h('tbody', {}, zeilen.map((z) => h('tr', {}, spalten.map((k) => h('td', {}, anzeige(k, z[k]))), aktionen.length > 0 && h('td', {}, aktionen.map(([text, fn]) => {
      const knopf = h('button', { type: 'button', class: 'knopf link', 'aria-label': `${text}: ${z.name || z.anzeige || z.id}`, onclick: () => beschaeftigt(knopf, async () => {
        melden.replaceChildren();
        try { await fn(z); } catch (f) { melden.replaceChildren(meldung('fehler', f.message)); }
      }) }, text);
      return knopf;
    }))))))), ];
}

// --------------------------------------------------------------------------------------------- Alle Endpunkte
function erweitern(c, s) {
  if (s.zustand.modus !== 'erweitert') {
    const knopf = h('button', { type: 'button', class: 'knopf', onclick: () => beschaeftigt(knopf, async () => {
      s.zustand = { ...s.zustand, ...await mitSitzung('PATCH', '/api/v1/sessions/current', { json: { modus: 'erweitert' } }) };
      systemZeigen();
    }) }, 'Erweiterten Modus einschalten');
    return h('div', { class: 'stapel' }, h('p', {}, `Im erweiterten Modus steht jeder Endpunkt von ${c.titel} zur Verfügung. Es gelten dieselben Rechte wie bei der Anmeldung.`), h('div', { class: 'knoepfe' }, knopf));
  }
  return null;
}
/** Zweispaltige Ansicht: links Suche und Trefferliste, rechts der gewählte Aufruf. `suchen` liefert Gruppen [Titel, Einträge]. */
function auswahlAnsicht(label, eintrag, detailVon) {
  const detail = h('div', { class: 'stapel' }, h('p', { class: 'gedaempft' }, 'Zuerst einen Endpunkt aus der Liste wählen.'));
  const liste = h('div', { class: 'treffer' });
  let aktiv = null;
  const waehle = (e, knopf) => {
    aktiv = e;
    liste.querySelectorAll('[aria-current]').forEach((x) => x.removeAttribute('aria-current'));
    knopf.setAttribute('aria-current', 'true');
    detail.replaceChildren(detailVon(e));
    if (matchMedia('(max-width: 60rem)').matches) detail.scrollIntoView({ block: 'start' });
  };
  const fuellen = (gruppen, fuss) => liste.replaceChildren(...(gruppen.length ? gruppen.flatMap(([g, es]) => [g && h('h2', {}, g), h('ul', {}, es.map((e) => h('li', {},
    h('button', { type: 'button', 'aria-current': e === aktiv ? 'true' : null, onclick: (ev) => waehle(e, ev.currentTarget) }, ...eintrag(e)))))])
    : [h('p', { class: 'gedaempft' }, 'Kein Endpunkt passt zur Suche.')]).filter(Boolean), ...(fuss ? [fuss] : []));
  const suche = eingabe({ name: 'suche', label, pflicht: true });
  const feld = suche.querySelector('input');
  return { feld, fuellen, liste, ansicht: (...mehr) => h('div', { class: 'endpunkte' }, h('div', { class: 'endpunktliste' }, suche, ...mehr, liste), detail) };
}
async function endpunktAnsicht(c, s) {
  const zuerst = erweitern(c, s);
  if (zuerst) return zuerst;
  if (!zustand.endpunkte.has(c.name)) zustand.endpunkte.set(c.name, (await senden('GET', `/api/v1/connectors/${c.name}/endpoints`)).endpunkte);
  const alle = zustand.endpunkte.get(c.name).filter((e) => !e.path.includes('/api/v1/original'));
  const a = auswahlAnsicht(`Suche in ${alle.length} Endpunkten`, (e) => [h('span', { class: 'methode' }, e.method), h('span', {}, ohneMarken(e.label))], endpunkt);
  const zeigen = (suche) => {
    const worte = suche.toLowerCase().split(/\s+/).filter(Boolean);
    const treffer = alle.filter((e) => { const t = `${e.method} ${e.path} ${e.label} ${e.group || ''}`.toLowerCase(); return worte.every((w) => t.includes(w)); });
    const gruppen = Map.groupBy ? Map.groupBy(treffer, (e) => e.group || 'Weitere') : treffer.reduce((m, e) => m.set(e.group || 'Weitere', [...(m.get(e.group || 'Weitere') || []), e]), new Map());
    a.fuellen([...gruppen]);
  };
  a.feld.addEventListener('input', () => zeigen(a.feld.value));
  zeigen('');
  return a.ansicht();
}

/** Jeder offizielle Aufruf des Herstellers unter seinem Originalpfad; gesucht wird im Dienst, weil die Listen gross sind. */
async function originalAnsicht(c, s) {
  const zuerst = erweitern(c, s);
  if (zuerst) return zuerst;
  const holen = (suche, ab = 0) => senden('GET', `/api/v1/connectors/${c.name}/original`, { abfrage: [['suche', suche], ['ab', ab], ['anzahl', 60]] });
  const anfang = await holen('');
  const zahl = (n) => n.toLocaleString('de-CH');
  const a = auswahlAnsicht(`Suche in ${zahl(anfang.gesamt)} offiziellen Aufrufen`, (e) => [h('span', { class: 'methode' }, e.methode), h('span', {}, e.titel || e.pfad, h('span', { class: 'pfad' }, e.pfad))],
    (e) => originalAufruf(e, s, c));
  let lauf = 0;
  let geladen = [];
  const zeigen = (d) => {
    geladen = [...geladen, ...d.aufrufe];
    const rest = d.treffer - geladen.length;
    const mehr = rest > 0 && h('button', { type: 'button', class: 'mehr', onclick: async () => { const nr = lauf; const n = await holen(a.feld.value, geladen.length); if (nr === lauf) zeigen(n); } }, `Weitere anzeigen (noch ${zahl(rest)})`);
    a.fuellen(geladen.length ? [[`${zahl(d.treffer)} Treffer`, geladen]] : [], mehr);
  };
  zeigen(anfang);
  let warte;
  a.feld.addEventListener('input', () => {
    clearTimeout(warte);
    const nr = ++lauf;
    warte = setTimeout(async () => {
      try { const d = await holen(a.feld.value.trim()); if (nr === lauf) { geladen = []; zeigen(d); a.liste.scrollTop = 0; } } catch (f) { if (nr === lauf) a.liste.replaceChildren(meldung('fehler', f.message)); }
    }, 250);
  });
  return a.ansicht();
}
/** Eintrag aus dem Verzeichnis des Herstellers als Endpunkt für das Formular. */
function originalAufruf(e, s, c) {
  const fehlt = e.rechte.filter((r) => r !== 'lesen' && !s.zustand.rechte.includes(r));
  if (e.rechte.includes('gesperrt')) return h('div', { class: 'stapel' }, h('div', { class: 'titel' }, h('h2', {}, 'Gesperrter Aufruf'), h('p', { class: 'pfad' }, `${e.methode} ${e.pfad}`)), meldung('info', e.titel));
  const hinweis = fehlt.length > 0 && meldung('info', `Dafür braucht die Sitzung: ${fehlt.map((r) => RECHT_KURZ[r]).join(', ')}. `,
    h('button', { type: 'button', class: 'knopf link', onclick: () => abmelden(c.name) }, 'Abmelden und neu anmelden'));
  const schreibt = e.rechte.some((r) => ['schreiben', 'loeschen', 'versand'].includes(r));
  const inhalt = e.methode !== 'GET' && (e.methode !== 'DELETE' || e.felder.length > 0 || e.inhalt !== 'json') ? { art: e.inhalt, felder: e.felder } : null;
  return endpunkt({ method: e.methode, path: e.aufruf, label: e.titel || e.pfad, effect: schreibt ? 'write' : 'read', probelauf: schreibt, inhalt, hinweis, params: e.parameter.map((p) => ({ name: p.name, in: 'query', required: p.pflicht })),
    zusatz: true });
}
const INHALTE = { json: ['JSON', 'application/json'], xml: ['XML', 'application/xml'], formular: ['Formular (name=wert, eine Angabe pro Zeile)', 'application/x-www-form-urlencoded'], datei: ['Datei', ''] };
/** Felder für den Inhalt eines offiziellen Aufrufs; die Beschreibungen nennen die Art nicht immer richtig, darum wählbar. */
function inhaltsFelder(i) {
  const pflicht = i.felder.filter((f) => f.pflicht).map((f) => f.name);
  const namen = i.felder.map((f) => f.name + (f.pflicht ? '*' : '')).join(', ');
  const vorlage = { json: pflicht.length ? JSON.stringify(Object.fromEntries(pflicht.map((n) => [n, ''])), null, 2) : '', formular: pflicht.map((n) => `${n}=`).join('\n') }[i.art] || '';
  const text = eingabe({ name: 'inhalt', label: 'Inhalt', typ: 'textarea', pflicht: false, vorgabe: vorlage, hilfe: namen && `Felder (* Pflicht): ${namen}` });
  const datei = [eingabe({ name: 'inhalt-datei', label: 'Datei', typ: 'file' }),
    eingabe({ name: 'inhalt-teil', label: 'Name des Formularteils', vorgabe: (i.felder.find((f) => /file/i.test(f.name)) || {}).name || '', hilfe: 'leer = Datei ohne Formular senden' })];
  const art = eingabe({ name: 'inhalt-art', label: 'Art des Inhalts', pflicht: true, vorgabe: i.art, auswahl: Object.entries(INHALTE).map(([wert, [label]]) => ({ wert, label })) });
  const wahl = art.querySelector('select');
  const zeigen = () => { text.hidden = wahl.value === 'datei'; datei.forEach((d) => { d.hidden = wahl.value !== 'datei'; }); };
  wahl.addEventListener('change', zeigen);
  zeigen();
  return [art, ...datei, text];
}
function inhaltLesen(formular) {
  const el = formular.elements;
  const art = el['inhalt-art'].value;
  const text = el.inhalt.value.trim();
  if (art === 'datei') {
    const d = el['inhalt-datei'].files[0];
    const teil = el['inhalt-teil'].value.trim();
    if (!d || !teil) return d ? { inhalt: d } : {};
    const f = new FormData();
    f.append(teil, d);
    return { inhalt: f };
  }
  if (!text) return {};
  if (art === 'json') { try { return { json: JSON.parse(text) }; } catch { throw new Fehler(0, 'Der Inhalt ist kein gültiges JSON.'); } }
  if (art === 'formular') return { inhalt: new URLSearchParams(text.split('\n').filter((z) => z.trim()).map((z) => { const n = z.indexOf('='); return n < 0 ? [z.trim(), ''] : [z.slice(0, n).trim(), z.slice(n + 1).trim()]; })) };
  return { inhalt: new Blob([text], { type: INHALTE[art][1] }) };
}
const ohneMarken = (t) => t.replaceAll('`', '').replaceAll('**', '');
function werteliste(p) {
  const w = p.choices || (typeof p.default === 'boolean' || ['true', 'false'].includes(p.default) ? ['true', 'false'] : null);
  return w && [...(p.required || p.default !== undefined ? [] : [{ wert: '', label: '–' }]), ...w.map((x) => ({ wert: String(x), label: String(x) }))];
}
function endpunkt(e) {
  const schreibt = e.method !== 'GET' && e.effect !== 'read';
  const antwort = h('div', { class: 'stapel', 'aria-live': 'polite' });
  const formular = h('form', {});
  const inPfad = [...e.path.matchAll(/\{([^}]+)\}/g)].map((m) => m[1]);
  const params = [...inPfad.filter((n) => !(e.params || []).some((p) => p.name === n)).map((name) => ({ name, in: 'path', required: true })), ...(e.params || []).filter((p) => p.in !== 'header')];
  const felder = params.map((p) => eingabe({ name: `p:${p.name}`, label: p.name, pflicht: Boolean(p.required), hilfe: p.help, beispiel: p.example, vorgabe: p.default,
    auswahl: werteliste(p) }));
  const teile = (e.form || []).map((f) => eingabe({ name: `t:${f.name}`, label: f.name, typ: f.type === 'file' ? 'file' : 'text', pflicht: Boolean(f.required), hilfe: f.help, vorgabe: '' }));
  if (e.zusatz) felder.push(eingabe({ name: 'weitere', label: 'Weitere Parameter', hilfe: 'wie in der Adresse: name=wert&name=wert' }));
  if (e.inhalt) teile.push(...inhaltsFelder(e.inhalt));
  else if (e.zusatz) { /* ohne Inhalt */ }
  else if (e.body !== undefined) teile.push(eingabe({ name: 'body', label: 'Inhalt (JSON)', typ: 'textarea', pflicht: false, vorgabe: JSON.stringify(e.body, null, 2) }));
  else if (!e.form && ['POST', 'PUT', 'PATCH'].includes(e.method)) teile.push(eingabe({ name: 'roh', label: 'Datei als Inhalt', typ: 'file' }));
  const senk = h('button', { class: 'knopf' }, 'Senden');
  formular.append(...[(felder.length || teile.length) > 0 && h('div', { class: 'eingaben' }, felder, teile), e.probelauf && haken('probelauf', 'Probelauf', 'Zeigt nur, was geschehen würde.', true), h('div', { class: 'knoepfe' }, senk)].filter(Boolean));
  formular.addEventListener('submit', (ev) => {
    ev.preventDefault();
    beschaeftigt(senk, async () => {
      antwort.replaceChildren(h('p', { class: 'gedaempft' }, 'Wird gesendet …'));
      try {
        let pfad = e.path;
        const abfrage = [];
        const mehr = { roh: true, abfrage };
        for (const p of params) {
          const w = formular.elements[`p:${p.name}`].value.trim();
          if (inPfad.includes(p.name)) pfad = pfad.replace(`{${p.name}}`, encodeURIComponent(w));
          else if (w !== '') abfrage.push([p.name, w]);
        }
        if (e.zusatz) abfrage.push(...new URLSearchParams(formular.elements.weitere.value.trim().replace(/^\?/, '')));
        if (e.probelauf) abfrage.push(['probelauf', formular.elements.probelauf.checked]);
        if (e.inhalt) Object.assign(mehr, inhaltLesen(formular));
        else if (e.form) {
          mehr.inhalt = new FormData();
          for (const f of e.form) {
            const x = formular.elements[`t:${f.name}`];
            if (f.type === 'file') { for (const d of x.files) mehr.inhalt.append(f.name, d); } else if (x.value.trim()) mehr.inhalt.append(f.name, x.value.trim());
          }
        } else if (formular.elements.body && formular.elements.body.value.trim()) {
          try { mehr.json = JSON.parse(formular.elements.body.value); } catch { throw new Fehler(0, 'Der Inhalt ist kein gültiges JSON.'); }
        } else if (formular.elements.roh && formular.elements.roh.files[0]) mehr.inhalt = formular.elements.roh.files[0];
        const start = performance.now();
        const r = await mitSitzung(e.method, pfad, mehr);
        if (r.status === 401) await nachsehen(zustand.gewaehlt, zustand.sitzungen.get(zustand.gewaehlt));
        antwort.replaceChildren(...await antwortZeigen(r, Math.round(performance.now() - start)));
      } catch (f) { antwort.replaceChildren(meldung('fehler', f.message)); }
    });
  });
  return h('div', { class: 'stapel' }, h('div', { class: 'titel' }, h('h2', {}, ohneMarken(e.label)), h('p', { class: 'pfad' }, `${e.method} ${e.path}`)), e.note && h('p', {}, ohneMarken(e.note)),
    e.hinweis, e.status === 'planned' && meldung('warnung', 'Das System bietet diesen Endpunkt noch nicht an oder er ist nicht geprüft.'),
    schreibt && meldung('warnung', 'Dieser Aufruf ändert Daten im System.'), formular, antwort);
}
async function antwortZeigen(r, ms) {
  const art = r.headers.get('content-type') || '';
  const kopf = meldung(r.ok ? 'erfolg' : 'fehler', `${r.status} nach ${ms} ms`);
  if (r.status === 204) return [kopf];
  if (art.includes('json')) {
    const text = JSON.stringify(await r.json(), null, 2);
    const kurz = text.length > 200_000 ? `${text.slice(0, 200_000)}\n… gekürzt, vollständig in der Datei` : text;
    return [h('div', { class: 'ergebnis-kopf' }, kopf, h('button', { type: 'button', class: 'knopf umriss', onclick: () => speichern(new Blob([text], { type: 'application/json' }), 'antwort.json') }, 'Als JSON speichern')),
      h('pre', { tabindex: '0', 'aria-label': 'Antwort' }, kurz)];
  }
  const blob = await r.blob();
  return [kopf, h('p', {}, `Datei, ${Math.max(1, Math.round(blob.size / 1024)).toLocaleString('de-CH')} KB (${art.split(';')[0] || 'unbekannt'})`),
    h('div', { class: 'knoepfe' }, h('button', { type: 'button', class: 'knopf umriss', onclick: () => speichern(blob, dateiname(r, 'datei')) }, 'Datei speichern'))];
}

// --------------------------------------------------------------------------------------------- Start
async function start() {
  const d = window.eduksxDarstellung;
  $('schema').value = d.schema;
  $('schema').addEventListener('change', (e) => d.setzeSchema(e.target.value));
  const k = $('kontrast');
  k.setAttribute('aria-pressed', String(d.kontrast));
  k.addEventListener('click', () => { d.setzeKontrast(!d.kontrast); k.setAttribute('aria-pressed', String(d.kontrast)); });
  $('systemwahl').addEventListener('click', () => navigation(!$('systeme').classList.contains('offen')));
  try {
    const v = await senden('GET', '/api/v1/connectors');
    zustand.connectors = v.connectors;
    zustand.betrieb = v.betrieb;
    $('version').textContent = `Version ${v.dienst}`;
    const links = [['Hilfe', v.links.hilfe], ['Datenschutz', v.links.datenschutz || '#datenschutz'], ['Rechtliches', v.links.rechtliches || '#rechtliches'], ['API', '/openapi.json'],
      ['Quellcode', v.links.quellcode], ['Fehler melden', v.links.fehler]];
    $('fusslinks').replaceChildren(...links.filter(([, u]) => u).map(([t, u]) => h('span', {}, h('a', { href: u, ...(u.startsWith('https:') ? { target: '_blank', rel: 'noopener noreferrer' } : {}) }, t))));
    window.addEventListener('hashchange', waehlen);
    waehlen();
  } catch (f) { $('inhalt').replaceChildren(meldung('fehler', f.message)); }
}
start();
