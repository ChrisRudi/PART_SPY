// PART_SPY Probe, Gehäuse-Entwurf 4, alles zum Einrasten. Maße in mm.
// Farbe zeigt die Aufgabe: Gelb = Bauteil hierher, Blau = Start, Rot/Schwarz = Prüfspitzen.
// Verbindungen: Rastfedern aus PETG, Dehnung höchstens rund 2,5 %. Einzige Schraube: M3 x 6 aus Stahl, weil die Magnete Eisen brauchen
// (8 in der Ablage, 5 im SMD-Kopf). Vier davon halten zugleich die Ablage.
// Teil wählen: openscad -D 'teil="oben"' -o oben.stl part_spy.scad
teil = "alles";
$fn = 96;

platine = [124.5, 100];    // Europaformat, rechts bei x = 44,5 abgetrennt: dort bleiben sonst nur Stege um die herausgebrochenen Platinen
platinenmitte = -17.75;
wand = 2.4;
aussen = [165, 131]; mitte = [-30, -2.5];   // spiegelgleich um den Sockel
hinten = mitte.y+aussen.y/2; seite = mitte.x+aussen.x/2; links = mitte.x-aussen.x/2;
gurt = 11;                 // Trennhöhe der Schalen
// Höhen von unten: Boden 2,4 | 4 frei für Lötstellen und Muttern | Platine 1,6 | zwei gesteckte Buchsenleisten je 8,5 | Hebelsockel 10 = 35
unterkante = 6.4;          // Unterseite der Platine
auflage = unterkante+1.6;  // Oberseite der Platine
deck = auflage+2*8.5+10;   // Höhe der Oberseite = Oberkante des Hebelsockels
sockelsprung = 5;          // schwarzer Fuß springt zurück
kopf = [-30, 10];           // Mitte des Wechselkopfs
kopfmass = [82, 44];
taster = [31, -42];        // Mitte der Taste, sitzt im Deckel und hängt an zwei Drähten
abstand = 55;              // Linse bis Bauteil. OV2640, von Hand scharf gestellt: 55. Autofokus-Kameras werden oft erst ab 10 cm scharf: 100, dann ändert sich nur das Teil "saeule"
teilhoch = 9;              // so hoch darf ein Bauteil über den Sockel ragen, ein IC braucht 4
linse = abstand+teilhoch;  // Linse über der Oberseite
// Gekaufte Teile im Kopf. Wo "angenommen" steht: nachmessen, sobald das Teil da ist, und hier eintragen
board = [50.7, 26.9, 1.6];     // ESP32-S3-Kameraboard: Länge und Breite aus dem Bild des Händlers, Dicke angenommen
stecker_x = 25;                // angenommen: vom USB-Ende des Boards bis dorthin, wo das Kabel der Kamera aus dem Stecker kommt
kamera = [8.5, 8.5, 4.2];      // angenommen: Gehäuse des Kameramoduls OV2640 ohne Objektiv
linsentief = 7;                // angenommen: so weit sitzt die Auflage der Kamera über der Unterseite des Kopfs, die Linse knapp darunter
kamera_x = -3; kameraweg = 3;  // Lage der Kamera neben der Mitte und wie weit sie sich beim Einbau nach beiden Seiten verschieben lässt
schlittenweg = 0;              // Board längs versetzen: 0, -2, -4 (Zähne im Raster von 2 mm)
adapter = [42, 27];            // angenommen, aus dem Bild des Händlers geschätzt: Adapter "FPC-30P 0.5MM" auf Stiftleiste 2 x 15
stiftreihe = 4;                // angenommen: Mitte der Stiftleiste bis zur Kante
streifen = [10, 33.3];         // Streifen SK6812 mit 30 LEDs je Meter: Breite angenommen, Abstand gerechnet
streifen_r = 29.5;             // Mitte der LEDs im Ring
// Zwei Messbuchsen in den Seitenwänden, auf Höhe der Sockelmitte: links Rot (Plus), rechts Schwarz (Minus). Drähte mit Ringösen führen zu J9 und J13
buchsen = [[kopf.y,1,-1], [kopf.y,0,1]];    // y, 1 = rot (Plus) 0 = schwarz (Minus), Seite
buchsenhoch = 24.3;
usb_x = -14;
// Display 2,8 Zoll mittig vor dem Sockel: zeigt die SMD-Platte (54 x 44) fast in Originalgröße, Maßstab 0,98
schirm = [kopf.x, -40];    // liegt in der Schräge, kein eigener Rahmen
schraeg = -13; vorn = 25.5; // ab hier fällt die Oberseite bis zur Vorderkante auf diese Höhe ab
modul = [73.1, 50.6];      // Waveshare 2.8inch Capacitive Touch LCD, 73,06 x 50,54
fenster = [58.8, 44.4];    // sichtbare Fläche 57,6 x 43,2
fensterversatz = [0, 0];   // sitzt das Bild nicht mittig auf dem Modul: nachmessen und hier eintragen
neigung = atan2(deck-vorn, schraeg-(mitte.y-aussen.y/2));

module eck(b, t, r=2) offset(r) square([b-2*r, t-2*r], center=true);
rund = 8; kante = 3;        // Radius der Ecken und der oberen Kanten
module klotz(z0, z1, i) translate([mitte.x,mitte.y,z0]) linear_extrude(z1-z0) eck(aussen.x-2*i, aussen.y-2*i, max(.6,rund-i));
module knopf(d, h, k) rotate_extrude() intersection() { offset(k) offset(-k) translate([-d/2,-h]) square([d,2*h]); square([d,h]); }   // Zylinder mit runder Oberkante
// Neben den Ecken, die aus der Europlatine herausbrechen (wie LOECHER in probe/platzieren.py)
platinenloch = [[-76,46], [-2,46], [-76,0], [28,-20]];
// Umriss der oberen Schale: hinten eben auf Sockelhöhe, vorn abfallend. i = Abstand nach innen
module profil(i) rotate([90,0,90]) translate([0,0,links-1]) linear_extrude(aussen.x+2) let (v=mitte.y-aussen.y/2)
    polygon([[v-1,0],[v-1,vorn-tan(neigung)-i/cos(neigung)],[schraeg,deck-i/cos(neigung)],[schraeg,deck-i],[hinten+1,deck-i],[hinten+1,0]]);
fase = 2.5;                // unten läuft die obere Schale um so viel ein, das Gehäuse wirkt leichter
module einlauf(i) hull() { klotz(gurt-1, gurt+.01, fase+i); klotz(gurt+6, 60, i); }
module korpus(i=0) if (i>0) intersection() { einlauf(i); profil(i); } else hull() { klotz(gurt, gurt+.01, fase); for (s=[links,seite]) let (e=s==links?1:-1, v=mitte.y-aussen.y/2) {
    for (y=[v+rund,hinten-rund]) translate([s+e*rund,y,gurt+6]) cylinder(r=rund,h=.5);
    translate([s+e*rund,hinten-rund,deck-6]) knopf(2*rund,6,kante);
    translate([s+e*kante,schraeg+kante*tan(neigung/2),deck-kante]) sphere(r=kante);
    auf_schraege([s+e*rund,v+rund+.3]) translate([0,0,-6]) knopf(2*rund,6,kante); } }
module usb() translate([usb_x,60,auflage+1.6]) cube([16,20,8.5], center=true);   // Platz für das Steckergehäuse, nicht nur für die Zunge
function buchsenplatz() = buchsen;
module posten(d, h, z) for (q=platinenloch) translate([q.x, q.y, z]) cylinder(d=d, h=h, $fn=32);

