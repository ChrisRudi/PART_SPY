// PART_SPY Eye — popup script (ES module entry point)

import { analyzeResistor, decodeSmdCode, formatOhms } from './resistor.js';
import { classifyImage } from './classifier.js';
import {
  PACKAGE_TYPES, defaultPinCount,
  drawPackage, renderStandalonePinDiagram,
} from './pindiagram.js';
import { LiveOcrLoop, isAvailable as liveOcrAvailable } from './liveocr.js';
import { buildKnowledgePromptBlock } from './component_knowledge.js';
import {
  parseDistributorCode, distributorInfoToPartNumber, formatDistributorInfo,
} from './barcode_parser.js';
import { rankPackageCandidates, formatPackageCandidates } from './package_candidates.js';
import {
  canvasCenterSharpness, tileSharpness,
} from './image_utils.js';

const DEBUG = false;
const log = (...a) => { if (DEBUG) console.log('[PART_SPY]', ...a); };
const warn = (...a) => { if (DEBUG) console.warn('[PART_SPY]', ...a); };
const fail = (...a) => console.error('[PART_SPY]', ...a);

const DEFAULT_SETTINGS = {
  defaultTarget: 'chatgpt',
  countdownSec: 3,
  captureProfile: 'single', // 'single' | 'sharp' | 'torch' | 'focus-stack'
  promptText: null,
};

const CONFIG = {
  chatUrl: 'https://chatgpt.com',
  claudeUrl: 'https://claude.ai/new',
  fallbackVideoWidth: 640,
  fallbackVideoHeight: 480,
  commandFreshnessMs: 5000,
  qrScanTimeoutMs: 15000,
  qrScanPollMs: 400,
};

let settings = { ...DEFAULT_SETTINGS };
let stream = null;
let currentTrack = null;
let crop = null;
let torchOn = false;
let promptTextCache = null;
let lastSnapshotCanvas = null;
let lastPreviewCanvas = null;
let calibration = null; // { pxPerMm }
let measureMode = 'off'; // 'off' | 'calibrate' | 'measure' | 'pitch' | 'multi'
let measureClicks = [];
let qrScanActive = false;
let liveOcrLoop = null;
let liveOcrOn = false;
let barcodeDetector = null;
let sharpnessRaf = null;
let lastScanId = null;

// Kontext, der in den naechsten Analyse-Prompt fliesst. Wird nach einem
// abgesendeten Scan verworfen, damit alte OCR-Treffer/Messungen nicht in
// den naechsten Prompt leaken.
const session = createSessionContext();

function createSessionContext() {
  return {
    classifier: null,
    ocrMatches: [],
    measurementMm: null,
    pinPitchMm: null,
    // Multi-Measurement fuer Geometrie-Constraints:
    geometry: {}, // { pitch, width, length, height, diameter }
    distributorInfo: null,
    lastSnapshotHash: null,
    packageCandidates: [],
  };
}

function resetSessionContext() {
  session.classifier = null;
  session.ocrMatches = [];
  session.measurementMm = null;
  session.pinPitchMm = null;
  session.geometry = {};
  session.distributorInfo = null;
  session.lastSnapshotHash = null;
  session.packageCandidates = [];
}

const elements = {};
const t = (key, ...subs) => chrome.i18n.getMessage(key, subs.length ? subs : undefined) || key;

function applyI18n() {
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const msg = chrome.i18n.getMessage(el.dataset.i18n);
    if (msg) el.textContent = msg;
  });
  document.querySelectorAll('[data-i18n-title]').forEach(el => {
    const msg = chrome.i18n.getMessage(el.dataset.i18nTitle);
    if (msg) el.title = msg;
  });
  const lang = chrome.i18n.getUILanguage();
  if (lang) document.documentElement.lang = lang.split('-')[0];
}

document.addEventListener('DOMContentLoaded', init);

async function init() {
  log('init');
  applyI18n();
  cacheElements();
  attachEventHandlers();
  populatePackageDropdown();

  const stored = await chrome.storage.local.get(['settings', 'lastCameraId', 'calibration']);
  settings = { ...DEFAULT_SETTINGS, ...(stored.settings || {}) };
  await migrateLegacySettings(stored.settings);
  calibration = stored.calibration || null;
  updateCalibrationStatus();
  updateDefaultScanButton();
  elements.captureProfile.value = settings.captureProfile || 'single';

  if (!navigator.mediaDevices?.getUserMedia) {
    fail('MediaDevices API nicht unterstützt');
    elements.status.textContent = t('cameraApiUnsupported');
    showNotification(t('cameraApiUnsupportedLong'), 5000);
    elements.btnStartCam.classList.remove('hidden');
    return;
  }

  try {
    const videoDevices = (await navigator.mediaDevices.enumerateDevices())
      .filter(d => d.kind === 'videoinput');

    if (videoDevices.length === 0) {
      elements.status.textContent = t('noCameraFound');
      showNotification(t('noCameraAtDevice'), 5000);
      elements.btnStartCam.classList.remove('hidden');
      elements.btnStartCam.textContent = t('scanForCameras');
      return;
    }

    await enumerateCameras(stored.lastCameraId);
    if (videoDevices.length > 1) elements.cameraSelect.classList.remove('hidden');

    const permission = await getCameraPermissionStatus();
    if (permission === 'denied') {
      elements.status.textContent = t('cameraAccessDeniedStatus');
      showCameraPermissionHelp();
      elements.btnStartCam.classList.remove('hidden');
      elements.btnStartCam.textContent = t('retryCameraAccess');
      return;
    }

    setTimeout(startCam, 300);
    await handlePendingCommand();
  } catch (e) {
    fail('Kamera-Abfrage fehlgeschlagen:', e);
    elements.btnStartCam.classList.remove('hidden');
  }

  await restorePendingFallback();
}

// Stellt nach Popup-Reopen den Fallback-Paste-Zustand wieder her: letzter
// Scan aus storage.session, Preview + resultPanel sichtbar, damit der
// Nutzer die Chat-Antwort einkleben kann, wenn das Content-Script sie
// nicht autonom gegriffen hat.
async function restorePendingFallback() {
  try {
    const { pendingPaste } = await chrome.storage.session.get('pendingPaste');
    if (!pendingPaste?.scanId) return;
    const scanId = pendingPaste.scanId;
    const scan = (await chrome.storage.session.get(scanId))[scanId];
    // Scan schon konsumiert (Report-Tab geoeffnet) oder Content-Script war
    // schneller → Fallback nicht noetig.
    if (!scan || scan.responseText) return;

    lastScanId = scanId;
    if (scan.imageDataUrl) {
      const img = new Image();
      img.onload = () => {
        const ctx = elements.previewCanvas.getContext('2d');
        const aspect = img.width / img.height;
        const w = 300;
        const h = Math.max(1, Math.round(w / aspect));
        elements.previewCanvas.width = w;
        elements.previewCanvas.height = h;
        ctx.drawImage(img, 0, 0, w, h);
      };
      img.src = scan.imageDataUrl;
    }
    elements.previewContainer.classList.remove('hidden');
    elements.resultPanel.classList.remove('hidden');
  } catch (e) {
    warn('restorePendingFallback:', e);
  }
}

