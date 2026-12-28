// PART_SPY Eye — content script
// Laeuft auf chatgpt.com / chat.openai.com / claude.ai.
// Zwei Aufgaben:
// 1) Synthetisches Paste des Prompts + Bilds, wenn das Popup ein
//    pendingPaste-Flag gesetzt hat.
// 2) Beobachten der Assistant-Antwort und sie an Background zurueck-
//    schicken, damit der Report-Tab geoeffnet wird (Variante B).

const DEBUG = false;
const log = (...a) => { if (DEBUG) console.log('[PART_SPY]', ...a); };
const warn = (...a) => { if (DEBUG) console.warn('[PART_SPY]', ...a); };

const FLAG_TTL_MS = 5 * 60 * 1000;
const INPUT_WAIT_MS = 10 * 1000;
const LOGIN_POLL_MS = 1500;
const LOGIN_MAX_WAIT_MS = 5 * 60 * 1000;
const RESPONSE_WATCH_MAX_MS = 3 * 60 * 1000;
const RESPONSE_STABLE_MS = 1500;

const SELECTORS = {
  claude: [
    'div.ProseMirror[contenteditable="true"]',
    'div[contenteditable="true"][aria-label*="prompt" i]',
    'fieldset div[contenteditable="true"]',
    'div[contenteditable="true"]',
  ],
  chatgpt: [
    'div#prompt-textarea[contenteditable="true"]',
    '#prompt-textarea',
    'form div[contenteditable="true"]',
    'main form textarea',
    'textarea[data-id="root"]',
    'form textarea',
  ],
};

// Selektoren fuer die letzte Assistant-Message im Chat.
const ASSISTANT_SELECTORS = {
  claude: [
    'div.font-claude-message',
    'div[data-testid="assistant-message"]',
    'div[data-message-author="assistant"]',
  ],
  chatgpt: [
    'div[data-message-author-role="assistant"]',
    'article[data-testid^="conversation-turn-"] div[data-message-author-role="assistant"]',
  ],
};

// Wenn einer dieser Knoten im DOM ist, streamt das LLM noch.
const STOP_BUTTON_SELECTORS = {
  claude: [
    'button[aria-label="Stop response"]',
    'button[aria-label*="Stop" i]',
    'button[data-testid="stop-button"]',
  ],
  chatgpt: [
    'button[data-testid="stop-button"]',
    'button[data-testid="composer-stop-button"]',
    'button[aria-label="Stop streaming"]',
    'button[aria-label*="Stop generating" i]',
  ],
};

function detectAiType() {
  return location.host.includes('claude.ai') ? 'claude' : 'chatgpt';
}

function looksLikeLogin() {
  const path = location.pathname.toLowerCase();
  if (/\/(auth|login|signin|sign-in|sign_in)/.test(path)) return true;
  if (document.querySelector('input[type="password"]')) return true;
  if (document.querySelector('form[action*="login" i], form[action*="auth" i]')) return true;
  const title = (document.title || '').toLowerCase();
  if (/log\s?in|sign\s?in|anmelden/.test(title)) return true;
  return false;
}

function isVisible(el) {
  if (!el || !el.isConnected) return false;
  if (el.offsetWidth === 0 || el.offsetHeight === 0) return false;
  const cs = getComputedStyle(el);
  return cs.display !== 'none' && cs.visibility !== 'hidden' && cs.opacity !== '0';
}

function findInput(aiType) {
  for (const sel of SELECTORS[aiType]) {
    for (const el of document.querySelectorAll(sel)) {
      if (!isVisible(el)) continue;
      if (el.type === 'password' || el.name === 'password') continue;
      return el;
    }
  }
  return null;
}

function waitForInput(aiType, timeoutMs) {
  return new Promise(resolve => {
    const immediate = findInput(aiType);
    if (immediate) { resolve(immediate); return; }
    let done = false;
    const obs = new MutationObserver(() => {
      const el = findInput(aiType);
      if (el && !done) {
        done = true;
        obs.disconnect();
        resolve(el);
      }
    });
    obs.observe(document.documentElement, { childList: true, subtree: true });
    setTimeout(() => {
      if (!done) {
        done = true;
        obs.disconnect();
        resolve(null);
      }
    }, timeoutMs);
  });
}

// Lexical- / ProseMirror- / Draft-kompatibles Einfuegen.
function setInputText(el, text) {
  el.focus();
  const tag = el.tagName.toLowerCase();

  if (tag === 'textarea' || tag === 'input') {
    const proto = tag === 'textarea'
      ? window.HTMLTextAreaElement.prototype
      : window.HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    if (setter) setter.call(el, text);
    else el.value = text;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    return true;
  }

  try {
    const sel = window.getSelection();
    sel.removeAllRanges();
    const range = document.createRange();
    range.selectNodeContents(el);
    sel.addRange(range);

    const dt = new DataTransfer();
    dt.setData('text/plain', text);
    const pasteEvent = new ClipboardEvent('paste', {
      clipboardData: dt,
      bubbles: true,
      cancelable: true,
    });
    el.dispatchEvent(pasteEvent);
    return true;
  } catch (e) {
    warn('Synthetic paste fehlgeschlagen:', e);
    return false;
  }
}

async function peekPendingPaste() {
  if (!chrome.storage?.session) return null;
  const { pendingPaste } = await chrome.storage.session.get('pendingPaste');
  if (!pendingPaste) return null;
  const fresh = Date.now() - pendingPaste.ts < FLAG_TTL_MS;
  if (!fresh) {
    await chrome.storage.session.remove('pendingPaste');
    return null;
  }
  return pendingPaste;
}

