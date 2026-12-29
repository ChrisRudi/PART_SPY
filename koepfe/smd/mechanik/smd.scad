// SMD-Kopf: eine Platine, zwei gelbe Deckel. Maße in mm.
// Der Deckel zentriert das Bauteil mit schrägen Kanten, drückt die Füße auf die Platine und lässt das Gehäuse durchschauen.
// openscad -D 'kopf="klein"' -D 'teil="druck_deckel"' -o deckel.stl smd.scad
// Druckteile, liegen richtig für den Drucker: druck_deckel, druck_schrift (zweite Farbe, optional), druck_ringe
kopf = "klein";        // klein oder gross
hoch = false;          // Deckel für Kondensatoren, die höher sind als Widerstände
include <masse.scad>
teil = "alles";
offen = 0;             // Ansicht: Deckel so weit abgehoben
umgelegt = false;      // Ansicht: Hebel des Sockels flach nach außen
$fn = 40;
leiterplatte = 1.6;
dicke = 3;             // Deckel
luft = .1;             // Spiel je Seite um das Bauteil, beim ersten Druck anpassen
vorspannung = .15;     // so weit drückt sich der weiche Deckel zusammen
schraege = .25;        // Einführschräge an flachen Bauteilen

function auf(q) = q[6];
function hoehe(q) = hoch ? q[5] : q[4];
// Rechnet immer mit den Beinchen in y-Richtung, dreht bei Bedarf
function b(q) = q[8] ? q[3].x : q[3].y;              // Breite quer zu den Beinchen
function l(q) = q[8] ? q[3].y : q[3].x;              // Länge über die Beinchen
module platz(q) translate([q[1].x,q[1].y,0]) rotate(q[8] ? 0 : 90) children();
module quader(x, y, z0, z1) translate([-x/2,-y/2,z0]) cube([x,y,z1-z0]);
module trichter(x0, y0, z0, x1, y1, z1) hull() { quader(x0,y0,z0,z0+.01); quader(x1,y1,z1-.01,z1); }

// voll: Deckel. plan: Platine mit Platz für den Hebel. Den Deckel legt man erst bei umgelegtem Hebel auf
module voll() offset(1.5) square([platte.x-3, platte.y-3], center=true);
module plan() difference() {
    voll();
    translate([-40,hebel[1]]) square([40+hebel[0],hebel[2]-hebel[1]]);
}
module loch(d) for (s=concat(schrauben,[drehschutz])) translate(s) circle(d=d);

// Bauteile mit Beinchen: flache Mulde über den Füßen, dahinter Freiraum für die Knie der Beinchen,
// darüber führt das Fenster das Gehäuse
module tasche_beine(q) {
    k = q[8] ? q[2] : [q[2].y,q[2].x]; f = [k.x+2*luft, k.y+2*luft]; frei = l(q)-2*q[9]; h = q[4];
    quader(b(q)+.6, l(q)+.6, -1, max(.02,q[10]-vorspannung));
    quader(b(q)+.6, frei, -1, .6*h);
    translate([0,q[7],0]) {
        intersection() { trichter(f.x+.4, f.y+.8, .6*h-.01, f.x, f.y, .75*h); quader(99, frei+2*abs(q[7]), -1, 9); }
        quader(f.x, f.y, 0, 9);
        trichter(f.x, f.y, max(.8*h,.9), f.x+2.4, f.y+2.4, max(.8*h,.9)+2.4);
    }
}
// Bauteile, auf deren Enden der Deckel drückt: Tasche in Bauteilgröße, Fenster nur über der Mitte
module tasche_enden(q) {
    k = [q[2].y,q[2].x]; h = hoehe(q)-vorspannung;
    quader(b(q)+2*luft, l(q)+2*luft, -1, h);
    trichter(b(q)+2*luft+2*schraege, l(q)+2*luft+2*schraege, -.01, b(q)+2*luft, l(q)+2*luft, min(schraege,h*.7));
    quader(k.x+2*luft, k.y-.1, 0, 9);
    trichter(k.x+2*luft, k.y-.1, min(h+.6,2.7), k.x+2*luft+2.4, k.y+2.3, min(h+.6,2.7)+2.4);
}
// Vier Magnete 6 x 2 mm ziehen an Schraubenköpfen aus Stahl, die Köpfe führen den Deckel zugleich.
// Verdrehschutz: fünfter Schraubenkopf oben in der Mitte, nur dort hat der Deckel eine Kerbe.
module klappen() translate([0,0,leiterplatte+offen]) children();
module deckel() difference() {
    linear_extrude(dicke) voll();
    for (q=plaetze) platz(q) if (auf(q)) tasche_enden(q); else tasche_beine(q);
    for (y=[-7.62,7.62]) translate([-20.5,y-1.4,-1]) cube([41,2.8,2.6]);   // Platz für die Lötstellen
    for (s=schrauben) translate(s) { translate([0,0,-1]) cylinder(d=5.7, h=3.1); translate([0,0,2.5]) cylinder(d=6.1, h=9); }
    translate([0,0,-1]) linear_extrude(9) hull() for (y=[0,6]) translate(drehschutz+[0,y]) circle(d=6.1);
    schriftzug();
    for (x=buchsen) translate([x-4.9,-30,-1]) cube([9.8,30+buchsenkante+.4,9]);      // USB-C-Buchsen, 3,2 mm hoch
    translate([usbteile[0],-30,-1]) cube([usbteile[1]-usbteile[0],30+buchsenkante+.4,2.7]);      // Baustein dazwischen, höchstens 1,45 mm hoch
}
module ring() difference() { cylinder(d=9, h=1.5); translate([0,0,-1]) cylinder(d=6.1, h=9); }
module oben() klappen() { deckel(); for (s=schrauben) translate([s[0],s[1],dicke]) ring(); }