// 1.4.2: 'jpegQuality' wurde als User-Einstellung entfernt.
// 1.5.1: 'multiFrame' wurde durch 'captureProfile' abgeloest. Wenn noch
//        kein captureProfile gesetzt ist und multiFrame=true war, auf
//        'sharp' mappen, damit das Verhalten identisch bleibt.
// Beide Keys werden danach dauerhaft aus chrome.storage.local entfernt.
async function migrateLegacySettings(storedSettings) {
  if (!storedSettings) return;
  const legacyKeys = ['jpegQuality', 'multiFrame'];
  const hasLegacy = legacyKeys.some(k => k in storedSettings);
  if (!hasLegacy) return;

  const cleaned = { ...storedSettings };
  if (cleaned.multiFrame && !cleaned.captureProfile) {
    cleaned.captureProfile = 'sharp';
    // settings live-state mitziehen, damit die aktuelle Session den
    // migrierten Wert sofort verwendet.
    settings.captureProfile = 'sharp';
  }
  for (const k of legacyKeys) delete cleaned[k];
  await chrome.storage.local.set({ settings: cleaned });
}

function cacheElements() {
  const ids = [
    'video', 'btnStartCam', 'btnScanDefault', 'btnScanChatGPT', 'btnScanClaude',
    'cameraSelect', 'countdown', 'flash', 'status', 'notification',
    'previewContainer', 'previewCanvas', 'cropRect', 'cropHint',
    'btnTorch', 'btnResetCrop', 'focusControl', 'focusSlider',
    'btnOptions', 'cameraContainer',
    'btnScanQr', 'scannerBadge',
    'btnLiveOcr', 'ocrOverlay',
    'btnCalibrate', 'btnMeasure', 'btnPinPitch', 'btnMultiMeasure', 'btnClearMeasurements',
    'calibrationStatus', 'measureOverlay',
    'classifierHint', 'resistorHint',
    'btnAnalyzeResistor', 'btnPinDiagram',
    'smdInput', 'smdResult',
    'pinDialog', 'pinPackage', 'pinCount', 'pinLabels', 'pinCanvas',
    'btnPinApply', 'btnPinClose',
    'sharpnessIndicator', 'sharpnessFill', 'sharpnessValue',
    'captureProfile',
    'resultPanel', 'resultJsonInput', 'btnParseResult', 'resultRendered',
  ];
  for (const id of ids) elements[id] = document.getElementById(id);
}

function attachEventHandlers() {
  elements.btnStartCam.addEventListener('click', startCam);
  elements.btnScanDefault.addEventListener('click', () => startScan(settings.defaultTarget));
  elements.btnScanChatGPT.addEventListener('click', () => startScan('chatgpt'));
  elements.btnScanClaude.addEventListener('click', () => startScan('claude'));
  elements.cameraSelect.addEventListener('change', changeCam);
  elements.btnTorch.addEventListener('click', toggleTorch);
  elements.btnResetCrop.addEventListener('click', resetCrop);
  elements.focusSlider.addEventListener('input', onFocusSlider);
  elements.btnOptions.addEventListener('click', () => chrome.runtime.openOptionsPage());

  elements.btnScanQr.addEventListener('click', toggleQrScan);
  elements.btnLiveOcr.addEventListener('click', toggleLiveOcr);

  elements.btnCalibrate.addEventListener('click', () => startMeasureMode('calibrate'));
  elements.btnMeasure.addEventListener('click', () => startMeasureMode('measure'));
  elements.btnPinPitch.addEventListener('click', () => startMeasureMode('pitch'));
  elements.btnMultiMeasure.addEventListener('click', () => startMeasureMode('multi'));
  elements.btnClearMeasurements.addEventListener('click', clearSessionGeometry);
  elements.captureProfile.addEventListener('change', () => {
    settings.captureProfile = elements.captureProfile.value;
    chrome.storage.local.set({ settings });
  });
  elements.btnParseResult.addEventListener('click', parseResultJson);

  elements.btnAnalyzeResistor.addEventListener('click', analyzeResistorFromSnapshot);
  elements.smdInput.addEventListener('input', onSmdInput);
  elements.btnPinDiagram.addEventListener('click', openPinDialog);
  elements.btnPinApply.addEventListener('click', applyPinDialog);
  elements.btnPinClose.addEventListener('click', closePinDialog);
  elements.pinPackage.addEventListener('change', () => {
    elements.pinCount.value = defaultPinCount(elements.pinPackage.value);
    renderPinDialogPreview();
  });
  elements.pinCount.addEventListener('input', renderPinDialogPreview);
  elements.pinLabels.addEventListener('input', renderPinDialogPreview);

  setupCropMouseHandlers();
  setupMeasureClickHandler();
}

// =================== Camera ===================

async function handlePendingCommand() {
  if (!chrome.storage?.session) return;
  const { pendingCommand } = await chrome.storage.session.get('pendingCommand');
  if (!pendingCommand) return;
  await chrome.storage.session.remove('pendingCommand');
  const fresh = Date.now() - pendingCommand.ts < CONFIG.commandFreshnessMs;
  if (!fresh) return;
  const waitReady = setInterval(() => {
    if (!elements.btnScanChatGPT.disabled) {
      clearInterval(waitReady);
      startScan(pendingCommand.target);
    }
  }, 200);
  setTimeout(() => clearInterval(waitReady), 10000);
}

async function getCameraPermissionStatus() {
  try {
    if (navigator.permissions?.query) {
      const p = await navigator.permissions.query({ name: 'camera' });
      return p.state;
    }
  } catch (e) { warn('Permission-Query fehlgeschlagen:', e); }
  return 'prompt';
}

