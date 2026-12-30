"""Textsuche mit Rückverfolgung. Die eingebaute kennt kein (?<=…), \b, {1,3} und keine Umlaute in […]"""


def _word(c):
    return c == '_' or c.isdigit() or c.isalpha() or ord(c) > 127 and c not in '\xa0·×÷−–—…„“”‚‘’«»°→←↔↑↓≈±≥≤≠•✓✗|§©®¿¡●↗'


CLASSES = {'d': lambda c: '0' <= c <= '9', 'w': _word, 's': lambda c: c in ' \t\n\r\xa0'}


def _not(test):
    return lambda c: not test(c)


def _class(c):
    return CLASSES[c] if c in CLASSES else _not(CLASSES[c.lower()]) if c.lower() in CLASSES else None


class _Parser:
    def __init__(self, text):
        self.text, self.at, self.groups = text, 0, 0

    def more(self):
        return self.at < len(self.text)

    def eat(self, what):
        if self.text[self.at:self.at+len(what)] == what:
            self.at += len(what)
            return True
        return False

    def choice(self):
        ways = [self.row()]
        while self.eat('|'):
            ways.append(self.row())
        return ways[0] if len(ways) == 1 else ('oder', ways)

    def row(self):
        out = []
        while self.more() and self.text[self.at] not in '|)':
            one, low, high = self.one(), 1, 1
            if self.eat('*'):
                low, high = 0, 9999
            elif self.eat('+'):
                low, high = 1, 9999
            elif self.eat('?'):
                low, high = 0, 1
            elif self.eat('{'):
                end = self.text.find('}', self.at)
                a, _, b = self.text[self.at:end].partition(',')
                low, high = int(a), int(b) if b else 9999 if _ else int(a)
                self.at = end+1
            lazy = (low, high) != (1, 1) and self.eat('?')
            out.append(one if low == high == 1 else ('mal', one, low, high, lazy))
        return ('folge', out)

    def one(self):
        if self.eat('('):
            for mark, kind in (('?<=', 'davor'), ('?<!', 'nicht davor'), ('?=', 'danach'), ('?!', 'nicht danach'), ('?:', None)):
                if self.eat(mark):
                    inner = self.choice()
                    self.at += 1
                    return (kind, inner) if kind else inner
            self.groups += 1
            number = self.groups
            inner = self.choice()
            self.at += 1
            return ('gruppe', number, inner)
        c = self.text[self.at]
        self.at += 1
        if c == '[':
            return ('zeichen', self.set())
        if c == '.':
            return ('zeichen', lambda x: x != '\n')
        if c in '^$':
            return (c,)
        if c == '\\':
            c = self.text[self.at]
            self.at += 1
            if c == 'b':
                return ('grenze',)
            test = _class(c)
            if test:
                return ('zeichen', test)
        return ('zeichen', lambda x: x == c)

    def set(self):
        turn, tests = self.eat('^'), []
        while not (self.text[self.at] == ']' and tests):
            c = self.text[self.at]
            self.at += 1
            if c == '\\':
                c = self.text[self.at]
                self.at += 1
                test = _class(c)
                if test:
                    tests.append(test)
                    continue
            if self.text[self.at] == '-' and self.text[self.at+1] != ']':
                end = self.text[self.at+1]
                self.at += 2
                tests.append(lambda x, a=c, b=end: a <= x <= b)
            else:
                tests.append(lambda x, a=c: x == a)
        self.at += 1
        return lambda x: any(t(x) for t in tests) != turn


