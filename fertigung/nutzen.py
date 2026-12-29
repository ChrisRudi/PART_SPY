"""Baut aus den vier Platinen eine einzige bestellbare Tafel und daraus Gerber, Stückliste und Bestückungsplan.

Aufruf: python nutzen.py   (nach jeder Änderung an einer Platine)
Hauptplatine und Fugen kommen aus probe.kicad_pcb, die anderen Platinen werden an ihren Platz geschoben.
Teile der Kopfplatine heißen hier KU1, KC1 ..., die der zwei Seitenlichter S1D1 bis S2D2."""
import csv
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from collections import defaultdict
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent
KICAD = Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/11.0/bin/kicad-cli.exe'
LIEFERUNG = HIER/'bestellung'
# Bestellnummern bei JLCPCB/LCSC, geprüft am 29.12.2026: (Wert, Teil des Footprints) -> (Nummer, Hersteller-Nummer)
TEILE = {
    ('0.1u', 'C_0603'): ('C14663', 'CC0603KRX7R9BB104'), ('1u', 'C_0603'): ('C15849', 'CL10A105KB8NNNC'), ('10n', 'C_0603'): ('C57112', '0603B103K500NT'),
    ('220n', 'C_0603'): ('C21120', 'CL10B224KA8NNNC'), ('680p', 'C_0603'): ('C1630', '0603B681K500NT'), ('4.7u', 'C_0603'): ('C19666', 'CL10A475KO8NNNC'),
    ('4.7u', 'C_0805'): ('C1779', 'CL21A475KAQNNNE'), ('10u', 'C_0805'): ('C15850', 'CL21A106KAYNNNE'), ('4.7u', 'C_1210'): ('C778722', 'UMK325B7475KM-P'),
    ('22u', 'CP_EIA-3528'): ('C7198', 'TAJB226K010RNJ'), ('10u', 'L_Changjiang'): ('C167937', 'FNR5020S100MT'),
    ('0.1', 'R_1206'): ('C25334', '1206W4F100LT5E'), ('33', 'R_0603'): ('C23140', '0603WAF330JT5E'), ('100', 'R_0603'): ('C22775', '0603WAF1000T5E'),
    ('200', 'R_0603'): ('C8218', '0603WAF2000T5E'), ('510', 'R_0603'): ('C23193', '0603WAF5100T5E'), ('1k', 'R_0603'): ('C21190', '0603WAF1001T5E'),
    ('2.2k', 'R_0603'): ('C4190', '0603WAF2201T5E'), ('3.3k', 'R_0603'): ('C22978', '0603WAF3301T5E'), ('3.9k', 'R_0603'): ('C23018', '0603WAF3901T5E'),
    ('5.1k', 'R_0603'): ('C23186', '0603WAF5101T5E'), ('8.2k', 'R_0603'): ('C25981', '0603WAF8201T5E'), ('10k', 'R_0603'): ('C25804', '0603WAF1002T5E'),
    ('15k', 'R_0603'): ('C22809', '0603WAF1502T5E'), ('47k', 'R_0603'): ('C25819', '0603WAF4702T5E'), ('66.5k', 'R_0603'): ('C321977', 'RS-03K6652FT'),
    ('100k', 'R_0603'): ('C25803', '0603WAF1003T5E'), ('210k', 'R_0603'): ('C168290', 'WR06X2103FTL'), ('232k', 'R_0603'): ('C321799', 'RS-03K2323FT'),
    ('10k', 'R_Array_Convex_4x0603'): ('C29718', '4D03WGJ0103T5E'), ('BAT54S', ''): ('C7420333', 'BAT54S'), ('AO3400A', ''): ('C20917', 'AO3400A'), ('AO3401A', ''): ('C15127', 'AO3401A'),
    ('AO3422', ''): ('C37130', 'AO3422'), ('B5819W', ''): ('C8598', 'B5819W SL'), ('74HC4067PW', ''): ('C179326', '74HC4067PW,118'), ('74HC595PW', ''): ('C5948', '74HC595PW,118'),
    ('74HCT245PW', ''): ('C5980', '74HCT245PW,118'), ('TLV9062IDR', ''): ('C398355', 'TLV9062IDR'), ('TPS2553DBV', ''): ('C55266', 'TPS2553DBVR'),
    ('MCP23S17-E/SS', ''): ('C128577', 'MCP23S17T-E/SS'), ('MCP4822-E/SN', ''): ('C16040', 'MCP4822-E/SN'), ('TPS61170', ''): ('C15163', 'TPS61170DRVR'),
    ('ADS131M02IPWR', ''): ('C2922448', 'ADS131M02IPWR'), ('INA219AIDR', ''): ('C138706', 'INA219AIDR'), ('AMS1117-3.3', ''): ('C6186', 'AMS1117-3.3'),
    ('USBLC6-2SC6', ''): ('C2827654', 'USBLC6-2SC6'), ('ME6211C28M5G-N', ''): ('C53099', 'ME6211C28M5G-N'), ('ME6211C15M5G-N', ''): ('C53100', 'ME6211C15M5G-N'),
    ('ESP32-S3-WROOM-1-N16R8', ''): ('C2913202', 'ESP32-S3-WROOM-1-N16R8'), ('SKC6812RGBW-WS', ''): ('C5378724', 'SKC6812RGBW-WS'),
    ('*', 'SW_Push_1P1T_XKB'): ('C318884', 'TS-1187A-B-A-B'), ('*', 'Molex_200528-0040'): ('C563728', '2005280040'), ('*', 'USB_C_Receptacle_HRO'): ('C165948', 'TYPE-C-31-M-12'),
    ('*', 'Hirose_FH12-24S'): ('C262669', 'AFC01-S24FCA-00'), ('*', 'Hirose_FH12-30S'): ('C262671', 'AFC01-S30FCA-00'),
    # kleine Bauformen der Hauptplatine
    ('0.1u', 'C_0402'): ('C307331', 'CL05B104KB54PNC'), ('10n', 'C_0402'): ('C15195', 'CL05B103KB5NNNC'), ('1n', 'C_0402'): ('C1523', '0402B102K500NT'),
    ('1u', 'C_0402'): ('C52923', 'CL05A105KA5NQNC'), ('220p', 'C_0402'): ('C1530', '0402B221K500NT'), ('FUSB302BMPX', ''): ('C132291', 'FUSB302BMPX'),
    ('0.1u', 'C_0805'): ('C28233', 'CL21B104KCFNNNE'), ('1k', 'R_1206'): ('C4410', '1206W4F1001T5E'), ('10k', 'R_Array_Convex_4x0402'): ('C25725', '4D02WGJ0103TCE'), ('470', 'R_Array_Convex_4x0603'): ('C25510', '4D03WGJ0471T5E'),
    **{(w, 'R_0402'): (n, f'0402WGF{k}TCE') for w, n, k in (('10', 'C25077', '100J'), ('22', 'C25092', '220J'), ('33', 'C25105', '330J'), ('100', 'C25076', '1000'), ('470', 'C25117', '4700'), ('1k', 'C11702', '1001'),
        ('2.2k', 'C25879', '2201'), ('3.3k', 'C25890', '3301'), ('3.9k', 'C51721', '3901'), ('4.7k', 'C25900', '4701'), ('5.1k', 'C25905', '5101'), ('8.2k', 'C25924', '8201'), ('10k', 'C25744', '1002'), ('2k', 'C4109', '2001'), 
        ('33k', 'C25779', '3302'), ('56k', 'C25796', '5602'), ('68k', 'C36871', '6802'), ('100k', 'C25741', '1003'), ('120k', 'C25750', '1203'), ('20k', 'C25765', '2002'), ('200k', 'C25764', '2003'), ('1M', 'C26083', '1004'))},
    ('2N7002DW', ''): ('C83571', '2N7002DW-7-F'), ('BAT54SDW', ''): ('C77323', 'BAT54SDW'), ('BCP53', ''): ('C148109', 'BCP53-16'), ('MMBT5401', ''): ('C8326', 'MMBT5401'), ('MMBT5551', ''): ('C2145', 'MMBT5551'),
    ('1N4148W', ''): ('C81598', '1N4148W'), ('INA168', ''): ('C134294', 'INA168NA/3K'), ('TPS3823-33DBV', ''): ('C7719', 'TPS3823-33DBVR'), ('SN74LV4T125PW', ''): ('C90755', 'SN74LV4T125PWR'),
    ('CD74HC4066PW', ''): ('C111285', 'CD74HC4066PWR'), ('MCP9700AT-E/TT', ''): ('C127949', 'MCP9700AT-E/TT'), ('SMAJ5.0A', ''): ('C2925443', 'SMAJ5.0A'), ('SMAJ40A', ''): ('C22378367', 'SMAJ40A')}