async function enumerateCameras(preferredId = null) {
  try {
    const videoDevices = (await navigator.mediaDevices.enumerateDevices())
      .filter(d => d.kind === 'videoinput');
    elements.cameraSelect.innerHTML = '';

    const defaultOption = document.createElement('option');
    defaultOption.value = '';
    defaultOption.textContent = t('chooseCamera');
    elements.cameraSelect.appendChild(defaultOption);

    videoDevices.forEach((device, index) => {
      const option = document.createElement('option');
      option.value = device.deviceId;
      let label = device.label || t('cameraLabelFallback', String(index + 1));
      if (label.length > 40) label = label.slice(0, 37) + '...';
      option.textContent = label;
      elements.cameraSelect.appendChild(option);
    });

    if (preferredId && videoDevices.some(d => d.deviceId === preferredId)) {
      elements.cameraSelect.value = preferredId;
    } else {
      for (let i = 0; i < elements.cameraSelect.options.length; i++) {
        const label = elements.cameraSelect.options[i].text.toLowerCase();
        if (label.includes('rück') || label.includes('back') || label.includes('hinten')) {
          elements.cameraSelect.selectedIndex = i;
          break;
        }
      }
    }
    return videoDevices;
  } catch (e) { fail('Enumerate cameras fehlgeschlagen:', e); return []; }
}

async function startCam() {
  try {
    elements.btnStartCam.classList.add('hidden');
    if (stream) stream.getTracks().forEach(track => track.stop());
    torchOn = false;

    const constraints = {
      video: {
        width: { ideal: 3840 },
        height: { ideal: 2160 },
        facingMode: { ideal: 'environment' },
      },
      audio: false,
    };
    if (elements.cameraSelect.value) {
      constraints.video.deviceId = { exact: elements.cameraSelect.value };
    }

    elements.status.textContent = t('cameraRequesting');

    try {
      stream = await navigator.mediaDevices.getUserMedia(constraints);
    } catch (mediaErr) {
      warn('Primäre Kamera-Anfrage fehlgeschlagen:', mediaErr);
      stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    }

    currentTrack = stream.getVideoTracks()[0];
    elements.video.srcObject = stream;
    elements.video.onloadedmetadata = () => {
      elements.video.play().catch(e => fail('Video-Wiedergabe:', e));
    };
    elements.status.textContent = t('cameraActive');
    setScanBusy(false);
    startSharpnessIndicator();

    persistCameraId();
    const devices = await enumerateCameras(elements.cameraSelect.value);
    if (devices && devices.length > 1) {
      elements.cameraSelect.classList.remove('hidden');
      elements.btnStartCam.textContent = t('switchCamera');
      elements.btnStartCam.classList.remove('hidden');
    }
    setupTrackControls();
    elements.cropHint.classList.remove('hidden');
  } catch (e) {
    fail('Kamera-Fehler:', e);
    handleCameraError(e);
  }
}

function persistCameraId() {
  if (!currentTrack) return;
  const s = currentTrack.getSettings();
  if (s.deviceId) {
    chrome.storage.local.set({ lastCameraId: s.deviceId }).catch(() => {});
  }
}

function handleCameraError(e) {
  let msg, status;
  switch (e.name) {
    case 'NotAllowedError':
    case 'PermissionDeniedError':
      msg = t('errNotAllowed'); status = t('cameraErrorDenied');
      showCameraPermissionHelp();
      elements.btnStartCam.textContent = t('retryCameraAccess'); break;
    case 'NotFoundError':
      msg = t('errNotFound'); status = t('cameraErrorNotFound');
      elements.btnStartCam.textContent = t('retryCamera'); break;
    case 'NotReadableError':
      msg = t('errNotReadable'); status = t('cameraErrorBusy');
      elements.btnStartCam.textContent = t('retryCamera'); break;
    default:
      msg = t('errGeneric', e.message || e.name || 'unknown');
      status = t('cameraError');
      elements.btnStartCam.textContent = t('retryCamera');
  }
  elements.status.textContent = status;
  elements.btnStartCam.classList.remove('hidden');
  showNotification(msg, 5000);
}

function setupTrackControls() {
  if (!currentTrack?.getCapabilities) return;
  const caps = currentTrack.getCapabilities();
  if (caps.torch) {
    elements.btnTorch.classList.remove('hidden');
    elements.btnTorch.textContent = t('torchOn');
    elements.btnTorch.classList.remove('active');
  } else {
    elements.btnTorch.classList.add('hidden');
  }
  if (caps.focusMode?.includes('manual') && caps.focusDistance) {
    elements.focusControl.classList.remove('hidden');
    elements.focusSlider.min = caps.focusDistance.min;
    elements.focusSlider.max = caps.focusDistance.max;
    elements.focusSlider.step = caps.focusDistance.step || 0.01;
    const cur = currentTrack.getSettings().focusDistance;
    if (cur != null) elements.focusSlider.value = cur;
  } else {
    elements.focusControl.classList.add('hidden');
  }
}

async function toggleTorch() {
  if (!currentTrack) return;
  try {
    torchOn = !torchOn;
    await currentTrack.applyConstraints({ advanced: [{ torch: torchOn }] });
    elements.btnTorch.textContent = torchOn ? t('torchOff') : t('torchOn');
    elements.btnTorch.classList.toggle('active', torchOn);
  } catch (e) { warn('Torch:', e); torchOn = !torchOn; }
}

async function onFocusSlider() {
  if (!currentTrack) return;
  try {
    await currentTrack.applyConstraints({
      advanced: [{ focusMode: 'manual', focusDistance: Number(elements.focusSlider.value) }],
    });
  } catch (e) { warn('Focus:', e); }
}

function changeCam() { if (elements.cameraSelect.value) startCam(); }

// =================== Crop ===================

function setupCropMouseHandlers() {
  let dragStart = null;

  elements.cameraContainer.addEventListener('mousedown', e => {
    if (qrScanActive || measureMode !== 'off') return;
    if (e.target.closest('button, input, select, .countdown, .status, .scanner-badge')) return;
    const rect = elements.video.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;
    if (x < 0 || x > 1 || y < 0 || y > 1) return;
    dragStart = { x, y };
    e.preventDefault();
  });

  const updateDrag = (e) => {
    if (!dragStart) return null;
    const rect = elements.video.getBoundingClientRect();
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    return {
      x: Math.min(dragStart.x, x),
      y: Math.min(dragStart.y, y),
      w: Math.abs(x - dragStart.x),
      h: Math.abs(y - dragStart.y),
    };
  };

  window.addEventListener('mousemove', e => {
    const c = updateDrag(e); if (c) drawCropRect(c);
  });
  window.addEventListener('mouseup', e => {
    if (!dragStart) return;
    const c = updateDrag(e); dragStart = null;
    if (!c || c.w < 0.02 || c.h < 0.02) return;
    crop = c;
    drawCropRect(crop);
    elements.btnResetCrop.classList.remove('hidden');
    elements.cropHint.classList.add('hidden');
  });
}

