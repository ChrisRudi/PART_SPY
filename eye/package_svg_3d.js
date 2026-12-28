// Isometrische 3D-Ansicht der Bauteil-Packages. Projiziert cuboide
// Koerper + Pin-Extrusionen orthografisch auf ein 2D-SVG, malt die
// Flaechen im Painter's-Algorithmus nach 3D-Tiefe und stempelt die
// Pin-Namen flach auf die Oberseite der Pin-Beinchen — das Label wird
// per Matrix-Transform entlang der Pin-Achse ausgerichtet.
//
// Interaktion: Maus-Wheel zoomt um die Cursor-Position, Ziehen
// verschiebt. Initialer Zoom passt den Inhalt in den Viewbox.
//
// Exports:
//   renderPackage3D(containerEl, pkgSpec, pinout) -> boolean
//     returnt `false`, wenn das Template nicht als 3D darstellbar ist.
//     Der Aufrufer soll dann das 3D-Panel ausblenden.
//
// Unterstuetzte Templates:
//   - dip / soic / tssop / ssop / mlf → zweireihiger Cuboid
//   - qfp / lqfp / qfn              → quadratischer Cuboid, 4 Pinseiten
//   - sot23 / sot23-5 / sot23-6     → kleiner Cuboid, 3/5/6 Pins
// Alles andere (axial/radial/TO-220/TO-92) liefert `false`.

const SVG_NS = 'http://www.w3.org/2000/svg';
const ISO_A = Math.cos(Math.PI / 6); // ≈ 0.8660
const ISO_B = Math.sin(Math.PI / 6); // = 0.5
const VB_W = 900;
const VB_H = 560;

export function renderPackage3D(container, pkgSpec, pinout) {
  container.replaceChildren();
  if (!pkgSpec || !pkgSpec.template) return false;
  if (!supports3D(pkgSpec.template)) return false;

  const pc = Math.max(0, Number(pkgSpec.pin_count) || 0);
  const list = normalizePinout(pinout);

  let model;
  try {
    switch (pkgSpec.template) {
      case 'dip':
      case 'soic':
      case 'tssop':
      case 'ssop':
      case 'mlf':
        model = buildDipModel(pc, list, pkgSpec.template);
        break;
      case 'qfp':
      case 'lqfp':
      case 'qfn':
        model = buildQfpModel(pc, list);
        break;
      case 'sot23':
      case 'sot23-3':
        model = buildSotModel(3, list);
        break;
      case 'sot23-5':
        model = buildSotModel(5, list);
        break;
      case 'sot23-6':
        model = buildSotModel(6, list);
        break;
      default:
        return false;
    }
  } catch (e) {
    console.error('renderPackage3D:', e);
    return false;
  }
  if (!model) return false;

  const svg = renderModelToSvg(model);
  attachZoomPan(svg);
  container.appendChild(svg);
  return true;
}

function supports3D(tpl) {
  return [
    'dip', 'soic', 'tssop', 'ssop', 'mlf',
    'qfp', 'lqfp', 'qfn',
    'sot23', 'sot23-3', 'sot23-5', 'sot23-6',
  ].includes(tpl);
}

function normalizePinout(raw) {
  const out = [];
  if (!Array.isArray(raw)) return out;
  for (const p of raw) {
    if (!p) continue;
    const pinNum = Number(p.pin);
    if (isNaN(pinNum)) continue;
    out.push({
      pin: pinNum,
      name: String(p.name || ''),
      type: normalizeType(p.type),
      short: p.short ? String(p.short) : '',
    });
  }
  return out;
}

