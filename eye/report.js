// Full-Tab-Report: liest Bild + LLM-Antwort unter scanId aus
// chrome.storage.session und rendert das Ergebnis als datenblatt-
// artiges Layout mit SVG-Pinout. Keine API-Calls — Eingabe kommt
// aus dem Content-Script (Chat-DOM) oder aus dem Popup-Fallback.

import { renderMarkdown } from './markdown.js';
import { renderPackage3D } from './package_svg_3d.js';
import { renderSchematic } from './schematic_svg.js';

const SECTION_HEADERS = {
  observations: /^#+\s*Beobachtete\s+Merkmale\s*$/i,
  function:     /^#+\s*Funktion\s*$/i,
  electrical:   /^#+\s*Elektrische\s+Eckdaten\s*$/i,
  reference:    /^#+\s*Typische\s+Beschaltung\s*$/i,
  alternatives: /^#+\s*Alternativen[^\n]*$/i,
  distributors: /^#+\s*Distributor[^\n]*$/i,
  sources:      /^#+\s*Quellen\s*$/i,
  uncertainty:  /^#+\s*Unsicherheit\s*$/i,
};

const el = {};
let buffer = '';

document.addEventListener('DOMContentLoaded', init);

async function init() {
  cacheElements();
  applyI18n();
  attachHandlers();

  const scanId = new URLSearchParams(location.search).get('id');
  if (!scanId) {
    showError('Kein Scan-Identifier uebergeben.');
    return;
  }
  let scan;
  try {
    const obj = await chrome.storage.session.get(scanId);
    scan = obj[scanId];
  } catch (e) {
    showError('Scan-Daten konnten nicht gelesen werden: ' + (e.message || e));
    return;
  }
  if (!scan || !scan.imageDataUrl) {
    showError('Scan-Daten nicht gefunden — der Scan ist vielleicht abgelaufen.');
    return;
  }

  // Einmalig geladen → aus Session-Storage loeschen, damit Reload-Missbrauch
  // verhindert wird und der Speicher frei wird.
  try { await chrome.storage.session.remove(scanId); } catch {}

  setHeroImage(scan.imageDataUrl);

  if (!scan.responseText || !scan.responseText.trim()) {
    showError('Keine Antwort vom Chat uebergeben — der Content-Script-Capture ist fehlgeschlagen. Nutze den Fallback-Paste im Popup.');
    return;
  }

  buffer = scan.responseText;
  finalizeReport({ source: scan.source || 'content-script' });
}

// =================== DOM-Setup ===================

function cacheElements() {
  const ids = [
    'heroBg', 'headPart', 'headCategory', 'headPackage', 'headManufacturer',
    'headConfidence', 'capturedImg',
    'scanStatus', 'scanStatusText', 'scanToolChips', 'scanError',
    'sectionSchematic', 'schematicHost', 'pinLegend',
    'sectionPinout3d', 'pinoutSvg3dHost',
    'sectionObservations', 'observationsBody',
    'sectionFunction', 'functionBody',
    'sectionElectrical', 'electricalBody',
    'sectionReference', 'referenceBody', 'referenceImages',
    'sectionAlternatives', 'alternativesBody',
    'sectionDistributors', 'distributorsBody',
    'sectionSources', 'sourcesBody',
    'sectionUncertainty', 'uncertaintyBody',
    'sectionDatasheet', 'datasheetBody',
    'sectionRaw', 'toggleRaw', 'rawBody',
  ];
  for (const id of ids) el[id] = document.getElementById(id);
}

function applyI18n() {
  for (const node of document.querySelectorAll('[data-i18n]')) {
    const key = node.dataset.i18n;
    const msg = chrome.i18n.getMessage(key);
    if (msg) node.textContent = msg;
  }
}

function attachHandlers() {
  el.toggleRaw.addEventListener('click', () => {
    el.sectionRaw.classList.toggle('collapsed');
  });
}

function setHeroImage(dataUrl) {
  el.heroBg.style.backgroundImage = `url("${dataUrl}")`;
  el.capturedImg.src = dataUrl;
}

function showError(msg) {
  el.scanStatus.classList.add('error');
  el.scanError.classList.remove('hidden');
  el.scanError.textContent = msg;
}

// =================== JSON + Prosa trennen ===================

