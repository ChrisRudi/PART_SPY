// component_knowledge.js - kompakte lokale Hinweise fuer die KI-Analyse.
//
// Diese Datei ist keine exakte Marking-Datenbank. Sie liefert dem Prompt
// Bauteilklassen, typische Kennzeichnungsarten und Vergleichskontext, damit
// die KI Markings vorsichtiger einordnet und weniger definitive Schluesse
// aus mehrdeutigen Codes zieht.
//
// LAST_REVIEWED: 2026-04-13
// Kuratierte Inhalte: wer den Block anpasst, setzt das Datum neu, damit
// spaeter nachvollziehbar bleibt, wann die Hinweise zuletzt geprueft wurden.

// classifier.js liefert freie Strings wie "IC / SMD-Chip"; hier auf eine
// kanonische Kategorie abbilden. null = unklar/unbekannt, Caller waehlt dann
// neutralen Fallback.
function canonicalCategory(type) {
  if (!type) return null;
  const lower = String(type).toLowerCase();
  if (lower.includes('unklar') || lower.includes('unbekannt')) return null;
  if (lower.includes('ic') || lower.includes('chip')) return 'ic';
  if (lower.includes('widerstand')) return 'resistor';
  if (lower.includes('kondensator') || lower.includes('folien')
      || lower.includes('induktivitaet') || lower.includes('induktivität')) {
    return 'capacitor';
  }
  if (lower.includes('pcb') || lower.includes('leiterplatte')) return 'pcb';
  if (lower.includes('stecker') || lower.includes('metall')
      || lower.includes('gehaeuse') || lower.includes('gehäuse')) {
    return 'connector';
  }
  return 'generic';
}

// Jeder MARKING_GUIDE-Eintrag hat ein 'tags'-Set, das grob mit den
// classifier.js-Typen ("IC / SMD-Chip", "Widerstand (Axial)", ...)
// abgeglichen wird. 'all' = immer einschliessen.
const MARKING_GUIDE = [
  {
    title: 'Passive SMD-/THT-Bauteile',
    tags: ['passive', 'resistor', 'capacitor', 'pcb'],
    hints: [
      'SMD-Widerstand: rechteckig, oft schwarz/grau, 3-/4-stelliger Code wie 103=10 kOhm, 1002=10 kOhm, 47R0=47 Ohm.',
      'Praezisions-SMD-Widerstand: EIA-96-Code aus zwei Ziffern plus Buchstabe, Package und Kontext pruefen.',
      'Tantal-Elko: gelb/orange/schwarz, Polaritaetsmarkierung, oft Kapazitaet in uF und Spannungsangabe.',
      'Keramik-SMD-Kondensator: meist beige/braun/grau, oft unbedruckt; Identifikation nur ueber Kontext/Messung belastbar.',
      'PTC/NTC-Thermistor: oft scheibenfoermig oder SMD, Codes wie 103/501 moeglich; 103 kann auch Widerstandscode sein.',
      'Varistor/VDR: scheibenfoermig blau/orange oder SMD grau/blau, numerische Codes; Netz-/Schutzschaltungskontext beachten.',
      'SMD-Sicherung: weiss/grau/schwarz, Markings wie F, T, 2A; Sicherung nicht mit Widerstand verwechseln.',
    ],
  },
  {
    title: 'Halbleiter',
    tags: ['semiconductor', 'ic', 'pcb'],
    hints: [
      'SMD-Diode/MELF: zylindrisch oder kleines SMD-Package, Polaritaetsring/Strich suchen; kurze Codes sind mehrdeutig.',
      'SOT-23/SOT-223 Transistor/Regler: schwarzes Kunststoffgehaeuse, 2-3 Zeichen Marking; Package, Pinzahl und Schaltungskontext sind entscheidend.',
      'SOIC/TSSOP/QFP/QFN-IC: schwarzes Package, Herstellerlogo, volle oder gekuerzte Teilenummer, Lot-/Date-Code unterscheiden.',
      'Bedrahtete Diode: Glas oder Kunststoff, Ring fuer Kathode; 1N4148/1N400x koennen Text oder Farbringe tragen.',
      'LED/Optokoppler/Sensor-IC: Gehaeuseform, optisches Fenster, Pinzahl und Platinenfunktion pruefen.',
    ],
  },
  {
    title: 'Weitere Komponenten',
    tags: ['misc', 'connector', 'pcb'],
    hints: [
      'SMD-Induktivitaet: grau/schwarz/metallisch, rechteckig/quadratisch; Code kann Induktivitaet oder Serienmarking sein.',
      'Quarz/Oszillator: metallisch oder keramisch, Frequenzangabe wie 16.000/12.000/32.768 suchen.',
      'Steckverbinder/Schalter/Relais: Mechanik, Pinraster und Beschriftung sind wichtiger als kurze Codes.',
      'Aktoren: Motor, Summer, Relais, Magnetventil oder LED-Modul ueber Mechanik, Anschluesse und Umfeld identifizieren.',
    ],
  },
];

