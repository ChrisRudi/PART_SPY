// schematic_svg.js — Parser + SVG-Renderer fuer KiCad-Symbol-Libraries.
//
// Laedt on-demand eine .kicad_sym-Datei aus assets/kicad/symbols/, parst
// die S-Expression, extrahiert Primitiven (rectangle / polyline / circle /
// arc / pin / text) und rendert sie als reines DOM-SVG. Pin-Nummern
// gehen aussen am Stummel, Pin-Namen innen am Body. IEC-Stil (weil die
// KiCad Device-Library Rechtecke fuer Widerstaende verwendet, nicht
// den US-Zickzack).
//
// Kein innerHTML. Keine eval. Keine externen Libraries. S-Expression-
// Parser ~80 LOC, Primitive-Extraktion ~80 LOC, Renderer ~200 LOC.
//
// Exports:
//   renderSchematic(container, symbolRef, pinoutOverride) → boolean
//
// symbolRef ist ein String der Form "LibName:SymbolName", z.B.
//   "Device:R", "Device:C_Polarized", "Timer:NE555", "RF_Module:ESP-12E".
//
// pinoutOverride ist optional — wenn das Modell fuer die gescante Teil
// konkretere Pin-Namen geliefert hat als die generische KiCad-Library,
// werden diese (gematcht ueber Pin-Nummer) auf die Symbol-Pins angewendet.

const SYM_LIB_PATH = 'assets/kicad/symbols/';
const SVG_NS = 'http://www.w3.org/2000/svg';
const SCALE = 10;              // 1 mm KiCad = 10 SVG-Einheiten
const PAD_MM = 4;              // Rand um die Primitiven in mm
const FONT_PIN_NAME = 11;
const FONT_PIN_NUM = 9;
const FONT_TEXT = 11;

const libCache = new Map();    // libName → parsed AST (oder null bei Load-Fehler)

// =================== Public API ===================

export async function renderSchematic(container, symbolRef, pinoutOverride) {
  container.replaceChildren();
  if (!symbolRef || typeof symbolRef !== 'string') return false;
  const sep = symbolRef.indexOf(':');
  if (sep <= 0) return false;
  const libName = symbolRef.slice(0, sep).trim();
  const symbolName = symbolRef.slice(sep + 1).trim();
  if (!libName || !symbolName) return false;

  let resolved;
  try {
    resolved = await getSymbol(libName, symbolName);
  } catch (e) {
    console.warn('[schematic] load failed:', e);
    return false;
  }
  if (!resolved) return false;

  const prims = extractPrimitives(resolved);
  const anything =
    prims.rectangles.length + prims.polylines.length +
    prims.circles.length + prims.arcs.length + prims.pins.length;
  if (!anything) return false;

  if (Array.isArray(pinoutOverride) && pinoutOverride.length > 0) {
    applyPinoutOverride(prims.pins, pinoutOverride);
  }

  const svg = buildSvg(prims);
  container.appendChild(svg);
  return true;
}

// =================== Symbol lookup + lib cache ===================

async function getSymbol(libName, symbolName) {
  const lib = await loadLib(libName);
  if (!lib) return null;
  const sym = findTopLevelSymbol(lib, symbolName);
  if (!sym) return null;
  return resolveExtends(lib, sym);
}

async function loadLib(libName) {
  if (libCache.has(libName)) return libCache.get(libName);
  const url = chrome.runtime.getURL(`${SYM_LIB_PATH}${libName}.kicad_sym`);
  try {
    const resp = await fetch(url);
    if (!resp.ok) {
      libCache.set(libName, null);
      return null;
    }
    const text = await resp.text();
    const ast = parseSExpr(text);
    libCache.set(libName, ast);
    return ast;
  } catch (e) {
    console.warn('[schematic] lib fetch failed', libName, e);
    libCache.set(libName, null);
    return null;
  }
}

function findTopLevelSymbol(lib, name) {
  for (const child of lib) {
    if (Array.isArray(child) && child[0] === 'symbol' && child[1] === name) {
      return child;
    }
  }
  return null;
}

function resolveExtends(lib, symbol) {
  const ext = findChild(symbol, 'extends');
  if (!ext) return symbol;
  const parent = findTopLevelSymbol(lib, ext[1]);
  if (!parent) return symbol;
  // Das Kind-Symbol erbt Graphiken vom Parent — fuer unser Rendering
  // interessieren nur Graphiken + Pins, also nehmen wir den Parent.
  return resolveExtends(lib, parent);
}

