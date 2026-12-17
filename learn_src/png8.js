// The pixels of one of the observatory's surface images, for the lessons that read a value from it (learn_src/do_read.js, do_more.js; docs/learn.md).
'use strict';
const fs = require('fs'), zlib = require('zlib');
const need = (ok, what) => { if (!ok) throw new Error(what); };

/** The pixels of an 8-bit indexed PNG (surface_image.py writes the heat image so: index 0 has no value, 1..N are the steps of the stored range). */
module.exports = function png8(file) {
  const b = fs.readFileSync(file), idat = []; let i = 8, w = 0, h = 0;
  while (i < b.length) {
    const n = b.readUInt32BE(i), t = b.toString('latin1', i + 4, i + 8);
    if (t === 'IHDR') { w = b.readUInt32BE(i + 8); h = b.readUInt32BE(i + 12); need(b[i + 16] === 8 && b[i + 17] === 3 && b[i + 20] === 0, `${file}: not an 8-bit indexed image`); }
    else if (t === 'IDAT') idat.push(b.subarray(i + 8, i + 8 + n));
    i += 12 + n;
  }
  const raw = zlib.inflateSync(Buffer.concat(idat)), px = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (w + 1)], o = y * (w + 1) + 1;
    for (let x = 0; x < w; x++) {
      const a = x ? px[y * w + x - 1] : 0, u = y ? px[(y - 1) * w + x] : 0, c = x && y ? px[(y - 1) * w + x - 1] : 0;
      let p = 0;
      if (f === 1) p = a; else if (f === 2) p = u; else if (f === 3) p = (a + u) >> 1;
      else if (f === 4) { const q = a + u - c, pa = Math.abs(q - a), pb = Math.abs(q - u), pc = Math.abs(q - c); p = pa <= pb && pa <= pc ? a : pb <= pc ? u : c; }
      px[y * w + x] = (raw[o + x] + p) & 255;
    }
  }
  return { w, h, px };
};
