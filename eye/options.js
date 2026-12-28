// PART_SPY Eye — options page

const DEFAULTS = {
  defaultTarget: 'chatgpt',
  countdownSec: 3,
  promptText: null,
};

const els = {};
let originalPromptText = '';

document.addEventListener('DOMContentLoaded', init);

function applyI18n() {
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const msg = chrome.i18n.getMessage(el.dataset.i18n);
    if (msg) el.textContent = msg;
  });
  const lang = chrome.i18n.getUILanguage();
  if (lang) document.documentElement.lang = lang.split('-')[0];
}

async function init() {
  applyI18n();

  for (const id of [
    'defaultTarget', 'countdownSec', 'promptText',
    'btnSave', 'btnResetPrompt', 'savedIndicator',
  ]) els[id] = document.getElementById(id);

  try {
    const res = await fetch(chrome.runtime.getURL('prompt.txt'));
    originalPromptText = await res.text();
  } catch (e) {
    console.error('[PART_SPY] load prompt.txt failed:', e);
  }

  const stored = await chrome.storage.local.get(['settings']);
  const settings = { ...DEFAULTS, ...(stored.settings || {}) };

  els.defaultTarget.value = settings.defaultTarget;
  els.countdownSec.value = settings.countdownSec;
  els.promptText.value = settings.promptText || originalPromptText;

  els.btnSave.addEventListener('click', save);
  els.btnResetPrompt.addEventListener('click', () => {
    els.promptText.value = originalPromptText;
  });
}

async function save() {
  const customPrompt = els.promptText.value;
  const isCustom = customPrompt.trim() && customPrompt.trim() !== originalPromptText.trim();
  const { settings: stored = {} } = await chrome.storage.local.get(['settings']);
  const { multiFrame: _mf, jpegQuality: _jq, ...cleanStored } = stored;
  const settings = {
    ...cleanStored,
    defaultTarget: els.defaultTarget.value,
    countdownSec: Number(els.countdownSec.value) || 3,
    promptText: isCustom ? customPrompt : null,
  };
  await chrome.storage.local.set({ settings });

  els.savedIndicator.classList.remove('hidden');
  setTimeout(() => els.savedIndicator.classList.add('hidden'), 1500);
}
