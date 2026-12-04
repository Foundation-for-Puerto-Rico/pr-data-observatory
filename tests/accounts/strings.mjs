// Lists the English texts of the account scripts, and with --check fails when one has no Spanish in site/js/account_es.js
// or when the Spanish lost a {placeholder}.
//   node tests/accounts/strings.mjs [--check]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const js = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'site', 'js');
const FILES = ['account.js', 'account_maps.js', 'account_mfa.js', 'account_page.js', 'my_maps.js', 'admin.js'];
const STR = String.raw`'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)"`;
const un = (m) => (m[0] !== undefined ? m[0] : m[1]).replace(/\\(['"\\])/g, '$1');
/** Every string literal inside the first balanced bracket after `start`. */
function table(src, start) {
  const i = src.indexOf(start); if (i < 0) return [];
  let j = i + start.length, depth = 0, out = '';
  for (; j < src.length; j++) { const c = src[j]; if (c === '{' || c === '[') depth++; if (c === '}' || c === ']') { depth--; if (depth === 0) break; } out += c; }
  return [...out.matchAll(new RegExp(String.raw`(?:[:\[,]\s*)(?:${STR})`, 'g'))].map(m => un(m.slice(1)));
}
export function strings() {
  const out = new Set();
  for (const f of FILES) {
    const src = fs.readFileSync(path.join(js, f), 'utf8');
    for (const m of src.matchAll(new RegExp(String.raw`\bt\(\s*(?:${STR})`, 'g'))) out.add(un(m.slice(1)));
    // t(cond ? 'A' : 'B'), also nested
    for (const m of src.matchAll(/\bt\(([^()]*\?(?:[^()]|\([^()]*\))*)\)/g)) for (const s of m[1].matchAll(new RegExp(STR, 'g'))) out.add(un(s.slice(1)));
    // tables of texts that go through t() where they are shown
    for (const name of ['WORDS = ', 'LABEL = ', 'ACTION = ', 'SETTING = ', 'ROLE = ', 'STATUS = ', 'VIEWS = ', 'health = ']) table(src, name).forEach(s => out.add(s));
  }
  return [...out].filter(s => /[A-Za-z]{2}/.test(s) && !/^[a-z_.0-9-]+$/.test(s)).sort();
}
if (process.argv[1] && process.argv[1].endsWith('strings.mjs')) {
  const all = strings();
  if (process.argv.includes('--check')) {
    const w = {}; new Function('window', fs.readFileSync(path.join(js, 'account_es.js'), 'utf8'))(w);
    const ES = w.ACCOUNT_ES, ph = (s) => JSON.stringify((s.match(/\{\w+\}/g) || []).sort());
    const miss = all.filter(s => !ES[s]), diff = all.filter(s => ES[s] && ph(s) !== ph(ES[s])), stale = Object.keys(ES).filter(k => k !== '__loaded' && !all.includes(k));
    miss.forEach(s => console.log('NO SPANISH: ' + s)); diff.forEach(s => console.log('PLACEHOLDERS DIFFER: ' + s)); stale.forEach(s => console.log('not used any more: ' + s));
    console.log(`${all.length} texts, ${miss.length} without Spanish, ${diff.length} with different placeholders, ${stale.length} unused`);
    process.exit(miss.length || diff.length ? 1 : 0);
  } else console.log(all.join('\n'));
}
