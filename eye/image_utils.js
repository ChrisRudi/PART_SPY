// image_utils.js — geteilte Bildverarbeitungs-Helfer.
//
// Einzige Quelle fuer die Luminanz-Formel und den Laplacian-Varianz-
// Kernel. Alle anderen Module rufen hier hinein statt eigene Schleifen
// zu schreiben.

// ImageData.data (RGBA Uint8ClampedArray) -> Uint8Array Luminance.
// Uint8 genuegt — die Folgeoperationen (Laplacian, adaptive Thresholds,
// Perceptual Hashes) brauchen keine Subpixel-Genauigkeit.
export function imageDataToGray(data, length) {
  const out = new Uint8Array(length);
  for (let i = 0; i < length; i++) {
    const j = i * 4;
    out[i] = (0.299 * data[j] + 0.587 * data[j + 1] + 0.114 * data[j + 2]) | 0;
  }
  return out;
}

// Laplacian-Varianz als Schaerfe-Mass auf einem vollen Gray-Buffer.
// gray: Uint8Array|Float32Array der Laenge w*h.
export function laplacianVariance(gray, w, h) {
  if (w < 3 || h < 3) return 0;
  let sum = 0, sumSq = 0, count = 0;
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const lap = -4 * gray[i] + gray[i - 1] + gray[i + 1] + gray[i - w] + gray[i + w];
      sum += lap; sumSq += lap * lap; count++;
    }
  }
  if (count === 0) return 0;
  const mean = sum / count;
  return (sumSq / count) - (mean * mean);
}

// Schaerfe auf einem zentrierten Crop eines Canvas. Ersetzt das alte
// measureSharpness() aus popup.js. Intern wird 1:1 imageDataToGray +
// laplacianVariance wiederverwendet.
export function canvasCenterSharpness(canvas, cropSize = 200) {
  const w = canvas.width, h = canvas.height;
  const size = Math.min(cropSize, w, h);
  if (size < 3) return 0;
  const sx = Math.floor((w - size) / 2);
  const sy = Math.floor((h - size) / 2);
  const data = canvas.getContext('2d').getImageData(sx, sy, size, size).data;
  const gray = imageDataToGray(data, size * size);
  return laplacianVariance(gray, size, size);
}

// Schaerfe fuer eine Kachel in einem Canvas-Context (Focus-Stack-Merge).
export function tileSharpness(ctx, x, y, w, h) {
  if (w < 3 || h < 3) return 0;
  const data = ctx.getImageData(x, y, w, h).data;
  const gray = imageDataToGray(data, w * h);
  return laplacianVariance(gray, w, h);
}
