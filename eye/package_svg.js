// Package-SVG-Templates im Datenblatt-Pinout-Stil. Alles DOM-basiert
// (createElementNS), damit die vom Modell gelieferten Pin-Namen niemals
// ueber innerHTML in den DOM kommen.
//
// Layout-Konvention (analog zu klassischen Datenblatt-"Pin Configuration"-
// Diagrammen):
//   - Top-down-Sicht auf das Gehaeuse, Rechteck mit Notch + Pin-1-Dot bei
//     DIP/SOIC/TSSOP, quadratisch bei QFP/QFN, Halbmond bei TO-92 etc.
//   - Pin-Stummel als kurze Rechtecke/Linien an den Body-Kanten.
//   - Pin-Nummer AUSSEN am Ende des Stummels (so wie im Datenblatt).
//   - Pin-Name INNERHALB des Body-Rechtecks an der Kante des zugehoerigen
//     Pins fuer 2-Reihen-Packages (DIP/SOIC/TSSOP/SSOP/MLF). Fuer 4-Reihen-
//     Packages (QFP/QFN/LQFP) stehen die Namen AUSSEN in Stern-Anordnung,
//     Top/Bottom um 90 Grad rotiert, weil innen zu wenig Platz ist.
//   - Kleine Packages (SOT-23, TO-*, axial, radial) haben Namen aussen
//     nahe am jeweiligen Pin-Stummel.
//
// Exports:
//   renderPackage(containerEl, pkgSpec, pinout)
//
// pkgSpec:
//   { template: 'dip'|'soic'|'tssop'|'ssop'|'mlf'|'qfp'|'lqfp'|'qfn'|
//               'sot23'|'sot23-5'|'sot23-6'|'to-220'|'to-92'|
//               'axial'|'radial'|'generic',
//     pin_count: number }
//
// pinout:
//   [{ pin: number, name: string, type: string, short?: string }, ...]
//
// pin.type ∈ {power, ground, input, output, io, analog, clock, nc, other}

const SVG_NS = 'http://www.w3.org/2000/svg';

export function renderPackage(container, pkgSpec, pinout) {
  container.replaceChildren();
  if (!pkgSpec || !pkgSpec.template) {
    renderFallbackText(container, 'Package unbekannt');
    return;
  }
  const pc = Math.max(0, Number(pkgSpec.pin_count) || 0);
  const list = normalizePinout(pinout, pc);
  let svg;
  try {
    switch (pkgSpec.template) {
      case 'dip':
      case 'soic':
      case 'tssop':
      case 'ssop':
      case 'mlf':
        svg = renderDualInLine(pc, list, pkgSpec.template);
        break;
      case 'qfp':
      case 'lqfp':
      case 'qfn':
        svg = renderQuadFlat(pc, list);
        break;
      case 'sot23':
      case 'sot23-3':
        svg = renderSotSmall(3, list);
        break;
      case 'sot23-5':
        svg = renderSotSmall(5, list);
        break;
      case 'sot23-6':
        svg = renderSotSmall(6, list);
        break;
      case 'to-220':
      case 'to220':
        svg = renderTo220(list);
        break;
      case 'to-92':
      case 'to92':
        svg = renderTo92(list);
        break;
      case 'axial':
        svg = renderAxial(list);
        break;
      case 'radial':
        svg = renderRadial(list);
        break;
      default:
        svg = renderGeneric(pc, list);
    }
  } catch (e) {
    console.error('renderPackage:', e);
    renderFallbackText(container, 'Rendering fehlgeschlagen');
    return;
  }
  container.appendChild(svg);
}

