// PART_SPY Probe, Gehäuse-Entwurf "Raumstation". Maße in mm.
// Teil wählen: openscad -D 'teil="oben"' -o oben.stl part_spy.scad
teil = "alles";
$fn = 72;

platine = [160, 100];      // Europaformat
wand = 2.4;
gurt = 18;                 // Trennhöhe mit Leuchtgürtel
deck = 34;                 // Höhe der Oberseite
kopf = [-34, 4];           // Mitte des Wechselkopfs
kopfmass = [72, 44];
modul = [50, 0];           // Mitte des Modulschachts
modulmass = [32, 58];
linse = 75;                // Linse über der Oberseite, Annahme bis zum Vorversuch
buchsen = [-62, -43, -24, -5];

module acht(b, t, e) polygon([[-b/2+e,-t/2],[b/2-e,-t/2],[b/2,-t/2+e],[b/2,t/2-e],[b/2-e,t/2],[-b/2+e,t/2],[-b/2,t/2-e],[-b/2,-t/2+e]]);
module lage(z, i) translate([0,0,z]) linear_extrude(.01) offset(delta=-i) acht(190,130,22);
module rumpf(i=0) {
    hull() { lage(3+i, 9+i); lage(11, i); }
    hull() { lage(11, i); lage(21, i); }
    hull() { lage(21, i); lage(deck-i, 9+i); }
}
module schale() difference() { rumpf(); rumpf(wand); }
module scheibe(a, b) translate([-120,-90,a]) cube([240,180,b-a]);

module ausschnitte() {
    translate([kopf.x-kopfmass.x/2, kopf.y-kopfmass.y/2, 25]) cube([kopfmass.x, kopfmass.y, 20]);
    translate([modul.x-modulmass.x/2, modul.y-modulmass.y/2, 25]) cube([modulmass.x, modulmass.y, 20]);
    for (x = buchsen) translate([x,-42,25]) cylinder(d=12.2, h=20);
    translate([modul.x,-43,25]) cylinder(d=18.6, h=20);
    for (k = [0:5]) translate([18+k*5,-20,25]) rotate(0) hull() { cylinder(d=2,h=20); translate([0,38-k*0,0]) cylinder(d=2,h=20); }
    translate([schirm.x-12,schirm.y+6,25]) cube([24,12,20]);   // Kabel zum Schirm
    for (s = [-1,1]) translate([kopf.x+s*26-3.2,43.8,25]) cube([6.4,12.4,20]);
}
module oben() difference() { intersection() { schale(); scheibe(gurt+1.2, 60); } ausschnitte(); }
module unten() difference() {
    union() {
        intersection() { schale(); scheibe(0, gurt-1.2); }
        for (x=[-1,1], y=[-1,1]) translate([x*(platine.x/2-4), y*(platine.y/2-4), 5]) cylinder(d=6.5, h=5);
        for (x=[-1,1], y=[-1,1]) translate([x*62, y*42, 0]) cylinder(d1=13, d2=17, h=4);
    }
    for (x=[-1,1], y=[-1,1]) translate([x*(platine.x/2-4), y*(platine.y/2-4), 6]) cylinder(d=2.5, h=10);
    translate([30,58,10.5]) cube([10,12,4.5]);   // USB-C hinten
}
module guertel() intersection() {
    difference() { rumpf(.9); rumpf(3.2); }
    scheibe(gurt-1.2, gurt+1.2);
}
module fluegel(b=6) for (s=[-1,1]) translate([kopf.x+s*26-b/2,0,0]) rotate([90,0,90]) linear_extrude(b) {
    p = [[50,30,12],[52,48,11],[55,66,10],[53,84,9],[44,98,8.5],[31,106,8]];
    for (i=[0:len(p)-2]) hull() for (q=[p[i],p[i+1]]) translate([q[0],q[1]]) circle(d=q[2]);
}
module untertasse() translate([kopf.x,kopf.y,deck+linse]) difference() {
    rotate_extrude($fn=96) polygon([[5,0],[20,0],[20,2],[29,2],[29,0],[36,1.5],[41,6],[36,9.5],[20,13],[17,18],[10,21],[0,22],[0,9],[5,9]]);
    translate([0,0,1.5]) cylinder(d=26, h=8);
}
// Auflicht: acht einzeln schaltbare Felder rund um die Linse
module ring() translate([kopf.x,kopf.y,deck+linse+.3]) for (i=[0:7]) rotate(i*45+3) rotate_extrude(angle=39,$fn=96) translate([20.2,0]) square([8.6,1.6]);
// Streiflicht: vier Pylone, Licht knapp über der Oberkante des Bauteils
module pylonen() for (x=[-1,1],y=[-1,1]) translate([kopf.x+x*42,kopf.y+y*25,deck-.5]) rotate(atan2(-y*25,-x*42)) difference() {
    hull() { translate([-5,-6,0]) cube([10,12,.1]); translate([-1,-4,13]) cube([7,8,.1]); translate([1,-4,20]) cube([4,8,.1]); }
    translate([3.2,-3.2,14.2]) cube([6,6.4,4.4]);
}
module streiflicht() for (x=[-1,1],y=[-1,1]) translate([kopf.x+x*42,kopf.y+y*25,deck-.5]) rotate(atan2(-y*25,-x*42)) translate([3.3,-3.1,14.3]) cube([1.6,6.2,4.2]);
module kuppel() translate([kopf.x,kopf.y,deck+linse+14]) rotate_extrude($fn=96) translate([18.6,0]) circle(d=2.2,$fn=16);
module kopfplatte() translate([kopf.x,kopf.y,0]) difference() {
    hull() { translate([0,0,deck-6]) linear_extrude(.1) acht(kopfmass.x-.6,kopfmass.y-.6,3);
             translate([0,0,deck+3]) linear_extrude(.1) acht(kopfmass.x-4,kopfmass.y-4,5); }
    translate([-30,-13,deck+1]) cube([60,26,10]);
}
// nur zur Ansicht
module sockel() translate([kopf.x,kopf.y,deck+1]) difference() {
    translate([-29,-12.4,0]) cube([58,24.8,10]);
    for (i=[0:11], s=[-1,1]) translate([-21+i*2.54,s*5.8-2.6,7]) cube([1.2,5.2,9]);
}
module hebel() translate([kopf.x+25,kopf.y-9,deck+10]) rotate([0,-28,0]) { cylinder(d=2.2,h=17); translate([0,0,17]) sphere(d=5.5); }
module ic() translate([kopf.x-8,kopf.y,deck+11.4]) translate([-10,-3.3,0]) cube([20,6.6,3.6]);
module icpins() translate([kopf.x-8,kopf.y,deck+10]) for (i=[0:7],s=[-1,1]) translate([-9.2+i*2.54,s*3.9-.3,0]) cube([.7,.6,3]);
module espplatte() translate([modul.x,modul.y,deck-1]) { translate([-13,-26,0]) cube([26,52,1.6]); }
module espchip() translate([modul.x,modul.y,deck+.6]) { translate([-8,1,0]) cube([16,17,3]); translate([-4.5,-27,0]) cube([9,7.5,3.2]); }
module schacht() translate([modul.x-modulmass.x/2,modul.y-modulmass.y/2,deck-8]) cube([modulmass.x,modulmass.y,5]);
module rote() for (x=[buchsen[0],buchsen[1]]) buchse(x);
module schwarze() for (x=[buchsen[2],buchsen[3]]) buchse(x);
module buchse(x) translate([x,-42,deck-4]) difference() { cylinder(d=12,h=8); translate([0,0,2]) cylinder(d=4.2,h=9); }
module taste() translate([modul.x,-43,deck-3]) { cylinder(d=17.6,h=5.4); }
module schrift() translate([0,-60.5,27.5]) rotate([atan2(13,9),0,0]) linear_extrude(.9) text("PART_SPY",size=8,halign="center",valign="center",font="Bahnschrift:style=Bold",spacing=1.08);
// Cockpit-Schirm für ein 1,54-Zoll-Display (240 x 240 Punkte, Modul etwa 44 x 32 x 4 mm laut Angebot, vor dem Druck nachmessen)
schirm = [50, 29.6]; neigung = atan2(42,23);
module pult_voll(i=0) translate([schirm.x-20+i,schirm.y,0]) rotate([90,0,90]) linear_extrude(40-2*i) offset(delta=-i) polygon([[0,deck-i*3],[23,deck+42],[25,deck+42],[25,deck-i*3]]);
module pult() difference() { pult_voll(); pult_voll(2); translate([schirm.x,schirm.y,deck]) rotate([neigung,0,0]) translate([-14.2,9.8,-5]) cube([28.4,28.4,12]); }
module linsenglas() translate([kopf.x,kopf.y,deck+linse+1]) sphere(d=9);