// Beschriftung aus Strichen (Feld 1 x 2), ohne Schriftart. Zum Drucken in zweiter Farbe
zeichen = [["0",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["1",[[.2,1.6],[.6,2],[.6,0]]], ["2",[[0,2],[1,2],[1,1],[0,1],[0,0],[1,0]]], ["3",[[0,2],[1,2],[1,1],[.2,1],[1,1],[1,0],[0,0]]],
    ["5",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]], ["6",[[1,2],[0,2],[0,0],[1,0],[1,1],[0,1]]], ["8",[[0,1],[0,2],[1,2],[1,0],[0,0],[0,1],[1,1]]], ["S",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]],
    ["O",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["V",[[0,2],[.5,0],[1,2]]], ["T",[[0,2],[1,2],[.5,2],[.5,0]]], ["D",[[0,0],[.6,0],[1,.4],[1,1.6],[.6,2],[0,2],[0,0]]], ["-",[[.2,1],[.8,1]]],
    ["I",[[.5,0],[.5,2]]], ["C",[[1,2],[0,2],[0,0],[1,0]]], ["M",[[0,0],[0,2],[.5,1],[1,2],[1,0]]], ["E",[[1,2],[0,2],[0,1],[.7,1],[0,1],[0,0],[1,0]]], ["L",[[0,2],[0,0],[1,0]]], ["F",[[1,2],[0,2],[0,1],[.7,1],[0,1],[0,0]]],
    ["P",[[0,0],[0,2],[1,2],[1,1],[0,1]]], ["A",[[0,0],[0,2],[1,2],[1,0],[1,1],[0,1]]], ["K",[[0,0],[0,2],[0,1],[1,2],[0,1],[1,0]]], ["W",[[0,2],[0,0],[.5,1],[1,0],[1,2]]], ["B",[[0,0],[0,2],[.8,2],[.8,1],[0,1],[1,1],[1,0],[0,0]]], ["9",[[1,1],[0,1],[0,2],[1,2],[1,0],[0,0]]], ["4",[[0,2],[0,1],[1,1],[1,2],[1,0]]], ["N",[[0,0],[0,2],[1,0],[1,2]]], ["i",[[.5,0],[.5,1.2]]], ["n",[[.1,0],[.1,1.2],[.9,1.2],[.9,0]]]];
module wort(w, g=.95) for (i=[0:len(w)-1]) for (z=zeichen) if (z[0]==w[i]) translate([(i-len(w)/2)*g*1.55+.25*g,0]) for (k=[0:len(z[1])-2]) hull() for (q=[z[1][k],z[1][k+1]]) translate(q*g) circle(d=.45,$fn=12);
// Vorn stehen die USB-C-Buchsen: Die Namen der vorderen Plätze rücken zur Seite
function ort(q) = q[1].y>5 ? [0,-6] : q[1].y>-5 ? [0,-7.6] : q[1].x<-10 ? [-4.6,-.9] : q[1].x>10 ? [6.35,-.8] : [q[1].x<0 ? 2.4 : 1.2,-6.4];
module schriftzug() translate([0,0,dicke-.4]) linear_extrude(.5) { for (q=plaetze) translate(q[1]+ort(q)) wort(q[0], .88); code(); }
// Code für die Kamera, links und rechts gleich: oben ein breiter Balken (zeigt, wo oben ist), darunter vier Felder und ein Prüffeld.
// Gefüllt = 1. Das Prüffeld macht die Zahl der gefüllten Felder gerade, ein verdecktes Feld fällt so auf.
nummer = (kopf=="klein" ? 1 : 3) + (hoch ? 1 : 0);      // 1 klein, 2 klein für Kondensatoren, 3 groß, 4 groß für Kondensatoren
bits = [for (i=[3:-1:0]) floor(nummer/pow(2,i))%2];
felder = concat(bits, [(bits[0]+bits[1]+bits[2]+bits[3])%2]);
module code() for (s=[-1,1]) translate([s*22.9,0]) { translate([-2.2,6.3]) square([4.4,2.4]); for (i=[0:4]) if (felder[i]==1) translate([-1.2,3.1-i*3.2]) square(2.4); }
module schrift() klappen() intersection() { schriftzug(); linear_extrude(dicke) voll(); }