function drawCropRect(c) {
  elements.cropRect.style.left = (c.x * 100) + '%';
  elements.cropRect.style.top = (c.y * 100) + '%';
  elements.cropRect.style.width = (c.w * 100) + '%';
  elements.cropRect.style.height = (c.h * 100) + '%';
  elements.cropRect.classList.remove('hidden');
}

function resetCrop() {
  crop = null;
  elements.cropRect.classList.add('hidden');
  elements.btnResetCrop.classList.add('hidden');
  if (stream) elements.cropHint.classList.remove('hidden');
}

// =================== Measure / Calibrate ===================

function startMeasureMode(mode) {
  if (mode !== 'calibrate' && !calibration) {
    showNotification(t('needsCalibration'), 3000);
    return;
  }
  measureMode = mode;
  measureClicks = [];
  elements.measureOverlay.classList.remove('hidden');
  clearMeasureOverlay();
  elements.status.textContent =
      mode === 'calibrate' ? t('calibrateHint')
    : mode === 'pitch'     ? t('pinPitchHint')
    : mode === 'multi'     ? t('multiMeasureHint')
    :                        t('measureHint');
}

function exitMeasureMode() {
  measureMode = 'off';
  measureClicks = [];
  elements.measureOverlay.classList.add('hidden');
  clearMeasureOverlay();
  if (stream) elements.status.textContent = t('cameraActive');
}

function clearMeasureOverlay() {
  elements.measureOverlay.innerHTML = '';
}

function setupMeasureClickHandler() {
  elements.cameraContainer.addEventListener('click', e => {
    if (measureMode === 'off') return;
    if (e.target.closest('button, input, select')) return;
    const rect = elements.video.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    if (x < 0 || y < 0 || x > rect.width || y > rect.height) return;
    const norm = { x: x / rect.width, y: y / rect.height };
    measureClicks.push({ cssX: x, cssY: y, normX: norm.x, normY: norm.y });
    drawMeasurePoint(x, y, measureClicks.length);
    if (measureClicks.length === 2) onTwoPointsPicked();
  });
}

function drawMeasurePoint(x, y, num) {
  const dot = document.createElement('div');
  dot.className = 'measure-point';
  if (measureMode === 'pitch') dot.dataset.kind = 'pitch';
  else if (measureMode === 'multi') dot.dataset.kind = 'width';
  dot.style.left = (x - 6) + 'px';
  dot.style.top = (y - 6) + 'px';
  dot.textContent = String(num);
  elements.measureOverlay.appendChild(dot);
  if (measureClicks.length === 2) {
    const [a, b] = measureClicks;
    const line = document.createElement('div');
    line.className = 'measure-line';
    const dx = b.cssX - a.cssX, dy = b.cssY - a.cssY;
    const len = Math.sqrt(dx * dx + dy * dy);
    line.style.left = a.cssX + 'px';
    line.style.top = a.cssY + 'px';
    line.style.width = len + 'px';
    line.style.transform = `rotate(${Math.atan2(dy, dx)}rad)`;
    elements.measureOverlay.appendChild(line);
  }
}

async function onTwoPointsPicked() {
  const vw = elements.video.videoWidth || CONFIG.fallbackVideoWidth;
  const vh = elements.video.videoHeight || CONFIG.fallbackVideoHeight;
  const [a, b] = measureClicks;
  const dxPx = (b.normX - a.normX) * vw;
  const dyPx = (b.normY - a.normY) * vh;
  const distPx = Math.sqrt(dxPx * dxPx + dyPx * dyPx);

  if (measureMode === 'calibrate') {
    const answer = prompt(t('calibratePromptMm'), '10');
    if (answer && !isNaN(parseFloat(answer))) {
      const mm = parseFloat(answer);
      calibration = { pxPerMm: distPx / mm, videoWidth: vw, videoHeight: vh };
      await chrome.storage.local.set({ calibration });
      updateCalibrationStatus();
      showNotification(t('calibrationSaved'), 2500);
    }
  } else if (measureMode === 'measure') {
    const mm = distPx / calibration.pxPerMm;
    session.measurementMm = mm;
    showNotification(t('measuredDistance', mm.toFixed(2)), 4000);
  } else if (measureMode === 'pitch') {
    const mm = distPx / calibration.pxPerMm;
    session.pinPitchMm = mm;
    session.geometry.pitch = mm;
    updatePackageCandidates();
    showNotification(t('pinPitchMeasured', mm.toFixed(2)), 4000);
  } else if (measureMode === 'multi') {
    const mm = distPx / calibration.pxPerMm;
    const kind = await promptMeasureKind();
    if (kind) {
      session.geometry[kind] = mm;
      updatePackageCandidates();
      elements.btnClearMeasurements.classList.remove('hidden');
      showNotification(t('multiMeasureAdded', kind, mm.toFixed(2)), 4000);
    }
  }
  exitMeasureMode();
}

async function promptMeasureKind() {
  const answer = (prompt(t('multiMeasureKindPrompt'), 'width') || '').trim().toLowerCase();
  if (!answer) return null;
  if (!['pitch', 'width', 'length', 'height', 'diameter'].includes(answer)) {
    showNotification('unbekannter Typ: ' + answer, 3000);
    return null;
  }
  return answer;
}

function clearSessionGeometry() {
  session.geometry = {};
  session.packageCandidates = [];
  elements.btnClearMeasurements.classList.add('hidden');
  showNotification('Geometrie-Messungen geloescht', 2000);
}

function updatePackageCandidates() {
  const ranked = rankPackageCandidates(session.geometry);
  session.packageCandidates = ranked;
}

function updateCalibrationStatus() {
  if (calibration) {
    elements.calibrationStatus.textContent = t('calibrationAt', calibration.pxPerMm.toFixed(1));
  } else {
    elements.calibrationStatus.textContent = t('calibrationNone');
  }
}

function updateDefaultScanButton() {
  const isClaude = settings.defaultTarget === 'claude';
  const targetLabel = isClaude ? 'Claude' : 'ChatGPT';
  elements.btnScanDefault.textContent = t('scanDefault', targetLabel);
  // Den zum Default passenden Override-Button ausblenden, damit nicht
  // "Scan ChatGPT" (Default) und "Scan ChatGPT" (explizit) nebeneinander
  // stehen. Der andere Override bleibt sichtbar.
  elements.btnScanChatGPT.classList.toggle('hidden', !isClaude);
  elements.btnScanClaude.classList.toggle('hidden', isClaude);
}

// =================== QR Scan ===================