SELBST = {'J3', 'J8', 'J15', 'J16', 'J17', 'SW1'}      # Buchsenleisten, Drähte zur Taste und zum Summer, werden selbst eingelötet
# JLCPCB zählt Drehung und Mittelpunkt bei diesen Gehäusen anders als KiCad, an der Vorschau dort abgelesen (30.12.2026).
# Anfang des Footprints -> Grad dazu, Verschiebung in mm im Footprint
KORREKTUR = {
    'TSSOP-': (270, 0, 0), 'SSOP-': (270, 0, 0), 'SOIC-': (270, 0, 0), 'WQFN-': (270, 0, 0),
    'SOT-223': (180, 0, 0), 'SOT-23': (180, 0, 0), 'SOT-363': (180, 0, 0), 'LED_SK6812': (180, 0, 0), 'CP_EIA-3528': (180, 0, 0),
    'R_Array_Convex': (90, 0, 0), 'ESP32-S3-WROOM-1': (0, 0, 3.62), 'USB_C_Receptacle_HRO': (0, 0, -1.46), 'Molex_200528': (0, 0, .515)}
# Name, Datei, Verschiebung in mm, Umriss übernehmen?
PLATINEN = [('K', 'kamerakopf/elektronik/kamerakopf.kicad_pcb', 94, 0)]+[(f'S{i+1}', f'seitenlicht/elektronik/seitenlicht{r}.kicad_pcb', 142+10*i, 64.8) for i, r in enumerate(('', '_rechts'))]+[('A', 'koepfe/smd/elektronik/smd.kicad_pcb', 0, 56)]
# Der Sockelhebel braucht am SMD-Adapter eine Kerbe, die im Umriss der Tafel fehlt
KERBE = '(xy 60.025 145) (xy 65.5 145) (xy 65.5 151.6) (xy 60.025 151.6) '