async function doPaste(text) {
  const aiType = detectAiType();
  const input = await waitForInput(aiType, INPUT_WAIT_MS);
  if (!input) { warn('Kein Eingabefeld gefunden'); return false; }
  const ok = setInputText(input, text);
  if (ok) log('Eingefuegt:', text.length, 'Zeichen');
  else warn('Einfuegen fehlgeschlagen');
  return ok;
}

function waitForLoginComplete(pending) {
  log('Auf Login-Seite, warte auf Navigation');
  let elapsed = 0;
  const interval = setInterval(async () => {
    elapsed += LOGIN_POLL_MS;
    if (elapsed > LOGIN_MAX_WAIT_MS) {
      clearInterval(interval);
      return;
    }
    if (looksLikeLogin()) return;
    clearInterval(interval);
    const stillPending = await peekPendingPaste();
    if (!stillPending) return;
    await chrome.storage.session.remove('pendingPaste');
    if (stillPending.text) {
      await doPaste(stillPending.text);
    }
    if (stillPending.scanId) {
      watchAssistantResponse(stillPending.scanId);
    }
  }, LOGIN_POLL_MS);
}

// =================== Response-Capture ===================

function findStreamIndicator(aiType) {
  for (const sel of STOP_BUTTON_SELECTORS[aiType]) {
    const el = document.querySelector(sel);
    if (el && isVisible(el)) return el;
  }
  return null;
}

function getAssistantMessages(aiType) {
  for (const sel of ASSISTANT_SELECTORS[aiType]) {
    const nodes = document.querySelectorAll(sel);
    if (nodes.length > 0) return Array.from(nodes);
  }
  return [];
}

function findLatestAssistantMessage(aiType) {
  const nodes = getAssistantMessages(aiType);
  return nodes.length > 0 ? nodes[nodes.length - 1] : null;
}

function extractMessageText(node) {
  if (!node) return '';
  // innerText respektiert Zeilenumbrueche und rendered Text wie der Nutzer
  // ihn sieht; das ist fuer JSON-Fence-Erkennung und Markdown-Headings
  // brauchbar. Leading/trailing Whitespace trimmen.
  return (node.innerText || node.textContent || '').trim();
}

// Beobachtet den Chat nach dem Paste. Wenn eine Assistant-Message
// erscheint und der Stream-Indikator fuer >= RESPONSE_STABLE_MS weg ist,
// gilt die Antwort als fertig — Text wird an Background geschickt.
function watchAssistantResponse(scanId) {
  const aiType = detectAiType();
  log('watchAssistantResponse gestartet fuer', scanId, 'aiType=', aiType);

  const startedAt = Date.now();
  const initialCount = getAssistantMessages(aiType).length;
  let sentResponse = false;
  let lastStreamSeen = Date.now();
  let streamSeenAtLeastOnce = false;
  let intervalId = null;
  let observer = null;

  const cleanup = () => {
    if (intervalId) { clearInterval(intervalId); intervalId = null; }
    if (observer) { observer.disconnect(); observer = null; }
  };

  const sendIfDone = async () => {
    if (sentResponse) return;
    if (Date.now() - startedAt > RESPONSE_WATCH_MAX_MS) {
      warn('Response-Watch Timeout');
      cleanup();
      return;
    }

    const streamIndicator = findStreamIndicator(aiType);
    if (streamIndicator) {
      streamSeenAtLeastOnce = true;
      lastStreamSeen = Date.now();
      return;
    }
    // Kein Stream-Indikator aktiv — war aber mal da. Wenn er lang genug
    // weg ist, ist die Antwort fertig.
    if (!streamSeenAtLeastOnce) return;
    const sinceLastStream = Date.now() - lastStreamSeen;
    if (sinceLastStream < RESPONSE_STABLE_MS) return;

    // Neue Assistant-Message muss erschienen sein — nicht eine alte
    // Nachricht aus einer vorangegangenen Konversation greifen.
    const messages = getAssistantMessages(aiType);
    if (messages.length <= initialCount) return;

    const msg = messages[messages.length - 1];
    const text = extractMessageText(msg);
    if (!text) return;

    sentResponse = true;
    cleanup();
    try {
      log('Sende scanResponse, Laenge=', text.length);
      await chrome.runtime.sendMessage({
        type: 'scanResponse',
        scanId,
        text,
        source: 'content-script',
      });
    } catch (e) {
      warn('sendMessage fehlgeschlagen:', e);
    }
  };

  // MutationObserver lauscht auf DOM-Aenderungen und pollt zusaetzlich
  // per Interval (falls der Stop-Button ohne weitere Mutation verschwindet).
  observer = new MutationObserver(() => { sendIfDone(); });
  observer.observe(document.body, { childList: true, subtree: true, attributes: true });
  intervalId = setInterval(sendIfDone, 500);
}

async function run() {
  const pending = await peekPendingPaste();
  if (!pending) return;
  if (!pending.text && !pending.scanId) return;

  if (looksLikeLogin()) {
    waitForLoginComplete(pending);
    return;
  }

  await chrome.storage.session.remove('pendingPaste');

  // Synthetisches Paste nur, wenn Text uebergeben wurde (Clipboard-write
  // ist im Popup gescheitert). Sonst hat der Nutzer das Bild+Prompt per
  // normaler Paste-Tastenkombi eingefuegt.
  if (pending.text) {
    await doPaste(pending.text);
  }

  // Response-Watch unabhaengig vom Paste starten — auch bei manuellem
  // Paste will das Content-Script die Antwort greifen und an Background
  // zurueckreichen, damit der Report-Tab aufgeht.
  if (pending.scanId) {
    watchAssistantResponse(pending.scanId);
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', run, { once: true });
} else {
  run();
}