function normalizeType(t) {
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

function findPin(pinout, n) {
  return pinout.find(p => p.pin === n) || null;
}

// =================== Isometrische Projektion ===================
//
// Kamera schaut aus Richtung (+X, +Y, +Z) auf den Ursprung. +Y ist
// oben (screen-up), +X laeuft rechts-unten, +Z laeuft links-unten.
// Sichtbare Flaechen eines Cuboids: top (y=y2), right (x=x2) und
// front (z=z2). Painter's-Algorithmus nach Summen-Tiefe
// d = x + y + z aufsteigend (hinten nach vorne).

function proj(x, y, z) {
  return {
    sx: (x - z) * ISO_A,
    sy: (x + z) * ISO_B - y,
  };
}

// Die drei sichtbaren Flaechen eines axially-aligned Cuboids.
function cuboidFaces(x1, y1, z1, x2, y2, z2, materialCls) {
  return [
    {
      face: 'front',
      materialCls,
      points: [
        [x1, y1, z2], [x2, y1, z2], [x2, y2, z2], [x1, y2, z2],
      ],
    },
    {
      face: 'right',
      materialCls,
      points: [
        [x2, y1, z1], [x2, y2, z1], [x2, y2, z2], [x2, y1, z2],
      ],
    },
    {
      face: 'top',
      materialCls,
      points: [
        [x1, y2, z1], [x2, y2, z1], [x2, y2, z2], [x1, y2, z2],
      ],
    },
  ];
}

// =================== Model Builders ===================

function buildDipModel(pinCount, pinout, templateId) {
  if (pinCount < 2) pinCount = 2;
  const half = Math.ceil(pinCount / 2);

  const pitch = 44;
  const marginX = 10;
  const bodyLen = half * pitch + marginX * 2;                           // +X
  const bodyWidth = (templateId === 'tssop' || templateId === 'ssop')
    ? 32 : 56;                                                           // +Z
  const bodyHeight = 22;                                                 // +Y
  const pinLen = 46;
  const pinT = 11; // Pin-Dicke entlang Body-Laengsachse (+X)
  const pinY = 6;  // Pin-Dicke in Hoehe
  const pinMidY = bodyHeight * 0.45;

  const faces = [];
  const labels = [];

  // Body
  faces.push(...cuboidFaces(0, 0, 0, bodyLen, bodyHeight, bodyWidth, 'iso-body'));

  // Notch oben am x=0-Ende (Pin-1-Markierung)
  const notchDepth = 5;
  const notchW = 14;
  faces.push({
    face: 'top',
    materialCls: 'iso-notch',
    points: [
      [0, bodyHeight + 0.05, bodyWidth / 2 - notchW / 2],
      [notchDepth, bodyHeight + 0.05, bodyWidth / 2 - notchW / 2],
      [notchDepth, bodyHeight + 0.05, bodyWidth / 2 + notchW / 2],
      [0, bodyHeight + 0.05, bodyWidth / 2 + notchW / 2],
    ],
  });

  // Row 1 (z=0): pins 1..half, x aufsteigend, extrudieren in -Z
  for (let i = 0; i < half; i++) {
    const cx = marginX + (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      cx - pinT / 2, pinMidY - pinY / 2, -pinLen,
      cx + pinT / 2, pinMidY + pinY / 2, 0,
      'iso-pin',
    ));
    const n = i + 1;
    const p = findPin(pinout, n);
    labels.push({
      x: cx, y: pinMidY + pinY / 2 + 0.05, z: -pinLen / 2,
      pinAxis: 'z', pinDir: -1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  // Row 2 (z=bodyWidth): pins (pinCount..half+1) x aufsteigend, extrudieren in +Z
  for (let i = 0; i < half; i++) {
    const n = pinCount - i;
    if (n <= half) break;
    const cx = marginX + (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      cx - pinT / 2, pinMidY - pinY / 2, bodyWidth,
      cx + pinT / 2, pinMidY + pinY / 2, bodyWidth + pinLen,
      'iso-pin',
    ));
    const p = findPin(pinout, n);
    labels.push({
      x: cx, y: pinMidY + pinY / 2 + 0.05, z: bodyWidth + pinLen / 2,
      pinAxis: 'z', pinDir: +1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  return { faces, labels };
}

function buildQfpModel(pinCount, pinout) {
  if (pinCount < 4) pinCount = 4;
  const perSide = Math.ceil(pinCount / 4);

  const pitch = 30;
  const margin = 12;
  const bodySide = perSide * pitch + margin * 2;
  const bodyHeight = 18;
  const pinLen = 30;
  const pinT = 9;
  const pinY = 5;
  const pinMidY = bodyHeight * 0.5;

  const faces = [];
  const labels = [];

  // Body
  faces.push(...cuboidFaces(0, 0, 0, bodySide, bodyHeight, bodySide, 'iso-body'));

  // Pin-1-Dot: kleines Rechteck auf Top-Face in der x=0/z=0-Ecke
  const dotS = 5;
  faces.push({
    face: 'top',
    materialCls: 'iso-notch',
    points: [
      [margin * 0.5, bodyHeight + 0.05, margin * 0.5],
      [margin * 0.5 + dotS, bodyHeight + 0.05, margin * 0.5],
      [margin * 0.5 + dotS, bodyHeight + 0.05, margin * 0.5 + dotS],
      [margin * 0.5, bodyHeight + 0.05, margin * 0.5 + dotS],
    ],
  });

  // Zaehlung wie bei QFP-Datenblatt: Pin 1 links oben (x=0/z=0-Ecke),
  // dann gegen den Uhrzeigersinn: links (z steigend), unten (x steigend),
  // rechts (z fallend), oben (x fallend).
  let n = 1;

  // Linke Seite x=0: pins extrudieren in -X, z laeuft von margin aufwaerts
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const cz = margin + (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      -pinLen, pinMidY - pinY / 2, cz - pinT / 2,
      0, pinMidY + pinY / 2, cz + pinT / 2,
      'iso-pin',
    ));
    const p = findPin(pinout, n);
    labels.push({
      x: -pinLen / 2, y: pinMidY + pinY / 2 + 0.05, z: cz,
      pinAxis: 'x', pinDir: -1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  // Unten z=bodySide: pins extrudieren in +Z, x laeuft von margin aufwaerts
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const cx = margin + (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      cx - pinT / 2, pinMidY - pinY / 2, bodySide,
      cx + pinT / 2, pinMidY + pinY / 2, bodySide + pinLen,
      'iso-pin',
    ));
    const p = findPin(pinout, n);
    labels.push({
      x: cx, y: pinMidY + pinY / 2 + 0.05, z: bodySide + pinLen / 2,
      pinAxis: 'z', pinDir: +1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  // Rechte Seite x=bodySide: pins extrudieren in +X, z laeuft von oben nach unten
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const cz = bodySide - margin - (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      bodySide, pinMidY - pinY / 2, cz - pinT / 2,
      bodySide + pinLen, pinMidY + pinY / 2, cz + pinT / 2,
      'iso-pin',
    ));
    const p = findPin(pinout, n);
    labels.push({
      x: bodySide + pinLen / 2, y: pinMidY + pinY / 2 + 0.05, z: cz,
      pinAxis: 'x', pinDir: +1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  // Oben z=0: pins extrudieren in -Z, x laeuft rueckwaerts
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const cx = bodySide - margin - (i + 0.5) * pitch;
    faces.push(...cuboidFaces(
      cx - pinT / 2, pinMidY - pinY / 2, -pinLen,
      cx + pinT / 2, pinMidY + pinY / 2, 0,
      'iso-pin',
    ));
    const p = findPin(pinout, n);
    labels.push({
      x: cx, y: pinMidY + pinY / 2 + 0.05, z: -pinLen / 2,
      pinAxis: 'z', pinDir: -1,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: n,
    });
  }

  return { faces, labels };
}

function buildSotModel(pinCount, pinout) {
  const bodyLen = 80;
  const bodyWidth = 46;
  const bodyHeight = 20;
  const pinLen = 30;
  const pinT = 9;
  const pinY = 5;
  const pinMidY = bodyHeight * 0.45;

  const faces = [];
  const labels = [];

  faces.push(...cuboidFaces(0, 0, 0, bodyLen, bodyHeight, bodyWidth, 'iso-body'));

  // Pin-1-Dot
  faces.push({
    face: 'top',
    materialCls: 'iso-notch',
    points: [
      [4, bodyHeight + 0.05, 4],
      [8, bodyHeight + 0.05, 4],
      [8, bodyHeight + 0.05, 8],
      [4, bodyHeight + 0.05, 8],
    ],
  });

  let positions;
  if (pinCount === 3) {
    positions = [
      { n: 1, cx: bodyLen * 0.28, side: 0 },
      { n: 2, cx: bodyLen * 0.72, side: 0 },
      { n: 3, cx: bodyLen * 0.5,  side: 1 },
    ];
  } else if (pinCount === 5) {
    positions = [
      { n: 1, cx: bodyLen * 0.2,  side: 0 },
      { n: 2, cx: bodyLen * 0.5,  side: 0 },
      { n: 3, cx: bodyLen * 0.8,  side: 0 },
      { n: 4, cx: bodyLen * 0.8,  side: 1 },
      { n: 5, cx: bodyLen * 0.2,  side: 1 },
    ];
  } else {
    positions = [
      { n: 1, cx: bodyLen * 0.2, side: 0 },
      { n: 2, cx: bodyLen * 0.5, side: 0 },
      { n: 3, cx: bodyLen * 0.8, side: 0 },
      { n: 4, cx: bodyLen * 0.8, side: 1 },
      { n: 5, cx: bodyLen * 0.5, side: 1 },
      { n: 6, cx: bodyLen * 0.2, side: 1 },
    ];
  }

  for (const pos of positions) {
    const dir = pos.side === 0 ? -1 : +1;
    const zStart = dir < 0 ? -pinLen : bodyWidth;
    const zEnd = dir < 0 ? 0 : bodyWidth + pinLen;
    faces.push(...cuboidFaces(
      pos.cx - pinT / 2, pinMidY - pinY / 2, zStart,
      pos.cx + pinT / 2, pinMidY + pinY / 2, zEnd,
      'iso-pin',
    ));
    const labelZ = dir < 0 ? -pinLen / 2 : bodyWidth + pinLen / 2;
    const p = findPin(pinout, pos.n);
    labels.push({
      x: pos.cx, y: pinMidY + pinY / 2 + 0.05, z: labelZ,
      pinAxis: 'z', pinDir: dir,
      name: p ? p.name : '',
      short: p ? p.short : '',
      type: p ? p.type : 'other',
      num: pos.n,
    });
  }

  return { faces, labels };
}

// =================== SVG-Rendering ===================

function renderModelToSvg(model) {
  // Flaechen nach 3D-Tiefe sortieren: d = x + y + z (Dot-Product mit
  // Kamera-Richtung (1,1,1)). Kleinste Tiefe zuerst → hinten zuerst
  // malen.
  const sortedFaces = [...model.faces].sort((a, b) => {
    const da = avgDepth(a.points);
    const db = avgDepth(b.points);
    return da - db;
  });

  // Bounding-Box aller projizierten Punkte (inkl. Labels)
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const f of model.faces) {
    for (const p of f.points) {
      const s = proj(p[0], p[1], p[2]);
      if (s.sx < minX) minX = s.sx;
      if (s.sx > maxX) maxX = s.sx;
      if (s.sy < minY) minY = s.sy;
      if (s.sy > maxY) maxY = s.sy;
    }
  }
  for (const lbl of model.labels) {
    const s = proj(lbl.x, lbl.y, lbl.z);
    if (s.sx < minX) minX = s.sx;
    if (s.sx > maxX) maxX = s.sx;
    if (s.sy < minY) minY = s.sy;
    if (s.sy > maxY) maxY = s.sy;
  }

  const contentW = Math.max(1, maxX - minX);
  const contentH = Math.max(1, maxY - minY);
  const fitScale = Math.min((VB_W - 60) / contentW, (VB_H - 100) / contentH);
  const centerContentX = (minX + maxX) / 2;
  const centerContentY = (minY + maxY) / 2;
  const tx = VB_W / 2 - centerContentX * fitScale;
  const ty = (VB_H - 30) / 2 - centerContentY * fitScale;

  const svg = el('svg', {
    xmlns: SVG_NS,
    class: 'package-svg package-svg-3d',
    viewBox: `0 0 ${VB_W} ${VB_H}`,
    preserveAspectRatio: 'xMidYMid meet',
  });

  const zoomG = el('g', {
    class: 'iso-zoom',
    transform: `translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${fitScale.toFixed(4)})`,
  });
  svg.appendChild(zoomG);

  // zoom-Fit-Scale merken (Doppelklick = reset)
  svg.dataset.fitTx = tx.toFixed(2);
  svg.dataset.fitTy = ty.toFixed(2);
  svg.dataset.fitScale = fitScale.toFixed(4);

  // Faces zeichnen
  for (const f of sortedFaces) {
    const pts2d = f.points.map(p => proj(p[0], p[1], p[2]));
    const poly = el('polygon', {
      class: `iso-face iso-face-${f.face} ${f.materialCls}`,
      points: pts2d.map(p => `${p.sx.toFixed(2)},${p.sy.toFixed(2)}`).join(' '),
    });
    zoomG.appendChild(poly);
  }

  // Pin-Labels (immer oben drauf)
  for (const lbl of model.labels) {
    appendPinLabel(zoomG, lbl);
  }

  // Hinweistext unten rechts, ausserhalb des Zoom-Groups (fix)
  const hint = el('text', {
    x: VB_W - 12, y: VB_H - 12,
    class: 'iso-zoom-hint',
    'text-anchor': 'end',
  }, 'Mausrad: Zoom  ·  Ziehen: Verschieben  ·  Doppelklick: Reset');
  svg.appendChild(hint);

  return svg;
}

function avgDepth(points) {
  let s = 0;
  for (const p of points) s += p[0] + p[1] + p[2];
  return s / points.length;
}

function appendPinLabel(parentG, lbl) {
  const center = proj(lbl.x, lbl.y, lbl.z);

  // Basislinien-Richtung im Screen: Projektion der Pin-Achse.
  let basis3d;
  if (lbl.pinAxis === 'x') basis3d = [lbl.pinDir, 0, 0];
  else basis3d = [0, 0, lbl.pinDir];

  let bx = (basis3d[0] - basis3d[2]) * ISO_A;
  let by = (basis3d[0] + basis3d[2]) * ISO_B - basis3d[1];
  const blen = Math.hypot(bx, by) || 1;
  bx /= blen; by /= blen;

  // Wenn Basislinie nach links zeigt, umdrehen — sonst laeuft der Text
  // rueckwaerts und ist unlesbar.
  if (bx < -0.001) { bx = -bx; by = -by; }

  // Matrix: local (1,0) → Baseline-Richtung, local (0,1) → screen (0,1)
  // (Text ist "aufrecht" in Screen-Y, Baseline entlang Pin-Achse).
  const a = bx, b = by;
  const c = 0, d = 1;
  const g = el('g', {
    class: `iso-pin-label pin-label pin-type-${lbl.type || 'other'}`,
    transform: `matrix(${a.toFixed(4)} ${b.toFixed(4)} ${c} ${d} ${center.sx.toFixed(2)} ${center.sy.toFixed(2)})`,
  });
  const t = el('text', {
    x: 0, y: 0,
    class: 'iso-pin-name pin-name',
    'text-anchor': 'middle',
    'dominant-baseline': 'middle',
  });
  const displayName = lbl.name || `(${lbl.num})`;
  t.appendChild(document.createTextNode(displayName));
  if (lbl.short) {
    const tsp = el('tspan', { class: 'pin-short', dx: 5 });
    tsp.appendChild(document.createTextNode(lbl.short));
    t.appendChild(tsp);
  }
  g.appendChild(t);
  parentG.appendChild(g);
}

// =================== Zoom + Pan ===================

function attachZoomPan(svg) {
  const zoomG = svg.querySelector('.iso-zoom');
  if (!zoomG) return;

  const fitScale = parseFloat(svg.dataset.fitScale);
  const fitTx = parseFloat(svg.dataset.fitTx);
  const fitTy = parseFloat(svg.dataset.fitTy);

  let scale = fitScale;
  let tx = fitTx;
  let ty = fitTy;

  const apply = () => {
    zoomG.setAttribute('transform',
      `translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${scale.toFixed(4)})`);
  };

  const cursorInViewBox = (e) => {
    const pt = svg.createSVGPoint();
    pt.x = e.clientX;
    pt.y = e.clientY;
    const ctm = svg.getScreenCTM();
    if (!ctm) return null;
    return pt.matrixTransform(ctm.inverse());
  };

  svg.addEventListener('wheel', (e) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? 1.15 : 1 / 1.15;
    const newScale = Math.max(fitScale * 0.5, Math.min(fitScale * 6, scale * delta));
    if (newScale === scale) return;
    const c = cursorInViewBox(e);
    if (!c) { scale = newScale; apply(); return; }
    // Inhalts-Koordinate unter Cursor: (c.x - tx) / scale
    const cx = (c.x - tx) / scale;
    const cy = (c.y - ty) / scale;
    tx = c.x - newScale * cx;
    ty = c.y - newScale * cy;
    scale = newScale;
    apply();
  }, { passive: false });

  let dragging = false;
  let lastX = 0, lastY = 0;
  svg.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 && e.pointerType === 'mouse') return;
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const ctm = svg.getScreenCTM();
    if (!ctm || !ctm.a) return;
    // Screen-Pixel-Delta in viewBox-Units umrechnen (ctm.a = x-Skalierung,
    // ctm.d = y-Skalierung; in unserem Fall ohne Rotation identisch).
    tx += (e.clientX - lastX) / ctm.a;
    ty += (e.clientY - lastY) / ctm.d;
    lastX = e.clientX;
    lastY = e.clientY;
    apply();
  });
  const endDrag = (e) => {
    if (!dragging) return;
    dragging = false;
    try { svg.releasePointerCapture(e.pointerId); } catch {}
  };
  svg.addEventListener('pointerup', endDrag);
  svg.addEventListener('pointercancel', endDrag);
  svg.addEventListener('pointerleave', endDrag);

  svg.addEventListener('dblclick', (e) => {
    e.preventDefault();
    scale = fitScale;
    tx = fitTx;
    ty = fitTy;
    apply();
  });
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
