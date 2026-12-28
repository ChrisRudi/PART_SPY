// package_candidates.js — lokale Geometrie-Tabelle fuer gaengige Packages.
//
// Wenn der Nutzer per Messmodus Package-Breite, -Laenge und Pin-Pitch
// sammelt, schlagen wir hier die plausibelsten Packages nach. Das ist
// keine exakte JEDEC-Datenbank, sondern ein Prior fuer das LLM: wir
// verkleinern den Suchraum.
//
// Dimensionen sind jeweils {nominal, tolerance} in mm. tolerance ist die
// halbe akzeptable Abweichung.

const PACKAGES = [
  // SOIC / SO family
  { name: 'SOIC-8',  pitch: 1.27, body: { w: 3.9, h: 4.9 }, pins: 8,  family: 'ic' },
  { name: 'SOIC-14', pitch: 1.27, body: { w: 3.9, h: 8.7 }, pins: 14, family: 'ic' },
  { name: 'SOIC-16', pitch: 1.27, body: { w: 3.9, h: 9.9 }, pins: 16, family: 'ic' },
  { name: 'SOIC-16W',pitch: 1.27, body: { w: 7.5, h: 10.3 },pins: 16, family: 'ic' },

  // TSSOP
  { name: 'TSSOP-8',  pitch: 0.65, body: { w: 3.0, h: 3.0 }, pins: 8,  family: 'ic' },
  { name: 'TSSOP-14', pitch: 0.65, body: { w: 4.4, h: 5.0 }, pins: 14, family: 'ic' },
  { name: 'TSSOP-16', pitch: 0.65, body: { w: 4.4, h: 5.0 }, pins: 16, family: 'ic' },
  { name: 'TSSOP-20', pitch: 0.65, body: { w: 4.4, h: 6.5 }, pins: 20, family: 'ic' },

  // SSOP
  { name: 'SSOP-16', pitch: 0.65, body: { w: 5.3, h: 6.2 }, pins: 16, family: 'ic' },

  // SOT
  { name: 'SOT-23',   pitch: 0.95,  body: { w: 1.3, h: 2.9 }, pins: 3, family: 'smd-transistor' },
  { name: 'SOT-23-5', pitch: 0.95,  body: { w: 1.6, h: 2.9 }, pins: 5, family: 'smd-transistor' },
  { name: 'SOT-23-6', pitch: 0.95,  body: { w: 1.6, h: 2.9 }, pins: 6, family: 'smd-transistor' },
  { name: 'SOT-223',  pitch: 2.3,   body: { w: 3.5, h: 6.5 }, pins: 4, family: 'smd-transistor' },
  { name: 'SOT-89',   pitch: 1.5,   body: { w: 2.5, h: 4.5 }, pins: 3, family: 'smd-transistor' },

  // TO
  { name: 'TO-92',    pitch: 2.54, body: { w: 4.5, h: 4.5 }, pins: 3, family: 'tht-transistor' },
  { name: 'TO-220',   pitch: 2.54, body: { w: 10.0,h: 15.0 },pins: 3, family: 'tht-power' },
  { name: 'TO-247',   pitch: 5.45, body: { w: 15.5,h: 20.0 },pins: 3, family: 'tht-power' },

  // DIP
  { name: 'DIP-8',  pitch: 2.54, body: { w: 6.35, h: 9.27 },  pins: 8,  family: 'ic' },
  { name: 'DIP-14', pitch: 2.54, body: { w: 6.35, h: 19.3 },  pins: 14, family: 'ic' },
  { name: 'DIP-16', pitch: 2.54, body: { w: 6.35, h: 19.3 },  pins: 16, family: 'ic' },
  { name: 'DIP-28', pitch: 2.54, body: { w: 7.62, h: 35.6 },  pins: 28, family: 'ic' },

  // QFP / QFN (quadratisch, body w == h)
  { name: 'QFP-32',  pitch: 0.8,  body: { w: 7.0,  h: 7.0 },  pins: 32, family: 'ic', square: true },
  { name: 'LQFP-48', pitch: 0.5,  body: { w: 7.0,  h: 7.0 },  pins: 48, family: 'ic', square: true },
  { name: 'LQFP-64', pitch: 0.5,  body: { w: 10.0, h: 10.0 }, pins: 64, family: 'ic', square: true },
  { name: 'QFN-16',  pitch: 0.5,  body: { w: 3.0,  h: 3.0 },  pins: 16, family: 'ic', square: true },
  { name: 'QFN-32',  pitch: 0.5,  body: { w: 5.0,  h: 5.0 },  pins: 32, family: 'ic', square: true },

  // SMD resistors / caps (no pitch — checked by body only)
  { name: '0402', body: { w: 0.5, h: 1.0 }, family: 'passive' },
  { name: '0603', body: { w: 0.8, h: 1.6 }, family: 'passive' },
  { name: '0805', body: { w: 1.25, h: 2.0 }, family: 'passive' },
  { name: '1206', body: { w: 1.6, h: 3.2 }, family: 'passive' },
  { name: '1210', body: { w: 2.5, h: 3.2 }, family: 'passive' },
  { name: '2512', body: { w: 3.2, h: 6.3 }, family: 'passive' },
];