// Acht Rastfedern verbinden die Schalen. Ort auf der Außenwand und Richtung nach außen (y im eigenen Maß)
rast = [[links,-35,90],[links,42,90],[seite,-30,-90],[seite,46,-90],[-90,mitte.y-aussen.y/2,180],[30,mitte.y-aussen.y/2,180],[-100,hinten,0],[40,hinten,0]];
module an_rast() for (r=rast) translate([r.x,r.y,0]) rotate(r.z) children();
module keil(b, p) translate([-b/2,0,0]) rotate([90,0,90]) linear_extrude(b) polygon(p);     // Profil in y und z
module rastleiste() an_rast() keil(12, [[-wand+.3,12.2],[-3.6,14.6],[-4.95,16],[-4.95,18],[-wand+.3,18]]);
module rastfeder() an_rast() { translate([-5,-6.7,2.2]) cube([10,1.5,18.8]); keil(10, [[-5.3,18.15],[-4.35,18.35],[-4.35,18.9],[-5.3,21]]); }
module rastschlitz() an_rast() translate([-6,-7.6,4]) cube([12,3.7,20]);                      // hier kommt von unten der Schraubendreher zum Öffnen hinein
schlitze = [32:4:52];
module oben() difference() {
    union() {
        difference() { korpus(); korpus(wand); }
        rastleiste(); intersection() { lehrenblock(); profil(1); }
        intersection() { union() { posten(6.5, deck, auflage+.1); translate([-79,-9.5,auflage+8.2]) cube([6,5,deck]); translate([-79,-9.5,auflage+8.2]) cube([6,9.5,7]);
            for (q=schraubort) translate([q.x,hinten-wand-3,q.y]) rotate([-90,0,0]) cylinder(d=8,h=4);            // Gewinde für die Ablage
            for (x=[-rastort,rastort],y=[-1,1]) translate([kopf.x+x-6,kopf.y+(y>0?22.1:-23.2),deck-12]) cube([12,1.1,11]);     // hier rastet die gelbe Platte ein
            translate([kopf.x-14.2,saeule_y-6.7,deck-19]) cube([28.4,13.4,18]);                                    // Schacht der Kamerasäule
        } profil(1); }
        intersection() { union() { schirmhalter(); tastenkragen(); summerhalter(); } profil(1); einlauf(1); }
    }
    posten(3.3, 4, auflage);                                    // Zapfen der unteren Schale
    usb();
    translate([kopf.x,kopf.y,0]) kopfkoerper(0, 10, 17.3);
    translate([kopf.x,kopf.y,deck-falz]) linear_extrude(9) kopfumriss(-1.4);
    for (b = buchsenplatz()) an_wand(b) translate([0,0,-9]) cylinder(d=12.2, h=20);
    auf_schraege(taster) translate([0,0,-9]) cylinder(d=22.6, h=20);
    translate([0,0,25]) linear_extrude(30) kabelschlitz(.3);      // Flachkabel zum Seitenlicht
    auf_schirm() translate([fensterversatz.x,fensterversatz.y,0]) hull() { translate([0,0,-4.5]) linear_extrude(4) eck(fenster.x,fenster.y,1); translate([0,0,.5]) linear_extrude(.01) eck(fenster.x+5,fenster.y+3,3); }   // Fenster mit schrägem Rand
    translate([kopf.x-12.15,saeule_y-4.65,deck-30]) cube([24.3,9.3,50]);      // Zapfen der Kamerasäule, innen das Flachkabel
    for (s=[-1,1]) translate([kopf.x+s*13.2-2,saeule_y-3.5,deck-17.9]) cube([4,7,3.8]);
    schraublocher(2.6); lehre();                                // die Biegelehre reicht hinten in die weiße Schale
    fussschlitze();
    for (s=[links,seite], y=schlitze) translate([s-5,y,23]) hull() { translate([0,0,.9]) rotate([0,90,0]) cylinder(d=1.8,h=10,$fn=24); translate([0,0,8]) rotate([0,90,0]) cylinder(d=1.8,h=10,$fn=24); }   // Lüftung
    difference() { auf_schraege([mitte.x,-41]) translate([0,0,-.5]) linear_extrude(5) difference() { eck(aussen.x-10,50,5); eck(aussen.x-11.2,48.8,4.4); } }     // feine Linie um das Bedienfeld
}
module unten() { difference() {
    union() {
        difference() { klotz(0, gurt-1.6, sockelsprung); klotz(wand, gurt, sockelsprung+wand); }
        posten(7, unterkante-2, 2);
        for (q=stuetzen) translate([q.x,q.y,2]) cylinder(d=6,h=unterkante-2,$fn=32);
        difference() { klotz(gurt-1.6, gurt, fase); klotz(gurt-3, gurt+1, sockelsprung+wand); }   // Auflage der oberen Schale
    }
    rastschlitz();
    an_haken() translate([-4.5,54.2,-1]) cube([9,3,wand+2]);      // hier rastet der Unterbau mit der Schublade ein
    usb();
    for (x=[links+18,seite-18],y=[hinten-18,mitte.y-aussen.y/2+18]) translate([x,y,-1]) cylinder(d=10.4,h=1.8);        // Klebefüße 10 mm
} rastfeder(); for (q=platinenloch) translate([q.x,q.y,unterkante-1]) { cylinder(d=2.9,h=4,$fn=32); translate([0,0,4]) cylinder(d1=2.9,d2=1.9,h=.8,$fn=32); } }
stuetzen = [[-50,10],[-30,10],[-10,10],[30,-34]];      // tragen die Platine unter dem Sockel, wenn man ein Bauteil einsteckt. Dort sind unten keine Lötstellen
// Dreieck: die Schräge mit dem Schirm. Das Modul wird von unten an die Schräge geklebt oder geklemmt
module auf_schraege(q) translate([q.x,q.y,deck-(schraeg-q.y)*tan(neigung)]) rotate([neigung,0,0]) children();
module auf_schirm() auf_schraege(schirm) children();
module an_wand(b) translate([b.z>0?seite:links,b.x,buchsenhoch]) rotate([0,b.z*90,0]) children();
// Displayhalter: links zwei feste Haken, rechts zwei Federn entlang der Kante. Das Modul links einhaken, rechts eindrücken
module schirmhalter() auf_schirm() { h=modul.x/2+.3;
    for (y=[-12,12]) { translate([-h-1.8,y-5,-8.4]) cube([1.8,10,8.4-wand+.4]); translate([-h-.1,y-5,-8.4]) cube([1.5,10,1.7]); }
    translate([h,-3,-8.4]) cube([1.6,6,8.4-wand+.4]);
    translate([h,-21,-8.4]) cube([1.6,42,8.4-wand-.5]);
    for (y=[-16,16]) translate([h,y,0]) rotate([0,0,0]) translate([0,-4,0]) rotate([-90,0,0]) linear_extrude(8) polygon([[.1,6.65],[-1.1,6.75],[-1.1,7.1],[.1,8.4]]);
    for (x=[-18,18],s=[-1,1]) translate([x-4,s>0?modul.y/2+.3:-modul.y/2-1.8,-5.5]) cube([8,1.5,5.5-wand+.4]); }
module schirmmodul() auf_schirm() { translate([-modul.x/2,-modul.y/2,-6.5]) cube([modul.x,modul.y,4]); translate([-modul.x/2+2,-modul.y/2+4,-12.5]) cube([modul.x-4,modul.y-8,6.1]); }   // Platine mit Glas, darunter 6 mm für Stecker und Kabel an beliebiger Stelle. Dicke und Steckerhöhe angenommen
// Kamerasäule: steckt mit einem Zapfen 18 mm tief im Deckel, oben sitzt der Kopf auf einem zweiten Zapfen. Beide rasten seitlich ein.
// Im breiten Fuß steht der Adapter vom Flachkabel auf Stifte: Das Kabel kommt gerade von unten, die Drähte gehen gerade nach oben in den Kopf
saeule_y = 51.7; zk = deck+linse-linsentief; rk = 40;      // Mitte des Zapfens, Unterseite und Radius des Kamerakopfs
module federzapfen(b, d, l, t=1.5, f=2.8, haken=.75, rueck=.3) difference() {      // steht auf z=0, Spitze bei l. Haken an den Schmalseiten, 4 mm vor der Spitze
    union() { linear_extrude(l) square([b,d],center=true); for (s=[-1,1]) rotate(s>0?0:180) translate([b/2,0,l-4]) rotate([90,0,0]) linear_extrude(2*f,center=true) polygon([[-.1,0],[haken,rueck],[haken,.8],[-.1,3.6]]); }
    for (s=[-1,1]) rotate(s>0?0:180) { translate([b/2-t-1.2,-f-.8,4]) cube([1.2,2*f+1.6,l]); for (y=[-f-.8,f]) translate([b/2-t-1.2,y,4]) cube([t+3,.8,l]); } }
flach = 38.4;              // hinten ist der Kopf abgeflacht, damit sich das Unterteil an der Säule vorbei nach unten abnehmen lässt
vorne = kopf.y+flach+.2; rueckseite = 60.2; bauch = 36.6;      // Säule vorn und hinten (dort beginnt die Ablage), Fuß vorn
fussbreit = adapter.x+5.2; fusshoehe = adapter.y+12;          // der Fuß richtet sich nach dem Adapter
adapter_z = deck+8.5; adapter_y = bauch+2.4;                  // Unterkante und Vorderseite der Adapterplatine
module schnitt(b, v, z, r=3.5) translate([kopf.x,0,z]) linear_extrude(.5) hull() { for (s=[-1,1]) { translate([s*(b/2-r),v+r]) circle(r=r); translate([s*(b/2-1),rueckseite-1]) circle(r=1); } }
module winkel() difference() {
    union() {
        hull() { schnitt(fussbreit+1.6,bauch-.8,deck,5.8); schnitt(fussbreit,bauch,deck+2,5); }
        hull() { schnitt(fussbreit,bauch,deck+2,5); schnitt(fussbreit,bauch,deck+fusshoehe-2,5); }
        hull() { schnitt(fussbreit,bauch,deck+fusshoehe-2,5); schnitt(26,vorne,deck+fusshoehe+7.5); }
        hull() { schnitt(26,vorne,deck+fusshoehe+7); schnitt(26,vorne,zk+24); schnitt(20,vorne+2,zk+30.5,3); }
        translate([kopf.x,saeule_y,deck+.01]) rotate([180,0,0]) federzapfen(24,9,18);
        translate([kopf.x,vorne+2,zk+23.75]) rotate([90,0,0]) federzapfen(24,7.5,17);
    }
    translate([kopf.x-9,saeule_y-2.5,deck-30]) cube([18,5,40]);                              // Flachkabel
    hull() { translate([kopf.x-9,saeule_y-2.5,deck-.5]) cube([18,5,.1]); translate([kopf.x-9,adapter_y+1.8,deck+2.5]) cube([18,saeule_y+.7-adapter_y,.1]); }
    kammer = adapter.x+.8;
    translate([kopf.x-kammer/2,bauch+2.2,deck+2.4]) cube([kammer,30,fusshoehe-4.4]);        // Kammer des Adapters, hinten offen
    translate([kopf.x-20,bauch+1,adapter_z+adapter.y-stiftreihe-4]) cube([40,3,8]);          // Platz für die Lötstellen der Stifte
    hull() { translate([kopf.x-17,bauch+4,deck+fusshoehe-2.1]) cube([34,rueckseite-bauch-6,.1]); translate([kopf.x-10,vorne+2.4,deck+fusshoehe+7]) cube([20,6,.1]); }
    translate([kopf.x-10,vorne+2.4,deck+fusshoehe+6.9]) cube([20,6,zk+15-deck-fusshoehe-6.9]);     // Drähte zum Kameraboard
    translate([kopf.x-7,vorne-5,zk+8.5]) cube([14,10,6.5]);
    for (s=[-1,1]) translate([kopf.x+s*(kammer/2+.4)-.6,rueckseite-6.6,deck+14]) cube([1.2,2.6,12]);      // hier rastet die Rückwand ein
    for (i=[1:10]) if (deck+10*i<zk-4) if (i*10<fusshoehe-3 || i*10>fusshoehe+8) translate([kopf.x-(i%5==0?6:3.5),(i*10<fusshoehe-3?bauch:vorne)-.6,deck+10*i-.3]) cube([i%5==0?12:7,1.1,.6]);     // Teilung alle 10 mm
}
module adapterhalter() difference() {     // zwei Absätze unten, zwei Nasen oben, gehören zur Säule
    for (s=[-1,1]) translate([kopf.x+s*(adapter.x/2-3)-3.5,bauch+2,0]) { translate([0,0,deck+2]) cube([7,4.6,adapter_z-deck-2]); translate([s<0?0:5.2,0,adapter_z+adapter.y+.4]) cube([1.8,3.5,deck+fusshoehe-1.9-adapter_z-adapter.y-.4]); }
    translate([kopf.x-50,adapter_y-.1,adapter_z]) cube([100,2,adapter.y]); }
module saeule() { winkel(); adapterhalter(); }
// Rückwand des Fußes: drückt mit zwei Leisten auf die Ecken des Adapters. Sie verschwindet hinter der Ablage, die Schlitze lassen Platz für die Drähte
module rueckwand() { b=adapter.x+.4; k=min(1.4,b/2-19.2); difference() {
        translate([kopf.x-b/2,rueckseite-1.2,deck+2.6]) cube([b,1.2,fusshoehe-4.8]);
        for (z=[-3:3:3]) translate([kopf.x,rueckseite-3,adapter_z+adapter.y-stiftreihe+z]) rotate([-90,0,0]) hull() for (s=[-1,1]) translate([s*(b/2-6),0,0]) cylinder(d=1.8,h=5,$fn=24);
        for (x=[-7.5,7.5]) translate([kopf.x+x,rueckseite-3,boden+41.5]) rotate([-90,0,0]) cylinder(d=4,h=5,$fn=24); }      // hier stehen zwei Schrauben der Ablage vor
    for (s=[-1,1]) { translate([kopf.x+s*(b/2-k/2)-k/2,adapter_y+1.8,adapter_z+2]) cube([k,rueckseite-adapter_y-2.4,8]);
        translate([kopf.x+s*(b/2-k/2)-k/2,adapter_y+1.8,adapter_z+adapter.y-4]) cube([k,rueckseite-adapter_y-2.4,3.5]);
        translate([kopf.x+s*(b/2-.55)-.55,rueckseite-7,deck+15]) cube([1.1,6.5,10]); 
        translate([kopf.x+s*b/2,rueckseite-4.2,deck+15]) mirror([s<0?1:0,0,0]) linear_extrude(10) polygon([[-.2,0],[.65,-.3],[.65,-.8],[-.2,-2.6]]); } }
