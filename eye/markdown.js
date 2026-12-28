// Winziger Markdown-zu-DOM-Renderer.
//
// Warum handgeschrieben? Wir brauchen garantierte XSS-Sicherheit. Das
// Modell kann Text ausgeben, der wie HTML aussieht. Deshalb arbeiten wir
// ausschliesslich mit textContent und createElement — nirgends innerHTML.
//
// Unterstuetzte Features: ##/###, **bold**, *italic*, `code`,
// ```code blocks```, - und * Listen, > quotes, [text](url)-Links mit
// https/http-Whitelist, automatische Absatz-Trennung.
//
// Bewusst NICHT unterstuetzt: Tabellen, verschachtelte Listen, Bilder,
// HTML-Passthrough. Reicht fuer den Report.

export function renderMarkdown(text) {
  const root = document.createDocumentFragment();
  if (!text) return root;

  const lines = text.split('\n');
  let i = 0;
  let paragraphBuf = [];
  let listBuf = null;

  const flushParagraph = () => {
    if (paragraphBuf.length === 0) return;
    const p = document.createElement('p');
    appendInline(p, paragraphBuf.join(' '));
    root.appendChild(p);
    paragraphBuf = [];
  };

  const flushList = () => {
    if (!listBuf) return;
    const ul = document.createElement('ul');
    for (const item of listBuf) {
      const li = document.createElement('li');
      appendInline(li, item);
      ul.appendChild(li);
    }
    root.appendChild(ul);
    listBuf = null;
  };

  const flushAll = () => { flushParagraph(); flushList(); };

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    // Leerzeile → Absatz/Listen-Trenner
    if (trimmed === '') {
      flushAll();
      i++;
      continue;
    }

    // Code-Block ```...```
    if (trimmed.startsWith('```')) {
      flushAll();
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // schliessendes ``` ueberspringen
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      code.textContent = codeLines.join('\n');
      pre.appendChild(code);
      root.appendChild(pre);
      continue;
    }

    // Ueberschriften
    const h = /^(#{1,3})\s+(.*)$/.exec(trimmed);
    if (h) {
      flushAll();
      const lvl = h[1].length;
      const el = document.createElement('h' + lvl);
      appendInline(el, h[2]);
      root.appendChild(el);
      i++;
      continue;
    }

    // Blockquote
    if (trimmed.startsWith('> ')) {
      flushAll();
      const q = document.createElement('blockquote');
      appendInline(q, trimmed.slice(2));
      root.appendChild(q);
      i++;
      continue;
    }

    // Liste
    const li = /^[-*]\s+(.*)$/.exec(trimmed);
    if (li) {
      flushParagraph();
      if (!listBuf) listBuf = [];
      listBuf.push(li[1]);
      i++;
      continue;
    }

    // Nummerierte Liste — behandeln wir wie eine ungeordnete, reicht fuer
    // den Report.
    const numLi = /^\d+\.\s+(.*)$/.exec(trimmed);
    if (numLi) {
      flushParagraph();
      if (!listBuf) listBuf = [];
      listBuf.push(numLi[1]);
      i++;
      continue;
    }

    // normaler Absatz
    flushList();
    paragraphBuf.push(trimmed);
    i++;
  }

  flushAll();
  return root;
}

function appendInline(parent, text) {
  // Inline-Format: **bold**, *italic*, `code`, [link](url).
  // Naiver Tokenizer — bewusst simpel, Reihenfolge strikt links-nach-
  // rechts, keine verschachtelten Kombinationen. Der Report ist
  // einfach genug strukturiert.
  const re = /(\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  let lastIndex = 0;
  let match;
  while ((match = re.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parent.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
    }
    const token = match[0];
    if (token.startsWith('**')) {
      const strong = document.createElement('strong');
      strong.textContent = token.slice(2, -2);
      parent.appendChild(strong);
    } else if (token.startsWith('`')) {
      const code = document.createElement('code');
      code.textContent = token.slice(1, -1);
      parent.appendChild(code);
    } else if (token.startsWith('[')) {
      const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
      if (m && isSafeUrl(m[2])) {
        const a = document.createElement('a');
        a.href = m[2];
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.textContent = m[1];
        parent.appendChild(a);
      } else if (m) {
        parent.appendChild(document.createTextNode(m[1]));
      } else {
        parent.appendChild(document.createTextNode(token));
      }
    } else if (token.startsWith('*')) {
      const em = document.createElement('em');
      em.textContent = token.slice(1, -1);
      parent.appendChild(em);
    }
    lastIndex = match.index + token.length;
  }
  if (lastIndex < text.length) {
    parent.appendChild(document.createTextNode(text.slice(lastIndex)));
  }
}

function isSafeUrl(url) {
  return /^https?:\/\//i.test(url);
}