function normalizePinout(raw, pinCount) {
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

// =================== Helpers ===================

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

function newSvg(vbWidth, vbHeight) {
  return el('svg', {
    xmlns: SVG_NS,
    viewBox: `0 0 ${vbWidth} ${vbHeight}`,
    class: 'package-svg',
    preserveAspectRatio: 'xMidYMid meet',
  });
}

// Einzeilige Pin-Beschriftung: "NAME  short". Name wird ueber CSS-Klasse
// pin-type-* eingefaerbt, short ist dim.
function pinLabel(x, y, name, short, type, anchor) {
  const g = el('g', { class: `pin-label pin-type-${type || 'other'}` });
  const t = el('text', {
    x, y,
    class: 'pin-name',
    'text-anchor': anchor,
    'dominant-baseline': 'middle',
  });
  t.appendChild(document.createTextNode(name || ''));
  if (short) {
    const tsp = el('tspan', { class: 'pin-short', dx: 8 });
    tsp.appendChild(document.createTextNode(short));
    t.appendChild(tsp);
  }
  g.appendChild(t);
  return g;
}

// Um einen Winkel gedrehte Pin-Beschriftung fuer Top-/Bottom-Seiten von
// QFP/QFN. Rotation erfolgt um den Ankerpunkt (x,y), sodass der Text
// radial vom Pin wegzeigt.
function pinLabelRotated(x, y, name, short, type, angle, anchor) {
  const g = el('g', {
    class: `pin-label pin-type-${type || 'other'}`,
    transform: `rotate(${angle} ${x} ${y})`,
  });
  const t = el('text', {
    x, y,
    class: 'pin-name',
    'text-anchor': anchor,
    'dominant-baseline': 'middle',
  });
  t.appendChild(document.createTextNode(name || ''));
  if (short) {
    const tsp = el('tspan', { class: 'pin-short', dx: 8 });
    tsp.appendChild(document.createTextNode(short));
    t.appendChild(tsp);
  }
  g.appendChild(t);
  return g;
}

function renderFallbackText(container, msg) {
  const p = document.createElement('p');
  p.className = 'package-fallback';
  p.textContent = msg;
  container.appendChild(p);
}

function findPin(pinout, n) {
  return pinout.find(p => p.pin === n) || null;
}

// =================== DIP / SOIC / TSSOP / SSOP / MLF ===================
//
// Datenblatt-Stil: breites Body-Rechteck, Pin-Namen INNERHALB des Bodys,
// Pin-Nummern AUSSEN am Stummel. Das ist die Variante aus den klassischen
// Pin-Configuration-Diagrammen (NE555, LM358, ATtiny, 74HC-Serie etc.).

function renderDualInLine(pinCount, pinout, templateId) {
  if (pinCount < 2) pinCount = 2;
  const half = Math.ceil(pinCount / 2);
  const pitch = 50;
  // Body breit genug, damit die zwei Pin-Namen-Spalten bequem passen.
  const bodyWidth = templateId === 'tssop' || templateId === 'ssop' ? 440 : 500;
  const sideMargin = 60; // Platz fuer Pin-Nummern + Stummel aussen
  const width = bodyWidth + sideMargin * 2;
  const bodyX = sideMargin;
  const bodyTopY = 40;
  const bodyHeight = half * pitch + 40;
  const bodyBottomY = bodyTopY + bodyHeight;
  const height = bodyBottomY + 40;

  const svg = newSvg(width, height);

  // Body
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyTopY,
    width: bodyWidth, height: bodyHeight,
    rx: 4, class: 'pkg-body',
  }));
  // Notch in der Mitte der Oberkante
  svg.appendChild(el('path', {
    d: `M ${bodyX + bodyWidth / 2 - 16} ${bodyTopY}
        a 16 16 0 0 0 32 0`,
    class: 'pkg-notch',
  }));
  // Pin-1-Dot oben links im Body (klassisch)
  svg.appendChild(el('circle', {
    cx: bodyX + 18, cy: bodyTopY + 18, r: 4, class: 'pkg-dot',
  }));

  const pinStub = 14;
  const pinH = 7;
  const innerInset = 32; // Abstand der Namen von der Body-Kante

  for (let i = 0; i < half; i++) {
    const cy = bodyTopY + 32 + i * pitch;

    // Linke Pins: nummeriert 1..half von oben nach unten
    const leftNum = i + 1;
    svg.appendChild(el('rect', {
      x: bodyX - pinStub, y: cy - pinH / 2,
      width: pinStub, height: pinH, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: bodyX - pinStub - 8, y: cy,
      class: 'pkg-num', 'text-anchor': 'end',
      'dominant-baseline': 'middle',
    }, String(leftNum)));
    const leftPin = findPin(pinout, leftNum);
    if (leftPin) {
      svg.appendChild(pinLabel(
        bodyX + innerInset, cy,
        leftPin.name, leftPin.short, leftPin.type, 'start',
      ));
    }

    // Rechte Pins: pinCount..half+1 von oben nach unten
    const rightNum = pinCount - i;
    if (rightNum > half) {
      svg.appendChild(el('rect', {
        x: bodyX + bodyWidth, y: cy - pinH / 2,
        width: pinStub, height: pinH, class: 'pkg-pin',
      }));
      svg.appendChild(el('text', {
        x: bodyX + bodyWidth + pinStub + 8, y: cy,
        class: 'pkg-num', 'text-anchor': 'start',
        'dominant-baseline': 'middle',
      }, String(rightNum)));
      const rightPin = findPin(pinout, rightNum);
      if (rightPin) {
        svg.appendChild(pinLabel(
          bodyX + bodyWidth - innerInset, cy,
          rightPin.name, rightPin.short, rightPin.type, 'end',
        ));
      }
    }
  }

  return svg;
}

