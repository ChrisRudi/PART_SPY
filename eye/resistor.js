// resistor.js — Widerstandsfarbcode-Reader (Best-Effort) + SMD-Code-Decoder.
//
// Farbband-Erkennung ist fehleranfaellig und nur als Hinweis gedacht. Gute
// Ergebnisse brauchen gleichmaessige Beleuchtung, senkrechte Sicht auf den
// Widerstand, und einen zugeschnittenen Frame (nur der Widerstand im Bild).

const COLORS = [
  { name: 'black',  rgb: [  0,   0,   0], value: 0, mul: 1e0 },
  { name: 'brown',  rgb: [102,  51,   0], value: 1, mul: 1e1, tol: 1 },
  { name: 'red',    rgb: [220,  30,  30], value: 2, mul: 1e2, tol: 2 },
  { name: 'orange', rgb: [255, 120,   0], value: 3, mul: 1e3 },
  { name: 'yellow', rgb: [255, 220,   0], value: 4, mul: 1e4 },
  { name: 'green',  rgb: [  0, 150,  60], value: 5, mul: 1e5, tol: 0.5 },
  { name: 'blue',   rgb: [ 30,  80, 220], value: 6, mul: 1e6, tol: 0.25 },
  { name: 'violet', rgb: [140,  30, 220], value: 7, mul: 1e7, tol: 0.1 },
  { name: 'grey',   rgb: [128, 128, 128], value: 8, mul: 1e8 },
  { name: 'white',  rgb: [255, 255, 255], value: 9, mul: 1e9 },
  { name: 'gold',   rgb: [200, 160,  30],             mul: 1e-1, tol: 5 },
  { name: 'silver', rgb: [192, 192, 192],             mul: 1e-2, tol: 10 },
];

const BODY_COLORS = [
  { name: 'tan',   rgb: [210, 180, 140] },
  { name: 'beige', rgb: [245, 222, 179] },
  { name: 'cream', rgb: [220, 200, 160] },
];

function distRgb(a, b) {
  const dr = a[0] - b[0], dg = a[1] - b[1], db = a[2] - b[2];
  return Math.sqrt(dr * dr + dg * dg + db * db);
}

function nearestBand(rgb) {
  let best = null, bestD = Infinity;
  for (const c of COLORS) {
    const d = distRgb(rgb, c.rgb);
    if (d < bestD) { bestD = d; best = c; }
  }
  return { color: best, distance: bestD };
}

function isBodyColor(rgb) {
  for (const c of BODY_COLORS) {
    if (distRgb(rgb, c.rgb) < 45) return true;
  }
  return false;
}

export function analyzeResistor(canvas) {
  const w = canvas.width, h = canvas.height;
  if (w < 20 || h < 10) return { ok: false, reason: 'image-too-small' };
  const ctx = canvas.getContext('2d');
  const stripH = Math.max(5, Math.round(h * 0.1));
  const stripY = Math.round(h / 2 - stripH / 2);
  const data = ctx.getImageData(0, stripY, w, stripH).data;

  const cols = new Array(w);
  for (let x = 0; x < w; x++) {
    let r = 0, g = 0, b = 0;
    for (let y = 0; y < stripH; y++) {
      const i = (y * w + x) * 4;
      r += data[i]; g += data[i + 1]; b += data[i + 2];
    }
    cols[x] = [r / stripH, g / stripH, b / stripH];
  }

  const segments = [];
  let current = null;
  for (let x = 0; x < w; x++) {
    if (isBodyColor(cols[x])) {
      if (current && current.length >= 4) segments.push(current);
      current = null;
    } else {
      if (!current) current = { start: x, rs: [], gs: [], bs: [], length: 0 };
      current.rs.push(cols[x][0]);
      current.gs.push(cols[x][1]);
      current.bs.push(cols[x][2]);
      current.length++;
    }
  }
  if (current && current.length >= 4) segments.push(current);

  if (segments.length < 3) return { ok: false, reason: 'too-few-bands', segments: segments.length };
  if (segments.length > 6) return { ok: false, reason: 'too-many-bands', segments: segments.length };

  const mean = arr => arr.reduce((a, b) => a + b, 0) / arr.length;
  const bands = segments.map(seg => {
    const rgb = [mean(seg.rs), mean(seg.gs), mean(seg.bs)];
    const { color, distance } = nearestBand(rgb);
    return { color: color.name, value: color.value, mul: color.mul, tol: color.tol, rgb, distance };
  });

  const decoded = decodeBands(bands);
  return { ok: true, bands, decoded };
}

