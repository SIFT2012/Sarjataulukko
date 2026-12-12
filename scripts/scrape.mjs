// Hakee joukkueen ottelut, ottelutilastot ja sarjataulukon Aktia tulospalvelusta
// ja kirjoittaa ne tiedostoon public/data.json.
//
// Sivusto on JavaScript-sovellus, joten se avataan oikealla selaimella (Playwright)
// ja tiedot luetaan valmiilta sivuilta.
//
// Käyttö: node scripts/scrape.mjs
// Asetukset ympäristömuuttujilla (oletukset alla).

import { chromium } from 'playwright';
import { readFile, writeFile } from 'node:fs/promises';

const BASE = 'https://tulospalvelu.finnhandball.net';
const TEAM_ID = process.env.TEAM_ID || '104361';
const TEAM = process.env.TEAM || 'SIF';
const TEAM_NAME = process.env.TEAM_NAME || 'Sjundeå IF';
const CATEGORY = process.env.CATEGORY || 'C-TYTÖT 12 KILPASARJA';
const SEASON = process.env.SEASON || '2026-27';
const OUT = new URL('../public/data.json', import.meta.url);

const wait = ms => new Promise(r => setTimeout(r, ms));
const upper = s => s.toLocaleUpperCase('fi');

// Kausi 2026-27: heinä–joulukuu = 2026, tammi–kesäkuu = 2027.
function fullDate(s) {
  const m = s.match(/(\d{1,2})\.(\d{1,2})\.(\d{4})?/);
  if (!m) return s;
  const [y1, y2] = SEASON.split('-').map(Number);
  const mon = +m[2];
  const y = m[3] || (mon >= 7 ? y1 : 2000 + y2);
  return `${m[1].padStart(2, '0')}.${m[2].padStart(2, '0')}.${y}`;
}

// "11. - 17.01.2027" -> "11.01.2027"
function weekStart(s) {
  const m = s.match(/^(\d{1,2})\.\s*-\s*\d{1,2}\.(\d{1,2})\.(\d{4})?/);
  return m ? fullDate(`${m[1]}.${m[2]}.${m[3] || ''}`) : fullDate(s);
}

// Lukee ottelulistan linkit sivulta.
async function readList(page) {
  return page.$$eval('main a[href^="/match/"]', as => as.map(a => ({
    id: +a.getAttribute('href').split('/')[2],
    lines: a.innerText.split('\n').map(s => s.trim()).filter(Boolean),
  })));
}

// Muuttaa listan rivin otteluksi. Muoto: [pvm, aika?, koti, maalit, maalit, vieras, sarja, halli?]
function parseListItem({ id, lines }) {
  const ci = lines.findIndex(l => upper(l) === upper(CATEGORY));
  if (ci < 4) return null; // sivupalkin LIVE-lista tai muu sarja
  const [h, hs, as, a] = lines.slice(ci - 4, ci);
  const pre = lines.slice(0, ci - 4);
  const time = pre.find(l => /^\d{1,2}:\d{2}$/.test(l)) || '';
  const dateRaw = pre.find(l => /\d/.test(l) && l !== time) || '';
  const range = dateRaw.includes('-'); // esim. "11. - 17.01.2027" = viikko, aika avoin
  if (![h, a].some(t => upper(t) === upper(TEAM))) return null;
  return {
    id, h, a, t: time,
    hs: hs === '-' ? null : +hs,
    as: as === '-' ? null : +as,
    d: range ? weekStart(dateRaw) : fullDate(dateRaw),
    v: lines[ci + 1] || (range ? `Aika ja paikka vahvistamatta (viikko ${dateRaw.replace(/\s/g, '')})` : ''),
  };
}

async function clickText(page, text) {
  const el = page.locator('main').getByText(text, { exact: true }).first();
  if (await el.count()) { await el.click(); await wait(2500); return true; }
  return false;
}

async function readStats(page, id) {
  // Odotetaan, kunnes pelaajatilastotaulukot (sarake "H%") ovat oikeasti latautuneet.
  // Yritetään uudelleen, jos sivu ei ehdi latautua.
  for (let attempt = 1; attempt <= 3; attempt++) {
    await page.goto(`${BASE}/match/${id}/statistics`, { waitUntil: 'networkidle' });
    for (let i = 0; i < 40; i++) {
      const n = await page.evaluate(() =>
        [...document.querySelectorAll('main table')].filter(t => t.rows[0]?.innerText.includes('H%')).length);
      if (n >= 2) break;
      await wait(500);
    }
    await wait(800);
    const st = await page.evaluate(() => {
      const main = document.querySelector('main');
      const text = main.innerText;
      const tables = [...main.querySelectorAll('table')]
        .map(t => [...t.rows].map(r => [...r.cells].map(c => c.innerText.trim())));
      return {
        text,
        no: (text.match(/Ottelu (\d+)/) || [])[1] || '',
        date: (text.match(/(\d{2}\.\d{2}\.\d{4})/) || [])[1] || '',
        done: /PELATTU/.test(text),
        tables,
      };
    });
    const playerTables = st.tables.filter(t => t[0]?.join(',').includes('H%')).length;
    if (playerTables >= 2 || !st.done) return st;
    console.log(`  ottelu ${id}: tilastot eivät latautuneet (yritys ${attempt}/3)`);
  }
  return null;
}