module leiterplatte() translate([-platine.x/2,-platine.y/2,10]) cube([platine.x,platine.y,1.6]);
module passt() {   // muss leer sein: Platine samt 8 mm hoher Bauteile gegen das Gehäuse
    intersection() { translate([-platine.x/2,-platine.y/2,10.1]) cube([platine.x,platine.y,9.5]); union() { oben(); unten(); } }
}

if (teil=="alles") { color("#30353f") { oben(); unten(); kopfplatte(); } color("#c9ced8") { fluegel(); pylonen(); pult(); untertasse(); }
    color("cyan") { guertel(); ring(); streiflicht(); kuppel(); taste(); schrift(); } color("green") sockel(); ic(); espplatte(); espchip(); rote(); schwarze(); }
if (teil=="oben") oben();
if (teil=="unten") unten();
if (teil=="guertel") guertel();
if (teil=="fluegel") fluegel();
if (teil=="untertasse") untertasse();
if (teil=="ring") ring();
if (teil=="pult") pult();
if (teil=="pylonen") pylonen();
if (teil=="streiflicht") streiflicht();
if (teil=="kuppel") kuppel();
if (teil=="kopfplatte") kopfplatte();
if (teil=="sockel") sockel();
if (teil=="hebel") hebel();
if (teil=="ic") ic();
if (teil=="icpins") icpins();
if (teil=="espplatte") espplatte();
if (teil=="espchip") espchip();
if (teil=="schacht") schacht();
if (teil=="rote") rote();
if (teil=="schwarze") schwarze();
if (teil=="taste") taste();
if (teil=="schrift") schrift();
if (teil=="linsenglas") linsenglas();
if (teil=="passt") passt();