def _run(node, text, at, groups, then):
    """Passt node ab at? then(Stelle, Gruppen) prüft den Rest. Gibt das Ende oder None zurück"""
    kind = node[0]
    if kind == 'zeichen':
        return then(at+1, groups) if at < len(text) and node[1](text[at]) else None
    if kind == 'folge':
        items = node[1]

        def step(i, p, g):
            return then(p, g) if i == len(items) else _run(items[i], text, p, g, lambda q, h: step(i+1, q, h))
        return step(0, at, groups)
    if kind == 'oder':
        for way in node[1]:
            r = _run(way, text, at, groups, then)
            if r is not None:
                return r
        return None
    if kind == 'mal':
        _, one, low, high, lazy = node
        if one[0] == 'zeichen':                      # der häufige Fall, ohne tiefe Verschachtelung
            most, test = 0, one[1]
            while most < high and at+most < len(text) and test(text[at+most]):
                most += 1
            for n in range(low, most+1) if lazy else range(most, low-1, -1):
                r = then(at+n, groups)
                if r is not None:
                    return r
            return None

        def again(n, p, g):
            if lazy and n >= low:
                r = then(p, g)
                if r is not None:
                    return r
            if n < high:
                r = _run(one, text, p, g, lambda q, h: None if q == p else again(n+1, q, h))
                if r is not None:
                    return r
            return then(p, g) if n >= low and not lazy else None
        return again(0, at, groups)
    if kind == 'gruppe':
        def close(q, g):
            h = dict(g)
            h[node[1]] = (at, q)
            return then(q, h)
        return _run(node[2], text, at, groups, close)
    if kind == '^':
        return then(at, groups) if at == 0 else None
    if kind == '$':
        return then(at, groups) if at == len(text) else None
    if kind == 'grenze':
        before, after = at > 0 and _word(text[at-1]), at < len(text) and _word(text[at])
        return then(at, groups) if before != after else None
    if kind in ('danach', 'nicht danach'):
        found = _run(node[1], text, at, groups, lambda q, g: q) is not None
    else:
        found = any(_run(node[1], text, p, groups, lambda q, g: q if q == at else None) is not None for p in range(at, -1, -1))
    return then(at, groups) if found != kind.startswith('nicht') else None


class Match:
    def __init__(self, text, start, end, groups, count):
        self.text, self.a, self.b, self.g, self.count = text, start, end, groups, count

    def start(self):
        return self.a

    def end(self):
        return self.b

    def group(self, n=0):
        a, b = (self.a, self.b) if n == 0 else self.g.get(n, (0, -1))
        return self.text[a:b] if b >= 0 else None

    def groups(self):
        return tuple(self.group(n+1) for n in range(self.count))

    def __getitem__(self, n):
        return self.group(n)


class Pattern:
    def __init__(self, text):
        p = _Parser(text)
        self.tree = p.choice()
        self.count = p.groups

    def _at(self, text, at, whole=False):
        kept = []

        def done(q, g):
            if whole and q != len(text):
                return None
            kept.append(g)
            return q
        end = _run(self.tree, text, at, {}, done)
        return None if end is None else Match(text, at, end, kept[-1], self.count)

    def match(self, text):
        return self._at(text, 0)

    def fullmatch(self, text):
        return self._at(text, 0, True)

    def finditer(self, text):
        at = 0
        while at <= len(text):
            m = self._at(text, at)
            if m is None:
                at += 1
                continue
            yield m
            at = m.b if m.b > m.a else m.b+1

    def search(self, text):
        for m in self.finditer(text):
            return m
        return None

    def findall(self, text):
        return [m.group(0) if not self.count else m.group(1) if self.count == 1 else m.groups() for m in self.finditer(text)]

    def sub(self, new, text):
        out, last = [], 0
        for m in self.finditer(text):
            out.append(text[last:m.a])
            out.append(new if isinstance(new, str) else new(m))
            last = m.b
        return ''.join(out)+text[last:]


_known = {}


def compile(text):
    if text not in _known:
        _known[text] = Pattern(text)
    return _known[text]


def match(p, text): return compile(p).match(text)
def fullmatch(p, text): return compile(p).fullmatch(text)
def search(p, text): return compile(p).search(text)
def findall(p, text): return compile(p).findall(text)
def sub(p, new, text): return compile(p).sub(new, text)