// =================== QFP / QFN / LQFP ===================
//
// Datenblatt-Stil: quadratischer Body, Pin-Nummern aussen am Stummel, Pin-
// Namen AUSSEN in Stern-Anordnung. Top- und Bottom-Pins bekommen um 90°
// gedrehten Text, damit die Beschriftung radial vom Body wegzeigt. Das ist
// das klassische QFP-Pinout (STM32, MCP-Serie etc.).

function renderQuadFlat(pinCount, pinout) {
  if (pinCount < 4) pinCount = 4;
  const perSide = Math.ceil(pinCount / 4);
  const pitch = 32;
  const bodySide = perSide * pitch + 40;
  const labelMargin = 220;
  const total = bodySide + labelMargin * 2;
  const cx = labelMargin;
  const cy = labelMargin;

  const svg = newSvg(total, total);

  // Body
  svg.appendChild(el('rect', {
    x: cx, y: cy, width: bodySide, height: bodySide,
    rx: 4, class: 'pkg-body',
  }));
  // Pin-1-Dot links oben im Body
  svg.appendChild(el('circle', {
    cx: cx + 18, cy: cy + 18, r: 5, class: 'pkg-dot',
  }));

  const pinStub = 14;
  const pinW = 5;
  const numGap = 6;
  const labelGap = 28;

  // Pin-Zaehlung QFP: Pin 1 links oben, dann gegen den Uhrzeigersinn.
  //   links  (oben->unten) = 1..perSide
  //   unten  (links->rechts) = perSide+1..2*perSide
  //   rechts (unten->oben) = 2*perSide+1..3*perSide
  //   oben   (rechts->links) = 3*perSide+1..4*perSide
  let n = 1;

  // Linke Seite
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const py = cy + 30 + i * pitch;
    svg.appendChild(el('rect', {
      x: cx - pinStub, y: py - pinW / 2,
      width: pinStub, height: pinW, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: cx - pinStub - numGap, y: py,
      class: 'pkg-num', 'text-anchor': 'end',
      'dominant-baseline': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      cx - pinStub - numGap - labelGap, py,
      p.name, p.short, p.type, 'end',
    ));
  }

  // Unten
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const px = cx + 30 + i * pitch;
    const by = cy + bodySide;
    svg.appendChild(el('rect', {
      x: px - pinW / 2, y: by,
      width: pinW, height: pinStub, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: px, y: by + pinStub + numGap + 10,
      class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabelRotated(
      px, by + pinStub + numGap + labelGap + 6,
      p.name, p.short, p.type, 90, 'start',
    ));
  }

  // Rechts
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const py = cy + bodySide - 30 - i * pitch;
    const rx = cx + bodySide;
    svg.appendChild(el('rect', {
      x: rx, y: py - pinW / 2,
      width: pinStub, height: pinW, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: rx + pinStub + numGap, y: py,
      class: 'pkg-num', 'text-anchor': 'start',
      'dominant-baseline': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      rx + pinStub + numGap + labelGap, py,
      p.name, p.short, p.type, 'start',
    ));
  }

  // Oben
  for (let i = 0; i < perSide && n <= pinCount; i++, n++) {
    const px = cx + bodySide - 30 - i * pitch;
    const ty = cy;
    svg.appendChild(el('rect', {
      x: px - pinW / 2, y: ty - pinStub,
      width: pinW, height: pinStub, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: px, y: ty - pinStub - numGap - 4,
      class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabelRotated(
      px, ty - pinStub - numGap - labelGap - 2,
      p.name, p.short, p.type, -90, 'start',
    ));
  }

  return svg;
}

// =================== SOT-23 / SOT-23-5 / SOT-23-6 ===================
//
// Kleines Gehaeuse — die Namen passen nicht in den Body. Layout wie in
// typischen SOT-Datenblaettern: Body-Rechteck, kurze Pin-Stummel, Pin-
// Nummern direkt am Body, Namen ausserhalb.

function renderSotSmall(pinCount, pinout) {
  const width = 640;
  const height = 440;
  const bodyW = 200;
  const bodyH = 120;
  const bodyX = (width - bodyW) / 2;
  const bodyY = (height - bodyH) / 2;

  const svg = newSvg(width, height);
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY, width: bodyW, height: bodyH,
    rx: 8, class: 'pkg-body',
  }));
  svg.appendChild(el('circle', {
    cx: bodyX + 16, cy: bodyY + 16, r: 4, class: 'pkg-dot',
  }));

  const pinLen = 18;
  const pinW = 8;

  if (pinCount === 3) {
    const positions = [
      { n: 1, x: bodyX + bodyW * 0.25, y: bodyY + bodyH, dir: 'down' },
      { n: 2, x: bodyX + bodyW * 0.75, y: bodyY + bodyH, dir: 'down' },
      { n: 3, x: bodyX + bodyW * 0.5,  y: bodyY,         dir: 'up' },
    ];
    for (const pos of positions) drawSmallPin(svg, pinout, pos, pinLen, pinW);
  } else if (pinCount === 5) {
    const positions = [
      { n: 1, x: bodyX + bodyW * 0.2, y: bodyY + bodyH, dir: 'down' },
      { n: 2, x: bodyX + bodyW * 0.5, y: bodyY + bodyH, dir: 'down' },
      { n: 3, x: bodyX + bodyW * 0.8, y: bodyY + bodyH, dir: 'down' },
      { n: 4, x: bodyX + bodyW * 0.75, y: bodyY,        dir: 'up' },
      { n: 5, x: bodyX + bodyW * 0.25, y: bodyY,        dir: 'up' },
    ];
    for (const pos of positions) drawSmallPin(svg, pinout, pos, pinLen, pinW);
  } else {
    const positions = [
      { n: 1, x: bodyX + bodyW * 0.2, y: bodyY + bodyH, dir: 'down' },
      { n: 2, x: bodyX + bodyW * 0.5, y: bodyY + bodyH, dir: 'down' },
      { n: 3, x: bodyX + bodyW * 0.8, y: bodyY + bodyH, dir: 'down' },
      { n: 4, x: bodyX + bodyW * 0.8, y: bodyY,         dir: 'up' },
      { n: 5, x: bodyX + bodyW * 0.5, y: bodyY,         dir: 'up' },
      { n: 6, x: bodyX + bodyW * 0.2, y: bodyY,         dir: 'up' },
    ];
    for (const pos of positions) drawSmallPin(svg, pinout, pos, pinLen, pinW);
  }

  return svg;
}

