// PART_SPY Eye — background service worker
// Zweck:
// 1) Keyboard-Shortcuts (Scan via Ctrl+Shift+G/L).
// 2) Scan-Response-Relay: Content-Script meldet die LLM-Antwort, Background
//    merged sie in den Scan-Eintrag in storage.session und oeffnet den
//    Report-Tab. Fallback-Paste aus dem Popup nimmt denselben Weg.

chrome.commands.onCommand.addListener(async (command) => {
  const target = command === 'scan-claude' ? 'claude' : 'chatgpt';
  try {
    await chrome.storage.session.set({
      pendingCommand: { target, ts: Date.now() },
    });
    if (chrome.action?.openPopup) {
      await chrome.action.openPopup();
    }
  } catch (e) {
    console.warn('[PART_SPY] command handler failed:', e);
  }
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg?.type === 'scanResponse') {
    handleScanResponse(msg.scanId, msg.text, msg.source || 'content-script')
      .then(() => sendResponse({ ok: true }))
      .catch(err => {
        console.warn('[PART_SPY] scanResponse failed:', err);
        sendResponse({ ok: false, error: String(err?.message || err) });
      });
    return true; // async response
  }
  return false;
});

async function handleScanResponse(scanId, text, source) {
  if (!scanId || !text) throw new Error('scanId und text erforderlich');
  const entry = (await chrome.storage.session.get(scanId))[scanId];
  if (!entry) throw new Error(`Scan ${scanId} nicht in storage.session`);
  if (entry.responseText) {
    // Race: Content-Script und Popup-Fallback haben beide gefeuert. Der
    // erste Treffer gewinnt — wir ignorieren den Zweiten still.
    console.log('[PART_SPY] responseText bereits gesetzt, ignoriere', source);
    return;
  }
  await chrome.storage.session.set({
    [scanId]: { ...entry, responseText: text, source, doneAt: Date.now() },
  });
  const url = chrome.runtime.getURL(`report.html?id=${encodeURIComponent(scanId)}`);
  await chrome.tabs.create({ url });
}