// nur zur Ansicht. Sockelmaße in der Ebene nach 3M 232-1285, Höhe angenommen
module sockel() translate([-29.6,-11.45,-12.5]) cube([55.5,22.9,10]);
module sockelhebel() translate([-25.4,-10.3,-5]) rotate([0,umgelegt?-90:0,0]) { translate([-1,-.8,0]) cube([2,1.6,12]); translate([-1.6,-2.3,11]) cube([3.2,4.6,5]); }
module hebelraum() translate([-41.9,-12.6,-20]) cube([19.4,4.6,50]);   // ganzer Schwenkbereich, zum Prüfen
module platine() linear_extrude(leiterplatte) difference() { plan(); loch(3.2); }
module gold() translate([0,0,leiterplatte]) { for (f=flaechen) translate([f[0]-f[2]/2,f[1]-f[3]/2,0]) cube([f[2],f[3],.05]); for (p=leiste) translate(p) cylinder(d1=1.7,d2=.8,h=1.1,$fn=20); }
module bolzen() { for (s=concat(schrauben,[drehschutz])) translate([s[0],s[1],leiterplatte-6]) { cylinder(d=2.9,h=6.01); translate([0,0,6]) cylinder(d=5.5,h=1.8); }
    klappen() for (s=schrauben) translate([s[0],s[1],2.5]) cylinder(d=6,h=2); }
module muttern() for (s=concat(schrauben,[drehschutz])) translate([s[0],s[1],-2.4]) difference() { cylinder(d=6.3,h=2.4,$fn=6); translate([0,0,-1]) cylinder(d=2.9,h=9); }
module steckerpins() for (p=leiste) translate([p.x-.32,p.y-.32,-8]) cube([.64,.64,9]);
module kunststoff() for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-2.5]) cube([40.64,2.54,2.5]);

// Bauteile als einfache Körper: gehaeuse mit den Knien der Beinchen darf der Deckel nicht berühren, fuesse muss er drücken
module gehaeuse(q) { k = q[8] ? q[2] : [q[2].y,q[2].x]; translate([0,q[7],0]) quader(k.x,k.y,.1,q[4]); quader(b(q)-.2,l(q)-2*q[9]-.1,.1,.55*q[4]); }
module fuesse(q) for (s=[-1,1]) translate([0,s*(l(q)-q[9]-.02)/2,0]) quader(b(q)-.2,q[9]-.02,0,q[10]);
module chip(q) quader(b(q),l(q),0,hoehe(q));
module muster() translate([0,0,leiterplatte]) platz(plaetze[0]) translate([0,plaetze[0][7],0]) quader(plaetze[0][2].x,plaetze[0][2].y,.1,plaetze[0][4]);
module musterpins() translate([0,0,leiterplatte+.05]) platz(plaetze[0]) { q = plaetze[0]; n = round((q[2].x-1)/1.27)+1; for (i=[0:n-1],s=[-1,1]) translate([(i-(n-1)/2)*1.27-.21,s*(l(q)-1.4)/2-.7,0]) cube([.42,1.4,.17]); }

if (teil=="alles") { color("#1f4e9c") platine(); gold(); color("#e8b10a") oben(); color("#1c1c1c") { schrift(); kunststoff(); } bolzen(); muttern(); steckerpins(); muster(); musterpins(); }
if (teil=="oben") oben();
if (teil=="schrift") schrift();
if (teil=="platine") platine();
if (teil=="gold") gold();
if (teil=="bolzen") bolzen();
if (teil=="muttern") muttern();
if (teil=="steckerpins") steckerpins();
if (teil=="kunststoff") kunststoff();
if (teil=="muster") muster();
if (teil=="musterpins") musterpins();
if (teil=="sockel") sockel();
if (teil=="sockelhebel") sockelhebel();
if (teil=="hebelraum") hebelraum();
if (teil=="pruef_code") intersection() { translate([0,0,-1]) linear_extrude(9) code(); union() { for (q=plaetze) platz(q) if (auf(q)) tasche_enden(q); else tasche_beine(q); for (s=schrauben) translate([s[0],s[1],-2]) cylinder(d=9,h=12); linear_extrude(9) for (q=plaetze) translate(q[1]+ort(q)) wort(q[0], .88); } }   // muss leer sein
if (teil=="pruef_frei") intersection() { deckel(); for (q=plaetze) if (!auf(q)) platz(q) gehaeuse(q); }   // muss leer sein
if (teil=="pruef_druck") intersection() { deckel(); for (q=plaetze) platz(q) if (auf(q)) chip(q); else fuesse(q); }   // zwei Druckstellen je Bauteil
if (teil=="pruef_dreh") intersection() { translate([0,0,leiterplatte]) rotate(180) deckel(); bolzen(); }   // darf nicht leer sein
if (teil=="pruef_zu") intersection() { translate([0,0,leiterplatte+.01]) deckel(); bolzen(); }   // muss leer sein
if (teil=="druck_deckel") translate([0,0,dicke]) rotate([180,0,0]) deckel();
if (teil=="druck_schrift") translate([0,0,dicke]) rotate([180,0,0]) intersection() { schriftzug(); linear_extrude(dicke) voll(); }
if (teil=="druck_ringe") for (i=[0:3]) translate([i*11,0,0]) ring();
