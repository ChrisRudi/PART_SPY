// pindiagram.js — Paket-Geometrien und beschriftetes Rendering.

export const PACKAGE_TYPES = [
  'DIP', 'SOIC', 'SSOP', 'TSSOP',
  'SOT-23', 'SOT-223',
  'TO-92', 'TO-220', 'TO-247',
  'QFP', 'QFN', 'LQFP',
];

export function getKind(pkg) {
  if (['DIP', 'SOIC', 'SSOP', 'TSSOP'].includes(pkg)) return 'dual-inline';
  if (['SOT-23', 'SOT-223', 'TO-92', 'TO-220', 'TO-247'].includes(pkg)) return 'single-row';
  if (['QFP', 'QFN', 'LQFP'].includes(pkg)) return 'quad';
  return 'dual-inline';
}

export function defaultPinCount(pkg) {
  switch (pkg) {
    case 'DIP': return 8;
    case 'SOIC': return 8;
    case 'SSOP': return 16;
    case 'TSSOP': return 16;
    case 'SOT-23': return 3;
    case 'SOT-223': return 4;
    case 'TO-92': return 3;
    case 'TO-220': return 3;
    case 'TO-247': return 3;
    case 'QFP': return 32;
    case 'QFN': return 32;
    case 'LQFP': return 32;
    default: return 8;
  }
}

// Zeichnet die Package-Darstellung auf den Context. Gibt die Pin-Positionen
// (in Canvas-Koordinaten) als Array zurueck — nuetzlich fuer Overlays auf
// dem Snapshot.
export function drawPackage(ctx, pkg, pinCount, center, boxW, boxH, labels = {}) {
  const kind = getKind(pkg);
  const positions = [];

  ctx.save();
  ctx.fillStyle = 'rgba(30, 30, 30, 0.88)';
  ctx.strokeStyle = '#888';
  ctx.lineWidth = 1.2;

  const halfW = boxW / 2, halfH = boxH / 2;

  if (kind === 'dual-inline') {
    ctx.fillRect(center.x - halfW, center.y - halfH, boxW, boxH);
    ctx.strokeRect(center.x - halfW, center.y - halfH, boxW, boxH);
    // Pin-1-Markierung (Kerbe)
    ctx.fillStyle = '#f0f0f0';
    ctx.beginPath();
    ctx.arc(center.x - halfW + 9, center.y - halfH + 9, 3.5, 0, Math.PI * 2);
    ctx.fill();

    const perSide = Math.ceil(pinCount / 2);
    const pinSpacing = boxH / (perSide + 1);
    ctx.font = '11px sans-serif';
    ctx.textBaseline = 'middle';

    for (let i = 0; i < perSide; i++) {
      const y = center.y - halfH + (i + 1) * pinSpacing;
      const pinNum = i + 1;
      ctx.fillStyle = '#aaa';
      ctx.fillRect(center.x - halfW - 8, y - 2, 8, 4);
      ctx.fillStyle = '#222';
      ctx.textAlign = 'right';
      const label = labels[pinNum] ? `${pinNum}: ${labels[pinNum]}` : String(pinNum);
      ctx.fillText(label, center.x - halfW - 12, y);
      positions.push({ pin: pinNum, x: center.x - halfW - 4, y });
    }
    for (let i = 0; i < pinCount - perSide; i++) {
      const y = center.y + halfH - (i + 1) * pinSpacing;
      const pinNum = perSide + i + 1;
      ctx.fillStyle = '#aaa';
      ctx.fillRect(center.x + halfW, y - 2, 8, 4);
      ctx.fillStyle = '#222';
      ctx.textAlign = 'left';
      const label = labels[pinNum] ? `${pinNum}: ${labels[pinNum]}` : String(pinNum);
      ctx.fillText(label, center.x + halfW + 12, y);
      positions.push({ pin: pinNum, x: center.x + halfW + 4, y });
    }
  }

  else if (kind === 'single-row') {
    ctx.fillRect(center.x - halfW, center.y - halfH, boxW, boxH);
    ctx.strokeRect(center.x - halfW, center.y - halfH, boxW, boxH);
    const pinSpacing = boxW / (pinCount + 1);
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'center';
    for (let i = 0; i < pinCount; i++) {
      const x = center.x - halfW + (i + 1) * pinSpacing;
      const pinNum = i + 1;
      ctx.fillStyle = '#aaa';
      ctx.fillRect(x - 2, center.y + halfH, 4, 12);
      ctx.fillStyle = '#222';
      const label = labels[pinNum] ? `${pinNum}: ${labels[pinNum]}` : String(pinNum);
      ctx.fillText(label, x, center.y + halfH + 24);
      positions.push({ pin: pinNum, x, y: center.y + halfH + 14 });
    }
  }

  else if (kind === 'quad') {
    ctx.fillRect(center.x - halfW, center.y - halfH, boxW, boxH);
    ctx.strokeRect(center.x - halfW, center.y - halfH, boxW, boxH);
    ctx.fillStyle = '#f0f0f0';
    ctx.beginPath();
    ctx.arc(center.x - halfW + 9, center.y - halfH + 9, 3.5, 0, Math.PI * 2);
    ctx.fill();

    const perSide = Math.ceil(pinCount / 4);
    ctx.font = '9px sans-serif';
    ctx.fillStyle = '#222';
    for (let side = 0; side < 4; side++) {
      for (let i = 0; i < perSide; i++) {
        const pinNum = side * perSide + i + 1;
        if (pinNum > pinCount) break;
        const t = (i + 1) / (perSide + 1);
        let x, y;
        if (side === 0) {
          x = center.x - halfW - 12; y = center.y - halfH + t * boxH;
          ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
        } else if (side === 1) {
          x = center.x - halfW + t * boxW; y = center.y + halfH + 16;
          ctx.textAlign = 'center'; ctx.textBaseline = 'top';
        } else if (side === 2) {
          x = center.x + halfW + 12; y = center.y + halfH - t * boxH;
          ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        } else {
          x = center.x + halfW - t * boxW; y = center.y - halfH - 6;
          ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
        }
        ctx.fillText(String(pinNum), x, y);
        positions.push({ pin: pinNum, x, y });
      }
    }
  }

  ctx.restore();
  return positions;
}

export function renderStandalonePinDiagram(pkg, pinCount, labels = {}) {
  const canvas = document.createElement('canvas');
  canvas.width = 400;
  canvas.height = 320;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#fafafa';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  drawPackage(ctx, pkg, pinCount, { x: 200, y: 160 }, 90, 220, labels);
  return canvas;
}