function decodeBands(bands) {
  const n = bands.length;
  for (const reversed of [false, true]) {
    const b = reversed ? [...bands].reverse() : bands;
    let value = null, tol = null;
    if (n === 4) {
      if (b[0].value != null && b[1].value != null && b[2].mul != null && b[3].tol != null) {
        value = (b[0].value * 10 + b[1].value) * b[2].mul;
        tol = b[3].tol;
      }
    } else if (n === 5) {
      if (b[0].value != null && b[1].value != null && b[2].value != null && b[3].mul != null && b[4].tol != null) {
        value = (b[0].value * 100 + b[1].value * 10 + b[2].value) * b[3].mul;
        tol = b[4].tol;
      }
    }
    if (value != null) {
      return { value, tolerance: tol, ohms: formatOhms(value), raw: b.map(x => x.color).join('-') };
    }
  }
  return null;
}

export function formatOhms(v) {
  if (v == null || !isFinite(v)) return '–';
  const fmt = (x) => x.toFixed(2).replace(/\.?0+$/, '');
  if (v >= 1e6) return fmt(v / 1e6) + ' MΩ';
  if (v >= 1e3) return fmt(v / 1e3) + ' kΩ';
  return fmt(v) + ' Ω';
}

// ------ SMD-Code-Decoder ------

const EIA96_VALUES = [
  100, 102, 105, 107, 110, 113, 115, 118, 121, 124, 127, 130,
  133, 137, 140, 143, 147, 150, 154, 158, 162, 165, 169, 174,
  178, 182, 187, 191, 196, 200, 205, 210, 215, 221, 226, 232,
  237, 243, 249, 255, 261, 267, 274, 280, 287, 294, 301, 309,
  316, 324, 332, 340, 348, 357, 365, 374, 383, 392, 402, 412,
  422, 432, 442, 453, 464, 475, 487, 499, 511, 523, 536, 549,
  562, 576, 590, 604, 619, 634, 649, 665, 681, 698, 715, 732,
  750, 768, 787, 806, 825, 845, 866, 887, 909, 931, 953, 976,
];

const EIA96_MULT = { Z: 1e-3, Y: 1e-2, R: 1e-2, X: 1e-1, S: 1e-1, A: 1e0, B: 1e1, H: 1e1, C: 1e2, D: 1e3, E: 1e4, F: 1e5 };

export function decodeSmdCode(code) {
  if (!code) return null;
  code = String(code).trim().toUpperCase().replace(/\s+/g, '');
  if (!code) return null;

  // R-Notation: 4R7 = 4.7 Ω, R47 = 0.47 Ω, 10R = 10 Ω
  if (/^R\d+$/.test(code)) {
    const v = parseFloat('0.' + code.slice(1));
    return { value: v, ohms: formatOhms(v), format: 'R-notation' };
  }
  if (/^\d+R\d*$/.test(code)) {
    const [a, b] = code.split('R');
    const v = parseFloat(`${a}.${b || '0'}`);
    return { value: v, ohms: formatOhms(v), format: 'R-notation' };
  }

  // EIA-96: zwei Ziffern + Buchstabe
  if (/^\d{2}[A-Z]$/.test(code)) {
    const idx = parseInt(code.slice(0, 2), 10) - 1;
    const mult = EIA96_MULT[code[2]];
    if (idx >= 0 && idx < EIA96_VALUES.length && mult != null) {
      const v = EIA96_VALUES[idx] * mult;
      return { value: v, ohms: formatOhms(v), format: 'EIA-96' };
    }
  }

  // 3-digit: XXY
  if (/^\d{3}$/.test(code)) {
    const d = parseInt(code.slice(0, 2), 10);
    const mul = Math.pow(10, parseInt(code[2], 10));
    const v = d * mul;
    return { value: v, ohms: formatOhms(v), format: '3-digit' };
  }

  // 4-digit: XXXY
  if (/^\d{4}$/.test(code)) {
    const d = parseInt(code.slice(0, 3), 10);
    const mul = Math.pow(10, parseInt(code[3], 10));
    const v = d * mul;
    return { value: v, ohms: formatOhms(v), format: '4-digit' };
  }

  return null;
}