// =================== S-Expression Parser ===================

function parseSExpr(text) {
  const tokens = tokenize(text);
  let pos = 0;

  function parseNode() {
    if (tokens[pos] !== '(') throw new Error(`Expected ( at token ${pos}`);
    pos++;
    const node = [];
    while (pos < tokens.length && tokens[pos] !== ')') {
      const tok = tokens[pos];
      if (tok === '(') node.push(parseNode());
      else { node.push(parseAtom(tok)); pos++; }
    }
    if (tokens[pos] !== ')') throw new Error('Unterminated list');
    pos++;
    return node;
  }

  return parseNode();
}

function tokenize(text) {
  const out = [];
  const n = text.length;
  let i = 0;
  while (i < n) {
    const c = text.charCodeAt(i);
    if (c === 40 /* ( */ || c === 41 /* ) */) { out.push(text[i]); i++; continue; }
    if (c === 32 || c === 9 || c === 10 || c === 13) { i++; continue; }
    if (c === 34 /* " */) {
      let j = i + 1;
      while (j < n && text.charCodeAt(j) !== 34) {
        if (text.charCodeAt(j) === 92 /* \ */ && j + 1 < n) j += 2;
        else j++;
      }
      out.push(text.slice(i, j + 1));
      i = j + 1;
      continue;
    }
    // atom
    let j = i;
    while (j < n) {
      const cc = text.charCodeAt(j);
      if (cc === 40 || cc === 41 || cc === 32 || cc === 9 ||
          cc === 10 || cc === 13 || cc === 34) break;
      j++;
    }
    out.push(text.slice(i, j));
    i = j;
  }
  return out;
}