function splitJsonAndProse(text) {
  if (!text) return { json: null, prose: '' };
  const fence = /```json\s*([\s\S]*?)\s*```/.exec(text);
  if (!fence) {
    // Fallback: erstes { ... } Block suchen
    const first = text.indexOf('{');
    const last = text.lastIndexOf('}');
    if (first !== -1 && last > first) {
      try {
        const candidate = text.slice(first, last + 1);
        const json = JSON.parse(candidate);
        const prose = (text.slice(0, first) + text.slice(last + 1)).trim();
        return { json, prose };
      } catch {}
    }
    return { json: null, prose: text };
  }
  let json = null;
  try {
    json = JSON.parse(fence[1]);
  } catch (e) {
    console.warn('JSON parse failed:', e);
  }
  const prose = (text.slice(0, fence.index) + text.slice(fence.index + fence[0].length)).trim();
  return { json, prose };
}

// =================== Finalisieren ===================

function finalizeReport(meta) {
  const { json, prose } = splitJsonAndProse(buffer);

  el.scanStatus.classList.add('done');
  el.scanStatusText.textContent = chrome.i18n.getMessage('scanDone') || 'Fertig.';

  fillHeader(json);
  renderPinoutSection(json);
  el.rawBody.textContent = buffer || '(leer)';

  const sections = splitProseIntoSections(prose);
  renderSection('observations', sections.observations, el.observationsBody, el.sectionObservations);
  renderSection('function',     sections.function,     el.functionBody,     el.sectionFunction);
  renderSection('electrical',   sections.electrical,   el.electricalBody,   el.sectionElectrical);
  renderSection('reference',    sections.reference,    el.referenceBody,    el.sectionReference);
  renderSection('alternatives', sections.alternatives, el.alternativesBody, el.sectionAlternatives);
  renderSection('distributors', sections.distributors, el.distributorsBody, el.sectionDistributors);
  renderSection('sources',      sections.sources,      el.sourcesBody,      el.sectionSources);
  renderSection('uncertainty',  sections.uncertainty,  el.uncertaintyBody,  el.sectionUncertainty);

  renderReferenceImages(json);
  renderDatasheetPanel(json);

  if (!json && !prose) {
    el.sectionRaw.classList.remove('collapsed');
    el.sectionRaw.classList.remove('hidden');
  }
}

function fillHeader(json) {
  if (!json) {
    el.headPart.textContent = chrome.i18n.getMessage('partUnknown') || 'unklar';
    return;
  }
  el.headPart.textContent = json.part_number && json.part_number !== 'unklar'
    ? json.part_number
    : chrome.i18n.getMessage('partUnknown') || 'unklar';

  if (json.category) el.headCategory.textContent = json.category;
  if (json.package?.description) {
    el.headPackage.textContent = json.package.description;
  } else if (json.package?.template) {
    const tpl = String(json.package.template).toUpperCase();
    const pc = json.package.pin_count ? `-${json.package.pin_count}` : '';
    el.headPackage.textContent = tpl + pc;
  }
  if (json.manufacturer) el.headManufacturer.textContent = json.manufacturer;
  if (json.confidence) {
    el.headConfidence.textContent = confidenceLabel(json.confidence);
    el.headConfidence.classList.remove('strong', 'medium', 'weak');
    el.headConfidence.classList.add(normalizeConfidenceClass(json.confidence));
  }
}

function confidenceLabel(c) {
  const v = String(c).toLowerCase();
  if (v === 'stark') return 'Vertrauen: stark';
  if (v === 'mittel') return 'Vertrauen: mittel';
  if (v === 'schwach') return 'Vertrauen: schwach';
  return 'Vertrauen: ' + c;
}

function normalizeConfidenceClass(c) {
  const v = String(c).toLowerCase();
  if (v === 'stark') return 'strong';
  if (v === 'mittel') return 'medium';
  return 'weak';
}

// =================== Pinout ===================

function renderPinoutSection(json) {
  if (!json) return;
  const pinout = Array.isArray(json.pinout) ? json.pinout : [];
  const hasPkg = !!json?.package?.template;
  const hasRef = typeof json.schematic_symbol_ref === 'string' && json.schematic_symbol_ref;

  if (hasRef || pinout.length > 0) {
    el.sectionSchematic.classList.remove('hidden');
    renderPinLegend(pinout);
    if (hasRef) {
      renderSchematic(el.schematicHost, json.schematic_symbol_ref, pinout)
        .catch((e) => console.warn('schematic render failed:', e));
    }
  }

  if (hasPkg) {
    const ok3d = renderPackage3D(el.pinoutSvg3dHost, json.package, pinout);
    if (ok3d) el.sectionPinout3d.classList.remove('hidden');
  }
}

