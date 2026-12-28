// barcode_parser.js — erkennt Distributor-Barcodes und extrahiert die
// Teile-Information fuer die grossen vier: Digi-Key, Mouser, LCSC,
// Farnell/Element14.
//
// - Digi-Key 2D Data Matrix (ANSI MH10.8.2, RS/GS-basiert).
// - Mouser 1D/2D: URL-basiert oder plain.
// - LCSC: URLs wie https://lcsc.com/product-detail/C25804.html oder
//   plain Cxxxxx.
// - Farnell / Element14 / Newark: URLs wie https://de.farnell.com/...
//   oder https://www.newark.com/.../dp/NNNNNNNN. Nutzen ebenfalls
//   MH10.8.2, werden dort ueber Herkunfts-Heuristiken (Ordnernummer-
//   Felder) erkannt.
// - Fallback: plain Text wird als rohe Part-Nummer zurueckgegeben,
//   wenn sie wie ein Halbleiter-Marking aussieht.

export function parseDistributorCode(raw) {
  if (!raw) return null;
  const s = String(raw);

  // ANSI MH10.8.2 — wird von DK, Mouser, Farnell, Newark u.a. genutzt.
  if (s.startsWith('[)>')) {
    return parseMH10(s);
  }

  // LCSC
  const lcscUrl = /lcsc\.com\/[^\s]*?\/(C\d{3,8})/i.exec(s);
  if (lcscUrl) {
    return { distributor: 'LCSC', distributorPn: lcscUrl[1] };
  }
  if (/^C\d{3,8}$/i.test(s.trim())) {
    return { distributor: 'LCSC', distributorPn: s.trim() };
  }

  // Mouser URL
  const mouserUrl = /mouser\.[a-z.]+\/ProductDetail\/.*?([^/?#]+?)(?:[/?#]|$)/i.exec(s);
  if (mouserUrl) {
    return { distributor: 'Mouser', distributorPn: decodeURIComponent(mouserUrl[1]) };
  }

  // Digi-Key URL
  const dkUrl = /digikey\.[a-z.]+\/.*?\/detail\/[^/]+\/([^/?#]+)/i.exec(s);
  if (dkUrl) {
    return { distributor: 'Digi-Key', distributorPn: decodeURIComponent(dkUrl[1]) };
  }

  // Farnell / Element14 / Newark URL. Pfad endet auf /dp/<sku>, wobei
  // sku eine 7- bis 10-stellige Nummer ist. Die Hersteller-Part-Nummer
  // ist meist als drittes Pfadsegment codiert.
  const farnellUrl = /(?:farnell|element14|newark)\.[a-z.]+\/(?:[^/]+\/){1,3}([^/?#]+)\/[^/]*\/dp\/(\d{6,10})/i.exec(s);
  if (farnellUrl) {
    return {
      distributor: /newark/i.test(s) ? 'Newark' : 'Farnell',
      distributorPn: farnellUrl[2],
      mfrPn: decodeURIComponent(farnellUrl[1]),
    };
  }
  const farnellDpOnly = /(?:farnell|element14|newark)\.[a-z.]+\/[^\s]*?\/dp\/(\d{6,10})/i.exec(s);
  if (farnellDpOnly) {
    return {
      distributor: /newark/i.test(s) ? 'Newark' : 'Farnell',
      distributorPn: farnellDpOnly[1],
    };
  }

  // Plain Text: schaut wie typische Part-Nummer aus
  const trimmed = s.trim();
  if (/^[A-Z0-9][A-Z0-9\-./]{3,24}$/i.test(trimmed) && /[A-Z]/i.test(trimmed)) {
    return { distributor: 'unknown', mfrPn: trimmed };
  }

  return null;
}

// MH10.8.2: Records start with RS (\x1e), fields separated by GS (\x1d).
// Header: [)>RS06GS
// Typische Felder:
//   P  -> customer/internal part number (Digi-Key "Digi-Key Part Number")
//   1P -> manufacturer part number
//   Q  -> quantity
//   1T -> lot code
//   9D -> date code
//   10D-> date code (alt)
//   K  -> customer purchase order (Digi-Key: "SO_xxxxxxx"; Farnell: andere Struktur)
//   1K -> supplier invoice number
//   4L -> country of origin
//   11K -> delivery note number
//
// Herkunfts-Heuristik:
//   - K beginnt mit "SO_" -> Digi-Key Purchase Order.
//   - K beginnt mit "WEB" oder Farnell-Ordnungsnummer-Pattern -> Farnell.
//   - sonst: generisch "MH10.8.2".
function parseMH10(s) {
  const normalized = s
    .replace(/\u001e/g, '\x1e')
    .replace(/\u001d/g, '\x1d');

  const afterHeader = normalized.replace(/^\[\)>\x1e?06\x1d?/, '');
  const fields = afterHeader.split(/\x1d|\x1e/).filter(Boolean);

  const out = { distributor: 'MH10.8.2', fields: {} };
  for (const f of fields) {
    const m = /^(1?P|1T|Q|9D|10D|K|1K|4L|11K)(.+)$/i.exec(f);
    if (!m) continue;
    out.fields[m[1].toUpperCase()] = m[2];
  }

  if (out.fields['1P']) out.mfrPn = out.fields['1P'];
  if (out.fields['P'])  out.distributorPn = out.fields['P'];
  if (out.fields['Q'])  out.quantity = parseInt(out.fields['Q'], 10);
  if (out.fields['1T']) out.lotCode = out.fields['1T'];
  if (out.fields['9D'] || out.fields['10D']) out.dateCode = out.fields['9D'] || out.fields['10D'];

  const k = out.fields['K'] || '';
  if (/^SO[_-]?\d/i.test(k)) {
    out.distributor = 'Digi-Key';
  } else if (/^(WEB|FAR|EL14|N\d)/i.test(k)) {
    out.distributor = 'Farnell';
  } else if (/^[A-Z]{1,3}\d{6,}$/i.test(k)) {
    // Kurze Ordnungsnummer-Praefixe tauchen bei Mouser auf; hier grob matchen.
    out.distributor = 'Mouser';
  }

  if (!out.mfrPn && !out.distributorPn) return null;
  return out;
}

export function formatDistributorInfo(info) {
  if (!info) return '';
  const bits = [];
  if (info.mfrPn) bits.push(`MFR: ${info.mfrPn}`);
  if (info.distributorPn) bits.push(`${info.distributor || 'Dist'}: ${info.distributorPn}`);
  if (info.quantity) bits.push(`Qty: ${info.quantity}`);
  if (info.lotCode) bits.push(`Lot: ${info.lotCode}`);
  if (info.dateCode) bits.push(`Date: ${info.dateCode}`);
  return bits.join(' • ');
}

export function distributorInfoToPartNumber(info) {
  if (!info) return null;
  return info.mfrPn || info.distributorPn || null;
}
