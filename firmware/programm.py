"""Macht aus den Messprogrammen in live/ das Programm für den Prozessor im Gerät. Die Dateien in live/ bleiben die einzige Quelle.

MicroPython kennt nicht jede Schreibweise von Python. Hier wird nur umgeschrieben, nie an einer Messregel geändert:
  [*a, b], {**a, 'b': 1}     werden zu Aufrufen aus python/hilfe.py
  {…} und dict(…)            merken sich die Reihenfolge, in MicroPython sonst nicht immer
  sorted(…)                  lässt Gleiches in der alten Reihenfolge, in MicroPython sonst nicht
  f'…'                       wird zusammengesetzt
  math.hypot                 fehlt dort
Was an Bibliotheken fehlt, liegt klein in python/. Geprüft in test_programm.py: gleiche Befehle, gleiches Ergebnis wie am PC.
"""
import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent/'live'
MODULES = 'arten auswertung bauteile beine display echt englisch farbringe geraet kennwerte logik messplatz qr quelle schaltzeichen stand versuche'.split()


def call(name, *args):
    return ast.Call(ast.Name(name, ast.Load()), list(args), [])


class Rewrite(ast.NodeTransformer):
    def parts(self, node, kind):
        """Aufzählung mit Sternen: Stücke aneinanderhängen"""
        self.generic_visit(node)
        if not isinstance(getattr(node, 'ctx', ast.Load()), ast.Load) or not any(isinstance(x, ast.Starred) for x in node.elts):
            return node
        pieces, plain = [], []
        for x in node.elts:
            if isinstance(x, ast.Starred):
                if plain:
                    pieces.append(ast.List(plain, ast.Load()))
                    plain = []
                pieces.append(x.value)
            else:
                plain.append(x)
        return call(kind, *pieces, *([ast.List(plain, ast.Load())] if plain else []))

    def visit_List(self, node):
        return self.parts(node, '_liste')

    def visit_Tuple(self, node):
        return self.parts(node, '_tupel')

    def visit_Set(self, node):
        return self.parts(node, '_menge')

    def visit_Dict(self, node):
        self.generic_visit(node)
        pieces, plain = [], []
        for k, v in zip(node.keys, node.values):
            if k is None:
                if plain:
                    pieces.append(ast.List(plain, ast.Load()))
                    plain = []
                pieces.append(v)
            else:
                plain.append(ast.Tuple([k, v], ast.Load()))
        return call('_buch', *pieces, *([ast.List(plain, ast.Load())] if plain else []))

    def visit_DictComp(self, node):
        self.generic_visit(node)
        return call('_buch', ast.ListComp(ast.Tuple([node.key, node.value], ast.Load()), node.generators))

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id in ('dict', 'sorted'):
            node.func.id = {'dict': '_dict', 'sorted': '_sortiert'}[node.func.id]
        if isinstance(node.func, ast.Attribute) and node.func.attr == 'hypot':
            node.func = ast.Name('_weite', ast.Load())
        return node

    def visit_JoinedStr(self, node):
        def text(v):
            if isinstance(v, ast.Constant):
                return v
            spec = self.visit_JoinedStr(v.format_spec) if v.format_spec else ast.Constant('')
            value = self.visit(v.value)
            return call('_form', call('repr', value) if v.conversion == 114 else value, spec)
        return call('_text', *map(text, node.values))

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        if ast.get_docstring(node) and len(node.body) > 1:
            node.body = node.body[1:]
        return node


def convert(source):
    tree = ast.parse(source)
    if ast.get_docstring(tree):
        tree.body = tree.body[1:]
    tree = ast.fix_missing_locations(Rewrite().visit(tree))
    return 'from hilfe import _buch, _dict, _form, _liste, _menge, _sortiert, _text, _tupel, _weite\n'+ast.unparse(tree)+'\n'


def files():
    """Alles, was auf das Gerät kommt: Name -> Text"""
    read = lambda p: p.read_text(encoding='utf-8').replace('\r\n', '\n')
    out = {f'{n}.py': convert(read(LIVE/f'{n}.py')) for n in MODULES}
    out.update({p.name: read(p) for p in sorted((HERE/'python').glob('*.py'))})
    out['englisch.json'] = json.dumps(json.loads(read(LIVE/'englisch.json')), ensure_ascii=False, separators=(',', ':'))
    return out


if __name__ == '__main__':
    for name, text in files().items():
        print(f'{name:20}{len(text.encode()):8}')
