// PART_SPY Probe, Gehäuse-Entwurf 3 "Bauhaus". Maße in mm.
// Kreis, Quadrat, Dreieck. Farbe zeigt die Aufgabe: Gelb = Bauteil hierher, Blau = Start, Rot/Schwarz = Prüfspitzen.
// Teil wählen: openscad -D 'teil="oben"' -o oben.stl part_spy.scad
teil = "alles";
$fn = 96;

platine = [160, 100];      // Europaformat
wand = 2.4;
aussen = [186, 126];
gurt = 14;                 // Trennhöhe der Schalen
deck = 34;                 // Höhe der Oberseite
sockelsprung = 5;          // schwarzer Fuß springt zurück
kopf = [-30, 10];           // Mitte des Wechselkopfs
kopfmass = [82, 44];
rechts = 54;               // Mitte von Schirm und Taste
abstand = 100;             // Linse bis Bauteil: Autofokus-Kameras werden oft erst ab 10 cm scharf. Fest eingestellte OV2640: 55, dann ändert sich nur das Teil "winkel"
teilhoch = 20;             // so hoch dürfen Sockel und Bauteil zusammen sein, ein IC im Hebelsockel liegt bei 15
linse = abstand+teilhoch;  // Linse über der Oberseite
// Vier Buchsen im Abstand 19 mm wie bei Laborgeräten: links Messen, rechts 30 V. Dieselben Plätze wie BUCHSEN in probe/platzieren.py
buchsen = [[-18,-25.5,1], [-18,-44.5,0], [16,-25.5,1], [16,-44.5,0]];    // x, y, 1 = rot (Plus), 0 = schwarz (Minus)
usb_x = -14;
schirm_y = 33; schirm_t = 24.1; schirm_h = 44; schirm_b = 50;
neigung = atan2(schirm_h, schirm_t);

module eck(b, t, r=2) offset(r) square([b-2*r, t-2*r], center=true);
module klotz(z0, z1, i) translate([0,0,z0]) linear_extrude(z1-z0) eck(aussen.x-2*i, aussen.y-2*i);
// Neben den Ecken, die aus der Europlatine herausbrechen (wie LOECHER in probe/platzieren.py)
platinenloch = [[-76,46], [-2,46], [76,-46], [-76,0], [28,-20]];
module usb() translate([usb_x,60,13.1]) cube([13,20,6.8], center=true);   // Platz für das Steckergehäuse, nicht nur für die Zunge
function buchsenplatz() = buchsen;
module posten(d, h, z) for (q=platinenloch) translate([q.x, q.y, z]) cylinder(d=d, h=h, $fn=32);

module oben() difference() {
    union() {
        difference() { klotz(gurt, deck, 0); klotz(gurt-1, deck-wand, wand); }
        posten(6.5, deck-wand-11.6+.5, 11.7);                   // Platine sitzt darunter, Schrauben kommen durch den Boden
    }
    posten(2.5, 14, 11.6);
    usb();
    translate([kopf.x-kopfmass.x/2, kopf.y-kopfmass.y/2, 25]) cube([kopfmass.x, kopfmass.y, 20]);
    for (b = buchsenplatz()) translate([b.x,b.y,25]) cylinder(d=12.2, h=20);
    translate([rechts,-42,25]) cylinder(d=22.6, h=20);
    for (l = leuchtort) translate([l.x,l.y,25]) cylinder(d=8.5, h=20);   // Stecker zum Seitenlicht
    translate([rechts-12,schirm_y+8,25]) cube([24,10,20]);      // Kabel zum Schirm
    translate([kopf.x-9,51.5,25]) cube([18,5,20]);              // Kabel zu Kamera und Licht
    schraublocher(3.3);                                         // Ablage hinten
}
module unten() difference() {
    union() {
        difference() { klotz(0, gurt-1.6, sockelsprung); klotz(wand, gurt, sockelsprung+wand); }
        posten(6.5, 8, 2);
        difference() { klotz(gurt-1.6, gurt, 0); klotz(gurt-3, gurt+1, sockelsprung+wand); }   // Auflage der oberen Schale
    }
    posten(3.4, 12, -1);
    posten(6.2, 4, -.1);      // Kopf der Schraube M3, versenkt
    usb();
}
// Dreieck: Schirm
module keil(i=0) translate([rechts-schirm_b/2+i,schirm_y,0]) rotate([90,0,90]) linear_extrude(schirm_b-2*i) offset(delta=-i)
    polygon([[0,deck-i*4],[0,deck],[schirm_t,deck+schirm_h],[schirm_t,deck-i*4]]);
