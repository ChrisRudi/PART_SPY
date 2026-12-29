"""Verbindet die Blätter zur Hauptplatine: schreibt elektronik/probe.kicad_sch (Hauptblatt).

Aufruf: python verbinden.py   Nach jeder Änderung an einem Blatt wiederholen.
Die Blätter hängen über gleichnamige globale Namen zusammen. Bauteilnummern müssen über alle Blätter eindeutig sein."""
import re
import uuid
from collections import Counter
from pathlib import Path

E = Path(__file__).resolve().parent / 'elektronik'
NS = uuid.UUID('5f0c4a52-6d0e-4d0b-9f0a-9a7a5b1c2d3e')
BLAETTER = [('strom', 'Strom aus USB-C'), ('wandler30', 'Spannung bis 36 V'), ('anschluss', 'Kamerakopf, Display, Licht'),
            ('sockel', 'Hebelsockel und Schutz'), ('schalter-plus', 'Plus schalten'), ('schalter-minus', 'Minus schalten'),
            ('messweg', 'Messleitungen'), ('pruefling', 'Versorgung des Prüflings'), ('messteil', 'Messteil'),
            ('hochspannung', 'Strombegrenzung bis 36 V'), ('kontakte', 'Kontakte 1 bis 4'), ('digital', 'Digitale Kontakte, Wächter'),
            ('zusatz', 'Rückkopplung, schnelle Leitungen, Selbsttest')]


def uid(name):
    return str(uuid.uuid5(NS, name))


def main():
    wurzel, felder, alle = uid('wurzel'), [], Counter()
    for i, (name, titel) in enumerate(BLAETTER):
        datei = E / f'{name}.kicad_sch'
        text = datei.read_text(encoding='utf-8')
        pfad = f'/{wurzel}/{uid(name)}'
        text = re.sub(r'\n\t\t\t\(project "probe".*?\n\t\t\t\)', '', text, flags=re.S)

        def dazu(m):
            ref, einheit = re.search(r'\(reference "([^"]+)"\)', m[0])[1], re.search(r'\(unit (\d+)\)', m[0])[1]
            if not ref.startswith('#'):
                alle[ref, einheit] += 1
            else:   # Versorgungszeichen je Blatt eigene Nummern
                ref = re.sub(r'(\D+)(\d+)', lambda n: f'{n[1]}{i+1}{int(n[2]):03d}', ref)
            return (m[1] + f'\n\t\t\t(project "probe"\n\t\t\t\t(path "{pfad}"\n\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit {einheit})\n\t\t\t\t)\n\t\t\t)' + m[2])
        text = re.sub(r'(\(instances(?:\n\t\t\t.*)+)(\n\t\t\))', dazu, text)
        if name != 'strom':   # die Versorgung meldet nur das Blatt strom an, sonst zählt KiCad jede Anmeldung als Kurzschluss
            text = re.sub(r'(\(symbol "PWR_FLAG_1_1"\s*\(pin )power_out|(\(symbol "PWR_FLAG_0_0"\s*\(pin )power_out', lambda m: (m[1] or m[2]) + 'passive', text)
        if name in ('messweg', 'digital'):   # SO ist laut Datenblatt hochohmig, solange der Baustein nicht liest
            text = re.sub(r'\(pin output line(?=(?:(?!\(pin ).)*?\(name "SO")', '(pin tri_state line', text, flags=re.S)
        datei.write_text(text, encoding='utf-8', newline='\n')
        x, y = 25.4 + 66.04 * (i % 4), 38.1 + 50.8 * (i // 4)
        schrift = '(effects (font (size 1.27 1.27)) (justify left {}))'
        felder.append(f'''\t(sheet
\t\t(at {x:.2f} {y:.2f}) (size 55.88 25.4) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))
\t\t(uuid "{uid(name)}")
\t\t(property "Sheetname" "{titel}" (at {x:.2f} {y-0.71:.2f} 0) {schrift.format('bottom')})
\t\t(property "Sheetfile" "{name}.kicad_sch" (at {x:.2f} {y+25.98:.2f} 0) {schrift.format('top')})
\t\t(instances (project "probe" (path "/{wurzel}" (page "{i+2}"))))
\t)''')
    doppelt = [k for k, n in alle.items() if n > 1]
    assert not doppelt, f'Bauteilnummern doppelt: {doppelt}'
    (E / 'probe.kicad_sch').write_text(f'''(kicad_sch
\t(version 20250114)
\t(generator "part_spy")
\t(generator_version "1.0")
\t(uuid "{wurzel}")
\t(paper "A4")
\t(title_block (title "PART_SPY Hauptplatine"))
\t(lib_symbols)
''' + '\n'.join(felder) + '\n\t(sheet_instances (path "/" (page "1")))\n)\n', encoding='utf-8', newline='\n')
    pro = E / 'probe.kicad_pro'
    if not pro.exists():
        pro.write_text('{}\n', encoding='utf-8')
    print(f'{len(BLAETTER)} Blätter, {len({r for r, _ in alle})} Bauteile verbunden')


if __name__ == '__main__':
    main()