// Der Kopf von unten nach oben: Lichtring, Streifen mit acht LEDs, Kamera in der Mitte, Kameraboard mit den Teilen nach unten, Drähte, Deckel
module an_kopf() translate([kopf.x,kopf.y,zk]) children();
module abflachen() difference() { children(); translate([-50,flach,-5]) cube([100,20,60]); }
module bogenstueck(r0, r1, w) rotate(-w/2) rotate_extrude(angle=w) translate([r0,0]) square([r1-r0,1]);
kopfrast = [35,145,215,325]; trenn = 17.5;       // Trennhöhe von Unterteil und Deckel, zugleich Mitte der USB-Buchsen
streifen_z = 6.5; board_z = 19.2;                 // Unterseite des Streifens (dort sitzen die LEDs), Unterseite des Boards
nutgrund = 4.8;
module seitenschlitz() for (s=[0,180]) rotate(s) translate([30,-11.5,trenn-4.3]) rotate([90,0,90]) linear_extrude(20) translate([11.5,4.3]) eck(23,8.6,3);       // rechts die zwei USB-Buchsen, links dasselbe als Lüftung für die Antenne
module kamerakopf() { an_kopf() { difference() {
    union() {
        difference() { translate([0,0,trenn]) mirror([0,0,1]) abflachen() knopf(2*rk,trenn,3); translate([0,0,streifen_z]) cylinder(r=36.6,h=20); }
        cylinder(r=21.6,h=9);                                                                // Kragen: hält das Licht von der Kamera fern
        for (x=[-1,1],y=[-1,1]) intersection() { translate([x*10.5-3.5,y*17.3-1.7,2]) cube([7,3.4,board_z-6.2]); cylinder(r=streifen_r-streifen.x/2-.4,h=40); }      // darauf liegt der Schlitten
        for (x=[-1,1],y=[-1,1],i=[-1:1]) intersection() { translate([x*10.5+i*2,y*17.3-1.7,board_z-4.3]) keil_x(3.4); cylinder(r=streifen_r-streifen.x/2-.4,h=40); }
        for (i=[0:7]) rotate(i*45) for (s=[-1,1]) let (r=streifen_r+s*streifen.x/2) { translate([s>0?r+.15:21,-2.5,streifen_z-1]) cube([s>0?36.9-r-.15:r-21.15,5,2.6]); translate([s>0?r-.7:r-1,-2.5,streifen_z+.7]) cube([1.7,5,.9]); }     // Nasen über dem Streifen
    }
    for (i=[0:7]) translate([0,0,3]) rotate(i*45-20) rotate_extrude(angle=40) translate([streifen_r-streifen.x/2+.8,0]) square([streifen.x-1.6,streifen_z-2.9]);      // Felder: der Streifen liegt innen und außen auf
    translate([0,0,-1]) rotate_extrude() translate([22.9,0]) square([13.4,nutgrund+1]);              // Nut für den Lichtring
    for (i=[0:7]) rotate(i*45+22.5) translate([0,0,1.2]) scale([1,1,1.4]) bogenstueck(36.1,37,10);
    translate([0,0,-.1]) cylinder(r1=14,r2=9.6,h=5.1); translate([kamera_x,0,0]) { translate([-4.25,-4.25,4]) cube([8.5,8.5,20]); }
    translate([-kameraweg-4.5+kamera_x,-4.6,linsentief+kamera.z-kamera.z]) cube([2*kameraweg+9,9.2,20]);     // Mulde: die Kamera lässt sich längs verschieben
    translate([-40,-9,linsentief+2.2]) cube([80,18,20]);                              // Platz für das Kabel der Kamera
    seitenschlitz();
    translate([-7.4,30,8.2]) cube([14.8,12,20]);                                             // Drähte aus der Säule, nach oben offen
    for (w=kopfrast) rotate(w) translate([0,0,8]) difference() { scale([1,1,15]) bogenstueck(36,38.7,24); scale([1,1,15]) bogenstueck(36,37.9,20); }
  }
  for (w=kopfrast) rotate(w) { translate([0,0,13.7]) scale([1,1,11.6]) bogenstueck(36.6,37.9,20); rotate(-9) rotate_extrude(angle=18) polygon([[37.8,22.3],[38.55,22.5],[38.55,23],[37.8,25.3]]); } } }
module keil_x(b) translate([0,b,0]) rotate([90,0,0]) linear_extrude(b) polygon([[-1,-.1],[0,.8],[1,-.1]]);
module kopfdeckel() an_kopf() difference() {
    union() { difference() { abflachen() translate([0,0,trenn+.1]) knopf(2*rk,12.9,6); translate([0,0,trenn-1]) cylinder(r=38.1,h=9.1); translate([0,0,trenn+8]) cylinder(r1=38.1,r2=35,h=3); translate([0,0,trenn+12.6]) rotate_extrude() translate([24,0]) square([.8,1]); }
        for (x=[-1,1],y=[-1,1]) translate([x*10.5-3,y*17-1.2,board_z-1.45]) cube([6,2.4,trenn+13.1-board_z]);          // drückt den Schlitten auf seine Zähne
        intersection() { translate([-14.2,21,trenn+.5]) cube([28.4,flach-21,11.5]); cylinder(r=rk-.5,h=40); } }
    translate([-12.15,22.9,19.85]) cube([24.3,30,7.8]);                                     // Zapfen der Säule
    for (s=[-1,1]) translate([s*13.2-2,23.8,20.4]) cube([4,3.8,6.7]);
    for (w=kopfrast) rotate(w) translate([0,0,22]) scale([1,1,2.6]) bogenstueck(37,43,20);        // hier rasten die Federn ein, sichtbar als Schlitz
    for (w=[0:15:345]) rotate(w) translate([13,0,20]) hull() { cylinder(d=1.6,h=20,$fn=20); translate([6.5,0,0]) cylinder(d=1.6,h=20,$fn=20); }       // warme Luft steigt hier hinaus
    seitenschlitz();
}
// Schlitten: hält das Kameraboard an den Kanten. Nur dieses kleine Teil ist an das Board angepasst. Er liegt auf Zähnen im Raster von 2 mm und lässt sich so in Längsrichtung versetzen
board_x = 33.2;            // hier endet das Board auf der Seite der USB-Buchsen, von der Mitte des Kopfs aus
federort = [0, 21.5];
module schlitten() an_kopf() translate([schlittenweg,0,0]) { l=board.x; b=board.y; sp=.2; difference() {
    intersection() { union() {
        for (s=[-1,1]) translate([board_x-l-1.6,s>0?b/2-.9:-b/2-1.5,board_z-2]) cube([l+3.2,2.4,3.6+board.z]);
        translate([board_x-l-1.7,-b/2-1.5,board_z-2]) cube([1.5,b+3,3.6]);                    // Anschlag am Ende mit der Antenne
        for (s=[-1,1]) translate([board_x+sp,s>0?11.8:-b/2-1.5,board_z-2]) cube([1.4,b/2+1.5-11.8,3.6]);      // Anschlag neben den USB-Buchsen
        for (s=[-1,1]) translate([-15.5,s>0?b/2+.5:-19,board_z-4]) cube([31,19-b/2-.5,2.4]);
        for (s=[-1,1]) translate([federort[1]-5.5,s>0?b/2-.9:-b/2-1.5,board_z-4]) cube([11,2.4,3]);
        for (s=[-1,1]) translate([federort[1]-5.5,s>0?b/2+.5:-b/2-2.6,board_z-4]) cube([11,2.1,2.4]); }
        cylinder(r=36.2,h=60); }
    translate([board_x-l-sp,-b/2-sp,board_z]) cube([l+2*sp,b+2*sp,20]);
    for (s=[-1,1],r=[-1,1],i=[0:8]) translate([r*(i*2+.5),s*17.3-3,board_z-4.2]) keil_x(6);
    for (s=[-1,1],x=federort) translate([x-3.8,s>0?b/2-1.2:-b/2-2.1,board_z-2.8]) cube([7.6,3.3,20]); }      // Platz für die Federn
    for (s=[-1,1],x=federort) translate([x-3,0,board_z]) mirror([0,s<0?1:0,0]) rotate([90,0,90]) linear_extrude(6) polygon([[b/2+.2,-3.2],[b/2+1.2,-3.2],[b/2+1.2,board.z+1.9],[b/2+.25,board.z+1.9],[b/2-.35,board.z+.75],[b/2-.35,board.z+.2],[b/2+.2,board.z+.1]]); }
// Gekaufte Teile, nur zur Ansicht und zum Prüfen
module kameraboard() an_kopf() translate([schlittenweg+board_x,0,board_z]) { translate([-board.x,-board.y/2,0]) difference() { cube([board.x,board.y,board.z]); for (i=[0:19],s=[0,1]) translate([1.2+2.54*i,s>0?board.y-.95:.95,-1]) cylinder(d=1,h=5,$fn=12); } }
module boardteile() an_kopf() translate([schlittenweg+board_x,0,board_z]) { translate([-board.x+6,-9,-3.2]) cube([19.5,18,3.2]); for (s=[-1,1]) translate([-6.7,s*4.8-4.5,-3.3]) cube([7.4,9,3.3]); }
module boardstecker() an_kopf() translate([schlittenweg+board_x,0,board_z]) translate([-stecker_x,-8,-2]) cube([4.5,16,2]);
module kameramodul() an_kopf() translate([kamera_x,0,linsentief]) { translate([-kamera.x/2,-kamera.y/2,.1]) cube(kamera); translate([0,0,-2.4]) cylinder(d=7,h=3); 
    m=schlittenweg+board_x-stecker_x-kamera_x; u=board_z-3.6-linsentief;      // das Kabel läuft unter dem Funkmodul zum Stecker
    hull() { translate([4,-3.5,kamera.z-.2]) cube([.5,7,.2]); translate([5.2,-3.5,kamera.z+.6]) cube([.2,7,.2]); } hull() { translate([5.2,-3.5,kamera.z+.6]) cube([.2,7,.2]); translate([m-.15,-6,u-.2]) cube([.1,12,.2]); } translate([m-.15,-6,u-.2]) cube([.1,12,1.8]); }
