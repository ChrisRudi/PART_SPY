// SMD-Kopf mit zwei Schablonen. Idee: Die untere legt das Bauteil richtig hin, die obere drückt die Beinchen
// auf die Platine und lässt das Gehäuse durchschauen. Maße in mm.
// openscad -D 'teil="oben"' -o oben.stl smd.scad     (Teile: unten, oben, schrift)
include <masse.scad>
teil = "alles";
offen = 0;             // Ansicht: Deckel so weit abgehoben
$fn = 40;
leiterplatte = 1.6;
unten_dicke = .4;      // zwei Schichten, dünner als das flachste Bauteil
oben_dicke = 2.8;
luft = .1;             // Spiel je Seite in der unteren Schablone, beim ersten Druck anpassen
vorspannung = .15;     // so weit drückt sich die elastische Lippe zusammen

function chip(q) = q[0]=="0603" || q[0]=="0805" || q[0]=="1206" || q[0]=="MiniMELF" || q[0]=="MELF";
module plan() offset(1.5) square([platte.x-3, platte.y-3], center=true);
module schrauben(d) for (s=schrauben) translate(s) circle(d=d);
module leisten(b) for (y=[-7.62,7.62]) translate([0,y]) square([41, b], center=true);

module unten() translate([0,0,leiterplatte]) linear_extrude(unten_dicke) difference() {
    plan(); schrauben(3.2); leisten(2.4);
    for (q=plaetze) translate(q[1]) square([q[3].x+2*luft, q[3].y+2*luft], center=true);
}
// Fenster: so groß wie das Gehäuse, nach oben 45° offen für Kamera und Streiflicht
module fenster(q) translate([q[1].x,q[1].y,0]) {
    b = [q[2].x+(chip(q)?-.1:.3), q[2].y+(chip(q)?.4:.3)];
    translate([0,0,-1]) linear_extrude(9) square(b, center=true);
    translate([0,0,max(.6,q[4]-.6)]) hull() { linear_extrude(.01) square(b, center=true); translate([0,0,3]) linear_extrude(.01) square([b.x+(chip(q)?3:4), b.y+4], center=true); }
}
// Vier Magnete 6 x 2 mm im Deckel ziehen an Schraubenköpfen aus Stahl, die Köpfe führen ihn zugleich.
module klappen() translate([0,0,leiterplatte+unten_dicke+offen]) children();
module oben() klappen() difference() {
    union() {
        for (s=schrauben) translate(s) cylinder(d=9, h=5.2);
        linear_extrude(oben_dicke) plan();
        // Lippen greifen durch die untere Schablone bis auf die Beinchen
        for (q=plaetze) if (!chip(q)) translate([q[1].x,q[1].y,-unten_dicke+.2-vorspannung]) linear_extrude(1) square([q[3].x-.2, q[3].y-.2], center=true);
    }
    for (q=plaetze) fenster(q);
    // Chips und MELF sind höher als die untere Schablone: Tasche mit Druck auf die Enden
    for (q=plaetze) if (chip(q)) translate([q[1].x,q[1].y,-1]) linear_extrude(1+q[4]-unten_dicke-vorspannung) square([q[3].x+.4, q[3].y+.4], center=true);
    translate([0,0,-1]) linear_extrude(2.6) leisten(2.8);   // Platz für die Lötstellen
    for (s=schrauben) translate(s) { translate([0,0,-1]) cylinder(d=5.8, h=3.2); translate([0,0,2.8]) cylinder(d=6.1, h=9); }
}