def kicad(*arg):
    einst = Path(os.environ['LOCALAPPDATA'])/'kicad11-mcp/settings'
    r = subprocess.run([str(KICAD), 'pcb', *map(str, arg)], capture_output=True, text=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL,
                       env={**os.environ, **({'KICAD_CONFIG_HOME': str(einst)} if einst.exists() else {})})
    if r.returncode:
        raise SystemExit(f'KiCad {arg[0]}: {(r.stderr or r.stdout)[-400:]}')


def eintraege(text):
    kopf, *rest = text.rstrip().removesuffix(')').rstrip().split('\n\t(')
    return kopf, ['\n\t('+r for r in rest]


def leer(e):
    """Flächen ohne Füllung, KiCad füllt neu."""
    return e.split('\n\t\t(filled_polygon', 1)[0].rstrip()+'\n\t)' if e.startswith('\n\t(zone') and '(filled_polygon' in e else e


def verschoben(e, dx, dy, name):
    schieb = lambda m: f'({m[1]} {float(m[2])+dx:.6g} {float(m[3])+dy:.6g}'
    art = re.match(r'\s*\((\w+)', e)[1]
    if art == 'footprint':
        e = re.sub(r'\((translate) (\S+) ([^)\s]+)', schieb, e, count=1)      # alles andere darin zählt vom Bauteil aus
        e = re.sub(r'(\(property "Reference" ")', r'\g<1>'+name, e, count=1)
        e = re.sub(r'\n\t\t\((?:path|sheetname|sheetfile) "[^"]*"\)', '', e)
    else:
        e = re.sub(r'\((start|end|mid|center|at|xy) (\S+) ([^)\s]+)', schieb, e)
    e = re.sub(r'\(net "([^"]+)"\)', lambda m: f'(net "{name}/{m[1].lstrip("/")}")', e)
    return re.sub(r'\(uuid "([^"]+)"\)', lambda m: f'(uuid "{uuid.uuid5(uuid.NAMESPACE_OID, name+m[1])}")', e)


def tafel(tmp):
    kopf, haupt = eintraege((WURZEL/'probe/elektronik/probe.kicad_pcb').read_text(encoding='utf-8'))
    aus = [leer(e) for e in haupt]
    i = next(i for i, e in enumerate(aus) if e.startswith('\n\t(gr_poly') and '(xy 60.025 159.975)' in e)
    # Kerbe zwischen den beiden linken Ecken des Adapters einsetzen
    neu = re.sub(r'(\(xy 60\.025 116\.025\)\s+)(\(xy 60\.025 159\.975\))', r'\g<1>'+KERBE+r'\2', aus[i])
    if neu == aus[i]:
        raise SystemExit('Der Umriss der Tafel hat sich geändert: Kerbe des Adapters prüfen')
    aus[i] = neu
    ende = [e for e in aus if e.startswith('\n\t(embedded_fonts')]
    aus = [e for e in aus if not e.startswith('\n\t(embedded_fonts')]
    for name, datei, dx, dy in PLATINEN:
        kopie = tmp/f'{name}.kicad_pcb'
        shutil.copyfile(WURZEL/datei, kopie)
        if '\n\t(' not in kopie.read_text(encoding='utf-8'):
            kicad('upgrade', '--force', kopie)
        for e in eintraege(kopie.read_text(encoding='utf-8'))[1]:
            art = re.match(r'\s*\((\w+)', e)[1]
            if art not in ('footprint', 'segment', 'arc', 'via', 'zone') and not art.startswith('gr_'):
                continue
            if '"Edge.Cuts"' in e and art.startswith('gr_'):
                aussen = name != 'K' or art == 'gr_circle' and re.search(r'\(end 126 93\)', e)
                if aussen:
                    continue               # steht schon im Umriss der Tafel
            aus.append(verschoben(leer(e), dx, dy, name))
    ziel = HIER/'nutzen.kicad_pcb'
    ziel.write_text(kopf+''.join(aus+ende)+'\n)\n', encoding='utf-8', newline='\n')
    shutil.copyfile(WURZEL/'probe/elektronik/probe.kicad_pro', ziel.with_suffix('.kicad_pro'))
    return ziel


