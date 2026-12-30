def permutations(items, count=None):
    items = list(items)
    count = len(items) if count is None else count
    if not count:
        yield ()
        return
    for i, x in enumerate(items):
        for rest in permutations(items[:i]+items[i+1:], count-1):
            yield (x,)+rest


def product(*pools, repeat=1):
    out = [()]
    for pool in [list(p) for p in pools]*repeat:
        out = [x+(y,) for x in out for y in pool]
    return iter(out)