function parseAtom(tok) {
  if (tok.length >= 2 && tok[0] === '"' && tok[tok.length - 1] === '"') {
    return tok.slice(1, -1)
      .replace(/\\"/g, '"')
      .replace(/\\\\/g, '\\')
      .replace(/\\n/g, '\n');
  }
  if (/^-?\d+(\.\d+)?$/.test(tok)) return parseFloat(tok);
  return tok;
}

function findChild(node, key) {
  for (const c of node) {
    if (Array.isArray(c) && c[0] === key) return c;
  }
  return null;
}

// =================== Primitive extraction ===================

function extractPrimitives(symbol) {
  const out = {
    rectangles: [], polylines: [], circles: [],
    arcs: [], pins: [], texts: [],
  };
  const parentName = typeof symbol[1] === 'string' ? symbol[1] : '';
  walk(symbol, parentName, out);
  return out;
}

function walk(node, parentName, out) {
  for (const child of node) {
    if (!Array.isArray(child)) continue;
    const kind = child[0];
    if (kind === 'symbol') {
      // Sub-Symbol "NAME_U_V" — Unit 0 = gemeinsame Teile, Unit 1 = erster
      // funktionaler Unit. Nur Unit <= 1 uebernehmen, damit Multi-Unit-
      // Symbole (Op-Amp mit 4 Einheiten) nicht alle 4 gleichzeitig rendern.
      const uv = parseSubsymbolName(typeof child[1] === 'string' ? child[1] : '', parentName);
      if (uv && uv.unit > 1) continue;
      walk(child, parentName, out);
    } else if (kind === 'rectangle') {
      out.rectangles.push(parseRectangle(child));
    } else if (kind === 'polyline') {
      out.polylines.push(parsePolyline(child));
    } else if (kind === 'circle') {
      out.circles.push(parseCircle(child));
    } else if (kind === 'arc') {
      out.arcs.push(parseArc(child));
    } else if (kind === 'pin') {
      out.pins.push(parsePin(child));
    } else if (kind === 'text') {
      out.texts.push(parseText(child));
    }
  }
}

function parseSubsymbolName(name, parentName) {
  if (!name.startsWith(parentName + '_')) return null;
  const rest = name.slice(parentName.length + 1);
  const m = /^(\d+)_(\d+)$/.exec(rest);
  if (!m) return null;
  return { unit: parseInt(m[1], 10), variant: parseInt(m[2], 10) };
}

function getFillType(node) {
  const f = findChild(node, 'fill');
  if (!f) return 'none';
  const t = findChild(f, 'type');
  return t ? String(t[1]) : 'none';
}

function parseRectangle(node) {
  const s = findChild(node, 'start');
  const e = findChild(node, 'end');
  if (!s || !e) return { x1: 0, y1: 0, x2: 0, y2: 0, fill: 'none' };
  return { x1: +s[1], y1: +s[2], x2: +e[1], y2: +e[2], fill: getFillType(node) };
}

function parsePolyline(node) {
  const pts = findChild(node, 'pts') || [];
  const points = [];
  for (const p of pts) {
    if (Array.isArray(p) && p[0] === 'xy') {
      points.push({ x: +p[1], y: +p[2] });
    }
  }
  return { points, fill: getFillType(node) };
}

function parseCircle(node) {
  const c = findChild(node, 'center');
  const r = findChild(node, 'radius');
  if (!c || !r) return { cx: 0, cy: 0, r: 0, fill: 'none' };
  return { cx: +c[1], cy: +c[2], r: +r[1], fill: getFillType(node) };
}

function parseArc(node) {
  const s = findChild(node, 'start');
  const m = findChild(node, 'mid');
  const e = findChild(node, 'end');
  if (!s || !m || !e) return null;
  return {
    x1: +s[1], y1: +s[2],
    xm: +m[1], ym: +m[2],
    x2: +e[1], y2: +e[2],
    fill: getFillType(node),
  };
}

function parsePin(node) {
  const type = typeof node[1] === 'string' ? node[1] : 'passive';
  const at = findChild(node, 'at');
  const lengthNode = findChild(node, 'length');
  const nameNode = findChild(node, 'name');
  const numberNode = findChild(node, 'number');
  return {
    type,
    x: at ? +at[1] : 0,
    y: at ? +at[2] : 0,
    rot: at && at[3] != null ? +at[3] : 0,
    length: lengthNode ? +lengthNode[1] : 2.54,
    name: nameNode ? String(nameNode[1] || '') : '',
    number: numberNode ? String(numberNode[1] || '') : '',
  };
}

function parseText(node) {
  const txt = node[1];
  const at = findChild(node, 'at');
  return {
    text: String(txt || ''),
    x: at ? +at[1] : 0,
    y: at ? +at[2] : 0,
    rot: at && at[3] != null ? +at[3] : 0,
  };
}

// =================== Pinout-Override ===================

function applyPinoutOverride(pins, override) {
  const byNum = new Map();
  for (const p of override) {
    if (p && p.pin != null) byNum.set(String(p.pin), p);
  }
  for (const pin of pins) {
    const o = byNum.get(pin.number);
    if (!o) continue;
    if (o.name) pin.name = o.name;
    if (o.type) pin.scanType = normalizeScanType(o.type);
    if (o.short) pin.scanShort = String(o.short);
  }
}

function normalizeScanType(t) {
  if (!t) return 'other';
  const s = String(t).toLowerCase();
  if (['power', 'vcc', 'vdd', 'vs', 'supply'].includes(s)) return 'power';
  if (['ground', 'gnd', 'vss', 'earth'].includes(s)) return 'ground';
  if (['input', 'in'].includes(s)) return 'input';
  if (['output', 'out'].includes(s)) return 'output';
  if (['io', 'i/o', 'bidir', 'bidirectional'].includes(s)) return 'io';
  if (['analog', 'adc', 'dac'].includes(s)) return 'analog';
  if (['clock', 'clk', 'xtal'].includes(s)) return 'clock';
  if (['nc', 'n/c', 'unused'].includes(s)) return 'nc';
  return 'other';
}

// =================== SVG-Rendering ===================

function buildSvg(prims) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const upd = (x, y) => {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  };
  for (const r of prims.rectangles) { upd(r.x1, r.y1); upd(r.x2, r.y2); }
  for (const p of prims.polylines) for (const pt of p.points) upd(pt.x, pt.y);
  for (const c of prims.circles) { upd(c.cx - c.r, c.cy - c.r); upd(c.cx + c.r, c.cy + c.r); }
  for (const a of prims.arcs) if (a) { upd(a.x1, a.y1); upd(a.xm, a.ym); upd(a.x2, a.y2); }
  for (const pin of prims.pins) {
    const ex = pin.x + pinDeltaX(pin);
    const ey = pin.y + pinDeltaY(pin);
    upd(pin.x, pin.y); upd(ex, ey);
    // Namen koennen ueber den Body hinaus rausragen — grob 4 mm reservieren
    upd(ex - 4, ey - 4); upd(ex + 4, ey + 4);
  }
  if (!isFinite(minX)) { minX = -10; minY = -10; maxX = 10; maxY = 10; }
  minX -= PAD_MM; minY -= PAD_MM; maxX += PAD_MM; maxY += PAD_MM;

  const vbW = (maxX - minX) * SCALE;
  const vbH = (maxY - minY) * SCALE;
  // KiCad Y-Achse zeigt nach oben, SVG nach unten → flippen.
  // Transform: sx = x*SCALE + tx ; sy = -y*SCALE + ty
  const tx = -minX * SCALE;
  const ty = maxY * SCALE;

  const svg = el('svg', {
    xmlns: SVG_NS,
    class: 'schematic-svg',
    viewBox: `0 0 ${vbW.toFixed(2)} ${vbH.toFixed(2)}`,
    preserveAspectRatio: 'xMidYMid meet',
  });
  const g = el('g', { class: 'schematic-root' });
  svg.appendChild(g);

  const toSvg = (x, y) => ({ sx: x * SCALE + tx, sy: -y * SCALE + ty });

  // Reihenfolge: gefuellte Flaechen zuerst, dann Linien, dann Pins, dann Text.
  for (const r of prims.rectangles) {
    const a = toSvg(r.x1, r.y1);
    const b = toSvg(r.x2, r.y2);
    g.appendChild(el('rect', {
      x: Math.min(a.sx, b.sx).toFixed(2),
      y: Math.min(a.sy, b.sy).toFixed(2),
      width: Math.abs(b.sx - a.sx).toFixed(2),
      height: Math.abs(b.sy - a.sy).toFixed(2),
      class: `sch-shape sch-rect sch-fill-${r.fill}`,
    }));
  }
  for (const p of prims.polylines) {
    if (p.points.length < 2) continue;
    const pts = p.points.map(pt => {
      const s = toSvg(pt.x, pt.y);
      return `${s.sx.toFixed(2)},${s.sy.toFixed(2)}`;
    }).join(' ');
    // Geschlossenes Polygon nur wenn gefuellt ODER wenn Start==End
    const closed = p.fill !== 'none' ||
      (p.points.length > 2 &&
       p.points[0].x === p.points[p.points.length - 1].x &&
       p.points[0].y === p.points[p.points.length - 1].y);
    g.appendChild(el(closed ? 'polygon' : 'polyline', {
      points: pts,
      class: `sch-shape sch-line sch-fill-${p.fill}`,
    }));
  }
  for (const c of prims.circles) {
    const s = toSvg(c.cx, c.cy);
    g.appendChild(el('circle', {
      cx: s.sx.toFixed(2),
      cy: s.sy.toFixed(2),
      r: (c.r * SCALE).toFixed(2),
      class: `sch-shape sch-circle sch-fill-${c.fill}`,
    }));
  }
  for (const a of prims.arcs) {
    if (!a) continue;
    const p1 = toSvg(a.x1, a.y1);
    const pm = toSvg(a.xm, a.ym);
    const p2 = toSvg(a.x2, a.y2);
    const d = threePointArcPath(p1, pm, p2);
    if (d) {
      g.appendChild(el('path', {
        d,
        class: `sch-shape sch-arc sch-fill-${a.fill}`,
      }));
    }
  }

  for (const pin of prims.pins) renderPin(g, pin, toSvg);

  for (const t of prims.texts) {
    const s = toSvg(t.x, t.y);
    g.appendChild(el('text', {
      x: s.sx.toFixed(2),
      y: s.sy.toFixed(2),
      class: 'sch-text',
      'font-size': FONT_TEXT,
      'text-anchor': 'middle',
      'dominant-baseline': 'middle',
    }, cleanText(t.text)));
  }

  return svg;
}

