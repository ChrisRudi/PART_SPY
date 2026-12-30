# Was der Übersetzer programm.py einsetzt
from collections import OrderedDict as _dict


def _liste(*parts):
    out = []
    for p in parts:
        out.extend(p)
    return out


def _tupel(*parts):
    return tuple(_liste(*parts))


def _menge(*parts):
    return set(_liste(*parts))


def _buch(*parts):
    out = _dict()
    for p in parts:
        for k, v in p.items() if isinstance(p, dict) else p:
            out[k] = v
    return out


def _sortiert(items, key=None, reverse=False):
    """Mischen statt schnellem Sortieren: Gleiches bleibt in der alten Reihenfolge"""
    todo = [[(key(x) if key else x, x)] for x in items]
    if not todo:
        return []
    while len(todo) > 1:
        done = []
        for n in range(0, len(todo), 2):
            if n+1 == len(todo):
                done.append(todo[n])
                break
            a, b, out, i, k = todo[n], todo[n+1], [], 0, 0
            while i < len(a) and k < len(b):
                if (a[i][0] < b[k][0]) if reverse else (b[k][0] < a[i][0]):
                    out.append(b[k])
                    k += 1
                else:
                    out.append(a[i])
                    i += 1
            done.append(out+a[i:]+b[k:])
        todo = done
    return [x for _, x in todo[0]]


def _form(value, spec):
    return ('{:'+spec+'}').format(value) if spec else str(value)


def _text(*parts):
    return ''.join(parts)


def _weite(a, b):
    return (a*a+b*b)**.5
