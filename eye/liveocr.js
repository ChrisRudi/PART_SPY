// liveocr.js — Live-OCR auf dem Video-Stream.
//
// Benoetigt Tesseract.js, liegt aber nicht im Extension-Bundle (Sandbox hat
// kein Internet zum Download). Nutzer muss `lib/tesseract/tesseract.min.js`
// + worker + wasm selbst platzieren.
//
// Das Modul erkennt Tesseract bei Bedarf, wenn nicht verfuegbar wird ein
// Status "unavailable" zurueckgegeben — der Aufrufer zeigt dann einen Hint.

import { imageDataToGray } from './image_utils.js';

let tesseractLoaded = false;
let tesseractAvailable = null; // null = unknown, true/false nach Check
let worker = null;

async function tryLoadTesseract() {
  if (tesseractLoaded) return tesseractAvailable;
  tesseractLoaded = true;
  try {
    await import(chrome.runtime.getURL('lib/tesseract/tesseract.min.js'));
    tesseractAvailable = typeof Tesseract !== 'undefined';
  } catch (e) {
    console.warn('[LiveOCR] Tesseract nicht geladen:', e);
    tesseractAvailable = false;
  }
  return tesseractAvailable;
}

export async function isAvailable() {
  return await tryLoadTesseract();
}

export async function ensureWorker() {
  if (!(await tryLoadTesseract())) return null;
  if (worker) return worker;
  try {
    worker = await Tesseract.createWorker('eng', 1, {
      workerPath: chrome.runtime.getURL('lib/tesseract/worker.min.js'),
      corePath: chrome.runtime.getURL('lib/tesseract/'),
      langPath: chrome.runtime.getURL('lib/tesseract/lang/'),
    });
    // Part-Nummer-Tuning:
    //   tessedit_pageseg_mode 7  = Treat the image as a single text line
    //     (Single-Line PSM liefert fuer Marking-Stempel deutlich bessere
    //     Ergebnisse als das Default "Auto")
    //   Whitelist begrenzt auf typische Marking-Zeichen.
    //   user_defined_dpi auf 150 setzen, damit Tesseract seine internen
    //     Skalierungsschritte sinnvoll kalibriert (Warning weg, dann kann
    //     er sich auf das Bild konzentrieren).
    await worker.setParameters({
      tessedit_char_whitelist: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./',
      tessedit_pageseg_mode: '7',
      user_defined_dpi: '150',
    });
    return worker;
  } catch (e) {
    console.error('[LiveOCR] Worker-Init fehlgeschlagen:', e);
    return null;
  }
}

// Pre-processing fuer OCR:
// - Upscale auf mindestens 200 px kurze Kante (Tesseract mag Chars mit >=20px)
// - Graustufen, dann lokaler adaptiver Threshold ueber Nachbarmittel
// Das ist billig und macht grauen/verrauschten Markings deutlich lesbarer.
function preprocessForOcr(canvas) {
  const srcW = canvas.width;
  const srcH = canvas.height;
  if (srcW === 0 || srcH === 0) return canvas;
  const targetShort = 240;
  const scale = targetShort / Math.min(srcW, srcH);
  const w = Math.max(srcW, Math.round(srcW * scale));
  const h = Math.max(srcH, Math.round(srcH * scale));
  const out = document.createElement('canvas');
  out.width = w; out.height = h;
  const ctx = out.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(canvas, 0, 0, w, h);

  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  const gray = imageDataToGray(d, w * h);
  // Adaptive Schwelle: 25x25 Box-Mittel, Schwelle = Mittel - 10
  const radius = 12;
  const integral = new Uint32Array((w + 1) * (h + 1));
  for (let y = 0; y < h; y++) {
    let rowSum = 0;
    for (let x = 0; x < w; x++) {
      rowSum += gray[y * w + x];
      integral[(y + 1) * (w + 1) + x + 1] = integral[y * (w + 1) + x + 1] + rowSum;
    }
  }
  const bwData = d;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - radius);
      const y0 = Math.max(0, y - radius);
      const x1 = Math.min(w - 1, x + radius);
      const y1 = Math.min(h - 1, y + radius);
      const area = (x1 - x0 + 1) * (y1 - y0 + 1);
      const sum = integral[(y1 + 1) * (w + 1) + x1 + 1]
                - integral[y0 * (w + 1) + x1 + 1]
                - integral[(y1 + 1) * (w + 1) + x0]
                + integral[y0 * (w + 1) + x0];
      const mean = sum / area;
      const val = gray[y * w + x] < mean - 8 ? 0 : 255;
      const j = (y * w + x) * 4;
      bwData[j] = bwData[j + 1] = bwData[j + 2] = val;
      bwData[j + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return out;
}

export async function recognizeCanvas(canvas) {
  const w = await ensureWorker();
  if (!w) return null;
  try {
    const prepped = preprocessForOcr(canvas);
    const { data } = await w.recognize(prepped);
    return {
      text: (data.text || '').trim(),
      confidence: data.confidence,
      words: (data.words || [])
        .filter(word => word.confidence > 60 && word.text.length >= 3)
        .map(word => ({ text: word.text, confidence: word.confidence, bbox: word.bbox })),
    };
  } catch (e) {
    console.error('[LiveOCR] recognize failed:', e);
    return null;
  }
}

// Laeuft alle intervalMs einen OCR-Durchgang auf einem Canvas, das vom
// Caller frisch bereitgestellt wird (typischerweise Video-Frame auf
// Offscreen-Canvas). Ruft onResult mit dem besten Match-Kandidaten auf.
export class LiveOcrLoop {
  constructor({ getFrame, onResult, onError, intervalMs = 2500 }) {
    this.getFrame = getFrame;
    this.onResult = onResult;
    this.onError = onError;
    this.intervalMs = intervalMs;
    this.running = false;
    this._tick = this._tick.bind(this);
  }

  async start() {
    const avail = await isAvailable();
    if (!avail) {
      this.onError?.(new Error('tesseract-unavailable'));
      return false;
    }
    this.running = true;
    this._tick();
    return true;
  }

  stop() {
    this.running = false;
  }

  async _tick() {
    if (!this.running) return;
    const canvas = this.getFrame();
    if (canvas) {
      try {
        const result = await recognizeCanvas(canvas);
        if (result && result.words && result.words.length > 0) {
          // Pick highest-confidence word that looks like a part number.
          const candidates = result.words
            .filter(w => /^[A-Z0-9][A-Z0-9\-]{2,}$/.test(w.text))
            .sort((a, b) => b.confidence - a.confidence);
          if (candidates.length > 0) {
            this.onResult?.(candidates[0], result);
          }
        }
      } catch (e) {
        this.onError?.(e);
      }
    }
    if (this.running) setTimeout(this._tick, this.intervalMs);
  }
}

export async function shutdown() {
  if (worker) {
    try { await worker.terminate(); } catch {}
    worker = null;
  }
}