function drawSmallPin(svg, pinout, pos, pinLen, pinW) {
  const { x, y, dir, n } = pos;
  if (dir === 'down') {
    svg.appendChild(el('rect', {
      x: x - pinW / 2, y,
      width: pinW, height: pinLen, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x, y: y - 8, class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      x, y + pinLen + 24, p.name, p.short, p.type, 'middle',
    ));
  } else {
    svg.appendChild(el('rect', {
      x: x - pinW / 2, y: y - pinLen,
      width: pinW, height: pinLen, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x, y: y + 18, class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      x, y - pinLen - 16, p.name, p.short, p.type, 'middle',
    ));
  }
}

// =================== TO-220 ===================

function renderTo220(pinout) {
  const width = 520;
  const height = 660;
  const svg = newSvg(width, height);

  const bodyX = 160, bodyY = 80, bodyW = 200, bodyH = 240;

  // Kuehlfahne oben mit Montageloch
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY, width: bodyW, height: 54,
    rx: 4, class: 'pkg-tab',
  }));
  svg.appendChild(el('circle', {
    cx: bodyX + bodyW / 2, cy: bodyY + 27, r: 11,
    class: 'pkg-tab-hole',
  }));

  // Body
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY + 54, width: bodyW, height: bodyH - 54,
    rx: 4, class: 'pkg-body',
  }));

  const pinLen = 170;
  const pinW = 10;
  const pinY = bodyY + bodyH;
  const xs = [bodyX + bodyW * 0.2, bodyX + bodyW * 0.5, bodyX + bodyW * 0.8];
  for (let i = 0; i < 3; i++) {
    const n = i + 1;
    svg.appendChild(el('rect', {
      x: xs[i] - pinW / 2, y: pinY,
      width: pinW, height: pinLen, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: xs[i], y: pinY + 24, class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      xs[i], pinY + pinLen + 26, p.name, p.short, p.type, 'middle',
    ));
  }

  return svg;
}