function renderPinLegend(pinout) {
  el.pinLegend.replaceChildren();
  if (!Array.isArray(pinout) || pinout.length === 0) return;
  const types = new Set();
  for (const p of pinout) {
    const type = normalizePinType(p?.type);
    types.add(type);
  }
  const labels = {
    power:  'Versorgung',
    ground: 'Masse',
    input:  'Eingang',
    output: 'Ausgang',
    io:     'Bidirektional',
    analog: 'Analog',
    clock:  'Clock',
    nc:     'N.C.',
    other:  'Sonstige',
  };
  const order = ['power', 'ground', 'input', 'output', 'io', 'analog', 'clock', 'nc', 'other'];
  for (const t of order) {
    if (!types.has(t)) continue;
    const item = document.createElement('span');
    item.className = 'legend-item';
    const sw = document.createElement('span');
    sw.className = 'legend-swatch';
    sw.style.background = `var(--type-${t})`;
    item.appendChild(sw);
    item.appendChild(document.createTextNode(labels[t] || t));
    el.pinLegend.appendChild(item);
  }
}

function normalizePinType(t) {
  if (!t) return 'other';
  const s = String(t).toLowerCase();
  if (['power','vcc','vdd','vs','supply'].includes(s)) return 'power';
  if (['ground','gnd','vss','earth'].includes(s)) return 'ground';
  if (['input','in'].includes(s)) return 'input';
  if (['output','out'].includes(s)) return 'output';
  if (['io','i/o','bidir','bidirectional'].includes(s)) return 'io';
  if (['analog','adc','dac'].includes(s)) return 'analog';
  if (['clock','clk','xtal'].includes(s)) return 'clock';
  if (['nc','n/c','unused'].includes(s)) return 'nc';
  return 'other';
}

// =================== Prosa → Sektionen ===================

function splitProseIntoSections(prose) {
  const out = {
    observations: '', function: '', electrical: '', reference: '',
    alternatives: '', distributors: '', sources: '', uncertainty: '',
  };
  if (!prose) return out;

  const lines = prose.split('\n');
  let currentKey = null;
  let accumulator = [];

  const flush = () => {
    if (currentKey && accumulator.length > 0) {
      out[currentKey] = (out[currentKey] + '\n' + accumulator.join('\n')).trim();
    }
    accumulator = [];
  };

  for (const line of lines) {
    let matched = null;
    for (const [key, re] of Object.entries(SECTION_HEADERS)) {
      if (re.test(line.trim())) { matched = key; break; }
    }
    if (matched) {
      flush();
      currentKey = matched;
      continue;
    }
    if (currentKey) accumulator.push(line);
  }
  flush();
  return out;
}

function renderSection(key, text, bodyEl, sectionEl) {
  if (!text || !text.trim()) {
    sectionEl.classList.add('hidden');
    return;
  }
  sectionEl.classList.remove('hidden');
  bodyEl.replaceChildren(renderMarkdown(text.trim()));
}

// =================== Reference-Bilder ===================

function renderReferenceImages(json) {
  el.referenceImages.replaceChildren();
  const imgs = json?.reference_images;
  if (!Array.isArray(imgs) || imgs.length === 0) return;

  el.sectionReference.classList.remove('hidden');

  for (const entry of imgs.slice(0, 3)) {
    if (!entry?.url || !isSafeHttpUrl(entry.url)) continue;
    const fig = document.createElement('figure');
    fig.className = 'reference-image';

    const img = document.createElement('img');
    img.src = entry.url;
    img.alt = entry.caption || 'Referenzschaltung';
    img.loading = 'lazy';
    img.referrerPolicy = 'no-referrer';
    img.addEventListener('error', () => fig.remove());
    fig.appendChild(img);

    const cap = document.createElement('figcaption');
    cap.textContent = entry.caption || 'Referenzschaltung';
    if (isSafeHttpUrl(entry.url)) {
      const link = document.createElement('a');
      link.href = entry.url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = 'Quelle';
      cap.appendChild(document.createTextNode(' '));
      cap.appendChild(link);
    }
    fig.appendChild(cap);
    el.referenceImages.appendChild(fig);
  }
}

function isSafeHttpUrl(url) {
  try {
    const u = new URL(url);
    return u.protocol === 'https:' || u.protocol === 'http:';
  } catch {
    return false;
  }
}

// =================== Datenblatt-Panel ===================

function renderDatasheetPanel(json) {
  const url = json?.datasheet_url;
  if (!url || !isSafeHttpUrl(url)) return;
  el.sectionDatasheet.classList.remove('hidden');
  el.datasheetBody.replaceChildren();
  const a = document.createElement('a');
  a.href = url;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.className = 'datasheet-link';
  a.textContent = 'Datenblatt oeffnen ↗';
  el.datasheetBody.appendChild(a);
}
