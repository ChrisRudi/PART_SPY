// SMD-Kopf: Auflage mit Plätzen, Abstandhalter, Andrücker. Maße in mm.
// openscad -D 'teil="auflage"' -o auflage.stl smd.scad
include <masse.scad>
teil = "alles";
$fn = 40;
leiterplatte = 1.6;
abstand = 8;           // zwischen den zwei Platinen
auflage_dicke = 2.6;   // Boden 1,8 und Rand 0,8
boden = 1.8;
luft = .1;             // Spiel je Seite zwischen Bauteil und Anschlag, beim ersten Druck anpassen
vorstand = .9;         // so weit stehen die Spitzen über dem Boden, mit den echten Stiften einstellen

z2 = leiterplatte+abstand;          // Unterseite obere Platine
za = z2+leiterplatte;               // Unterseite Auflage
module plan() offset(1.5) square([platte.x-3, platte.y-3], center=true);
module schraubloecher(d) for (s=schrauben) translate([s[0],-s[1]]) circle(d=d);

module auflage() translate([0,0,za]) difference() {
    linear_extrude(auflage_dicke) difference() { plan(); schraubloecher(3); }   // Übermaß: einmal ausrichten, dann festziehen
    for (p=stifte) translate([p.x,p.y,-1]) cylinder(d=1, h=9);
    for (q=plaetze) translate([q[1].x,q[1].y,boden]) {
        linear_extrude(9) square([q[2].x+2*luft, q[2].y+2*luft], center=true);
        // Griffmulde für die Pinzette
        translate([0,0,.25]) linear_extrude(9) square([min(q[2].x*.45,1.6), q[2].y+4], center=true);
    }
}
// Beschriftung aus Strichen (Feld 1 x 2), ohne Schriftart. Zum Drucken in zweiter Farbe
zeichen = [["0",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["1",[[.2,1.6],[.6,2],[.6,0]]], ["2",[[0,2],[1,2],[1,1],[0,1],[0,0],[1,0]]], ["3",[[0,2],[1,2],[1,1],[.2,1],[1,1],[1,0],[0,0]]],
    ["5",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]], ["6",[[1,2],[0,2],[0,0],[1,0],[1,1],[0,1]]], ["8",[[0,1],[0,2],[1,2],[1,0],[0,0],[0,1],[1,1]]], ["S",[[1,2],[0,2],[0,1],[1,1],[1,0],[0,0]]],
    ["O",[[0,0],[1,0],[1,2],[0,2],[0,0]]], ["T",[[0,2],[1,2],[.5,2],[.5,0]]], ["D",[[0,0],[.6,0],[1,.4],[1,1.6],[.6,2],[0,2],[0,0]]], ["-",[[.2,1],[.8,1]]]];
module wort(w, g=1.15) for (i=[0:len(w)-1]) for (z=zeichen) if (z[0]==w[i]) translate([(i-len(w)/2)*g*1.55+.25*g,0]) for (k=[0:len(z[1])-2]) hull() for (q=[z[1][k],z[1][k+1]]) translate(q*g) circle(d=.5,$fn=12);
module schrift() translate([0,0,za+auflage_dicke]) linear_extrude(.4) for (q=plaetze) translate(q[1]+(abs(q[1].y)>5 ? [11,-1.15] : [0,2.9])) wort(q[0]);
module abstandhalter() translate([0,0,leiterplatte]) linear_extrude(abstand) for (s=schrauben) translate([s[0],-s[1]]) difference() { circle(d=4.4); circle(d=2.3); }
module andruecker() { cylinder(d=9, h=4); translate([0,0,4]) cylinder(d1=9, d2=16, h=6); translate([0,0,10]) cylinder(d=16, h=5); }   // unten 2 mm Moosgummi ankleben
// nur zur Ansicht
module platinen() for (z=[0,z2]) translate([0,0,z]) linear_extrude(leiterplatte) difference() { plan(); schraubloecher(2.2); for (p=stifte) translate(p) circle(d=.8); }
module nadeln() for (p=stifte) translate([p.x,p.y,za+boden+vorstand-16.4]) { cylinder(d=.68,h=13.2,$fn=16); cylinder(d=.48,h=15.7,$fn=16); translate([0,0,15.7]) cylinder(d1=.48,d2=.05,h=.7,$fn=16); }
module steckerpins() for (p=leiste) translate([p.x-.32,p.y-.32,-8]) cube([.64,.64,11]);
module kunststoff() for (y=[-7.62,7.62]) translate([-20.32,y-1.27,-2.5]) cube([40.64,2.54,2.5]);
module muster() { translate([plaetze[3][1].x,plaetze[3][1].y,za+boden+.35]) translate([-.65,-1.45,0]) cube([1.3,2.9,1]); }
module musterpins() translate([plaetze[3][1].x,plaetze[3][1].y,za+boden+.35]) for (p=[[-1.2,-1.16],[-1.2,.74],[.65,-.21]]) translate([p.x,p.y,0]) cube([.55,.42,.15]);

if (teil=="alles") { color("#e8b10a") auflage(); color("#1c1c1c") { schrift(); abstandhalter(); kunststoff(); } color("#1f4e9c") platinen(); nadeln(); steckerpins(); muster(); musterpins(); }
if (teil=="auflage") auflage();
if (teil=="schrift") schrift();
if (teil=="abstandhalter") abstandhalter();
if (teil=="andruecker") andruecker();
if (teil=="platinen") platinen();
if (teil=="nadeln") nadeln();
if (teil=="steckerpins") steckerpins();
if (teil=="kunststoff") kunststoff();
if (teil=="muster") muster();
if (teil=="musterpins") musterpins();