// Streifen mit acht LEDs: flach auf den Feldern, dazwischen ein Bogen nach oben, weil die LEDs am Streifen weiter auseinander sitzen als im Ring. So muss man nichts trennen und nichts löten
flachstueck = 11;
module bogen_stueck(t) { a=[streifen_r,flachstueck/2]; e=[streifen_r*cos(45)+flachstueck/2*sin(45),streifen_r*sin(45)-flachstueck/2*cos(45)]; q=a+(e-a)*t; translate([q.x,q.y,streifen_z+.1+bogenhoch*sin(180*t)]) rotate([0,0,45*t]) translate([-streifen.x/2,-.05,0]) cube([streifen.x,.1,.4]); }
bogenhoch = 7.6;
module ledstreifen() an_kopf() for (i=[0:7]) rotate(i*45) { translate([streifen_r-streifen.x/2,-flachstueck/2,streifen_z+.1]) cube([streifen.x,flachstueck,.4]); if (i<7) for (n=[0:9]) hull() { bogen_stueck(n/10); bogen_stueck((n+1)/10); } }
module leds() an_kopf() for (i=[0:7]) rotate(i*45) translate([streifen_r-2.5,-2.5,streifen_z-1.6]) cube([5,5,1.7]);
// Adapter: Platine, Stiftleiste mit aufgesteckten Drähten, Stecker unten
module an_adapter() translate([kopf.x,adapter_y,adapter_z]) children();
module adapterplatte() an_adapter() difference() { translate([-adapter.x/2,0,0]) cube([adapter.x,1.6,adapter.y]); for (s=[-1,1]) translate([s*(adapter.x/2-4.5),-1,8]) rotate([-90,0,0]) cylinder(d=3.2,h=4,$fn=24); }
module adapterstecker() an_adapter() { translate([-19.05,1.6,adapter.y-stiftreihe-2.54]) cube([38.1,2.5,5.08]); translate([-11,1.6,3.5]) cube([22,2,5.5]); }
module steckdraehte() an_adapter() { for (i=[0:14],r=[-1,1]) translate([-17.78+2.54*i,4.15,adapter.y-stiftreihe+r*1.27]) translate([-1.2,0,-1.2]) cube([2.4,14,2.4]); translate([-18,-1.4,adapter.y-stiftreihe-3]) cube([36,1.4,6]); }
module kabelweg() { translate([0,0,0]) hull() { translate([kopf.x-8,saeule_y-.2,deck-20]) cube([16,.4,20]); } hull() { translate([kopf.x-8,saeule_y-.2,deck-.2]) cube([16,.4,.2]); translate([kopf.x-8,adapter_y+2.4,adapter_z+2.9]) cube([16,.4,.2]); }
    translate([kopf.x-7,vorne+2.8,zk]) cube([14,5,14]); translate([kopf.x-6,kopf.y+24,zk+9]) cube([12,22.8,5]); 
    hull() { translate([kopf.x-15,adapter_y+10,deck+fusshoehe-3]) cube([30,8,.1]); translate([kopf.x-8,vorne+2.8,deck+fusshoehe+7]) cube([16,5,.1]); } }
// Auflicht: acht einzeln schaltbare Felder rund um die Linse, bis zum Rand des Kamerakopfs. Innen hohl, damit sich das Licht verteilt.
// Zum Fotografieren weiß, danach als Signal: grün = in Ordnung, gelb = teilweise, rot = defekt
module ring() an_kopf() difference() { union() { rotate_extrude() translate([23.1,.2]) square([12.9,3.4]);
    for (i=[0:7]) rotate(i*45+22.5) translate([0,0,1.5]) scale([1,1,.8]) bogenstueck(35.9,36.45,6); }
    for (i=[0:7]) { rotate(i*45+22.5) translate([0,0,-1]) scale([1,1,6]) bogenstueck(34.3,35,26); rotate(i*45+22.5) translate([22.7,-.4,1]) cube([14,.8,5]);      // Federn am Rand, Schlitze trennen die Felder
        translate([0,0,1.6]) rotate(i*45-14) rotate_extrude(angle=28) translate([24.6,0]) square([8.6,5]); } }
// Seitenlicht: vier Säulen, die LED sitzt 37 mm über Oberseite und Sockel. Tiefer werfen die Deckel des SMD-Kopfs Schatten auf ihre eigenen Bauteile:
// (Höhen der Rechnung ab der früheren, 11 mm tieferen Oberseite) bei 16,7 mm kam bei keiner SMD-Bauform Licht an, bei 48 mm bei allen außer den kleinsten Chips (0603 bis 1210), für die das Ringlicht genügt.
leuchtort = [for (x=[-1,1],y=[0,1]) [kopf.x+x*49, kopf.y+17-y*streifen.y, 0]];
lichthub = 20.3;           // so viel höher als dicht über dem Bauteil, die Oberseite liegt schon auf Sockelhöhe
// Je Seite eine Säule mit Arm. Darin klebt ein Stück Streifen mit zwei LEDs im Abstand 33,3 mm schräg auf einem Keil, sie schauen zum Bauteil.
// Vorn bleibt der Platz für die Hand frei. Die LEDs sitzen 37 mm über der Oberseite. Hinten ist der Streifen umgelegt, dort treffen seine Lötflächen auf die Drähte aus dem Schacht
armhoch = 43; armunten = 30.8; armlang = streifen.y; saeule = 14; hinterlicht = [for (l=leuchtort) if (l.y>kopf.y) l];
module je_seite() for (l=hinterlicht) translate([l.x,l.y,deck]) rotate(l.x<kopf.x?0:180) translate([0,l.x<kopf.x?0:armlang,0]) { $hinten = l.x<kopf.x; $keil = $hinten?-armlang-3:12-armlang; children(); }   // x zeigt zum Bauteil
lichtneigung = 25;         // so weit schauen die LEDs nach unten. Genau zum Bauteil wären es 33
module geneigt() je_seite() translate([0,0,37]) rotate([0,lichtneigung,0]) children();      // Ursprung in der LED-Mitte auf der Platine
fusshoch = 7.5; fussort = [for (s=[-1,1], y=[15,28]) [kopf.x+s*53.5, kopf.y+y]];      // vorn ein fester Haken, hinten eine Feder: vorn einhaken, hinten eindrücken
// Schacht für vier dünne Drähte von J4 und J5
kabelort = [3, 8.8];       // so weit liegt der Schacht von der LED-Mitte entfernt: nach außen und nach vorn
module kabelschlitz(i=0) for (l=hinterlicht) translate([l.x+(l.x<kopf.x?-1:1)*kabelort.x,l.y-kabelort.y]) square([3.2+2*i,6+2*i],center=true);
module fuss() difference() { for (s=[-1,1]) hull() { for (q=[[6,9],[28,11]]) translate([kopf.x+s*53.5,kopf.y+q.x,deck]) knopf(q.y,fusshoch,1.5); translate([kopf.x+s*49,kopf.y+17,deck]) knopf(13,fusshoch,1.5); }
    for (q=fussort) if (q.y>kopf.y+20) translate([q.x-3.4,q.y-2,deck-1]) cube([6.8,3.9,fusshoch-.5]);
    translate([kopf.x,kopf.y,deck-1]) linear_extrude(3) kopfumriss(-1.6); }
module fusshaken() for (q=fussort) if (q.y>kopf.y+20) { translate([q.x-2.5,q.y-.6,deck-5.4]) cube([5,1.2,fusshoch+4.4]); translate([q.x,q.y,deck-wand]) keil(5, [[.5,-.1],[1.25,-.3],[1.25,-.7],[.5,-3]]); }
    else { translate([q.x-3,q.y-1,deck-wand-1.8]) cube([6,2,wand+2.3]); translate([q.x-3,q.y-3,deck-wand-1.8]) cube([6,2.5,1.65]); }
module fussschlitze() for (q=fussort) if (q.y>kopf.y+20) translate([q.x-2.75,q.y-1.5,deck-9]) cube([5.5,2.25,20]); else translate([q.x-3.25,q.y-1.75,deck-9]) cube([6.5,3.75,20]);
module halter() intersection() {       // schräger Keil hinter dem Streifen, unten eine Rinne für den Draht, der von vorn zurückläuft
    difference() { je_seite() translate([-5.8,$keil,armunten+1]) cube([6.4,armlang-9,armhoch-armunten-1.6]); je_seite() translate([-6.2,-60,armunten+1.3]) cube([2.8,80,2.4]);
        je_seite() for (y=[-10.5,-19.5]) translate([-7,$hinten?y-3.2:-armlang-y-3.2,armhoch-5.6]) cube([2.9,6.4,9]); }       // Platz für die Federn des Deckels
    geneigt() translate([-20.5,-60,-20]) cube([20,80,40]); }
module leuchten() { difference() { halter(); translate([0,0,deck]) linear_extrude(38) kabelschlitz(2.4); } leuchtkoerper(); fusshaken(); }
module leuchtkoerper() difference() {
    union() { fuss();
    for (l=hinterlicht) translate([l.x,l.y,deck]) {
        translate([0,0,-3]) hull() { translate([0,1.5,0]) cylinder(d=saeule,h=3+armhoch); translate([(l.x<kopf.x?-1:1)*kabelort.x,-kabelort.y-2,0]) cylinder(d=saeule-2*kabelort.x,h=3+armhoch); }
        translate([0,0,armhoch]) rotate([180,0,0]) hull() { translate([0,-1.5,0]) cylinder(d=saeule,h=armhoch-armunten); translate([0,armlang,0]) knopf(saeule,armhoch-armunten,1.4); } } }
    for (l=hinterlicht) translate([l.x,l.y,deck]) {
        translate([0,0,armunten+1.4]) hull() { translate([0,1.5,0]) cylinder(d=saeule-3,h=30); translate([0,-armlang,0]) cylinder(d=saeule-3,h=30); } }
    geneigt() for (y=[0,-armlang]) translate([2.6,y-4,-2.3]) cube([9,8,4.6]);      // Fenster
    profil(0);
    translate([0,0,deck-4]) linear_extrude(40) kabelschlitz();
    for (l=hinterlicht, y=[-10.5,-19.5]) translate([l.x+(l.x<kopf.x?-6.05:5.4),l.y+y-3,deck+armhoch-4.4]) cube([.65,6,1.5]);      // hier rastet der Deckel ein
}
module armdeckel() for (l=hinterlicht) translate([l.x,l.y,deck+armhoch]) {
    for (y=[-10.5,-19.5]) translate([0,y,0]) rotate(l.x<kopf.x?90:-90) { translate([-2.5,4.45,-4.9]) cube([5,.95,5]); keil(5, [[5.3,-2.95],[5.8,-3.15],[5.8,-3.6],[5.3,-4.9]]); }
    hull() { translate([0,1.5,0]) knopf(saeule,2,1.4); translate([0,-armlang,0]) knopf(saeule,2,1.4); }
    translate([l.x<kopf.x?2.2:-4.8,-24,-1.5]) cube([2.6,18,2]); }      // Leiste, hält den Streifen oben am Keil
