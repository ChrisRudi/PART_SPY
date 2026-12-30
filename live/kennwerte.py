"""Eine Schreibweise für alle Bauteile: Kurzzeichen wie im Datenblatt, dazu der Name für die Oberfläche.

Jede Zeile eines Ergebnisses ist (Kurzzeichen, Urteil, „Wert bei Bedingung“). Das Display zeigt Kurzzeichen, Wert und Bedingung,
die Oberfläche schreibt den Namen dazu. Auf Englisch steht V statt U, siehe englisch.json.
"""
NAMES = {
    'R': 'Widerstand', 'RN': 'Nennwert laut Farbringen', 'LN': 'Nennwert laut Farbringen', 'C': 'Kapazität', 'L': 'Induktivität', 'RDC': 'Widerstand des Drahts', 'ESR': 'Widerstand in Reihe', 'I': 'Strom', 'U': 'Spannung am Bauteil',
    'UF': 'Flussspannung', 'UR': 'Sperrspannung', 'UZ': 'Zenerspannung', 'UBR': 'Durchbruchspannung', 'UBO': 'Kippspannung', 'UBO−U': 'Rückgang nach dem Kippen',
    'hFE': 'Stromverstärkung', 'hFE rev.': 'Stromverstärkung, umgekehrt gepolt', 'UBE': 'Spannung Basis–Emitter', 'UCE(sat)': 'Spannung eingeschaltet',
    'UGS(th)': 'Schwellspannung', 'UGE(th)': 'Schwellspannung', 'IR': 'Sperrstrom', 'UREF': 'Referenzspannung', 'RBE': 'Widerstand Basis–Emitter', 'ICEO': 'Strom ohne Basisstrom', 'I dunkel': 'Strom, Licht aus', 'I hell': 'Strom, Licht an', 'Anzahl': 'gefundene Dioden', 'RDS(on)': 'Widerstand eingeschaltet', 'IGSS': 'Strom ins Gate', 'IDSS': 'Strom ohne Ansteuerung', 'UGS(off)': 'Abschnürspannung',
    'IGT': 'Zündstrom', 'IH': 'Haltestrom', 'UT': 'Spannung eingeschaltet', 'UA': 'Ausgangsspannung ohne Last', 'UE(min)': 'Eingang mindestens', 'IQ': 'Eigenverbrauch',
    'Q': 'Güte, hoch = wenig Verlust', 'D': 'Verlustfaktor, klein = wenig Verlust', 'Z': 'Wechselstromwiderstand', 'φ': 'Phasenwinkel', 'Abgezogen': 'Leitungen und Kontakte',
    'CTR': 'Übertragung', 'Logikpegel': 'schaltet mit 3,3 V voll ein', 'R kalt': 'vor dem Wärmen', 'R warm': 'nach dem Wärmen mit den Fingern', 'R dunkel': 'Licht aus', 'R hell': 'Licht an', 'Stellung': 'Schleifer',
}

ONLY_PC = 'Hinweis', 'Leitet', 'IGSS', 'Logikpegel'     # am Display nur, wenn etwas nicht stimmt


def split(name, text):
    """„283 bei IC 4,25 mA“ -> („283“, „IC 4,25 mA“)"""
    if name not in NAMES:
        return str(text), ''
    value, _, condition = str(text).partition(' bei ')
    return value, condition
