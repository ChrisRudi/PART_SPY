"""Baut MicroPython, die Messprogramme und die Oberfläche zu einer Bibliothek für die Firmware.

python micropython.py QUELLE ZIEL COMPILER
QUELLE    entpacktes MicroPython 1.29.0 (https://micropython.org, MIT-Lizenz)
ZIEL      Ordner für die Bibliothek, beim Übersetzen mit arduino-cli compile --library ZIEL angeben
COMPILER  xtensa-esp32s3-elf-gcc aus dem ESP32-Paket
Nach jeder Änderung in live/ oder firmware/python/ neu aufrufen. Nichts davon liegt im Projekt.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import programm
import seite

HERE = Path(__file__).resolve().parent
OWN = HERE/'micropython'
PROPERTIES = '''name=PartspyPython
version=1.29.0
author=MicroPython, PART_SPY
maintainer=PART_SPY
sentence=MicroPython mit den Messprogrammen
paragraph=
category=Other
url=https://github.com/micropython/micropython
architectures=esp32
includes=partspy_python.h
'''


def c_text(text):
    """Text als C-Zeichenkette, Zeile für Zeile"""
    show = lambda b: ''.join(chr(x) if 32 <= x < 127 and x not in b'"\\?' else f'\\{x:03o}' for x in b)
    return '\n'.join(f'"{show(line)}"' for line in text.encode().splitlines(keepends=True)) or '""'


def build(source, target, compiler):
    if target.exists():
        if not (target/'library.properties').exists() or 'PartspyPython' not in (target/'library.properties').read_text(encoding='utf-8'):
            sys.exit(f'{target} gibt es schon und ist nicht von hier. Nichts geändert.')
        shutil.rmtree(target)
    src = target/'src'
    for folder in ('py', 'extmod', 'shared/runtime', 'genhdr'):
        (src/folder).mkdir(parents=True)
    for p in (source/'py').glob('*.[ch]'):
        shutil.copyfile(p, src/'py'/p.name)
    for name in ('extmod/modplatform.h', 'extmod/modjson.c', 'shared/runtime/interrupt_char.h'):
        shutil.copyfile(source/name, src/name)
    for p in OWN.iterdir():
        shutil.copyfile(p, src/p.name)
    shutil.copyfile(source/'LICENSE', target/'LICENSE')
    (target/'library.properties').write_text(PROPERTIES, encoding='utf-8', newline='\n')
    files = programm.files()
    (src/'programm.c').write_text('#include <stddef.h>\ntypedef struct { const char *name; const char *text; size_t laenge; } datei_t;\n'
                                  + ''.join(f'static const char d{i}[] =\n{c_text(t)};\n' for i, t in enumerate(files.values()))
                                  + 'const datei_t programm_dateien[] = {\n'+''.join(f'  {{"{n}", d{i}, sizeof d{i} - 1}},\n' for i, n in enumerate(files))+'  {0},\n};\n', encoding='ascii', newline='\n')
    (src/'seite.c').write_text('#include "partspy_python.h"\n'+''.join(
        f'const unsigned char seite_{n}[] = {{{",".join(map(str, d))}}};\nconst size_t seite_{n}_laenge = sizeof seite_{n};\nconst char seite_{n}_marke[] = "{seite.mark(d)}";\n'
        for n, d in seite.files().items()), encoding='ascii', newline='\n')
    headers(source/'py', src, compiler)


def headers(tools, src, compiler):
    """Die Listen, die sonst das Makefile von MicroPython erzeugt"""
    gen, work = src/'genhdr', src.parent/'zwischen'
    work.mkdir()

    def tool(name, *args, **more):
        r = subprocess.run([sys.executable, str(tools/name), *map(str, args)], capture_output=True, text=True, encoding='utf-8', **more)
        if r.returncode:
            sys.exit(f'{name}: {r.stdout[-1500:]}{r.stderr[-3000:]}')
        return r.stdout
    (gen/'mpversion.h').write_text('#define MICROPY_GIT_TAG "v1.29.0"\n#define MICROPY_GIT_HASH ""\n#define MICROPY_BUILD_DATE ""\n', encoding='ascii')
    flags = ['-I'+str(src), '-I'+str(work)]
    for name in ('esp_timer.h', 'esp_cpu.h'):                    # für die Listen reichen leere Dateien
        (work/name).write_text('', encoding='ascii')
    sources = [p for p in sorted(src.rglob('*.c')) if p.name not in ('programm.c', 'seite.c')]
    tool('makeqstrdefs.py', 'pp', compiler, '-E', 'output', work/'qstr.i.last', 'cflags', *flags, '-DNO_QSTR', 'cxxflags', 'sources', *sources, 'dependencies', 'changed_sources', *sources)
    for mode, file in (('qstr', work/'qstrdefs.collected.h'), ('module', work/'moduledefs.collected'), ('root_pointer', work/'root_pointers.collected')):
        tool('makeqstrdefs.py', 'split', mode, work/'qstr.i.last', work/mode, '_')
        tool('makeqstrdefs.py', 'cat', mode, '_', work/mode, file)
    text = (tools/'qstrdefs.h').read_text(encoding='utf-8')+(work/'qstrdefs.collected.h').read_text(encoding='utf-8')
    text = re.sub(r'(?m)^Q\(.*\)', lambda m: f'"{m[0]}"', text)      # vor dem Präprozessor schützen
    r = subprocess.run([compiler, '-E', *flags, '-'], input=text, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit(r.stderr[-3000:])
    (work/'qstrdefs.preprocessed.h').write_text(re.sub(r'(?m)^"(Q\(.*\))"', r'\1', r.stdout), encoding='utf-8')
    for name, script, file in (('qstrdefs.generated.h', 'makeqstrdata.py', 'qstrdefs.preprocessed.h'), ('moduledefs.h', 'makemoduledefs.py', 'moduledefs.collected'), ('root_pointers.h', 'make_root_pointers.py', 'root_pointers.collected')):
        (gen/name).write_text(tool(script, work/file), encoding='utf-8', newline='\n')
    shutil.rmtree(work)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
    print('Fertig:', sys.argv[2])