module streiflicht() geneigt() for (y=[0,-armlang]) translate([4.9,y-3.9,-2.2]) cube([1,7.8,4.4]);
// Streifen mit zwei LEDs, der Kleber hält ihn am Keil. Vorn knapp hinter der LED abgeschnitten, hinten an der Trennstelle, dieses Ende ist nach hinten umgelegt
module seitenstreifen(raus=0) geneigt() translate([0,0,raus]) { h=$hinten?0:-armlang; v=$hinten?-armlang:0; e=$hinten?1:-1; b=streifen.x;
    hull() for (y=[h+e*2.9,v-e*3.5]) translate([-.4,y-.05,-b/2]) cube([.4,.1,b]);
    translate([-1.3,h+e*2.9,-b/2]) rotate([0,0,$hinten?0:180]) rotate_extrude(angle=180) translate([.9,0]) square([.4,b]);
    hull() for (y=[h+e*2.9,h-e*6.5]) translate([-2.6,y-.05,-b/2]) cube([.4,.1,b]);
    for (y=[0,-armlang]) translate([0,y-2.5,-2.5]) cube([1.6,5,5]); }
// Rechteck: Wechselkopf
// eben mit dem Deckel, nur um den Hebel eine Mulde. Links ein Ansatz, weil der umgelegte Hebel über die Platte hinausreicht
mulde = [[-45.5,-13.2], [-22,2]]; muldentief = 8; fingerplatz = 9;   // neben dem Sockel reicht die Mulde bis hierher nach hinten: 17 mm neben dem Hebel für den Finger
module kopfumriss(i) offset(delta=-i) { eck(kopfmass.x,kopfmass.y,1.3); translate([-46.5,-14]) square([10,fingerplatz+15]); }
ansatztief = 10.5;         // so tief reicht der Ansatz links, darunter sitzt eine Schraubsäule der Platine
rastort = 23;              // hier rasten die Federn der gelben Platte ein, von der Mitte aus
falz = 1.2;                // so dick ist der Rand der gelben Platte, der auf dem Deckel aufliegt, eben mit der Oberseite
module kopfkoerper(i, oben, tief) { translate([0,0,deck-tief]) linear_extrude(tief+oben) offset(delta=-i) eck(kopfmass.x,kopfmass.y,1.3); translate([0,0,deck-ansatztief-(i>0?0:.3)]) linear_extrude(ansatztief+.3+oben-(i>0?.3:0)) kopfumriss(i); }
// Die fünf M3 x 6 der SMD-Platte stehen unten 1,9 mm unter die Oberseite vor und greifen hier ein: Sie nehmen die Kraft beim Stecken der USB-C-Kabel auf.
// 0,25 mm Spiel, der Sockel selbst hat 0,35 mm: Die Schrauben tragen, bevor der Sockel anstößt
zapfen = [[-23.5,18.5],[-23.5,-18.5],[23.5,18.5],[23.5,-18.5],[0,19]]; zapfenloch = 3.5; zapfentief = 2.4;
module zapfenloecher() for (z=zapfen) translate([z.x,z.y,deck]) { translate([0,0,-zapfentief]) cylinder(d=zapfenloch,h=9); translate([0,0,-.5]) cylinder(d1=zapfenloch,d2=zapfenloch+1.1,h=.55); }
module kopfplatte() translate([kopf.x,kopf.y,0]) { difference() {
    union() { kopfkoerper(.3, 0, 12); translate([lehrenmitte-5-kopf.x,lehrenkante-6-kopf.y,deck-14.7]) cube([9.6,8,10]); translate([0,0,deck-falz+.05]) linear_extrude(falz-.05) kopfumriss(-1.2); }
    translate([-30,-11.8,deck-10]) cube([56.3,23.6,20]);          // Sockel
    translate([-27,-10,deck-20]) cube([50,20,20]);                // Kontakte nach unten
    translate([(mulde[0].x+mulde[1].x)/2,(mulde[0].y+mulde[1].y)/2,deck-muldentief]) linear_extrude(20) eck(mulde[1].x-mulde[0].x,mulde[1].y-mulde[0].y,2.5);
    translate([mulde[0].x,mulde[0].y,deck-muldentief]) linear_extrude(20) offset(2.5) offset(-2.5) square([14.7,fingerplatz-mulde[0].y]);
    for (x=[-rastort,rastort],s=[0,180]) rotate(s) translate([x-6,19.1,deck-20]) cube([12,3.5,17]);
    translate([-kopf.x,-kopf.y,0]) lehre(); zapfenloecher();
    for (i=[0:10]) translate([-25+5*i-.25,-22,deck-.5]) cube([.5,i%2==0?6:4,1]); }                                    // Maßstab 50 mm, Teilung 5 mm: damit misst die Kamera
    for (x=[-rastort,rastort],s=[0,180]) rotate(s) translate([x,0,0]) { translate([-5,20.2,deck-16]) cube([10,1.5,13.5]); keil(10, [[21.6,deck-12.1],[22.5,deck-12.9],[22.5,deck-13.4],[21.6,deck-15.8]]); } }
module hebelflach(w=90) translate([kopf.x-25.4,kopf.y-10.3,deck-2.5]) rotate([0,-w,0]) { translate([-1,-.8,0]) cube([2,1.6,12]); translate([-1.6,-2.3,11]) cube([3.2,4.6,5]); }
// nur zur Ansicht und zum Prüfen: SMD-Kopf im Sockel, Platine 2,5 mm über der Oberseite
smdauf = false; kopfda = true;      // ohne Kopf sieht man das Bauteil von oben
module smdoben(n="gross") translate([kopf.x,kopf.y,deck+2.5]) { translate([0,0,1.6]) deckel(n); difference() { translate([-27,-22,0]) cube([54,44,1.6]); translate([-40,-13.6,-1]) cube([18.5,6.6,4]); }
    for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-2.4]) cube([40.64,2.54,2.4]); for (x=[-23.5,23.5],y=[-18.5,18.5]) translate([x,y,-2.4]) cylinder(d=6.3,h=2.4,$fn=6); translate([0,19,-2.4]) cylinder(d=6.3,h=2.4,$fn=6); for (z=zapfen) translate([z.x,z.y,-4.4]) cylinder(d=3,h=4.4); }
// Taste: Kappe mit Rand, darunter ein Halter mit einem üblichen Taster 6 x 6 x 5 mm. Der Halter rastet hinter vier Federn ein
module taste() auf_schraege(taster) { translate([0,0,-3]) knopf(22,6.5,2); translate([0,0,-4.2]) cylinder(d=25,h=1.6); }
module tastenkragen() auf_schraege(taster) { translate([0,0,-9.2]) difference() { cylinder(r=14.2,h=9.2-wand+.3); translate([0,0,-1]) cylinder(r=13,h=20); }
    for (w=[45:90:315]) rotate(w) { translate([0,0,-12.4]) scale([1,1,12.4-wand+.3]) bogenstueck(14.5,15.8,36); rotate(-18) rotate_extrude(angle=36) polygon([[14.6,-11.35],[13.8,-11.5],[13.8,-11.8],[14.6,-12.4]]); } }
module tastenhalter() auf_schraege(taster) difference() { translate([0,0,-11.3]) cylinder(r=14.1,h=2); for (x=[-3.25,3.25],y=[-2.25,2.25]) translate([x,y,-12]) cylinder(d=1.4,h=4,$fn=16); }
module taster6() auf_schraege(taster) { translate([-3,-3,-9.3]) cube([6,6,3.5]); translate([0,0,-9.3]) cylinder(d=3.5,h=5); }

// Summer 12 x 9,5 mm (TMB12A05), wird von unten in vier Federn gedrückt, die Beinchen schauen nach unten. Neben den Lüftungsschlitzen hört man ihn gut
summerort = [38, 37]; summermass = [12, 9.5]; summerluft = 1.5;      // 1,5 mm Luft über dem Schallloch
module an_summer() translate([summerort.x,summerort.y,deck-wand-summerluft-summermass.y]) children();
module summer() an_summer() { difference() { cylinder(d=summermass.x,h=summermass.y); translate([0,0,summermass.y-1]) cylinder(d=2,h=2,$fn=24); } for (s=[-3.8,3.8]) translate([s,0,-3]) cylinder(d=.6,h=3.1,$fn=16); }
module summerhalter() an_summer() difference() { union() {
        rotate_extrude() polygon([[6.15,-.15],[5.65,-.3],[5.65,-.7],[6.4,-1.6],[7.5,-1.6],[7.5,summermass.y+summerluft+.3],[6.15,summermass.y+summerluft+.3]]);
        for (w=[45:90:315]) rotate(w) translate([4.6,-.6,summermass.y+.1]) cube([1.9,1.2,summerluft+.2]); }      // Anschlag oben
    for (w=[0,90]) rotate(w) translate([-9,-1.5,-2]) cube([18,3,summermass.y+summerluft+2.05]); }
