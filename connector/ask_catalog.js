// The list the model chooses from (docs/ask-ai.md): every layer of the 2D map's registry and every dataset the map can shade, one per line as `id | English | Spanish`.
// bundle_data.sh writes it beside the connector's data at each publish, so it always matches the site: node connector/ask_catalog.js > connector/data/ask_catalog.txt
'use strict';
const fs = require('fs'), path = require('path'), R = require('../tests/ask_runtime');
const bundle = (f) => R.spanish(fs.readFileSync(path.join(R.ROOT, 'site', 'i18n', f), 'utf8'));
const T = R.makeT('es', { ...bundle('es.map.js'), ...bundle('es.map.economy.js') });
const layers = require('../site/js/core/layers').rows().filter(r => r.views.includes('2d')).map(r => [r.id, r.en, r.es]);
const datasets = R.engine().info().map(d => [d.key, d.label, T(d.label)]);
const lines = (rows) => rows.map(r => r.map(x => String(x).replace(/\s*\|\s*|\s+/g, ' ')).join(' | ')).join('\n');
process.stdout.write(`LAYERS\n${lines(layers)}\n\nDATASETS\n${lines(datasets)}\n`);
