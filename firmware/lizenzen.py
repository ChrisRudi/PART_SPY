"""Welche fremden Teile stecken in der Firmware? Aus der Karte des Linkers, nicht aus dem Gedächtnis.

python lizenzen.py ORDNER...     schreibt docs/lizenzen.txt, ORDNER wie bei veroeffentlichen.py (das ruft es selbst auf)
Kommt eine Bibliothek dazu, die hier fehlt, bricht es ab: Dann zuerst ihre Lizenz nachsehen und unten eintragen.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXTS, OUT = HERE.parent/'LICENSES', HERE.parent/'docs/lizenzen.txt'
IDF = 'https://github.com/espressif/esp-idf'
# Name, Version, Lizenz, Herkunft, Archive des Linkers
PARTS = [
    ('Arduino core for the ESP32, with WiFi, Network, DNSServer, ESPmDNS, Preferences, SPI, Wire', '4.0.0', 'LGPL-2.1-or-later, some files Apache-2.0 or MIT', 'https://github.com/espressif/arduino-esp32', 'core AsyncUDP DNSServer ESPmDNS Network Preferences SPI WiFi Wire'),
    ('ESP-IDF, Copyright 2015-2026 Espressif Systems', '6.1.1', 'Apache-2.0', IDF,
     'app_update bootloader_support bt cxx efuse esp_* espcoredump heap log nvs_flash nvs_sec_provider protocomm pthread soc spi_flash vfs xtensa hal'),
    ('Espressif radio libraries (Wi-Fi, Bluetooth, PHY), available as binaries only', 'as in ESP-IDF 6.1.1', 'Apache-2.0', 'https://github.com/espressif/esp32-wifi-lib, esp-phy-lib, esp32c3-bt-lib, esp-coex-lib',
     'btdm_app btbb coexist core_radio espnow mesh net80211 phy pp smartconfig wapi'),
    ('ESP32 camera driver', 'as in Arduino core 4.0.0', 'Apache-2.0', 'https://github.com/espressif/esp32-camera', 'espressif__esp32-camera'),
    ('esp_jpeg with TJpgDec by ChaN', '1.3.2, R0.03', 'Apache-2.0 and the TJpgDec licence: free for any use, no warranty', 'https://components.espressif.com/components/espressif/esp_jpeg', 'espressif__esp_jpeg'),
    ('Espressif mDNS, network provisioning, diagnostics, JSON generator', '1.15.1, 1.4.0, 1.3.4, 2.1.0', 'Apache-2.0', 'https://components.espressif.com', 'espressif__mdns espressif__network_provisioning espressif__esp_diagnostics espressif__json_generator'),
    ('Mbed TLS and TF-PSA-Crypto', 'as in ESP-IDF 6.1.1', 'Apache-2.0 OR GPL-2.0-or-later, used under Apache-2.0', 'https://github.com/Mbed-TLS/mbedtls', 'mbedtls mbedtls_2 mbedx509 tfpsacrypto'),
    ('FreeRTOS kernel', '10.5.1', 'MIT', 'https://github.com/FreeRTOS', 'freertos'),
    ('lwIP', 'as in ESP-IDF 6.1.1', 'BSD-3-Clause', 'https://savannah.nongnu.org/projects/lwip/', 'lwip'),
    ('wpa_supplicant', 'as in ESP-IDF 6.1.1', 'BSD-3-Clause', 'https://w1.fi/wpa_supplicant/', 'wpa_supplicant'),
    ('HTTP Parser', '2.7.0', 'MIT', 'https://github.com/nodejs/http-parser', 'http_parser'),
    ('protobuf-c', 'as in ESP-IDF 6.1.1', 'BSD-2-Clause', 'https://github.com/protobuf-c/protobuf-c', 'protobuf-c'),
    ('Xtensa HAL', 'as in ESP-IDF 6.1.1', 'MIT', IDF, 'xt_hal'),
    ('Picolibc and Newlib', 'as in esp-x32 2512', 'BSD and similar', 'https://github.com/picolibc/picolibc', 'c m'),
    ('GCC runtime libraries libgcc and libstdc++', '15.2.0', 'GPL-3.0-or-later with GCC Runtime Library Exception', 'https://gcc.gnu.org', 'gcc stdc++'),
]
OWN = [                                              # ohne eigenes Archiv
    ('MicroPython', '1.29.0', 'MIT', 'https://micropython.org', 'unmodified, built by firmware/micropython.py'),
    ('DejaVu Sans Mono', '', 'Bitstream Vera and Arev licences, changes public domain', 'https://dejavu-fonts.github.io', 'turned into a 12 x 24 pixel bitmap (firmware/partspy/schrift.h, live/schrift.json), not usable as a font file'),
]
ORDER = [('GPL-Zusatz.txt', 'PART_SPY: additional permission for the radio libraries'), ('LGPL-2.1.txt', 'GNU Lesser General Public License 2.1'), ('Apache-2.0.txt', 'Apache License 2.0'), ('BSD-MIT.txt', 'BSD and MIT licences of the single parts'), ('MicroPython.txt', 'MicroPython'),
         ('DejaVu.txt', 'DejaVu fonts'), ('GCC-Ausnahme.txt', 'GCC Runtime Library Exception'), ('C-Bibliothek.txt', 'Picolibc and Newlib')]


def linked(folder):
    """Archive, aus denen der Linker etwas geholt hat"""
    text = (Path(folder)/'partspy.ino.map').read_text(encoding='utf-8', errors='replace')
    text = text[text.index('Archive member included'):re.search(r'^(Discarded input sections|Memory Configuration)', text, re.M).start()]
    text = re.sub(r'libcore\.a\(', 'libcore_radio.a(', text)      # Funk von Espressif, nicht der Arduino-Kern core.a
    return {re.sub('^lib', '', n) for n in re.findall(r'([^/\\\s]+)\.a\(', text)}


def owner(name):
    for part in PARTS:
        if any(name == a or a.endswith('*') and name.startswith(a[:-1]) for a in part[4].split()):
            return part
    sys.exit(f'Bibliothek {name} steht noch nicht in lizenzen.py. Zuerst ihre Lizenz nachsehen. Nichts geändert.')


def text(folders):
    found = {}
    for name in sorted(set().union(*map(linked, folders))):
        found.setdefault(owner(name)[0], []).append(name)
    lines = ['PART_SPY firmware: third-party parts and licences', '', 'PART_SPY itself: GNU General Public License 3.0 with an additional permission, see below, https://github.com/ChrisRudi/PART_SPY/blob/main/LICENSE',
             'Complete source, build guide and scripts: https://github.com/ChrisRudi/PART_SPY/tree/main/firmware',
             'You may change the LGPL parts, link the firmware again and install it on the device. Nothing in the device prevents that.',
             'The list comes from the linker map of the published files.', '']
    for name, version, licence, origin, _ in PARTS:
        if name in found:
            lines += [name, f'  Version: {version}', f'  Licence: {licence}', f'  Source: {origin}', f"  Linked archives: {', '.join(found[name])}", '']
    for name, version, licence, origin, note in OWN:
        lines += [name, *([f'  Version: {version}'] if version else []), f'  Licence: {licence}', f'  Source: {origin}', f'  Note: {note}', '']
    for file, title in ORDER:
        lines += ['', '='*78, title, '='*78, '', (TEXTS/file).read_text(encoding='utf-8').strip(), '']
    return '\n'.join(lines)


def main(*folders):
    done = text(folders)
    OUT.write_text(done, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(*sys.argv[1:])