// Ablage: SMD-Kopf und Deckel stehen hinten am Gehäuse, die gelbe Seite nach vorn. Alle vier Magnete jedes Deckels ziehen an Stahlschrauben M3,
// die Magnetringe rasten in vier Mulden ein. Die Schrauben liegen 1,2 mm tiefer, damit der Deckel fester an seiner Platine hält als an der Ablage.
faecher = [mitte.x-31, mitte.x+31]; boden = 16.5;
schraubort = [for (f=faecher, x=[-23.5,23.5]) [f+x, boden+4.5]];        // gehen durch die Rückwand und halten die Ablage
haftort = concat(schraubort, [for (q=schraubort) [q.x, q.y+37]]);         // die oberen vier sitzen nur in der Ablage
ruecken = 5; rastung = 1.2; haftluft = 1.2; ablagehoch = 64; randhoch = 50;
module schraublocher(d) for (q=schraubort) translate([q.x,56,q.y]) rotate([-90,0,0]) cylinder(d=d,h=12,$fn=32);
module an_ablage(q, y) translate([q.x,hinten+y,q.y]) rotate([-90,0,0]) children();
module ablage() difference() {
    intersection() { translate([mitte.x,hinten-3,0]) linear_extrude(ablagehoch) hull() { translate([-63,-3]) square([126,4]); for (x=[-57,57]) translate([x,19]) circle(r=6); }
    union() {
        translate([mitte.x-63,hinten,boden-2]) cube([126,ruecken,ablagehoch-boden+2]);      // liegt an der Rückwand
        translate([mitte.x-63,hinten-2.7,deck]) cube([126,3,ablagehoch-deck]);              // Lippe auf der Oberseite, gibt den oberen Schrauben Halt
        for (q=haftort) if (q.y>deck && abs(q.x-kopf.x)>20) translate([q.x,hinten-5.6,q.y]) rotate([-90,0,0]) { translate([0,0,0]) cylinder(d1=5,d2=7,h=1.5); translate([0,0,1.5]) cylinder(d=7,h=2); }      // Kappen über den Schraubenspitzen
        translate([mitte.x-63,hinten,boden-2]) cube([126,22,2]);
        translate([mitte.x-63,hinten+20,boden-2]) cube([126,2,randhoch-boden+2]);           // schützt die Stifte
        for (x=[mitte.x-62,mitte.x,mitte.x+62]) translate([x-1,hinten,boden-2]) cube([2,22,randhoch-boden+2]);
    } }
    schraublocher(3.3);
    for (q=haftort) { an_ablage(q, ruecken-rastung) cylinder(d1=9.4, d2=10, h=rastung+.01); an_ablage(q, ruecken-rastung-haftluft-1.65) cylinder(d=6, h=9); }
    for (q=haftort) if (q.y>deck) an_ablage(q, -5.1) cylinder(d=2.6, h=9, $fn=32);
}
module ablageschrauben() for (q=haftort) an_ablage(q, ruecken-rastung-haftluft-1.65) { cylinder(d=5.5,h=1.65,$fn=32); translate([0,0,-6]) cylinder(d=2.5,h=6.1,$fn=24); }     // M3 x 6, Kern
// nur zur Ansicht und zum Prüfen: Deckel in der Ablage, links mit Platine und Stiften
module im_fach(f) translate([f,hinten+ruecken-rastung+4.5,boden+23]) rotate([90,0,0]) children();
module deckel(n) { translate([0,0,3]) rotate([180,0,0]) import(str("../koepfe/smd/druck/deckel-",n,".stl")); for (x=[-23.5,23.5],y=[-18.5,18.5]) translate([x,y,3]) difference() { cylinder(d=9,h=1.5); translate([0,0,-1]) cylinder(d=6.1,h=9); } }
module deckelschrift(n) translate([0,0,3.02]) rotate([180,0,0]) import(str("../koepfe/smd/druck/deckel-",n,"-schrift.stl"));
module magnete() for (f=faecher) im_fach(f) for (x=[-23.5,23.5],y=[-18.5,18.5]) translate([x,y,2.5]) cylinder(d=6,h=2);
module deckelgelb() { im_fach(faecher[0]) deckel("klein"); im_fach(faecher[1]) deckel("gross"); }
module deckelschwarz() { im_fach(faecher[0]) deckelschrift("klein"); im_fach(faecher[1]) deckelschrift("gross"); im_fach(faecher[0]) for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-4.1]) cube([40.64,2.54,2.5]); }
module smdplatte() im_fach(faecher[0]) translate([-27,-22,-1.6]) cube([54,44,1.6]);
module smdstifte() im_fach(faecher[0]) for (y=[-7.62,7.62],i=[0:15]) translate([-19.37+i*2.54,y-.32,-9.6]) cube([.64,.64,8]);

// Biegelehre: Mulde hinter der Hebelmulde, zur Kamerasäule hin. Bauteil flach mit der Schrift nach oben einlegen, Beinchen in den Kamm, vorn nach unten biegen.
// Am Boden der Hebelmulde bündig abschneiden. Danach liegt das Bauteil an Kontakt 1 bis 3 auf dem Sockel, immer gleich weit von der Kamera
lehrenkante = 19;          // hier werden die Beinchen gebogen, zugleich das hintere Ende der Hebelmulde
lehrenweg = 4.5;           // vom Knick bis zum Gehäuse des Bauteils, dort laufen die Beinchen von 1,27 auf 2,54 mm auseinander
lehrentief = 3.5;          // Bett für den Körper. Die Beinchen kommen bei TO-92 und TO-220 rund 2,4 mm über der Unterseite heraus
bett = [-70.1, -59.6, lehrenkante+lehrenweg, 39.6];      // links, rechts (Wand des Sockels), vorn, hinten: ein TO-220 mit 10,4 x 16 mm passt hinein
lehrenmitte = (bett[0]+bett[1])/2;
module lehrenblock() translate([bett[0]-1.6,kopf.y+22.5,deck-lehrentief-2]) cube([bett[1]-bett[0]+3.2,bett[3]+1.6-kopf.y-22.5,lehrentief+1]);
module lehre() { translate([0,0,deck]) {
    translate([bett[0],bett[2],-lehrentief]) cube([bett[1]-bett[0],bett[3]-bett[2],10]);
    translate([lehrenmitte-3.9,lehrenkante+1.6,-1.5]) cube([7.8,lehrenweg,10]);                    // Auflage der Beinchen, ihre Stufe ist der Anschlag für den Körper
    for (s=[-1:1]) translate([lehrenmitte+2.54*s,lehrenkante+2,0]) rotate([90,0,0]) linear_extrude(3) polygon([[-.3,-1.9],[.3,-1.9],[.85,.1],[-.85,.1]]);      // Kamm
    translate([lehrenmitte-3.9,lehrenkante-4.5,-13.5]) cube([7.8,4.5,20]); } }                     // Tasche für die Beinchen, tiefer als die Hebelmulde
// nur zum Prüfen: Körper und Beinchen, y=0 am Austritt der Beinchen, Schrift oben. wo = Mitte, Unterseite
module pruefling(b, l, h, raster, bein) { translate([-b/2,0,0]) cube([b,l,h]); for (s=[-1:1]) { hull() { translate([raster*s-.25,-.1,2.1]) cube([.5,.2,.5]); translate([2.54*s-.25,1.6-lehrenweg,2.1]) cube([.5,.2,.5]); }
    translate([2.54*s-.25,-lehrenweg-.6,2.1]) cube([.5,2.5,.5]); translate([2.54*s-.25,-lehrenweg-.6,2.6-bein]) cube([.5,.5,bein]); } }

// Unterbau mit Schublade für Pico-Kopf und ESP-Kopf. Rastet mit vier Haken im Boden ein, das Gerät geht auch ohne.
// Kein Griff: links hineindrücken, dann kommt die Schublade rechts heraus, und umgekehrt
fach = true; auszug = 0; kopfdrin = true;
fachhoch = 23; breit = 106.8; lang = aussen.x-2*sockelsprung;      // Schublade so lang wie das Gerät
boardkopf = [62, 46]; stiftlang = 8.6;                              // angenommen, die Platine ist noch nicht gezeichnet: 8,6 Stifte + 1,6 Platine + 8,5 Buchsenleiste
module an_haken() for (s=[0,180], x=[-30,30]) translate([mitte.x,mitte.y,0]) rotate(s) translate([x,0,0]) children();
module unterbau() {
    difference() { klotz(-fachhoch, 0, sockelsprung);
        translate([mitte.x-100,mitte.y-53.8,-fachhoch+1.6]) cube([200,107.6,40]);
        for (s=[0,180]) translate([mitte.x,mitte.y,0]) rotate(s) translate([-lang/2+2.4,55,-fachhoch+1.6]) cube([lang-4.8,3.1,40]);
        an_haken() translate([-7,50,-fachhoch+1.6]) cube([14,8.1,40]);
        for (s=[0,180]) translate([mitte.x,mitte.y,0]) rotate(s) { translate([-10.4,53,-fachhoch+1.6]) cube([20.8,3,40]); }
        for (x=[-1,1],y=[-1,1]) translate([mitte.x+x*(lang/2-13),mitte.y+y*47.5,-fachhoch-1]) cylinder(d=10.4,h=1.8); }       // Klebefüße
    an_haken() { translate([-4,54.4,-fachhoch+1]) cube([8,1.6,fachhoch+4.2]); translate([-4,0,0]) rotate([90,0,90]) linear_extrude(8) polygon([[54.7,wand+.2],[53.5,wand+.4],[53.5,wand+.9],[54.7,wand+2.6]]); }
    for (s=[0,180]) translate([mitte.x,mitte.y,0]) rotate(s) { translate([-10.5,53.8,-fachhoch+2]) cube([20,1.2,fachhoch-3]); translate([-10.5,53.8,-fachhoch+1]) cube([2,1.2,fachhoch-2]);     // Feder, hält die Schublade in der Mitte
        translate([7,53.9,-fachhoch+4]) rotate([0,0,0]) linear_extrude(14) polygon([[-1.6,0],[-.4,-.95],[.4,-.95],[1.6,0]]); }
}
module schublade() translate([mitte.x+auszug,mitte.y,-fachhoch+2]) { h=fachhoch-2.4; difference() {
        translate([0,0,0]) linear_extrude(h) eck(lang,breit,1.5);
        translate([0,0,1.6]) linear_extrude(h) { for (s=[-1,1]) translate([s*fachmitte,-breit/2+2+(boardkopf.y+1)/2]) eck(boardkopf.x+1,boardkopf.y+1,1);     // links Pico-Kopf, rechts ESP-Kopf
            translate([0,-breit/2+2+(boardkopf.y+1)/2]) eck(2*fachmitte-boardkopf.x-1-3.2,boardkopf.y+1,3);           // Kleinteile
            translate([0,(boardkopf.y+1+1.6)/2]) eck(lang-4,breit-4-boardkopf.y-1-1.6,3); }                                          // Klemmkabel und Prüfspitzen
        for (s=[0,180]) rotate(s) for (x=[7,7-62,7+62]) translate([x,breit/2,-1]) linear_extrude(40) polygon([[-2,.1],[-.5,-.8],[.5,-.8],[2,.1]]); }
    for (s=[-1,1], x=[-(boardkopf.x+1)/2,(boardkopf.x+1)/2-3]) translate([s*fachmitte+x,-breit/2+2,1]) cube([3,boardkopf.y+1,stiftlang+.6]); }       // Auflage, die Stifte hängen frei
fachmitte = lang/2-2-(boardkopf.x+1)/2;
module im_kopffach(s) translate([mitte.x+auszug+s*fachmitte,mitte.y-breit/2+2+(boardkopf.y+1)/2,0]) children();
module b_i() { strich(0,0,d,6); strich(0,7.3,d,d); }
module b_c() translate([3,3,0]) bogen(3,45,315);
module b_o() translate([3,3,0]) bogen(3,0,360);
module b_e() { translate([3,3,0]) bogen(3,0,310); strich(.6,2.35,4.8,d); }
module psst() translate([0,0,-fachhoch+3.55]) { im_kopffach(-1) { translate([0,5,0]) scale([1.8,1.8,.6]) translate([-11.2,-2.8,0]) { b_p(); translate([8,0,0]) b_s(); translate([13,0,0]) b_s(); translate([17.6,0,0]) b_t(); }
        translate([-10.6,-17,0]) scale([1,1,.6]) { b_p(); translate([7.6,0,0]) b_i(); translate([10.6,0,0]) b_c(); translate([17,0,0]) b_o(); } }
    im_kopffach(1) translate([-9.2,-17,0]) scale([1,1,.6]) { b_e(); translate([7.6,0,0]) b_s(); translate([12.8,0,0]) b_p(); } }