const num = x => (x === '–' || x === '' || x == null ? 0 : +x);

function parseTables(tables) {
  const P = [], G = [];
  let per = [], standings = null;
  for (const t of tables) {
    const hd = t[0].join(',');
    if (hd.includes('T%')) {
      G.push(t.slice(1).map(r => ({ n: r[0], nm: r[1], sv: num(r[2]), ga: num(r[3]), g: num(r[5]) })));
    } else if (hd.includes('H%')) {
      P.push(t.slice(1).map(r => ({ n: r[0], nm: r[1], g: num(r[2]), p7: num(r[3]), s: num(r[4]), v: num(r[6]), u: num(r[7]), r: num(r[8]) })));
    } else if (t[0][0] === 'Jakso') {
      per = t.slice(1).map(r => r[1]);
    } else if (t[0][2] === 'O' && t[0][3] === 'V') {
      standings = t.slice(1);
    }
  }
  // Jos toisella joukkueella ei ole maalivahtitaulukkoa, järjestystä ei voi päätellä varmasti.
  while (P.length < 2) P.push([]);
  while (G.length < 2) G.push([]);
  return { P, G, per, standings };
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ locale: 'fi-FI', timezoneId: 'Europe/Helsinki' });

  // 1. Ottelulistat: tulevat + kuluva kausi
  await page.goto(`${BASE}/team/${TEAM_ID}/results`, { waitUntil: 'networkidle' });
  await wait(2500);
  const items = new Map();
  for (const it of (await readList(page)).map(parseListItem).filter(Boolean)) items.set(it.id, it);
  if (await clickText(page, SEASON)) {
    for (const it of (await readList(page)).map(parseListItem).filter(Boolean)) {
      items.set(it.id, { ...items.get(it.id), ...Object.fromEntries(Object.entries(it).filter(([, v]) => v !== '' && v != null)) });
    }
  }
  if (!items.size) throw new Error('Otteluita ei löytynyt – sivun rakenne on ehkä muuttunut.');

  let old = null;
  try { old = JSON.parse(await readFile(OUT, 'utf8')); } catch {}

  // 2. Pelattujen otteluiden tilastot
  const played = [], upcoming = [];
  let standings = null;
  for (const it of [...items.values()]) {
    if (it.hs == null) { upcoming.push({ id: it.id, d: it.d, t: it.t, h: it.h, a: it.a, v: it.v }); continue; }
    const st = await readStats(page, it.id);
    if (!st) {
      // Tilastot eivät latautuneet: käytetään edellisen haun tietoja, jos ne ovat olemassa.
      const prev = old?.played?.find(m => m.id === it.id && m.P?.[0]?.length);
      played.push(prev ? { ...prev, hs: it.hs, as: it.as } :
        { id: it.id, no: '', d: it.d, t: it.t, h: it.h, hs: it.hs, a: it.a, as: it.as, v: it.v, per: [], P: [[], []], G: [[], []] });
      console.log(`  ${it.h} ${it.hs}–${it.as} ${it.a} (tilastot ${prev ? 'edellisestä hausta' : 'puuttuvat'})`);
      continue;
    }
    if (!st.done) { upcoming.push({ id: it.id, d: it.d, t: it.t, h: it.h, a: it.a, v: it.v }); continue; }
    const p = parseTables(st.tables);
    if (p.standings) standings = p.standings;
    played.push({ id: it.id, no: st.no, d: st.date || it.d, t: it.t, h: it.h, hs: it.hs, a: it.a, as: it.as, v: it.v, per: p.per, P: p.P, G: p.G });
    console.log(`  ${it.h} ${it.hs}–${it.as} ${it.a}`);
  }

  // 3. Sarjataulukko (jos ei vielä pelattuja otteluita, käytetään vanhaa)
  if (!standings) {
    standings = old?.standings || [];
  }

  await browser.close();

  const key = d => { const [dd, mm, yy] = d.split('.'); return `${yy}${mm}${dd}`; };
  played.sort((x, y) => key(x.d).localeCompare(key(y.d)) || x.t.localeCompare(y.t));
  upcoming.sort((x, y) => key(x.d).localeCompare(key(y.d)) || x.t.localeCompare(y.t));

  const content = { team: TEAM, teamName: TEAM_NAME, category: CATEGORY, season: SEASON, standings, played, upcoming };
  // Aikaleima vaihtuu vain, kun tiedot oikeasti muuttuvat (ei turhia committeja).
  if (old) {
    const { updated, ...rest } = old;
    if (JSON.stringify(rest) === JSON.stringify(content)) { console.log('Ei muutoksia.'); return; }
  }
  await writeFile(OUT, JSON.stringify({ updated: new Date().toISOString(), ...content }, null, 1) + '\n');
  console.log(`Valmis: ${played.length} pelattua, ${upcoming.length} tulevaa, ${standings.length} joukkuetta taulukossa.`);
}

main().catch(e => { console.error(e); process.exit(1); });
