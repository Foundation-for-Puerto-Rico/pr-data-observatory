// The list the model chooses from (docs/ask-ai.md): every layer of the 2D map's registry and every dataset the map can shade, one per line as `id | English | Spanish`.
// bundle_data.sh writes it beside the connector's data at each publish, so it always matches the site: node connector/ask_catalog.js > connector/data/ask_catalog.txt
'use strict';
const fs = require('fs'), path = require('path'), R = require('../tests/ask_runtime');
const bundle = (f) => R.spanish(fs.readFileSync(path.join(R.ROOT, 'site', 'i18n', f), 'utf8'));
const T = R.makeT('es', Object.assign({}, ...fs.readdirSync(path.join(R.ROOT, 'site', 'i18n')).filter(f => /^es\.map(\.\w+)?\.js$/.test(f)).map(bundle)));   // the names of some datasets are in the map's other modules
// What a layer shows when its name does not say it. The model reads it; the page shows the layer's own name.
const WCRP = JSON.parse(fs.readFileSync(path.join(R.ROOT, 'site', 'data', 'wcrp.geojson'), 'utf8')).features.map(f => `${f.properties.comunidad} (${f.properties.municipio})`).sort().join('; ');
const HINT = {
  lySoil: ['type, quality for farming, slope, limits to build, signs of flooding', 'tipo, calidad para cultivar, pendiente, límites para construir, señales de inundación'],
  lyWcrp: ['named in the next column', WCRP],   // the names once: they are the same in both languages
  lyLanduse: ['urban, rural, and land protected for agriculture, water or landscape', 'suelo urbano, rústico y protegido por su valor agrícola, hídrico o de paisaje'],
};
const layers = require('../site/js/core/layers').rows().filter(r => r.views.includes('2d')).map(r => [r.id, ...[r.en, r.es].map((name, i) => HINT[r.id] ? `${name}: ${HINT[r.id][i]}` : name)]);
const datasets = R.engine().info().map(d => [d.key, d.label, T(d.label)]);
const lines = (rows) => rows.map(r => r.map(x => String(x).replace(/\s*\|\s*|\s+/g, ' ')).join(' | ')).join('\n');
process.stdout.write(`LAYERS\n${lines(layers)}\n\nDATASETS\n${lines(datasets)}\n`);