// Board-Köpfe auf Lochraster, nur zur Ansicht. Reihen in Rasterlöchern von 2,54 mm, Stifte für den Hebelsockel sechs auseinander
module lochkopf(s, reihen, stifte, n, was) im_kopffach(s) translate([0,0,-fachhoch+3.6+stiftlang+.05]) { m=reihen[1]/2;
    if (was=="platte") translate([-boardkopf.x/2,-boardkopf.y/2,0]) cube([boardkopf.x,boardkopf.y,1.6]);
    if (was=="leisten") { for (r=reihen) translate([-n*1.27,(r-m)*2.54-1.27,1.6]) difference() { cube([n*2.54,2.54,8.5]); for (i=[0:n-1]) translate([i*2.54+.87,.87,3]) cube([.8,.8,9]); }
        for (r=stifte) translate([-20.32,(r-m)*2.54-1.27,-2.5]) cube([40.64,2.54,2.5]); }
    if (was=="stifte") for (r=stifte,i=[0:15]) translate([-19.37+i*2.54,(r-m)*2.54-.32,-8.5]) cube([.64,.64,6.1]); }
module picokopf(was) lochkopf(-1, [0,7], [-1,5], 20, was);
module espkopf(was) lochkopf(1, [0,9,10], [2,8], 19, was);
module kopfprobe() for (w=["platte","leisten","stifte"]) { picokopf(w); espkopf(w); }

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
schriftfeld = [mitte.x-(aussen.x-11.2)/2, schirm.x-(fenster.x+5)/2];      // von der feinen Linie bis zum Rand des Displayfensters
schriftmass = [47.4, 5.6];       // Breite, und Unter- plus Oberkante der Buchstaben: p und y reichen bis -3, t bis 8,6
module schrift() auf_schraege([(schriftfeld[0]+schriftfeld[1])/2,-41]) scale([.75,.75,.8]) translate([-schriftmass.x/2,-schriftmass.y/2,-.25]) {        // mittig im Feld links neben dem Display
    b_p(); translate([7.6,0,0]) b_a(); translate([15.6,0,0]) b_r(); translate([20.8,0,0]) b_t();
    translate([28.6,0,0]) { b_s(); translate([5.4,0,0]) b_p(); translate([12.8,0,0]) b_y(); } }
// nur zur Ansicht
// Hebelsockel: Umriss und Hebel nach 3M 232-1285, Hebel links unten bei Pin 1, Höhe angenommen
module sockel() translate([kopf.x,kopf.y,deck-10]) difference() {
    translate([-29.6,-11.45,0]) cube([55.5,22.9,10]);
    for (i=[0:15], s=[-1,1]) translate([-19.65+i*2.54,s*5.8-2.6,7]) cube([1.2,5.2,9]); }
module hebel() translate([kopf.x-25.4,kopf.y-10.3,deck-2.5]) { translate([-1,-.8,0]) cube([2,1.6,12]); translate([-1.6,-2.3,11]) cube([3.2,4.6,5]); }
module ic() translate([kopf.x-21.08,kopf.y-3.2,deck+.4]) difference() { cube([19.3,6.4,3.6]); translate([0,3.2,2.9]) cylinder(d=2.4,h=2,$fn=32); }      // DIP-14, Kerbe links: Pin 1 vorn links
module icpins() translate([kopf.x-10.2,kopf.y,deck-1]) for (i=[0:6],s=[-1,1]) translate([-9.2+i*2.54,s*3.9-.3,0]) cube([.7,.6,3]);
// Buchse nach Datenblatt Electro-PJP 3265: Kragen 14,2 x 2,8, Körper M12 x 0,75 mit 21,2, runde Mutter 14,5 x 5, Bolzen M4 mit 10 mm
module buchse(b) an_wand(b) { difference() { cylinder(d=14.2,h=2.8); translate([0,0,-1]) cylinder(d=8,h=9); }
    difference() { cylinder(d=6,h=2.6); translate([0,0,-1]) cylinder(d=4.1,h=9); } }
module rote() for (b=buchsenplatz()) if (b.y==1) buchse(b);
module schwarze() for (b=buchsenplatz()) if (b.y==0) buchse(b);
module bolzen() for (b=buchsenplatz()) an_wand(b) { translate([0,0,-21.2]) cylinder(d=12,h=21.2);
    translate([0,0,-wand-5.05]) cylinder(d=14.5,h=5); translate([0,0,-31.2]) cylinder(d=4,h=11); translate([0,0,-28.1]) cylinder(d=6.93,h=4,$fn=6); translate([-4.5,-4.5,-30]) cube([9,9,3]); }
module linie(a, b) hull() { translate(a) cylinder(d=d,h=.9,$fn=16); translate(b) cylinder(d=d,h=.9,$fn=16); }
module zug(p) for (i=[0:len(p)-2]) linie(p[i], p[i+1]);
module passt() intersection() {   // muss leer sein: Platine samt Bauteilen, oben 8 mm und unten 3,5 mm hoch, gegen das Gehäuse
    difference() { translate([platinenmitte-platine.x/2,-platine.y/2,unterkante-3.5]) cube([platine.x,platine.y,13]); posten(8, 16, 1); for (q=stuetzen) translate([q.x,q.y,1]) cylinder(d=6.1,h=unterkante-1); usb(); } union() { oben(); unten(); } }

if (teil=="alles") { color("#eceff1") oben(); color("#2b3036") { unten(); saeule(); rueckwand(); if (kopfda) { kamerakopf(); kopfdeckel(); } leuchten(); armdeckel(); schwarze(); schrift(); ablage(); } color("#0b0d10") schirmmodul();
    color("#e8b10a") kopfplatte(); color("#c8261c") rote(); color("#1f4e9c") { taste(); sockel(); smdplatte(); } color("#e8b10a") { deckelgelb(); smdstifte(); } color("#1c1c1c") deckelschwarz(); color("#b8b8b8") { magnete(); ablageschrauben(); } streiflicht(); if (kopfda) { ring(); color("#e8b10a") schlitten(); color("#23272e") kameraboard(); color("#c9ccd0") boardteile(); color("#111") kameramodul(); } if (smdauf) { hebelflach(); color("#e8b10a") smdoben(); color("#1c1c1c") translate([kopf.x,kopf.y,deck+4.1]) deckelschrift("gross"); } else { hebel(); ic(); icpins(); } }
if (teil=="alles" && fach) { color("#2b3036") { unterbau(); schublade(); } color("#e8b10a") psst(); if (kopfdrin) for (w=[["platte","#b98a4a"],["leisten","#191c20"],["stifte","#d9b13b"]]) color(w[1]) { picokopf(w[0]); espkopf(w[0]); } }
if (teil=="unterbau") unterbau();
if (teil=="schublade") schublade();
if (teil=="psst") psst();
if (teil=="picoplatte") picokopf("platte");
if (teil=="picoleisten") picokopf("leisten");
if (teil=="picostifte") picokopf("stifte");
if (teil=="espplatte") espkopf("platte");
if (teil=="espleisten") espkopf("leisten");
if (teil=="espstifte") espkopf("stifte");
if (teil=="lehrenprobe") intersection() { kopfplatte(); translate([-80,-5,deck-14.7]) cube([22.5,40,20]); }     // zuerst dieses kleine Stück drucken
if (teil=="fachfrei") { intersection() { unterbau(); union() { unten(); oben(); platinenraum(); bolzen(); } } intersection() { schublade(); union() { unterbau(); unten(); } } intersection() { kopfprobe(); union() { schublade(); unterbau(); unten(); } } }   // muss leer sein
if (teil=="lehrenfrei") {      // muss leer sein
    intersection() { union() { translate([lehrenmitte,bett[2]+.05,deck-lehrentief+.05]) { pruefling(5.2,5.2,4.2,1.27,11); pruefling(10.4,15.9,4.8,2.54,9); } translate([-72.5,-2.5,deck-muldentief+.1]) cube([10.5,20.5,7]); }     // in der Lehre, dazu der Platz für die Zange
        union() { oben(); kopfplatte(); sockel(); leuchten(); saeule(); } }
    intersection() { translate([kopf.x-16.51,kopf.y-5.8+lehrenweg+.35,deck+.05]) { pruefling(5.2,5.2,4.2,1.27,2.5); pruefling(10.4,15.9,4.8,2.54,2.5); } union() { oben(); kopfplatte(); sockel(); hebel(); leuchten(); saeule(); } }      // im Sockel, Beinchen in Kontakt 1 bis 3
    intersection() { lehrenblock(); union() { leuchten(); bolzen(); saeule(); ablage(); platinenraum(); } } }
if (teil=="oben") oben();
if (teil=="unten") unten();
if (teil=="smdfrei") intersection() { union() { smdoben("gross"); smdoben("klein"); } union() { leuchten(); armdeckel(); oben(); kopfplatte(); hebelflach(); sockel(); saeule(); } }   // muss leer sein
if (teil=="schwenkfrei") intersection() { for (w=[0:5:90]) hebelflach(w); union() { leuchten(); armdeckel(); oben(); kopfplatte(); } }   // muss leer sein
if (teil=="griff") intersection() { translate([kopf.x-41,kopf.y-21,deck+2.5]) cube([82,60,28.2]); union() { leuchten(); armdeckel(); } }   // muss leer sein: Platz rund um den SMD-Kopf, je Seite 13 mm
if (teil=="hebelfrei") intersection() { hebelflach(); union() { oben(); kopfplatte(); leuchten(); } }   // muss leer sein
if (teil=="kopffrei") intersection() { union() { sockel(); hebel(); } union() { oben(); kopfplatte(); } }   // muss leer sein
if (teil=="plattefrei") intersection() { kopfplatte(); union() { oben(); leuchten(); } }   // muss leer sein
if (teil=="ablage") ablage();
if (teil=="ablagefrei") intersection() { union() { deckelgelb(); deckelschwarz(); smdplatte(); smdstifte(); magnete(); } union() { ablage(); ablageschrauben(); oben(); saeule(); } }   // muss leer sein
if (teil=="ablagepasst") intersection() { ablage(); union() { oben(); unten(); saeule(); usb(); } }   // muss leer sein
if (teil=="ablageschrauben") ablageschrauben();
if (teil=="schirmpasst") intersection() { schirmmodul(); union() { oben(); unten(); bolzen(); leuchten(); kopfplatte(); taste(); translate([platinenmitte-platine.x/2,-platine.y/2,unterkante-3.5]) cube([platine.x,platine.y,13]); posten(6.5,40,auflage+.1); } }   // muss leer sein
if (teil=="buchsenfrei") intersection() { bolzen(); union() { leuchten(); posten(6.5,40,auflage+.1); saeule(); kopfplatte(); schirmmodul(); for (l=hinterlicht) translate([l.x,l.y,deck-12]) cylinder(d=8.5,h=30); translate([platinenmitte-platine.x/2,-platine.y/2,unterkante-3.5]) cube([platine.x,platine.y,13]); } }   // muss leer sein
if (teil=="tastefrei") intersection() { taste(); union() { oben(); leuchten(); bolzen(); posten(6.5,40,auflage+.1); } }   // muss leer sein
// Ansichten in den Kopf hinein: "offen" ohne Deckel und Säulenrückwand, "schnitt" in der Mitte durchgeschnitten
module teil(c, s) if ($halb) difference() { color(c) children(); color(s) translate([kopf.x+1.27,-100,-50]) cube([200,300,300]); } else color(c) children();
module inneres(deckel=true) { teil("#2b3036","#7d8894") saeule(); teil("#2b3036","#7d8894") kamerakopf(); if (deckel) { teil("#3a414a","#a3adb8") rueckwand(); teil("#3a414a","#a3adb8") kopfdeckel(); } teil("#e8b10a","#e8b10a") schlitten(); teil("#f5f5f5","#f5f5f5") ring(); teil("#1f7a45","#1f7a45") kameraboard(); teil("#c9ccd0","#c9ccd0") boardteile(); teil("#e9e2cf","#e9e2cf") boardstecker(); teil("#c26a1b","#c26a1b") kameramodul();
    teil("#6a7686","#6a7686") ledstreifen(); teil("#fff","#fff") leds(); teil("#1f7a45","#1f7a45") adapterplatte(); teil("#8d959e","#8d959e") adapterstecker(); teil("#a33","#a33") steckdraehte(); }