module auf_schirm() translate([rechts,schirm_y,deck]) rotate([neigung,0,0]) children();
module dreieck() difference() { keil(); keil(2); auf_schirm() translate([-17,3.6,-6]) cube([34,41,12]); }
module glas() auf_schirm() translate([-16.8,3.8,-1.6]) cube([33.6,40.6,.9]);
// Kreis: Kamerakopf, getragen von einem Winkel aus Flachprofil
module winkel() difference() {
    union() { translate([kopf.x-14,48,deck]) cube([28,12,linse+22]); translate([kopf.x-14,kopf.y+34.5,deck+linse+8]) cube([28,14.5,14]); }
    translate([kopf.x-9,51.5,deck-1]) cube([18,5,linse+19]);
    translate([kopf.x-9,kopf.y+30,deck+linse+11]) cube([18,24,7]);
}
// Im Kopf liegt eine runde Platine (Ø 66) mit den Teilen nach unten: acht LEDs leuchten durch die Felder, die Kamera sitzt im Loch der Mitte
kopfloch = [[-21.2,21.2],[-21.2,-21.2],[0,-30]];     // wie in probe/platzieren.py, dort mit Blick auf die Teile, hier von oben gespiegelt
module kamerakopf() difference() {
    union() {
        difference() { translate([kopf.x,kopf.y,deck+linse+3.8]) cylinder(r=36, h=22.2); translate([kopf.x,kopf.y,deck+linse+6]) cylinder(r=33.6, h=17.6);
            for (i=[0:7]) translate([kopf.x,kopf.y,deck+linse+3]) rotate(i*45+2) rotate_extrude(angle=41) translate([21,0]) square([11,4]); }
        for (q=kopfloch) translate([kopf.x-q.x,kopf.y+q.y,deck+linse+3.8]) cylinder(d=5,h=5.7,$fn=32);
    }
    for (q=kopfloch) translate([kopf.x-q.x,kopf.y+q.y,deck+linse+4.6]) cylinder(d=2,h=9,$fn=32);
    translate([kopf.x,kopf.y,deck+linse]) cylinder(d=12, h=9);
    translate([kopf.x-9,kopf.y+20,deck+linse+11]) cube([18,20,7]);
}
module kopfplatine() translate([kopf.x,kopf.y,deck+linse+9.5]) difference() { cylinder(r=33,h=1.6); translate([-5,-5,-1]) cube([10,10,4]); for (q=kopfloch) translate([-q.x,q.y,-1]) cylinder(d=2.7,h=4,$fn=32); }
module traeger() translate([kopf.x,kopf.y,deck+linse]) difference() { cylinder(r=19.8,h=3.8); translate([0,0,-.1]) cylinder(d1=22,d2=11,h=4); }
// Auflicht: acht einzeln schaltbare Felder rund um die Linse, bis zum Rand des Kamerakopfs.
// Zum Fotografieren weiß, danach als Signal: grün = in Ordnung, gelb = teilweise, rot = defekt
module ring() translate([kopf.x,kopf.y,deck+linse]) for (i=[0:7]) rotate(i*45+.6) rotate_extrude(angle=43.8) translate([20,0]) square([13,3.7]);
// Seitenlicht: vier Säulen, die LED sitzt 48 mm über der Oberseite. Tiefer werfen die Deckel des SMD-Kopfs Schatten auf ihre eigenen Bauteile:
// bei 16,7 mm kam bei keiner SMD-Bauform Licht an, bei 48 mm bei allen außer den kleinsten Chips (0603 bis 1210), für die das Ringlicht genügt.
lichthub = 31.3;           // so viel höher als dicht über dem Bauteil
module leuchten() for (l=leuchtort) translate([l.x,l.y,deck]) rotate(l.z) difference() {
    cylinder(d=13,h=21+lichthub);
    translate([0,0,lichthub]) cylinder(d=10.4,h=19.5);      // Kammer der Platine, unten eine Stufe als Auflage
    translate([0,0,-1]) cylinder(d=8.5,h=lichthub+2);       // Kabel, breit genug für den Stecker
    translate([2.6,-4,14.4+lichthub]) cube([6,8,4.6]); }