// =================== TO-92 ===================

function renderTo92(pinout) {
  const width = 520;
  const height = 580;
  const svg = newSvg(width, height);
  const cx = width / 2;
  const bodyY = 80, bodyR = 130;

  // Body als Halbmond (Kreis mit abgeflachter Unterseite)
  svg.appendChild(el('path', {
    d: `M ${cx - bodyR} ${bodyY + bodyR}
        A ${bodyR} ${bodyR} 0 1 1 ${cx + bodyR} ${bodyY + bodyR}
        L ${cx + bodyR * 0.75} ${bodyY + bodyR}
        L ${cx - bodyR * 0.75} ${bodyY + bodyR} Z`,
    class: 'pkg-body',
  }));

  const pinLen = 200;
  const pinW = 10;
  const pinY = bodyY + bodyR;
  const xs = [cx - 44, cx, cx + 44];
  for (let i = 0; i < 3; i++) {
    const n = i + 1;
    svg.appendChild(el('rect', {
      x: xs[i] - pinW / 2, y: pinY,
      width: pinW, height: pinLen, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: xs[i], y: pinY + 22, class: 'pkg-num', 'text-anchor': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      xs[i], pinY + pinLen + 26, p.name, p.short, p.type, 'middle',
    ));
  }

  return svg;
}

// =================== Axial (Widerstand / Diode) ===================

function renderAxial(pinout) {
  const width = 760;
  const height = 260;
  const svg = newSvg(width, height);
  const cy = height / 2;
  const bodyW = 300;
  const bodyH = 90;
  const bodyX = (width - bodyW) / 2;
  const bodyY = cy - bodyH / 2;

  // Leads
  svg.appendChild(el('line', {
    x1: 40, y1: cy, x2: bodyX, y2: cy, class: 'pkg-lead',
  }));
  svg.appendChild(el('line', {
    x1: bodyX + bodyW, y1: cy, x2: width - 40, y2: cy, class: 'pkg-lead',
  }));

  // Body (Pille)
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY, width: bodyW, height: bodyH,
    rx: 42, class: 'pkg-body',
  }));

  const pins = [
    { n: 1, x: 40,         anchor: 'start' },
    { n: 2, x: width - 40, anchor: 'end' },
  ];
  for (const pos of pins) {
    svg.appendChild(el('text', {
      x: pos.x, y: cy - 22, class: 'pkg-num', 'text-anchor': 'middle',
    }, String(pos.n)));
    const p = findPin(pinout, pos.n);
    if (p) svg.appendChild(pinLabel(
      pos.x, cy + 34, p.name, p.short, p.type, 'middle',
    ));
  }

  return svg;
}

