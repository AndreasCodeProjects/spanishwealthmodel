// Brutto-Netto-Rechner Spanien (Angestellte, allgemeines IRPF, Comunitat Valenciana).
//
// Quellen (Stand Veranlagung 2026):
//   escala estatal general     Art. 63.1.1 LIRPF, 9,5 bis 24,5 %
//   escala autonomica CV       Llei 5/2026 Generalitat Valenciana, 8,8 bis 29,35 %
//   minimo estatal             Art. 57 bis 61 LIRPF
//   minimo autonomico CV       AEAT Manual IRPF, Comunitat Valenciana (Art. 2 bis Ley 13/1997)
//   reduccion trabajo          Art. 20 LIRPF, AEAT Manual IRPF 2025
//   otros gastos               Art. 19.2.f LIRPF, 2.000 EUR
//   Sozialversicherung         6,5 % Arbeitnehmeranteil bis zur Beitragsbemessungsgrenze
//   Beckham                    Art. 93 LIRPF, 24 % bis 600.000 EUR
//
// Gleiche Tabellen wie der Beckham-Rechner, damit die Zahlen zusammenpassen.
// Die englische Seite (lang="en") nutzt dieses Skript, nur Texte und Format wechseln.

const EN = (document.documentElement.lang || '').toLowerCase().startsWith('en');
const LOCALE = EN ? 'en-GB' : 'de-DE';

const TEXT = {
  de: {
    proMonat: (n) => `pro Monat, bei ${n} Zahlungen im Jahr`,
    beckhamMehr: (b) => `Mit Beckham Law blieben dir etwa ${b} pro Jahr mehr.`,
    beckhamWeniger: (b) => `Bei diesem Gehalt wäre die Beckham Law etwa ${b} pro Jahr teurer als das normale Regime.`,
    reduktion: 'Ermäßigung für niedrige Arbeitseinkommen (Art. 20 LIRPF)',
    keineReduktion: 'Keine Ermäßigung für niedrige Arbeitseinkommen (greift nur unter 19.747,50 € Nettoeinkunft).',
  },
  en: {
    proMonat: (n) => `per month, paid in ${n} instalments a year`,
    beckhamMehr: (b) => `Under the Beckham Law you would keep about ${b} more per year.`,
    beckhamWeniger: (b) => `At this salary the Beckham Law would cost about ${b} more per year than the normal regime.`,
    reduktion: 'Reduction for low employment income (Art. 20 LIRPF)',
    keineReduktion: 'No reduction for low employment income (only applies below €19,747.50 net employment income).',
  },
}[EN ? 'en' : 'de'];

const SKALEN = {
  estatal: [[0, 9.5], [12450, 12], [20200, 15], [35200, 18.5], [60000, 22.5], [300000, 24.5]],
  autonomica: [[0, 8.8], [12000, 11.7], [22000, 14.6], [32000, 17], [42000, 19.4],
               [52000, 21.9], [62000, 24.4], [72000, 26.1], [100000, 27.35],
               [150000, 28.35], [200000, 29.35]],
  beckham: [[0, 24], [600000, 47]],
};

// Mindestbetraege: staatlich und valencianisch getrennt, jede Tabelle mit ihrem eigenen.
const MINIMO = {
  estatal: { person: 5550, ue65: 1150, ue75: 1400, kinder: [2400, 2700, 4000, 4500], unter3: 2800 },
  autonomica: { person: 6105, ue65: 1265, ue75: 1540, kinder: [2640, 2970, 4400, 4950], unter3: 3080 },
};

const SV_SATZ = 6.5;
const SV_GRENZE = 61214;
const OTROS_GASTOS = 2000;

const defaults = { gross: 45000, payments: 14, age: 'u65', children: 0, under3: 0, share: 'half' };
const state = { ...defaults };

const $ = (id) => document.getElementById(id);
const euro = (v) => new Intl.NumberFormat(LOCALE, { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 }).format(v);
const prozent = (v) => `${new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 }).format(v)} %`;

function tarif(basis, skala) {
  let steuer = 0;
  for (let i = 0; i < skala.length; i += 1) {
    const [schwelle, satz] = skala[i];
    const obergrenze = i + 1 < skala.length ? skala[i + 1][0] : Infinity;
    if (basis <= schwelle) break;
    steuer += ((Math.min(basis, obergrenze) - schwelle) * satz) / 100;
  }
  return steuer;
}

