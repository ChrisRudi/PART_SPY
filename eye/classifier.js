// classifier.js — heuristischer Erst-Klassifikator.
// Rein regelbasiert, keine ML. Gibt einen groben Hint zurueck, damit Nutzer
// sofort sieht "das sieht nach einem Widerstand aus" ohne KI-Round-Trip.

export function classifyImage(canvas) {
  const w = canvas.width, h = canvas.height;
  if (w < 10 || h < 10) return { type: 'unknown', confidence: 0, reason: 'image-too-small' };

  const ctx = canvas.getContext('2d');
  const data = ctx.getImageData(0, 0, w, h).data;

  const hist = { black: 0, white: 0, silver: 0, tan: 0, green: 0, blue: 0, red: 0, yellow: 0, other: 0 };
  let totalLum = 0;
  let sampleCount = 0;

  for (let y = 0; y < h; y += 2) {
    for (let x = 0; x < w; x += 2) {
      const i = (y * w + x) * 4;
      const r = data[i], g = data[i + 1], b = data[i + 2];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      totalLum += lum;
      sampleCount++;

      const grayish = Math.abs(r - g) < 20 && Math.abs(g - b) < 20;
      if (lum < 45) hist.black++;
      else if (lum > 215 && grayish) hist.white++;
      else if (grayish && lum > 90 && lum < 200) hist.silver++;
      else if (r > g && g > b && (r - b) > 35 && lum > 80 && lum < 200) hist.tan++;
      else if (g > r + 25 && g > b + 15) hist.green++;
      else if (b > r + 25 && b > g + 15) hist.blue++;
      else if (r > g + 40 && r > b + 40) hist.red++;
      else if (r > 200 && g > 170 && b < 110) hist.yellow++;
      else hist.other++;
    }
  }

  const total = sampleCount || 1;
  const pct = n => n / total;
  const meanLum = totalLum / total;

  const rules = [];
  if (pct(hist.black) > 0.4) {
    rules.push({ type: 'IC / SMD-Chip', confidence: 0.7, reason: 'ueberwiegend schwarz' });
  }
  if (pct(hist.tan) > 0.25) {
    rules.push({ type: 'Widerstand (Axial)', confidence: 0.75, reason: 'beige/tan Koerper' });
  }
  if (pct(hist.blue) > 0.3) {
    rules.push({ type: 'Kondensator / Induktivitaet', confidence: 0.55, reason: 'dominant blauer Koerper' });
  }
  if (pct(hist.yellow) > 0.35) {
    rules.push({ type: 'Folienkondensator', confidence: 0.6, reason: 'dominant gelb' });
  }
  if (pct(hist.green) > 0.35) {
    rules.push({ type: 'PCB / Leiterplatte', confidence: 0.75, reason: 'Loetstopplack gruen' });
  }
  if (pct(hist.silver) > 0.5 && pct(hist.black) < 0.2) {
    rules.push({ type: 'Metall / Stecker / Gehaeuse', confidence: 0.55, reason: 'ueberwiegend Metall-Oberflaechen' });
  }
  if (meanLum < 30) {
    rules.push({ type: 'unklar (zu dunkel)', confidence: 0.9, reason: 'Belichtung zu gering' });
  }
  if (meanLum > 240) {
    rules.push({ type: 'unklar (ueberbelichtet)', confidence: 0.9, reason: 'ueberbelichtet' });
  }

  rules.sort((a, b) => b.confidence - a.confidence);
  return rules[0] || { type: 'unbekannt', confidence: 0, reason: 'keine eindeutige Farbverteilung' };
}