async function toggleQrScan() {
  if (qrScanActive) { stopQrScan(); return; }
  if (!('BarcodeDetector' in window)) {
    showNotification(t('barcodeNotSupported'), 4000);
    return;
  }
  if (!stream) { showNotification(t('cameraNotActive'), 3000); return; }
  try {
    if (!barcodeDetector) {
      const supported = await BarcodeDetector.getSupportedFormats();
      barcodeDetector = new BarcodeDetector({
        formats: supported.includes('qr_code') ? ['qr_code'] : supported,
      });
    }
  } catch (e) {
    fail('BarcodeDetector init:', e);
    showNotification(t('barcodeNotSupported'), 4000);
    return;
  }
  qrScanActive = true;
  elements.scannerBadge.classList.remove('hidden');
  elements.btnScanQr.classList.add('active');
  qrScanLoop(Date.now() + CONFIG.qrScanTimeoutMs);
}

function stopQrScan() {
  qrScanActive = false;
  elements.scannerBadge.classList.add('hidden');
  elements.btnScanQr.classList.remove('active');
}

async function qrScanLoop(deadline) {
  if (!qrScanActive) return;
  if (Date.now() > deadline) {
    stopQrScan();
    showNotification(t('qrScanTimeout'), 3000);
    return;
  }
  try {
    const barcodes = await barcodeDetector.detect(elements.video);
    if (barcodes.length > 0) {
      const raw = barcodes[0].rawValue;
      log('QR detected:', raw);
      stopQrScan();
      await handleBarcodeResult(raw);
      return;
    }
  } catch (e) { warn('barcode detect:', e); }
  setTimeout(() => qrScanLoop(deadline), CONFIG.qrScanPollMs);
}

async function handleBarcodeResult(raw) {
  const distInfo = parseDistributorCode(raw);
  if (distInfo) {
    session.distributorInfo = distInfo;
    const pn = distributorInfoToPartNumber(distInfo);
    if (pn) {
      showNotification(t('distributorCodeDetected', pn), 4000);
      elements.smdInput.value = pn;
    }
    return;
  }
  showNotification(t('distributorCodeUnknown', raw.slice(0, 30)), 4000);
}

// =================== Live OCR ===================

async function toggleLiveOcr() {
  if (liveOcrOn) { stopLiveOcr(); return; }
  const avail = await liveOcrAvailable();
  if (!avail) {
    showNotification(t('liveOcrUnavailable'), 6000);
    return;
  }
  session.ocrMatches = [];
  liveOcrLoop = new LiveOcrLoop({
    getFrame: () => {
      if (!elements.video.videoWidth) return null;
      return grabFrame();
    },
    onResult: (match) => {
      rememberOcrMatch(match);
      elements.ocrOverlay.textContent = match.text;
      elements.ocrOverlay.classList.remove('hidden');
    },
    onError: (e) => warn('LiveOCR:', e),
    intervalMs: 2500,
  });
  const started = await liveOcrLoop.start();
  if (started) {
    liveOcrOn = true;
    elements.btnLiveOcr.textContent = t('liveOcrOff');
    elements.btnLiveOcr.classList.add('active');
  } else {
    showNotification(t('liveOcrUnavailable'), 6000);
  }
}

function stopLiveOcr() {
  if (liveOcrLoop) liveOcrLoop.stop();
  liveOcrLoop = null;
  liveOcrOn = false;
  elements.btnLiveOcr.textContent = t('liveOcrOn');
  elements.btnLiveOcr.classList.remove('active');
  elements.ocrOverlay.classList.add('hidden');
}

function rememberOcrMatch(match) {
  const text = String(match?.text || '').trim().toUpperCase();
  if (!text) return;
  const existing = session.ocrMatches.find(item => item.text === text);
  if (existing) {
    existing.count++;
    existing.confidence = Math.max(existing.confidence, Math.round(match.confidence || 0));
  } else {
    session.ocrMatches.push({
      text,
      confidence: Math.round(match.confidence || 0),
      count: 1,
    });
  }
  session.ocrMatches = session.ocrMatches
    .sort((a, b) => (b.count - a.count) || (b.confidence - a.confidence))
    .slice(0, 8);
}

// =================== Scan / capture ===================

function setScanBusy(busy) {
  elements.btnScanDefault.disabled = busy;
  elements.btnScanChatGPT.disabled = busy;
  elements.btnScanClaude.disabled = busy;
}

function startScan(target) {
  target = target === 'claude' ? 'claude' : 'chatgpt';
  setScanBusy(true);
  elements.status.textContent = t('countdownRunning');

  const seconds = Math.max(0, Math.round(settings.countdownSec));
  if (seconds === 0) { captureSnapshot(target); return; }
  let remaining = seconds;
  elements.countdown.textContent = remaining;
  elements.countdown.classList.remove('hidden');
  const interval = setInterval(() => {
    remaining--;
    if (remaining <= 0) {
      clearInterval(interval);
      elements.countdown.classList.add('hidden');
      captureSnapshot(target);
    } else {
      elements.countdown.textContent = remaining;
    }
  }, 1000);
}

function grabFrame() {
  const canvas = document.createElement('canvas');
  const vw = elements.video.videoWidth || CONFIG.fallbackVideoWidth;
  const vh = elements.video.videoHeight || CONFIG.fallbackVideoHeight;
  const cx = crop ? Math.round(crop.x * vw) : 0;
  const cy = crop ? Math.round(crop.y * vh) : 0;
  const cw = crop ? Math.max(1, Math.round(crop.w * vw)) : vw;
  const ch = crop ? Math.max(1, Math.round(crop.h * vh)) : vh;
  canvas.width = cw;
  canvas.height = ch;
  canvas.getContext('2d').drawImage(elements.video, cx, cy, cw, ch, 0, 0, cw, ch);
  return canvas;
}

async function pickSharpestFrame(numFrames = 5, delayMs = 60) {
  let best = { canvas: grabFrame(), variance: -Infinity };
  best.variance = canvasCenterSharpness(best.canvas);
  for (let i = 1; i < numFrames; i++) {
    await new Promise(r => setTimeout(r, delayMs));
    const c = grabFrame();
    const v = canvasCenterSharpness(c);
    if (v > best.variance) best = { canvas: c, variance: v };
  }
  return best.canvas;
}

function showPreview(canvas) {
  lastSnapshotCanvas = canvas;
  lastPreviewCanvas = elements.previewCanvas;
  const ctx = elements.previewCanvas.getContext('2d');
  const aspect = canvas.width / canvas.height;
  const previewW = 300;
  const previewH = Math.max(1, Math.round(previewW / aspect));
  elements.previewCanvas.width = previewW;
  elements.previewCanvas.height = previewH;
  ctx.drawImage(canvas, 0, 0, previewW, previewH);
  elements.previewContainer.classList.remove('hidden');
  runClassifierOnSnapshot();
}