// Score: jede verfuegbare Messung tragt bei. Smaller diff = higher score.
// Rueckgabe: absteigend sortierte Liste {pkg, score, reasons[]}.
export function rankPackageCandidates(measurements) {
  const m = measurements || {};
  const have = (k) => typeof m[k] === 'number' && isFinite(m[k]) && m[k] > 0;

  const scored = PACKAGES.map(pkg => {
    const reasons = [];
    let score = 0;
    let considered = 0;

    if (have('pitch') && pkg.pitch != null) {
      considered++;
      const diff = Math.abs(m.pitch - pkg.pitch);
      if (diff < 0.05) { score += 3; reasons.push(`pitch ${pkg.pitch} mm match`); }
      else if (diff < 0.15) { score += 1.5; reasons.push(`pitch ~${pkg.pitch} mm`); }
      else if (diff < 0.3) { score += 0.5; reasons.push(`pitch grob ${pkg.pitch} mm`); }
      else return null; // hard-reject
    }

    // Body-Abmessungen: vergleiche beide Permutationen (wegen Orientation).
    if (pkg.body && (have('width') || have('length'))) {
      const candidates = [
        { w: pkg.body.w, h: pkg.body.h },
        { w: pkg.body.h, h: pkg.body.w },
      ];
      let bestDiff = Infinity;
      for (const c of candidates) {
        let d = 0; let used = 0;
        if (have('width')) { d += Math.abs(m.width - c.w); used++; }
        if (have('length')) { d += Math.abs(m.length - c.h); used++; }
        if (used > 0) d /= used;
        if (d < bestDiff) bestDiff = d;
      }
      considered++;
      if (bestDiff < 0.3) { score += 2; reasons.push(`body ~${pkg.body.w}x${pkg.body.h} mm`); }
      else if (bestDiff < 0.8) { score += 0.8; reasons.push(`body grob passend`); }
      else if (bestDiff > 2) return null;
    }

    // Pin count, wenn gegeben
    if (have('pinCount') && pkg.pins != null) {
      considered++;
      if (Math.round(m.pinCount) === pkg.pins) { score += 2; reasons.push(`${pkg.pins} Pins`); }
      else return null;
    }

    if (considered === 0) return null;
    return { name: pkg.name, family: pkg.family, score, reasons };
  }).filter(Boolean);

  scored.sort((a, b) => b.score - a.score);
  return scored.slice(0, 6);
}

export function formatPackageCandidates(candidates) {
  if (!candidates || candidates.length === 0) return '';
  return candidates
    .map(c => `${c.name} (${c.reasons.join(', ')})`)
    .join('; ');
}