// Beschriftung aus Strichen (Feld 1 x 2), ohne Schriftart. Zum Drucken in zweiter Farbe
zeichen = [["0",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["1",[[.2,1.6],[.6,2],[.6,0]]], ["2",[[0,2],[1,2],[1,1],[0,1],[0,0],[1,0]]], ["3",[[0,2],[1,2],[1,1],[.2,1],[1,1],[1,0],[0,0]]],
    ["5",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]], ["6",[[1,2],[0,2],[0,0],[1,0],[1,1],[0,1]]], ["8",[[0,1],[0,2],[1,2],[1,0],[0,0],[0,1],[1,1]]], ["S",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]],
    ["O",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["T",[[0,2],[1,2],[.5,2],[.5,0]]], ["D",[[0,0],[.6,0],[1,.4],[1,1.6],[.6,2],[0,2],[0,0]]], ["-",[[.2,1],[.8,1]]],
    ["I",[[.5,0],[.5,2]]], ["C",[[1,2],[0,2],[0,0],[1,0]]], ["M",[[0,0],[0,2],[.5,1],[1,2],[1,0]]], ["E",[[1,2],[0,2],[0,1],[.7,1],[0,1],[0,0],[1,0]]], ["L",[[0,2],[0,0],[1,0]]], ["F",[[1,2],[0,2],[0,1],[.7,1],[0,1],[0,0]]],
    ["N",[[0,0],[0,2],[1,0],[1,2]]], ["i",[[.5,0],[.5,1.2]]], ["n",[[.1,0],[.1,1.2],[.9,1.2],[.9,0]]]];
module wort(w, g=.95) for (i=[0:len(w)-1]) for (z=zeichen) if (z[0]==w[i]) translate([(i-len(w)/2)*g*1.55+.25*g,0]) for (k=[0:len(z[1])-2]) hull() for (q=[z[1][k],z[1][k+1]]) translate(q*g) circle(d=.45,$fn=12);
function name(q) = q[0]=="MiniMELF" ? "MINI" : q[0];
function ort(q) = q[0]=="SOIC" ? [0,-5.6-1.4] : q[0]=="SOT-23" ? [-8.2,-1] : q[0]=="SOT-223" ? [-10,-4.6] : [0,-5];
module schrift() klappen() translate([0,0,oben_dicke]) linear_extrude(.4) for (q=plaetze) translate(q[1]+ort(q)) wort(name(q), .88);

// nur zur Ansicht
module platine() linear_extrude(leiterplatte) difference() { plan(); schrauben(3.2); }
module gold() translate([0,0,leiterplatte]) { for (f=flaechen) translate([f[0]-f[2]/2,f[1]-f[3]/2,0]) cube([f[2],f[3],.05]); for (p=leiste) translate(p) cylinder(d1=1.7,d2=.8,h=1.1,$fn=20); }
module bolzen() { for (s=schrauben) translate([s[0],s[1],-3]) { cylinder(d=2.9,h=6); translate([0,0,3+leiterplatte+unten_dicke]) cylinder(d=5.5,h=1.8); }
    klappen() for (s=schrauben) translate([s[0],s[1],2.85]) cylinder(d=6,h=2); }
module muttern() for (s=schrauben) translate([s[0],s[1],-2.4]) difference() { cylinder(d=6.3,h=2.4,$fn=6); translate([0,0,-1]) cylinder(d=2.9,h=9); }
module steckerpins() for (p=leiste) translate([p.x-.32,p.y-.32,-8]) cube([.64,.64,9]);
module kunststoff() for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-2.5]) cube([40.64,2.54,2.5]);
module muster() translate([plaetze[0][1].x,plaetze[0][1].y,leiterplatte]) { translate([-4.95,-1.95,.15]) cube([9.9,3.9,1.6]); }
module musterpins() translate([plaetze[0][1].x,plaetze[0][1].y,leiterplatte]) for (i=[0:7],s=[-1,1]) translate([-4.445+i*1.27-.21,s*2.45-.55,.05]) cube([.42,1.1,.17]);

if (teil=="alles") { color("#1f4e9c") platine(); gold(); color("#ece6d8") unten(); color("#e8b10a") oben(); color("#1c1c1c") { schrift(); muttern(); kunststoff(); } bolzen(); steckerpins(); muster(); musterpins(); }
if (teil=="unten") unten();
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
if (teil=="frei") intersection() { oben(); union() { muster(); unten(); } }   // muss leer sein