async function loadPrompt() {
  if (settings.promptText) return settings.promptText;
  if (promptTextCache) return promptTextCache;
  try {
    const res = await fetch(chrome.runtime.getURL('prompt.txt'));
    promptTextCache = await res.text();
    return promptTextCache;
  } catch (e) {
    fail('Prompt laden:', e);
    return 'Benenne und beschreibe das im Bild gezeigte Bauteil.';
  }
}

async function buildAnalysisPrompt(basePrompt, canvas) {
  const context = [];
  context.push('Lokaler Kontext aus der Mikroskop-Extension:');
  context.push(`- Bild: ${canvas.width}x${canvas.height}px, Crop aktiv: ${crop ? 'ja' : 'nein'}`);
  if (session.classifier) {
    context.push(`- Heuristische Klassifizierung: ${session.classifier.type} (${Math.round(session.classifier.confidence * 100)}%)`);
  }
  if (session.ocrMatches.length > 0) {
    context.push('- OCR-Kandidaten aus Live-Frames: ' +
      session.ocrMatches.map(item => `${item.text} (${item.confidence}%, ${item.count}x)`).join(', '));
  }
  const smdCode = elements.smdInput.value.trim();
  if (smdCode) {
    const decoded = decodeSmdCode(smdCode);
    context.push(`- Manuell eingegebener SMD-Code: ${smdCode}${decoded ? ` => ${decoded.ohms} (${decoded.format})` : ' => nicht dekodiert'}`);
  }
  if (session.distributorInfo) {
    context.push(`- Distributor-Barcode: ${formatDistributorInfo(session.distributorInfo)}`);
  }
  if (calibration) context.push(`- Kalibrierung: ${calibration.pxPerMm.toFixed(1)} px/mm`);
  if (session.measurementMm != null) context.push(`- Letzte Messung: ${session.measurementMm.toFixed(2)} mm`);
  if (session.pinPitchMm != null) context.push(`- Pin-Rastermass: ${session.pinPitchMm.toFixed(2)} mm zwischen zwei benachbarten Pins`);

  // Multi-Measurement Geometrie
  const geom = session.geometry || {};
  const geomEntries = Object.entries(geom).filter(([, v]) => typeof v === 'number');
  if (geomEntries.length > 0) {
    context.push('- Geometrie-Messungen: ' +
      geomEntries.map(([k, v]) => `${k}=${v.toFixed(2)}mm`).join(', '));
  }
  if (session.packageCandidates && session.packageCandidates.length > 0) {
    context.push('- Lokale Package-Kandidaten aus Geometrie (nach Score): ' +
      formatPackageCandidates(session.packageCandidates));
  }

  const knowledge = buildKnowledgePromptBlock(session.classifier?.type);
  if (knowledge) {
    context.push('');
    context.push(knowledge);
  }

  context.push('');
  context.push('Antwortformat:');
  context.push('Gib das Ergebnis zusaetzlich als kompakten JSON-Block (```json ... ```) am Ende deiner Antwort zurueck, damit die Extension ihn parsen kann. Struktur:');
  context.push('```json');
  context.push('{');
  context.push('  "part_number": "...",');
  context.push('  "confidence": 0.0-1.0,');
  context.push('  "package": "...",');
  context.push('  "pin_count": 0,');
  context.push('  "category": "...",');
  context.push('  "manufacturer": "...",');
  context.push('  "description": "...",');
  context.push('  "markings_read": ["..."],');
  context.push('  "alternatives": ["..."],');
  context.push('  "datasheet_terms": ["..."],');
  context.push('  "pinout": [{"pin": 1, "name": "VCC"}],');
  context.push('  "uncertainty": "..."');
  context.push('}');
  context.push('```');
  context.push('Vor dem JSON-Block bitte als Fliesstext kurz: Kurzbefund, sichtbare Markings, Package, wahrscheinlichste Identifikation, Alternativen und Unsicherheit. JSON-Felder leer lassen (empty string / null / leeres Array), wenn du sie nicht belastbar hast.');

  return `${basePrompt.trim()}\n\n${context.join('\n')}\n`;
}

function canvasToBlob(canvas, type, quality) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(blob => {
      if (blob) resolve(blob);
      else reject(new Error(`canvas.toBlob failed for ${type}`));
    }, type, quality);
  });
}

async function writeSnapshotToClipboard(canvas, promptText) {
  const pngBlob = await canvasToBlob(canvas, 'image/png');
  const item = new ClipboardItem({
    'image/png': pngBlob,
    'text/plain': new Blob([promptText], { type: 'text/plain' }),
  });
  await navigator.clipboard.write([item]);
}

function canvasToDataUrl(canvas, type = 'image/jpeg', quality = 0.85) {
  return canvas.toDataURL(type, quality);
}