function pinDeltaX(pin) {
  const r = ((pin.rot || 0) % 360 + 360) % 360;
  if (r === 0) return pin.length;
  if (r === 180) return -pin.length;
  return 0;
}
function pinDeltaY(pin) {
  const r = ((pin.rot || 0) % 360 + 360) % 360;
  if (r === 90) return pin.length;
  if (r === 270) return -pin.length;
  return 0;
}

function renderPin(g, pin, toSvg) {
  const r = ((pin.rot || 0) % 360 + 360) % 360;
  const anchor = toSvg(pin.x, pin.y);
  const bodyXk = pin.x + pinDeltaX(pin);
  const bodyYk = pin.y + pinDeltaY(pin);
  const body = toSvg(bodyXk, bodyYk);

  const scanCls = pin.scanType ? ` sch-scan-${pin.scanType}` : '';

  g.appendChild(el('line', {
    x1: anchor.sx.toFixed(2), y1: anchor.sy.toFixed(2),
    x2: body.sx.toFixed(2),   y2: body.sy.toFixed(2),
    class: `sch-pin-line sch-pin-type-${pin.type}${scanCls}`,
  }));

  // Pin-Nummer: aussen am Stummel, senkrecht zur Pin-Richtung.
  if (pin.number && pin.number !== '~' && pin.number !== '') {
    const mx = (anchor.sx + body.sx) / 2;
    const my = (anchor.sy + body.sy) / 2;
    let nx = 0, ny = -6;
    if (r === 90 || r === 270) { nx = -8; ny = 0; }
    g.appendChild(el('text', {
      x: (mx + nx).toFixed(2), y: (my + ny).toFixed(2),
      class: 'sch-pin-num',
      'font-size': FONT_PIN_NUM,
      'text-anchor': (r === 90 || r === 270) ? 'end' : 'middle',
      'dominant-baseline': 'middle',
    }, pin.number));
  }

  // Pin-Name: innen am Body, in Richtung des Body-Zentrums.
  if (pin.name && pin.name !== '~' && pin.name !== '') {
    let nameX = body.sx;
    let nameY = body.sy;
    let anchorAttr = 'middle';
    const offset = 4;
    // "Innen" ist die Fortsetzung der Pin-Richtung ueber den Body-
    // Anschluss hinaus (also weiter weg vom Pin-Anker).
    if (r === 0)        { nameX += offset; anchorAttr = 'start'; }
    else if (r === 180) { nameX -= offset; anchorAttr = 'end'; }
    else if (r === 90)  { nameY -= offset; anchorAttr = 'middle'; }
    else if (r === 270) { nameY += offset; anchorAttr = 'middle'; }
    g.appendChild(el('text', {
      x: nameX.toFixed(2), y: nameY.toFixed(2),
      class: `sch-pin-name sch-pin-type-${pin.type}${scanCls}`,
      'font-size': FONT_PIN_NAME,
      'text-anchor': anchorAttr,
      'dominant-baseline': 'middle',
    }, cleanText(pin.name)));
  }
}

