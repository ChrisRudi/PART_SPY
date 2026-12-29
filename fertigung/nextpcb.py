"""Macht aus Stückliste und Bestückungsplan für JLCPCB die beiden Dateien für NextPCB.

Aufruf: python nextpcb.py   (nach nutzen.py, braucht openpyxl)
Spalten wie in der Vorlage auf https://www.nextpcb.com/pcb-assembly-quote (gelesen am 29.12.2026).
Hersteller und Kennwerte stehen in hersteller.csv, sie stammen von den Artikelseiten bei LCSC."""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HIER = Path(__file__).resolve().parent
ORDNER = HIER/'bestellung'
# Bauform oder Anschluss muss genau passen
FEST = {'TYPE-C-31-M-12', 'AFC01-S24FCA-00', 'AFC01-S30FCA-00', '2005280040', 'ESP32-S3-WROOM-1-N16R8', 'SKC6812RGBW-WS', 'TS-1187A-B-A-B', 'FNR5020S100MT'}


def lesen(datei):
    with open(datei, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def hinweis(mpn, hersteller, werte):
    if mpn in FEST:
        return f'{hersteller}. Do not substitute.'
    if werte:
        return f'{hersteller}. {werte}. Equivalent with same size and same or better ratings is OK.'
    return f'{hersteller}. Please ask before substituting.'


def stueckliste():
    daten = {z['LCSC']: z for z in lesen(HIER/'hersteller.csv')}
    zeilen = []
    for z in lesen(ORDNER/'part_spy-stueckliste.csv'):
        d = daten.get(z['JLCPCB Part #'])
        if not d or d['Herstellernummer'] != z['Comment']:
            raise SystemExit(f'In hersteller.csv fehlt {z["JLCPCB Part #"]} {z["Comment"]}')
        zeilen.append([len(zeilen)+1, z['Designator'], len(z['Designator'].split(',')), z['Comment'], '', hinweis(z['Comment'], d['Hersteller'], d['Kennwerte'])])
    return zeilen


def plan():
    mm = lambda t: float(t.removesuffix('mm'))
    return [[z['Designator'], mm(z['Mid X']), mm(z['Mid Y']), float(z['Rotation']), z['Layer']] for z in lesen(ORDNER/'part_spy-bestueckung.csv')]


def schreiben(name, titel, breiten, zeilen):
    mappe = Workbook(); blatt = mappe.active; blatt.title = name.split('-')[-1]
    blatt.append(titel)
    for z in zeilen:
        blatt.append(z)
    for zelle in blatt[1]:
        zelle.font = Font(bold=True)
    for spalte, breite in zip('ABCDEF', breiten):
        blatt.column_dimensions[spalte].width = breite
    for zeile in blatt.iter_rows(min_row=2):
        for zelle in zeile:
            zelle.alignment = Alignment(vertical='top', wrap_text=isinstance(zelle.value, str))
            if zelle.data_type == 'f':
                zelle.data_type = 's'
    blatt.freeze_panes = 'A2'
    mappe.save(ORDNER/f'{name}.xlsx')


def main():
    teile, lage = stueckliste(), plan()
    namen = [r for z in teile for r in z[1].split(',')]
    if len(set(namen)) != len(namen) or sorted(namen) != sorted(z[0] for z in lage):
        raise SystemExit('Stückliste und Bestückungsplan passen nicht zusammen, zuerst nutzen.py laufen lassen')
    schreiben('nextpcb-bom', ['S/N', 'Designator *', 'Quantity *', 'Manufacturer Part Number *', 'Procurement Type', 'Customer Note'], (6, 60, 12, 30, 18, 70), teile)
    schreiben('nextpcb-centroid', ['Designator', 'Mid X (mm)', 'Mid Y (mm)', 'Rotation (deg)', 'Side'], (14, 14, 14, 16, 8), lage)
    print(f'{len(lage)} Teile, {len(teile)} Sorten')


if __name__ == '__main__':
    main()
