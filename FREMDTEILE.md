# Fremde Teile und ihre Lizenzen

PART_SPY selbst steht unter der [GPL-3.0](LICENSE), auch Platine und Gehäuse, mit einem [Zusatz](LICENSES/GPL-Zusatz.txt). Diese Teile stammen von anderen:

| Teil | Wo | Lizenz | Geändert? |
|---|---|---|---|
| Bibliotheken in der fertigen Firmware: Arduino-Kern für den ESP32, ESP-IDF, FreeRTOS, lwIP und weitere | `docs/usb`, `docs/uart` | [vollständige Liste mit allen Lizenztexten](docs/lizenzen.txt) | nein |
| [MicroPython 1.29.0](https://micropython.org) | in der fertigen Firmware | [MIT](LICENSES/MicroPython.txt) | nein |
| [DejaVu Sans Mono](https://dejavu-fonts.github.io) | `firmware/partspy/schrift.h`, `live/schrift.json` | [Bitstream Vera, Arev](LICENSES/DejaVu.txt) | in ein Pixelbild umgerechnet |
| [KiCad-Symbole](https://gitlab.com/kicad/libraries/kicad-symbols) | `eye/assets/kicad` | CC BY-SA 4.0, [Herkunft](eye/assets/kicad/ATTRIBUTION.txt) | nein |
| [KiCad-3D-Modelle](https://gitlab.com/kicad/libraries/kicad-packages3D) der Bauteile | auf den Platinen in `docs/zusammenbau` | [CC BY-SA 4.0 mit Ausnahme für eigene Entwürfe](https://www.kicad.org/libraries/license/) | ins Netzformat umgerechnet |

Nur aus dem Internet geladen, nicht im Projekt gespeichert:

| Teil | Wofür | Lizenz |
|---|---|---|
| [ESP Web Tools 10.5.2](https://github.com/esphome/esp-web-tools) | Firmware im Browser aufspielen | Apache-2.0 |
| [Pyodide 0.29.0](https://github.com/pyodide/pyodide) | Demo im Browser | MPL-2.0 |
| [three.js 0.167.1](https://github.com/mrdoob/three.js) | Zusammenbau in 3D | MIT |

## Firmware

- **Die Liste ist nicht von Hand geschrieben.** [`firmware/lizenzen.py`](firmware/lizenzen.py) liest bei jeder Veröffentlichung, welche Bibliotheken der Linker verwendet hat. Fehlt zu einer die Lizenz, wird nichts veröffentlicht.
- **Eigene Fassung bauen (LGPL-2.1, Abschnitt 6):** Wer den Arduino-Kern oder eine andere Bibliothek ändert, kann die Firmware damit [neu übersetzen und aufspielen](firmware/README.md#aufspielen). Alles Nötige liegt offen, das Gerät sperrt nichts.
- **Die Funk-Bibliotheken von Espressif gibt es nur übersetzt,** ohne Quelltext. Sie stehen unter Apache-2.0. Der [Zusatz](LICENSES/GPL-Zusatz.txt) erlaubt ausdrücklich, PART_SPY zusammen mit ihnen weiterzugeben.

## Vorbilder

[component-tester-esp32](https://github.com/szmidtpiotr/component-tester-esp32) und [vi-tester](https://github.com/Vectaro/vi-tester) haben das Projekt angeregt, beide stehen unter MIT. Am 30.12.2026 Zeile für Zeile verglichen: gleich sind nur einzelne übliche Zeilen wie der Kopf einer HTML-Seite. Von [TheMakersWorkbench.com](https://themakersworkbench.com) stammt die Idee, die Werkzeuge in Reitern anzuordnen. Mit dem Code dieser Seite wurde nicht verglichen.