const CODE_RULES = [
  '3-stelliger Widerstandscode: erste zwei Ziffern plus Zehnerpotenz, z.B. 103 = 10 kOhm.',
  '4-stelliger Widerstandscode: erste drei Ziffern plus Zehnerpotenz, z.B. 1002 = 10 kOhm.',
  'R-Notation: R47 = 0.47 Ohm, 4R7 = 4.7 Ohm, 47R0 = 47 Ohm.',
  'EIA-96: zwei Ziffern plus Buchstabe fuer Praezisionswiderstaende; nicht mit Halbleiter-Stempelcodes verwechseln.',
  '2-3 Zeichen auf SOT-23/SOT-223 sind oft Hersteller-Stempelcodes und ohne Package/Schaltungskontext nicht eindeutig.',
  'Produktionscodes, Date-Codes und Chargencodes nicht als Teilenummer behandeln, wenn Hersteller-/Package-Hinweise fehlen.',
];

const BOARD_FAMILIES = [
  'Arduino Uno/Nano/Mega/Micro, typische ATmega-/USB-Seriell-Bausteine',
  'ESP8266/ESP32 DevKit, NodeMCU, Wemos/Lolin, typische WLAN-Module und Spannungsregler',
  'Raspberry Pi/Pico/RP2040-Boards, HATs und Breakouts',
  'STM32 Nucleo/Blue Pill/Black Pill, ST-Link-nahe Schaltungskontexte',
  'Adafruit/Feather, SparkFun, Seeed/Grove, Waveshare und Pololu-Breakout-Boards',
  '3D-Drucker-/CNC-Boards mit Stepper-Treibern wie A4988/DRV8825/TMC-Familien',
];

const SENSOR_ACTUATOR_FAMILIES = [
  'I2C/SPI-Sensoren: BME280/BMP280, SHT3x, MPU-6050/ICM-Serie, LIS3DH, HMC/QMC-Kompassfamilien',
  'Temperatur/Feuchte/Licht: DS18B20, DHT11/DHT22, BH1750, TSL/TCS-Farbsensorfamilien',
  'Strom/Spannung/ADC: INA219/INA226, ACS712, ADS1115, HX711',
  'Displays und Treiber: OLED SSD1306/SH1106, LCD-HD44780-I2C, MAX7219, WS2812/NeoPixel',
  'Aktoren/Treiber: Relaismodule, MOSFET-Module, ULN2003, L298N/TB6612, Servo-/PWM-Treiber PCA9685',
  'Kommunikation/Interface: CH340/CP210x/FT232, MAX485/RS485, CAN-Transceiver, Level-Shifter',
];

// Kanonische Kategorie -> Set von Tags, die zu den MARKING_GUIDE-Gruppen
// passen. Jede Kategorie darf mehrere Tags ziehen (IC braucht auch etwas
// von "connector" etc. nicht, aber Kondensator bezieht bewusst "misc" mit,
// damit Quarze/Induktivitaeten auftauchen).
const CATEGORY_TAG_SETS = {
  ic:        ['semiconductor', 'ic'],
  resistor:  ['passive', 'resistor'],
  capacitor: ['passive', 'capacitor', 'misc'],
  connector: ['misc', 'connector'],
  pcb:       ['pcb', 'passive', 'semiconductor', 'misc'],
};

// Rueckgabe: Set<string> oder null (null = "alles einschliessen", weil
// der Klassifikator entweder nichts gesagt oder explizit "unklar" gesagt
// hat — dann wollen wir das volle Wissen im Prompt).
function tagsForClassifierType(type) {
  const category = canonicalCategory(type);
  if (category == null) return null;
  const tagList = CATEGORY_TAG_SETS[category];
  if (!tagList || tagList.length === 0) return null;
  return new Set(tagList);
}

// classifierType: optionaler Klassifikator-Typ (siehe classifier.js).
// Wenn gesetzt, werden nur relevante Gruppen eingefuegt, um Token-Budget
// zu sparen. Board- und Sensor-Familien kommen nur bei PCB-Kontext mit.
export function buildKnowledgePromptBlock(classifierType) {
  const tags = tagsForClassifierType(classifierType);
  const includeAll = tags == null;

  const groups = includeAll
    ? MARKING_GUIDE
    : MARKING_GUIDE.filter(g => g.tags.some(t => tags.has(t)));

  if (groups.length === 0) return '';

  const lines = [];
  lines.push('Lokale Wissensbasis fuer Kennzeichnungsarten:');
  for (const group of groups) {
    lines.push(`- ${group.title}:`);
    for (const hint of group.hints) lines.push(`  - ${hint}`);
  }
  lines.push('- Kennzeichnungsregeln:');
  for (const rule of CODE_RULES) lines.push(`  - ${rule}`);

  const showBoardFamilies = includeAll
    || (tags && (tags.has('pcb') || tags.has('ic')));
  if (showBoardFamilies) {
    lines.push('- Gaengige Prozessorboards/Breakouts als Kontext, falls im Bild sichtbar:');
    for (const family of BOARD_FAMILIES) lines.push(`  - ${family}`);
    lines.push('- Gaengige Sensor-/Aktor-Familien als Kontext, falls Modul/Breakout sichtbar:');
    for (const family of SENSOR_ACTUATOR_FAMILIES) lines.push(`  - ${family}`);
  }

  lines.push('Wichtig: Diese Hinweise sind Vergleichskontext, keine Beweise. Marking, Package, Pinzahl, Rastermass, Platinenumfeld und Part-DB-Treffer gegeneinander abgleichen.');
  return lines.join('\n');
}