function cleanText(s) {
  // KiCads ~{NAME} = Overline. Klammerung entfernen (kein echtes Overline).
  return String(s || '').replace(/~\{([^}]*)\}/g, '$1');
}

function threePointArcPath(p1, pm, p2) {
  const ax = p1.sx, ay = p1.sy;
  const bx = pm.sx, by = pm.sy;
  const cx = p2.sx, cy = p2.sy;
  const d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
  if (Math.abs(d) < 1e-4) {
    return `M ${ax.toFixed(2)} ${ay.toFixed(2)} L ${cx.toFixed(2)} ${cy.toFixed(2)}`;
  }
  const ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d;
  const uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d;
  const r = Math.hypot(ax - ux, ay - uy);
  // Sweep-Flag: Kreuzprodukt der Teilstrecken (Start→Mid) × (Mid→End)
  const cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx);
  const sweep = cross > 0 ? 1 : 0;
  // Large-arc immer 0 — Symbol-Boegen sind typischerweise < 180°.
  return `M ${ax.toFixed(2)} ${ay.toFixed(2)} A ${r.toFixed(2)} ${r.toFixed(2)} 0 0 ${sweep} ${cx.toFixed(2)} ${cy.toFixed(2)}`;
}

// =================== DOM-Helper ===================

function el(tag, attrs, ...children) {
  const n = document.createElementNS(SVG_NS, tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v != null) n.setAttribute(k, String(v));
  }
  for (const c of children) {
    if (c == null) continue;
    n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  }
  return n;
}