module streiflicht() for (l=leuchtort) translate([l.x,l.y,deck+lichthub]) rotate(l.z) translate([4.2,-3.9,14.5]) cube([1.1,7.8,4.4]);
// Seitenlicht-Platinchen 8 x 20 mm, LED hinter dem Fenster, Stecker unten
module lichtplatine() for (l=leuchtort) translate([l.x,l.y,deck+lichthub]) rotate(l.z) { translate([-1.6,-4,.4]) cube([1.6,8,18.9]); translate([0,-2.5,14.2]) cube([1.6,5,5]); translate([0,-3.6,.4]) cube([2.95,7.2,4.3]); }
// Rechteck: Wechselkopf
module kopfplatte() translate([kopf.x,kopf.y,0]) difference() {
    translate([0,0,deck-6]) linear_extrude(8) eck(kopfmass.x-.6,kopfmass.y-.6,1);
    translate([-35.2,-13,deck+1]) cube([70.4,26,10]); }
module taste() translate([rechts,-42,deck-3]) cylinder(d=22,h=6.5);

// Ablage: SMD-Kopf und Deckel stehen hinten am Gehäuse, die gelbe Seite nach vorn. Sechs Stahlschrauben M3 halten die Ablage
// an der Rückwand, an ihren Köpfen haften zugleich die unteren zwei Magnete jedes Deckels.
faecher = [-62, 0, 62]; boden = 18.5;
leuchtort = [for (x=[-1,1],y=[-1,1]) [kopf.x+x*48, kopf.y+y*20, atan2(-y*20,-x*48)]];
schraubort = [for (f=faecher, q=[[-23.5,4.5],[23.5,4.5]]) [f+q.x, boden+q.y]];
module schraublocher(d) for (q=schraubort) translate([q.x,55,q.y]) rotate([-90,0,0]) cylinder(d=d,h=12,$fn=32);
module ablage() difference() {
    union() {
        translate([-aussen.x/2,aussen.y/2,boden-2]) cube([aussen.x,2,deck-boden+2]);       // liegt an der Rückwand
        translate([-aussen.x/2,aussen.y/2,boden-2]) cube([aussen.x,22,2]);
        translate([-aussen.x/2,aussen.y/2+20,boden-2]) cube([aussen.x,2,14]);               // schützt die Stifte
        for (x=[-92,-31,31,92]) translate([x-1,aussen.y/2,boden-2]) cube([2,22,14]);
    }
    schraublocher(3.3);
}
module ablageschrauben() for (q=schraubort) translate([q.x,aussen.y/2+2,q.y]) rotate([-90,0,0]) cylinder(d=5.5,h=1.65,$fn=32);

// Schriftzug aus Kreisen und Strichen, ohne Schriftart
d = 1.3;
module bogen(r, a, b) rotate(a) rotate_extrude(angle=b-a) translate([r-d,0]) square([d,.9]);
module strich(x, y, b, h) translate([x,y,0]) cube([b,h,.9]);
module b_p() { translate([3,3,0]) bogen(3,0,360); strich(0,-3,d,6); }
module b_a() { translate([3,3,0]) bogen(3,0,360); strich(6-d,0,d,6); }
module b_r() { strich(0,0,d,6); translate([3,3,0]) bogen(3,50,180); }
module b_t() { strich(1.2,0,d,8.6); strich(0,6-d,3.8,d); }
module b_s() { translate([1.83,4.17,0]) bogen(1.83,20,270); translate([1.83,1.83,0]) bogen(1.83,-160,90); }
module b_y() { translate([3,3,0]) bogen(3,180,360); strich(0,3,d,3); strich(6-d,-3,d,9); }
module schrift() translate([-aussen.x/2+12,-aussen.y/2+.1,21]) rotate([90,0,0]) {
    b_p(); translate([7.6,0,0]) b_a(); translate([15.6,0,0]) b_r(); translate([20.8,0,0]) b_t(); strich(26,-d,5.4,d);
    translate([32.8,0,0]) b_s(); translate([38.2,0,0]) b_p(); translate([45.6,0,0]) b_y(); }

// nur zur Ansicht
// Hebelsockel: Umriss und Hebel nach 3M 232-1285, Hebel links unten bei Pin 1, Höhe angenommen
module sockel() translate([kopf.x,kopf.y,deck+1]) difference() {
    translate([-29.6,-11.45,0]) cube([55.5,22.9,10]);
    for (i=[0:15], s=[-1,1]) translate([-19.65+i*2.54,s*5.8-2.6,7]) cube([1.2,5.2,9]); }
