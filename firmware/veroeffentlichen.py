"""Übersetzte Firmware auf die Seite zum Aufspielen legen (docs/, GitHub Pages).

python veroeffentlichen.py ORDNER_USB ORDNER_UART
Die Ordner sind die Ergebnisse von arduino-cli (--build-path), einmal mit USB CDC On Boot Enabled, einmal mit Disabled.
"""
import json
import re
import sys
from pathlib import Path

import lizenzen

HERE = Path(__file__).resolve().parent
SITE = HERE.parent/'docs'
PARTS = {'bootloader': ('partspy.ino.bootloader.bin', 0), 'partitionen': ('partspy.ino.partitions.bin', 0x8000),
         'start': ('boot_app0.bin', 0xE000), 'partspy': ('partspy.ino.bin', 0x10000)}
PRIVATE = re.compile(rb'[\\/](?:Users|home)[\\/]+[^\\/\x00]+', re.I)      # der Compiler schreibt gern den Benutzernamen hinein


def main(usb, uart):
    version = re.search(r'\\"version\\":\\"([\d.]+)', (HERE/'partspy/partspy.ino').read_text(encoding='utf-8'))[1]
    found = {}
    for kind, folder in (('usb', usb), ('uart', uart)):
        for name, (file, _) in PARTS.items():
            data = (Path(folder)/file).read_bytes()
            if PRIVATE.search(data):
                sys.exit(f'{kind}/{file} enthält einen persönlichen Pfad. Mit -ffile-prefix-map übersetzen. Nichts geändert.')
            if name in ('bootloader', 'partspy') and data[:1] != b'\xe9':
                sys.exit(f'{kind}/{file} ist keine Firmware. Nichts geändert.')
            found[kind, name] = data
    lizenzen.main(usb, uart)                         # bricht ab, wenn die Lizenz einer Bibliothek noch nicht geklärt ist
    for kind in ('usb', 'uart'):
        (SITE/kind).mkdir(parents=True, exist_ok=True)
        for name in PARTS:
            (SITE/kind/f'{name}.bin').write_bytes(found[kind, name])
        manifest = dict(name='PART_SPY', version=version, new_install_prompt_erase=False, new_install_improv_wait_time=0,
                        builds=[dict(chipFamily='ESP32-S3', parts=[dict(path=f'{name}.bin', offset=at) for name, (_, at) in PARTS.items()])])
        (SITE/kind/'manifest.json').write_text(json.dumps(manifest, indent=1)+'\n', encoding='utf-8', newline='\n')
    print(f'Version {version} liegt in docs/')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
