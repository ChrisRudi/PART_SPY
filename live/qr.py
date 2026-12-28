"""QR-Code ohne Zusatzpaket: Byte-Modus, Fehlerkorrektur L, Version 1 bis 5 (höchstens 106 Zeichen)."""
SIZES = {1: (19, 7), 2: (34, 10), 3: (55, 15), 4: (80, 20), 5: (108, 26)}   # Version: Daten- und Prüfbytes

EXP, LOG = [1]*512, [0]*256
for i in range(1, 512):
    EXP[i] = EXP[i-1] << 1 ^ (0x11d if EXP[i-1] & 128 else 0)
for i in range(255):
    LOG[EXP[i]] = i


def check_bytes(data, count):
    """Reed-Solomon-Prüfbytes"""
    gen = [1]
    for i in range(count):
        gen = [a ^ b for a, b in zip(gen+[0], [0]+[EXP[LOG[g]+i] if g else 0 for g in gen])]
    rest = list(data)+[0]*count
    for i in range(len(data)):
        factor = rest[i]
        if factor:
            for j, g in enumerate(gen):
                if g:
                    rest[i+j] ^= EXP[LOG[g]+LOG[factor]]
    return rest[-count:]


def matrix(text):
    """Zeilen aus True (dunkel) und False"""
    raw = text.encode('utf-8')
    version = next((v for v, (n, _) in SIZES.items() if len(raw)+2 <= n), None)
    if not version:
        raise ValueError('Text zu lang für den QR-Code (höchstens 106 Zeichen)')
    room, checks = SIZES[version]
    bits = '0100'+f'{len(raw):08b}'+''.join(f'{b:08b}' for b in raw)+'0000'
    bits = bits[:room*8]
    bits += '0'*(-len(bits) % 8)
    data = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
    data += [(0xec, 0x11)[i % 2] for i in range(room-len(data))]
    stream = ''.join(f'{b:08b}' for b in data+check_bytes(data, checks))

    n = 17+4*version
    grid = [[None]*n for _ in range(n)]
    for r0, c0 in (0, 0), (0, n-7), (n-7, 0):                 # drei große Ecken mit hellem Rand
        for r in range(max(0, r0-1), min(n, r0+8)):
            for c in range(max(0, c0-1), min(n, c0+8)):
                far = max(abs(r-r0-3), abs(c-c0-3))
                grid[r][c] = far in (0, 1, 3)
    if version > 1:                                           # kleines Ausrichtmuster
        for r in range(n-9, n-4):
            for c in range(n-9, n-4):
                grid[r][c] = max(abs(r-n+7), abs(c-n+7)) != 1
    for i in range(8, n-8):                                   # Taktlinien
        grid[6][i] = grid[i][6] = i % 2 == 0
    first = [(8, i) for i in (0, 1, 2, 3, 4, 5, 7, 8)]+[(i, 8) for i in (7, 5, 4, 3, 2, 1, 0)]
    second = [(n-1-i, 8) for i in range(7)]+[(8, n-8+i) for i in range(8)]
    for r, c in first+second:
        grid[r][c] = False
    grid[n-8][8] = True
    places, up, col = [], True, n-1
    while col > 0:
        col -= col == 6
        places += [(r, c) for r in (range(n-1, -1, -1) if up else range(n)) for c in (col, col-1) if grid[r][c] is None]
        up, col = not up, col-2

    def masked(kind):
        rule = [lambda r, c: (r+c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r+c) % 3, lambda r, c: (r//2+c//3) % 2,
                lambda r, c: r*c % 2+r*c % 3, lambda r, c: (r*c % 2+r*c % 3) % 2, lambda r, c: ((r+c) % 2+r*c % 3) % 2][kind]
        out = [row[:] for row in grid]
        for i, (r, c) in enumerate(places):
            out[r][c] = (i < len(stream) and stream[i] == '1') ^ (rule(r, c) == 0)
        info = rest = 0b01000 | kind                          # 01 = Fehlerkorrektur L
        for _ in range(10):
            rest = rest << 1 ^ (0x537 if rest & 512 else 0)
        info = (info << 10 | rest) ^ 0x5412
        for spots in first, second:
            for i, (r, c) in enumerate(spots):
                out[r][c] = bool(info >> 14-i & 1)
        return out

    def ugly(g):                                              # Flächen und Schieflage stören Kameras
        blocks = sum(g[r][c] == g[r+1][c] == g[r][c+1] == g[r+1][c+1] for r in range(n-1) for c in range(n-1))
        return 3*blocks+abs(sum(map(sum, g))*20//(n*n)-10)*10
    return min((masked(k) for k in range(8)), key=ugly)


def svg(text):
    g = matrix(text)
    n = len(g)+8
    path = ''.join(f'M{c+4} {r+4}h1v1h-1z' for r, row in enumerate(g) for c, dark in enumerate(row) if dark)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h{n}v{n}H0z"/><path d="{path}"/></svg>'