async function captureSnapshot(target) {
  try {
    elements.flash.classList.add('active');
    setTimeout(() => elements.flash.classList.remove('active'), 300);

    const canvas = await captureByProfile();
    showPreview(canvas);

    const promptText = await buildAnalysisPrompt(await loadPrompt(), canvas);

    // Scan-Eintrag fuer den Report-Tab anlegen. Der Report-Tab liest das
    // Bild spaeter aus chrome.storage.session unter scanId, nachdem das
    // Content-Script die Antwort geschickt hat.
    const scanId = `scan_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
    lastScanId = scanId;
    const imageDataUrl = await canvasToDataUrl(canvas);
    await chrome.storage.session.set({
      [scanId]: {
        imageDataUrl,
        mediaType: 'image/jpeg',
        createdAt: Date.now(),
        target,
      },
    });

    let clipboardOk = false;
    try {
      await writeSnapshotToClipboard(canvas, promptText);
      clipboardOk = true;
      showNotification(t('notificationCopied'), 2000);
    } catch (e) { warn('ClipboardItem write:', e); }

    if (!clipboardOk) {
      try {
        await navigator.clipboard.writeText(promptText);
        showNotification(t('notificationTextOnly'), 3000);
      } catch (e) {
        fail('clipboard.writeText:', e);
        showNotification(t('notificationClipboardFailed'), 3000);
      }
    }

    // pendingPaste immer setzen — das Content-Script braucht scanId, um
    // die Antwort spaeter zuordnen zu koennen. Wenn Clipboard-write
    // funktioniert hat, ist `text` leer und das Content-Script pastet nicht.
    await chrome.storage.session.set({
      pendingPaste: {
        ts: Date.now(),
        target,
        scanId,
        text: clipboardOk ? '' : promptText,
      },
    });

    const targetLabel = target === 'chatgpt' ? 'ChatGPT' : 'Claude';
    elements.status.textContent = t('statusDoneOpening', targetLabel);

    elements.resultPanel.classList.remove('hidden');

    const url = target === 'chatgpt' ? CONFIG.chatUrl : CONFIG.claudeUrl;
    setTimeout(() => chrome.tabs.create({ url }), 500);
  } catch (e) {
    fail('Snapshot-Fehler:', e);
    showNotification(t('snapshotError'), 3000);
    elements.status.textContent = t('errorOccurred');
  } finally {
    setScanBusy(false);
    // Der lokale Kontext (OCR, Messungen, Klassifikator) ist mit dem
    // abgeschickten Snapshot "verbraucht" — naechster Scan startet frisch.
    resetSessionContext();
  }
}

// =================== Post-snapshot tools ===================

function runClassifierOnSnapshot() {
  if (!lastSnapshotCanvas) return;
  try {
    const result = classifyImage(lastSnapshotCanvas);
    session.classifier = result;
    // Confidence ist ein Regelgewicht der Farbhistogramm-Heuristik, keine
    // empirische Trefferwahrscheinlichkeit — daher grobe Stufe statt Prozent.
    const level = result.confidence >= 0.75
      ? t('confidenceStrong')
      : result.confidence >= 0.4
        ? t('confidenceMedium')
        : t('confidenceWeak');
    elements.classifierHint.textContent = t('classifierHint',
      `${result.type} (${level})`);
    elements.classifierHint.classList.remove('hidden');
  } catch (e) { warn('classify:', e); }
}

function analyzeResistorFromSnapshot() {
  if (!lastSnapshotCanvas) return;
  const result = analyzeResistor(lastSnapshotCanvas);
  if (!result.ok) {
    elements.resistorHint.textContent = t('resistorNoMatch', result.reason);
    elements.resistorHint.classList.remove('hidden');
    return;
  }
  const bandList = result.bands.map(b => b.color).join(' · ');
  if (result.decoded) {
    elements.resistorHint.textContent = t('resistorResult',
      `${result.decoded.ohms} ±${result.decoded.tolerance}%`, bandList);
  } else {
    elements.resistorHint.textContent = t('resistorBands', bandList);
  }
  elements.resistorHint.classList.remove('hidden');
}

function onSmdInput() {
  const code = elements.smdInput.value;
  if (!code.trim()) { elements.smdResult.textContent = ''; return; }
  const decoded = decodeSmdCode(code);
  elements.smdResult.textContent = decoded
    ? `= ${decoded.ohms} (${decoded.format})`
    : t('smdInvalid');
}

// =================== Pin Diagram Dialog ===================

function populatePackageDropdown() {
  elements.pinPackage.innerHTML = '';
  for (const pkg of PACKAGE_TYPES) {
    const opt = document.createElement('option');
    opt.value = pkg; opt.textContent = pkg;
    elements.pinPackage.appendChild(opt);
  }
}

function openPinDialog() {
  elements.pinDialog.classList.remove('hidden');
  renderPinDialogPreview();
}

function closePinDialog() {
  elements.pinDialog.classList.add('hidden');
}

function parseLabels(text) {
  const labels = {};
  for (const line of text.split('\n')) {
    const m = /^\s*(\d+)\s*[:=]\s*(.+?)\s*$/.exec(line);
    if (m) labels[parseInt(m[1], 10)] = m[2];
  }
  return labels;
}

function renderPinDialogPreview() {
  const pkg = elements.pinPackage.value;
  const count = parseInt(elements.pinCount.value, 10) || defaultPinCount(pkg);
  const labels = parseLabels(elements.pinLabels.value);
  const ctx = elements.pinCanvas.getContext('2d');
  ctx.fillStyle = '#fafafa';
  ctx.fillRect(0, 0, elements.pinCanvas.width, elements.pinCanvas.height);
  drawPackage(ctx, pkg, count, { x: 200, y: 160 }, 90, 220, labels);
}

function applyPinDialog() {
  if (!lastSnapshotCanvas) { closePinDialog(); return; }
  const pkg = elements.pinPackage.value;
  const count = parseInt(elements.pinCount.value, 10) || defaultPinCount(pkg);
  const labels = parseLabels(elements.pinLabels.value);
  const pinCanvas = renderStandalonePinDiagram(pkg, count, labels);

  // Composite: snapshot on top, pin diagram below
  const out = document.createElement('canvas');
  const snapW = lastSnapshotCanvas.width;
  const snapH = lastSnapshotCanvas.height;
  const ratio = 300 / snapW;
  out.width = Math.max(300, pinCanvas.width);
  out.height = Math.round(snapH * ratio) + pinCanvas.height + 20;
  const octx = out.getContext('2d');
  octx.fillStyle = '#ffffff';
  octx.fillRect(0, 0, out.width, out.height);
  octx.drawImage(lastSnapshotCanvas, 0, 0, 300, Math.round(snapH * ratio));
  octx.drawImage(pinCanvas, (out.width - pinCanvas.width) / 2, Math.round(snapH * ratio) + 10);

  lastSnapshotCanvas = out;
  elements.previewCanvas.width = out.width;
  elements.previewCanvas.height = out.height;
  elements.previewCanvas.getContext('2d').drawImage(out, 0, 0);
  closePinDialog();
  showNotification(t('pinDiagramApplied'), 2500);
}

// =================== UI helpers ===================

function showCameraPermissionHelp() {
  const helpDiv = document.createElement('div');
  helpDiv.className = 'permission-help';
  const h3 = document.createElement('h3');
  h3.textContent = t('permissionDeniedTitle');
  const p = document.createElement('p');
  p.textContent = t('permissionDeniedP1');
  const ol = document.createElement('ol');
  for (const key of ['permissionStep1', 'permissionStep2', 'permissionStep3']) {
    const li = document.createElement('li');
    li.textContent = t(key);
    ol.appendChild(li);
  }
  const btn = document.createElement('button');
  btn.className = 'primary-btn';
  btn.textContent = t('close');
  btn.addEventListener('click', () => helpDiv.remove());
  helpDiv.append(h3, p, ol, btn);
  document.body.appendChild(helpDiv);
}

function showNotification(message, duration = 3000) {
  elements.notification.textContent = message;
  elements.notification.classList.remove('hidden');
  setTimeout(() => elements.notification.classList.add('hidden'), duration);
}

// =================== Capture-Profile ===================

async function captureByProfile() {
  const profile = settings.captureProfile || 'single';
  try {
    switch (profile) {
      case 'sharp':       return await pickSharpestFrame();
      case 'torch':       return await torchBracketCapture();
      case 'focus-stack': return await focusStackCapture();
      default:            return grabFrame();
    }
  } catch (e) {
    warn('captureByProfile fallback:', profile, e);
    return grabFrame();
  }
}

async function torchBracketCapture() {
  if (!currentTrack) return grabFrame();
  const caps = currentTrack.getCapabilities?.();
  if (!caps || !caps.torch) {
    // Ohne Torch fallback auf schaerfste-aus-3
    return await pickSharpestFrame(3, 100);
  }
  elements.status.textContent = t('torchBracketingProgress');
  const states = [false, true, false];
  const canvases = [];
  const initialTorch = torchOn;
  for (const on of states) {
    try {
      await currentTrack.applyConstraints({ advanced: [{ torch: on }] });
    } catch (e) { warn('torch set:', e); }
    await new Promise(r => setTimeout(r, 180));
    canvases.push(grabFrame());
  }
  // Zustand zuruecksetzen — inkl. UI-Button, damit Text und active-Klasse
  // wieder synchron zum echten Hardware-Zustand sind.
  try {
    await currentTrack.applyConstraints({ advanced: [{ torch: initialTorch }] });
  } catch (e) { warn('torch reset:', e); }
  torchOn = initialTorch;
  elements.btnTorch.textContent = torchOn ? t('torchOff') : t('torchOn');
  elements.btnTorch.classList.toggle('active', torchOn);
  // Besten nach Laplacian-Varianz waehlen
  let best = canvases[0]; let bestVar = canvasCenterSharpness(best);
  for (let i = 1; i < canvases.length; i++) {
    const v = canvasCenterSharpness(canvases[i]);
    if (v > bestVar) { best = canvases[i]; bestVar = v; }
  }
  return best;
}

async function focusStackCapture() {
  if (!currentTrack) return grabFrame();
  const caps = currentTrack.getCapabilities?.();
  if (!caps || !caps.focusDistance || !caps.focusMode?.includes('manual')) {
    showNotification(t('focusStackUnavailable'), 3000);
    return await pickSharpestFrame(5, 80);
  }
  elements.status.textContent = t('focusStackProgress');
  const { min, max, step } = caps.focusDistance;
  const settingsCur = currentTrack.getSettings?.() || {};
  const initialFocus = settingsCur.focusDistance;
  const n = 5;
  const frames = [];
  for (let i = 0; i < n; i++) {
    const f = min + (max - min) * (i / (n - 1));
    try {
      await currentTrack.applyConstraints({
        advanced: [{ focusMode: 'manual', focusDistance: f }],
      });
    } catch (e) { warn('focus set:', e); }
    await new Promise(r => setTimeout(r, 220));
    frames.push(grabFrame());
  }
  // Ursprung restaurieren
  if (initialFocus != null) {
    try {
      await currentTrack.applyConstraints({
        advanced: [{ focusMode: 'manual', focusDistance: initialFocus }],
      });
    } catch (e) { warn('focus reset:', e); }
  }
  return focusStackMerge(frames);
}

// Einfacher Tile-basierter Merge: Bild in 32x32 Kacheln teilen, pro
// Kachel aus allen Frames diejenige mit hoechster Laplacian-Varianz
// nehmen. Keine Alignment-Korrektur.
function focusStackMerge(frames) {
  if (!frames || frames.length === 0) return grabFrame();
  if (frames.length === 1) return frames[0];
  const w = frames[0].width, h = frames[0].height;
  const out = document.createElement('canvas');
  out.width = w; out.height = h;
  const outCtx = out.getContext('2d');

  const TILE = 64;
  const frameCtx = frames.map(f => f.getContext('2d'));
  for (let ty = 0; ty < h; ty += TILE) {
    for (let tx = 0; tx < w; tx += TILE) {
      const tw = Math.min(TILE, w - tx);
      const th = Math.min(TILE, h - ty);
      let bestIdx = 0, bestVar = -Infinity;
      for (let i = 0; i < frames.length; i++) {
        const v = tileSharpness(frameCtx[i], tx, ty, tw, th);
        if (v > bestVar) { bestVar = v; bestIdx = i; }
      }
      const src = frameCtx[bestIdx].getImageData(tx, ty, tw, th);
      outCtx.putImageData(src, tx, ty);
    }
  }
  return out;
}

// =================== Sharpness indicator ===================

function startSharpnessIndicator() {
  if (sharpnessRaf) return;
  elements.sharpnessIndicator.classList.remove('hidden');
  let last = 0;
  const loop = (ts) => {
    sharpnessRaf = requestAnimationFrame(loop);
    if (ts - last < 200) return;
    last = ts;
    if (!elements.video.videoWidth) return;
    const c = grabFrame();
    const v = canvasCenterSharpness(c);
    // Mapping: logaritmisch 0..2000 -> 0..100%
    const pct = Math.max(0, Math.min(100, Math.log10(1 + v) * 30));
    elements.sharpnessFill.style.width = pct.toFixed(0) + '%';
    elements.sharpnessValue.textContent = Math.round(v);
  };
  sharpnessRaf = requestAnimationFrame(loop);
}

function stopSharpnessIndicator() {
  if (sharpnessRaf) cancelAnimationFrame(sharpnessRaf);
  sharpnessRaf = null;
  elements.sharpnessIndicator.classList.add('hidden');
}

// =================== Fallback-Paste-Back ===================

// Fallback-Pfad: wenn das Content-Script die Antwort nicht greifen konnte
// (z.B. DOM-Rewrite bei ChatGPT/Claude), kann der Nutzer die Antwort hier
// manuell einkleben. Wir schicken sie an Background, das oeffnet den
// Report-Tab wie beim normalen Flow.
async function parseResultJson() {
  const raw = elements.resultJsonInput.value.trim();
  if (!raw) {
    showNotification(t('resultInvalidJson'), 4000);
    return;
  }
  if (!lastScanId) {
    showNotification(t('resultNoActiveScan'), 4000);
    return;
  }
  try {
    await chrome.runtime.sendMessage({
      type: 'scanResponse',
      scanId: lastScanId,
      text: raw,
      source: 'popup-fallback',
    });
    elements.resultJsonInput.value = '';
    elements.resultPanel.classList.add('hidden');
  } catch (e) {
    fail('popup-fallback scanResponse:', e);
    showNotification('Fehler: ' + (e.message || e), 4000);
  }
}