def nummer(wert, fp):
    return next((v for (w, f), v in TEILE.items() if w in (wert, '*') and f in fp), None)


def fuer_jlcpcb(fp, x, y, grad):
    """Lage aus KiCad (y nach oben) so, wie JLCPCB sie erwartet."""
    dreh, u, v = next((k for anfang, k in KORREKTUR.items() if fp.startswith(anfang)), (0, 0, 0)); a = math.radians(grad)
    return x+u*math.cos(a)+v*math.sin(a), y+u*math.sin(a)-v*math.cos(a), (grad+dreh)%360


def listen(ziel, tmp):
    text = ziel.read_text(encoding='utf-8')
    teile = {}
    for e in eintraege(text)[1]:
        if e.startswith('\n\t(footprint'):
            p = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', e)); fp = re.search(r'\(footprint "([^"]*)"', e)[1].split(':')[-1]
            if 'exclude_from_bom' not in e and p['Reference'] not in SELBST:
                teile[p['Reference']] = p.get('Value', ''), fp
    gruppen, ohne = defaultdict(list), []
    for ref, (wert, fp) in teile.items():
        n = nummer(wert, fp)
        (gruppen[(n, fp)].append((ref, wert)) if n and n[0] != '?' else ohne.append((ref, wert, fp)))
    if ohne:
        raise SystemExit(f'Ohne Bestellnummer: {ohne}')
    zahl = lambda r: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', r)]
    with open(LIEFERUNG/'part_spy-stueckliste.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'])
        for ((lcsc, mpn), fp), r in sorted(gruppen.items(), key=lambda g: g[0][0]):
            w.writerow([mpn, ','.join(sorted((a for a, _ in r), key=zahl)), fp, lcsc])
    kicad('export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '-o', tmp/'pos.csv', ziel)
    plan = {z['Ref']: z for z in csv.DictReader(open(tmp/'pos.csv', encoding='utf-8'))}
    if fehlt := set(teile)-set(plan):
        raise SystemExit(f'Nicht im Bestückungsplan: {sorted(fehlt)}')
    lage = {ref: (float(plan[ref]['PosX']), float(plan[ref]['PosY']), float(plan[ref]['Rot'])%360) for ref in sorted(teile, key=zahl)}
    for datei, umrechnen in (('part_spy-bestueckung.csv', fuer_jlcpcb), ('part_spy-lage-kicad.csv', lambda fp, *l: l)):
        with open(LIEFERUNG/datei, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
            for ref, l in lage.items():
                x, y, grad = umrechnen(teile[ref][1], *l); w.writerow([ref, f'{x:.4f}mm', f'{y:.4f}mm', 'Top', f'{grad:g}'])
    return len(teile), len(gruppen)


def main():
    LIEFERUNG.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t); ziel = tafel(tmp)
        kicad('drc', '--refill-zones', '--save-board', '--severity-all', '--format', 'json', '-o', tmp/'drc.json', ziel)
        d = json.loads((tmp/'drc.json').read_text(encoding='utf-8')); arten = defaultdict(int)
        for v in d['violations']:
            arten[v['severity'], v['type']] += 1
        fehler = [v for v in d['violations'] if v['severity'] == 'error']
        print('Prüfung:', dict(arten), 'offen', len(d['unconnected_items']))
        for v in (fehler+d['unconnected_items'])[:12]:
            print('  ', v['type'], v['description'][-90:], [(i['description'][:60], i['pos']) for i in v['items']])
        if fehler or d['unconnected_items']:
            raise SystemExit('Nicht bestellbar, siehe oben')
        print('%d Teile, %d Sorten' % listen(ziel, tmp))
        g = tmp/'gerber'; g.mkdir()
        kicad('export', 'gerbers', '--layers', 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask', '-o', str(g)+os.sep, ziel)
        kicad('export', 'drill', '--excellon-separate-th', '-o', str(g)+os.sep, ziel)
        shutil.make_archive(str(LIEFERUNG/'part_spy-gerber'), 'zip', g)
        print(sorted(p.name for p in g.iterdir()))


if __name__ == '__main__':
    main()