module hebel() translate([kopf.x-25.4,kopf.y-10.3,deck+8.5]) { translate([-1,-.8,0]) cube([2,1.6,12]); translate([-1.6,-2.3,11]) cube([3.2,4.6,5]); }
module ic() translate([kopf.x-20.2,kopf.y-3.3,deck+11.4]) cube([20,6.6,3.6]);
module icpins() translate([kopf.x-10.2,kopf.y,deck+10]) for (i=[0:7],s=[-1,1]) translate([-9.2+i*2.54,s*3.9-.3,0]) cube([.7,.6,3]);
// Buchse nach Datenblatt Electro-PJP 3265: Kragen 14,2 x 2,8, Körper M12 x 0,75 mit 21,2, runde Mutter 14,5 x 5, Bolzen M4 mit 10 mm
module buchse(b) translate([b.x,b.y,deck]) { difference() { cylinder(d=14.2,h=2.8); translate([0,0,-1]) cylinder(d=8,h=9); }
    difference() { cylinder(d=6,h=2.6); translate([0,0,-1]) cylinder(d=4.1,h=9); } }
module rote() for (b=buchsenplatz()) if (b.z==1) buchse(b);
module schwarze() for (b=buchsenplatz()) if (b.z==0) buchse(b);
module bolzen() for (b=buchsenplatz()) translate([b.x,b.y,deck]) { translate([0,0,-21.2]) cylinder(d=12,h=21.2);
    translate([0,0,-wand-5.05]) cylinder(d=14.5,h=5); translate([0,0,-31.2]) cylinder(d=4,h=11); translate([0,0,-28.1]) cylinder(d=6.93,h=4,$fn=6); }
module linie(a, b) hull() { translate(a) cylinder(d=d,h=.9,$fn=16); translate(b) cylinder(d=d,h=.9,$fn=16); }
module zug(p) for (i=[0:len(p)-2]) linie(p[i], p[i+1]);
module hochschrift() translate([25.5,-38.5,deck]) {      // "30 V" rechts neben den beiden Buchsen
    zug([[0,6],[3.4,6],[1.6,3.6],[3.4,2.4],[2.8,.4],[0,0]]); zug([[5.8,1],[5.8,5],[7.4,6],[9,5],[9,1],[7.4,0],[5.8,1]]); zug([[11.6,6],[13.4,0],[15.2,6]]); }
module passt() intersection() {   // muss leer sein: Platine samt Bauteilen, oben 8 mm und unten 3,5 mm hoch, gegen das Gehäuse
    difference() { translate([-platine.x/2,-platine.y/2,6.6]) cube([platine.x,platine.y,13]); posten(8, 16, 5); usb(); } union() { oben(); unten(); } }

if (teil=="alles") { color("#ece6d8") { oben(); dreieck(); kamerakopf(); } color("#1c1c1c") { unten(); winkel(); leuchten(); traeger(); glas(); schwarze(); schrift(); hochschrift(); ablage(); }
    color("#e8b10a") kopfplatte(); color("#c8261c") rote(); color("#1f4e9c") { taste(); sockel(); } ring(); streiflicht(); hebel(); ic(); icpins(); }
if (teil=="oben") oben();
if (teil=="unten") unten();
if (teil=="dreieck") dreieck();
if (teil=="ablage") ablage();
if (teil=="ablageschrauben") ablageschrauben();
if (teil=="glas") glas();
if (teil=="winkel") winkel();
if (teil=="kamerakopf") kamerakopf();
if (teil=="traeger") traeger();
if (teil=="ring") ring();
if (teil=="leuchten") leuchten();
if (teil=="streiflicht") streiflicht();
if (teil=="kopfplatte") kopfplatte();
if (teil=="taste") taste();
if (teil=="schrift") { schrift(); hochschrift(); }
if (teil=="bolzen") bolzen();
if (teil=="lichtpasst") intersection() { union() { lichtplatine(); kopfplatine(); } union() { leuchten(); streiflicht(); kamerakopf(); winkel(); traeger(); ring(); } }   // muss leer sein
if (teil=="bolzenpasst") intersection() { bolzen(); union() { oben(); unten(); kopfplatte(); taste(); } }   // muss leer sein
if (teil=="sockel") sockel();
if (teil=="hebel") hebel();
if (teil=="ic") ic();
if (teil=="icpins") icpins();
if (teil=="rote") rote();
if (teil=="schwarze") schwarze();
if (teil=="passt") passt();