function reduktionArbeit(rendimiento) {
  if (rendimiento <= 14852) return 7302;
  if (rendimiento <= 17673.52) return 7302 - 1.75 * (rendimiento - 14852);
  if (rendimiento < 19747.5) return 2364.34 - 1.14 * (rendimiento - 17673.52);
  return 0;
}

function minimo(t) {
  let m = t.person;
  if (state.age !== 'u65') m += t.ue65;
  if (state.age === 'u75') m += t.ue75;
  let kinder = 0;
  for (let i = 0; i < state.children; i += 1) kinder += t.kinder[Math.min(i, 3)];
  kinder += Math.min(state.under3, state.children) * t.unter3;
  if (state.share === 'half') kinder /= 2;
  return m + kinder;
}

function rechne(gross) {
  const sv = (Math.min(gross, SV_GRENZE) * SV_SATZ) / 100;
  const rendimiento = Math.max(gross - sv, 0);
  const reduktion = Math.min(reduktionArbeit(rendimiento), rendimiento);
  const basis = Math.max(rendimiento - OTROS_GASTOS - reduktion, 0);
  const minE = minimo(MINIMO.estatal);
  const minA = minimo(MINIMO.autonomica);
  const estatal = Math.max(tarif(basis, SKALEN.estatal) - tarif(Math.min(minE, basis), SKALEN.estatal), 0);
  const autonomica = Math.max(tarif(basis, SKALEN.autonomica) - tarif(Math.min(minA, basis), SKALEN.autonomica), 0);
  const irpf = estatal + autonomica;
  const netto = gross - sv - irpf;
  const beckhamSteuer = tarif(gross, SKALEN.beckham);
  return { sv, reduktion, basis, estatal, autonomica, irpf, netto, beckhamSteuer, beckhamNetto: gross - sv - beckhamSteuer };
}

function lesen() {
  const num = (id, min, max, fb) => {
    const v = Number.parseFloat($(id).value);
    return Number.isFinite(v) ? Math.min(Math.max(v, min), max) : fb;
  };
  state.gross = num('gross', 0, 2000000, defaults.gross);
  state.payments = Number($('payments').value) === 12 ? 12 : 14;
  state.age = $('age').value;
  state.children = Math.round(num('children', 0, 10, 0));
  state.under3 = Math.round(num('under3', 0, 10, 0));
  state.share = $('share').value;
}

function schreiben() {
  $('gross').value = state.gross;
  $('payments').value = String(state.payments);
  $('age').value = state.age;
  $('children').value = state.children;
  $('under3').value = state.under3;
  $('share').value = state.share;
}

function render() {
  lesen();
  const r = rechne(state.gross);
  const g = state.gross || 1;
  const grenze = ((rechne(state.gross + 100).netto - r.netto) / 100);

  $('netMonth').textContent = euro(r.netto / state.payments);
  $('netMonthUnit').textContent = TEXT.proMonat(state.payments);
  $('netYear').textContent = euro(r.netto);
  $('rowGross').textContent = euro(state.gross);
  $('rowSs').textContent = `− ${euro(r.sv)}`;
  $('rowEstatal').textContent = `− ${euro(r.estatal)}`;
  $('rowAutonomica').textContent = `− ${euro(r.autonomica)}`;
  $('rowNet').textContent = euro(r.netto);
  $('rowNetMonth12').textContent = euro(r.netto / 12);
  $('rowNetMonth14').textContent = euro(r.netto / 14);
  $('avgTax').textContent = prozent((r.irpf / g) * 100);
  $('avgTotal').textContent = prozent(((r.irpf + r.sv) / g) * 100);
  $('marginal').textContent = prozent((1 - grenze) * 100);
  $('baseNote').textContent = r.reduktion > 0
    ? `${TEXT.reduktion}: ${euro(r.reduktion)}`
    : TEXT.keineReduktion;

  const diff = r.beckhamNetto - r.netto;
  $('beckhamNet').textContent = euro(r.beckhamNetto);
  $('beckhamTax').textContent = euro(r.beckhamSteuer);
  $('beckhamNote').textContent = diff >= 0 ? TEXT.beckhamMehr(euro(diff)) : TEXT.beckhamWeniger(euro(-diff));
}

document.querySelectorAll('#calc input, #calc select').forEach((el) => {
  el.addEventListener('input', render);
  el.addEventListener('change', render);
});
$('resetButton').addEventListener('click', () => {
  Object.assign(state, defaults);
  schreiben();
  render();
});
document.querySelectorAll('[data-gross]').forEach((btn) => {
  btn.addEventListener('click', () => {
    $('gross').value = btn.dataset.gross;
    render();
  });
});

schreiben();
render();