if (teil=="offen") { $halb=false; inneres(false); }
if (teil=="schnitt") { $halb=true; inneres(); teil("#eceff1","#eceff1") oben(); teil("#d08a2a","#d08a2a") kabelbild(); teil("#1f4e9c","#1f4e9c") sockel(); teil("#e8b10a","#e8b10a") kopfplatte(); teil("#1f7a45","#1f7a45") translate([platinenmitte-platine.x/2,-platine.y/2,unterkante]) cube([platine.x,platine.y,1.6]); teil("#2b3036","#7d8894") unten(); teil("#2b3036","#a3adb8") ablage(); }
module kabelbild() { translate([kopf.x-8,0,0]) rotate([90,0,90]) linear_extrude(16) { for (q=[[[45,9.5],[50,10.5]],[[50,10.5],[saeule_y,14]],[[saeule_y,14],[saeule_y,deck+1]],[[saeule_y,deck+1],[adapter_y+2.6,adapter_z+4]]]) hull() for (e=q) translate(e) circle(d=.5,$fn=12); } }
if (teil=="saeule") saeule();
if (teil=="rueckwand") rueckwand();
if (teil=="schlitten") schlitten();
if (teil=="kamerakopf") kamerakopf();
if (teil=="ring") ring();
if (teil=="leuchten") leuchten();
if (teil=="armdeckel") armdeckel();
if (teil=="armpasst") intersection() { armdeckel(); union() { leuchten(); seitenstreifen(); kamerakopf(); } }   // muss leer sein
if (teil=="strahlfrei") intersection() { for (l=leuchtort) hull() { translate([l.x+(l.x<kopf.x?1.6:-1.6),l.y,deck+36.3]) sphere(d=2); translate([kopf.x,kopf.y,deck+8]) cube([12,10,.1],center=true); } union() { leuchten(); armdeckel(); hebelflach(); } }   // muss leer sein: Weg des Lichts zum Bauteil
if (teil=="stuetzefrei") intersection() { translate([-79.3,-9.5,auflage+.1]) cube([6.6,12.8,16]); union() { kopfplatte(); bolzen(); hebelflach(); schirmmodul(); } }   // muss leer sein
module platinenraum() translate([platinenmitte-platine.x/2,-platine.y/2,unterkante-3.5]) cube([platine.x,platine.y,13]);
if (teil=="fussfrei") { intersection() { fuss(); union() { kopfplatte(); hebelflach(); saeule(); ablage(); taste(); oben(); } } intersection() { fusshaken(); union() { bolzen(); schirmmodul(); kopfplatte(); platinenraum(); oben(); } } }   // muss leer sein
if (teil=="schalenfrei") intersection() { unten(); union() { oben(); bolzen(); schirmmodul(); } }   // muss leer sein
if (teil=="federfrei") intersection() { union() { rastfeder(); rastleiste(); } union() { bolzen(); schirmmodul(); tastenhalter(); platinenraum(); } }   // muss leer sein
if (teil=="saeulefrei") intersection() { union() { saeule(); rueckwand(); } union() { oben(); unten(); kamerakopf(); kopfdeckel(); schlitten(); kameraboard(); ledstreifen(); platinenraum(); ablage(); ablageschrauben(); kopfplatte(); leuchten(); armdeckel(); } }   // muss leer sein
if (teil=="kopfpasst") { intersection() { kamerakopf(); union() { kopfdeckel(); ring(); } } intersection() { schlitten(); union() { kamerakopf(); kopfdeckel(); ring(); } } }   // muss leer sein
if (teil=="kaufteile") intersection() { union() { kameraboard(); boardteile(); boardstecker(); kameramodul(); ledstreifen(); leds(); } union() { kamerakopf(); kopfdeckel(); ring(); schlitten(); saeule(); } }   // muss leer sein: Kameraboard, Kamera und Streifen im Kopf
if (teil=="kaufteile2") { intersection() { ledstreifen(); union() { kameraboard(); boardteile(); boardstecker(); kameramodul(); } } intersection() { kameramodul(); union() { boardteile(); kameraboard(); } } }   // muss leer sein: untereinander
if (teil=="adapterfrei") intersection() { union() { adapterplatte(); adapterstecker(); steckdraehte(); } union() { saeule(); rueckwand(); ablage(); ablageschrauben(); oben(); } }   // muss leer sein
if (teil=="kabelfrei") intersection() { kabelweg(); union() { saeule(); rueckwand(); oben(); kamerakopf(); kopfdeckel(); schlitten(); kameraboard(); adapterplatte(); ledstreifen(); } }   // muss leer sein: Flachkabel und Drähte
if (teil=="usbfrei") intersection() { for (s=[-1,1]) an_kopf() translate([board_x+.8,s*4.8,trenn]) rotate([90,0,90]) linear_extrude(30) eck(12.4,7,2); union() { kamerakopf(); kopfdeckel(); schlitten(); leuchten(); } }   // muss leer sein: Stecker 12,4 x 7 mm
if (teil=="blickfrei") intersection() { hull() { an_kopf() translate([kamera_x,0,linsentief-.6]) cylinder(d=4,h=.1); translate([kopf.x+kamera_x,kopf.y,deck+4]) cube([64,48,.1],center=true); } union() { kamerakopf(); ring(); leuchten(); armdeckel(); saeule(); } }   // muss leer sein: Bild der Kamera, 64 x 48 mm
if (teil=="tastepasst") intersection() { union() { tastenhalter(); taster6(); } union() { oben(); taste(); unten(); platinenraum(); schirmmodul(); } }   // muss leer sein
if (teil=="kopfdeckel") kopfdeckel();
if (teil=="tastenhalter") tastenhalter();
if (teil=="taster6") taster6();
if (teil=="summer") summer();
if (teil=="summerfrei") { intersection() { summer(); oben(); } intersection() { an_summer() translate([0,0,-3]) cylinder(d=17,h=summermass.y+summerluft+2.9); union() { unten(); platinenraum(); bolzen(); leuchten(); saeule(); kopfplatte(); schirmmodul(); posten(6.5,40,auflage+.1); fusshaken(); } } }   // muss leer sein
if (teil=="schirmmodul") schirmmodul();
if (teil=="deckelgelb") deckelgelb();
if (teil=="deckelschwarz") deckelschwarz();
if (teil=="smdplatte") smdplatte();
if (teil=="smdstifte") smdstifte();
if (teil=="magnete") magnete();
if (teil=="handfrei") intersection() { union() { leuchten(); armdeckel(); } translate([kopf.x-60,mitte.y-aussen.y/2,deck+.1]) cube([120,78.4,30.6]); }   // muss leer sein: Platz für die Hand von vorn
if (teil=="streiflicht") streiflicht();
if (teil=="kopfplatte") kopfplatte();
if (teil=="taste") taste();
if (teil=="kameraboard") kameraboard();
if (teil=="boardteile") { boardteile(); boardstecker(); }
if (teil=="kameramodul") kameramodul();
if (teil=="ledstreifen") ledstreifen();
if (teil=="leds") leds();
if (teil=="adapterplatte") adapterplatte();
if (teil=="adapterstecker") adapterstecker();
if (teil=="steckdraehte") steckdraehte();
if (teil=="seitenstreifen") seitenstreifen();
if (teil=="schrift") schrift();
if (teil=="bolzen") bolzen();
if (teil=="lichtpasst") intersection() { seitenstreifen(); union() { leuchten(); streiflicht(); armdeckel(); } }   // muss leer sein
if (teil=="bolzenpasst") intersection() { bolzen(); union() { oben(); unten(); kopfplatte(); taste(); } }   // muss leer sein
if (teil=="sockel") sockel();
if (teil=="hebel") hebel();
if (teil=="ic") ic();
if (teil=="icpins") icpins();
if (teil=="rote") rote();
if (teil=="schwarze") schwarze();
if (teil=="passt") passt();
// Einzelteile für die 3D-Ansicht in zusammenbau/
if (teil=="buchsenkoerper") for (b=buchsenplatz()) an_wand(b) { translate([0,0,-21.2]) cylinder(d=12,h=21.2); translate([0,0,-31.2]) cylinder(d=4,h=11); }
if (teil=="buchsenmuttern") for (b=buchsenplatz()) an_wand(b) { translate([0,0,-wand-5.05]) cylinder(d=14.5,h=5); translate([0,0,-28.1]) cylinder(d=6.93,h=4,$fn=6); }
if (teil=="smdschrauben") im_fach(faecher[0]) for (q=[[-23.5,-18.5],[23.5,-18.5],[-23.5,18.5],[23.5,18.5],[0,19]]) translate([q.x,q.y,-4.4]) { cylinder(d=2.9,h=5,$fn=24); translate([0,0,4.4]) cylinder(d=5.5,h=1.65,$fn=32); translate([0,0,.4]) cylinder(d=6.3,h=2.4,$fn=6); }
if (teil=="stifteisolator") im_fach(faecher[0]) for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-4.1]) cube([40.64,2.54,2.5]);
if (teil=="deckelschrift") { im_fach(faecher[0]) deckelschrift("klein"); im_fach(faecher[1]) deckelschrift("gross"); }