// =================== Radial (Elko / Keramik) ===================

function renderRadial(pinout) {
  const width = 460;
  const height = 620;
  const svg = newSvg(width, height);
  const cx = width / 2;
  const bodyY = 40;
  const bodyW = 240;
  const bodyH = 300;
  const bodyX = cx - bodyW / 2;

  // Body (Seitenansicht Elko)
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY, width: bodyW, height: bodyH,
    rx: 30, class: 'pkg-body',
  }));
  // Polaritaetsstreifen (Minus-Seite)
  svg.appendChild(el('rect', {
    x: bodyX + 8, y: bodyY + 22, width: 34, height: bodyH - 44,
    class: 'pkg-polarity',
  }));

  // Leads
  const pinLen = 200;
  const leftLeadX = cx - 44, rightLeadX = cx + 44;
  svg.appendChild(el('line', {
    x1: leftLeadX, y1: bodyY + bodyH, x2: leftLeadX, y2: bodyY + bodyH + pinLen,
    class: 'pkg-lead',
  }));
  svg.appendChild(el('line', {
    x1: rightLeadX, y1: bodyY + bodyH, x2: rightLeadX, y2: bodyY + bodyH + pinLen,
    class: 'pkg-lead',
  }));

  const pinsMeta = [
    { n: 1, x: leftLeadX },
    { n: 2, x: rightLeadX },
  ];
  for (const pos of pinsMeta) {
    svg.appendChild(el('text', {
      x: pos.x + 16, y: bodyY + bodyH + 26, class: 'pkg-num',
    }, String(pos.n)));
    const p = findPin(pinout, pos.n);
    if (p) svg.appendChild(pinLabel(
      pos.x, bodyY + bodyH + pinLen + 28,
      p.name, p.short, p.type, 'middle',
    ));
  }

  return svg;
}

// =================== Generic fallback ===================
//
// Fallback-Layout: Body-Rechteck mit Pin-Namen innen, Pin-Nummern aussen
// am Stummel (wie DIP, aber nur einseitig).

function renderGeneric(pinCount, pinout) {
  if (pinCount <= 0) pinCount = Math.max(2, pinout.length);
  const pitch = 46;
  const bodyW = 400;
  const bodyH = Math.max(pinCount, 2) * pitch + 40;
  const sideMargin = 60;
  const width = bodyW + sideMargin * 2;
  const height = bodyH + 80;
  const bodyX = sideMargin;
  const bodyY = 40;

  const svg = newSvg(width, height);
  svg.appendChild(el('rect', {
    x: bodyX, y: bodyY, width: bodyW, height: bodyH,
    rx: 4, class: 'pkg-body',
  }));
  svg.appendChild(el('circle', {
    cx: bodyX + 18, cy: bodyY + 18, r: 4, class: 'pkg-dot',
  }));

  const pinStub = 14, pinH = 7, innerInset = 32;
  for (let i = 0; i < pinCount; i++) {
    const n = i + 1;
    const cy = bodyY + 30 + i * pitch;
    svg.appendChild(el('rect', {
      x: bodyX - pinStub, y: cy - pinH / 2,
      width: pinStub, height: pinH, class: 'pkg-pin',
    }));
    svg.appendChild(el('text', {
      x: bodyX - pinStub - 8, y: cy,
      class: 'pkg-num', 'text-anchor': 'end',
      'dominant-baseline': 'middle',
    }, String(n)));
    const p = findPin(pinout, n);
    if (p) svg.appendChild(pinLabel(
      bodyX + innerInset, cy,
      p.name, p.short, p.type, 'start',
    ));
  }
  return svg;
}
