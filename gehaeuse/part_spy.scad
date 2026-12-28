// PART_SPY Probe, Gehäuse-Entwurf 2 "Laborgerät". Maße in mm.
// Teil wählen: openscad -D 'teil="oben"' -o oben.stl part_spy.scad
teil = "alles";
$fn = 64;

platine = [160, 100];      // Europaformat
wand = 2.4;
aussen = [186, 126];
gurt = 14;                 // Trennhöhe der Schalen
deck = 34;                 // Höhe der Oberseite
kopf = [-34, 4];           // Mitte des Wechselkopfs
kopfmass = [72, 44];
modul = [50, 0];           // Mitte des Modulschachts
modulmass = [32, 58];
linse = 75;                // Linse über der Oberseite, Annahme bis zum Vorversuch
buchsen = [-62, -43, -24, -5];
pult = [33, 23, 42];       // Beginn y, Tiefe der Schräge, Höhe
neigung = atan2(pult[2], pult[1]);

module eck(b, t, r) offset(r) square([b-2*r, t-2*r], center=true);
module lage(z, i, r=10) translate([0,0,z]) linear_extrude(.01) eck(aussen.x-2*i, aussen.y-2*i, r-i/2);
module rumpf(i=0) { hull() { lage(3+i, 2+i); lage(5+i, i); lage(deck-2.5-i, i); lage(deck-i, 2+i); } }
module schale() difference() { rumpf(); rumpf(wand); }
module scheibe(a, b) translate([-120,-90,a]) cube([240,180,b-a]);
module posten(d, h, z) for (x=[-1,1], y=[-1,1]) translate([x*(platine.x/2-4), y*(platine.y/2-4), z]) cylinder(d=d, h=h);

module ausschnitte() {
    translate([kopf.x-kopfmass.x/2, kopf.y-kopfmass.y/2, 25]) cube([kopfmass.x, kopfmass.y, 20]);
    translate([modul.x-modulmass.x/2, modul.y-modulmass.y/2, 25]) cube([modulmass.x, modulmass.y, 20]);
    for (x = buchsen) translate([x,-42,25]) cylinder(d=12.2, h=20);
    translate([modul.x,-43,25]) cylinder(d=16.6, h=20);
    translate([modul.x-12,pult[0]+6,25]) cube([24,12,20]);      // Kabel zum Schirm
    translate([kopf.x-12,pult[0]+6,25]) cube([24,12,20]);       // Kabel zu Kamera und Licht
}
module oben() difference() { intersection() { schale(); scheibe(gurt+.8, 60); } ausschnitte(); }
module unten() difference() {
    union() { intersection() { schale(); scheibe(0, gurt-.8); } posten(6.5, 5, 5);
        for (x=[-1,1], y=[-1,1]) translate([x*74, y*46, 0]) cylinder(d1=13, d2=15, h=4); }
    posten(2.5, 10, 6);
    translate([30,56,10.2]) cube([10,12,3.5]);   // USB-C hinten
}
module fuge() intersection() { difference() { rumpf(1); rumpf(wand+.6); } scheibe(gurt-.8, gurt+.8); }
module blende() difference() { translate([0,-15.5,deck]) linear_extrude(.8) eck(aussen.x-12, aussen.y-43, 5); translate([0,0,1]) ausschnitte(); }

// Pult über die ganze Breite: links die Säule, rechts der Schirm
module keil(i=0) translate([-aussen.x/2+6+i,pult[0],0]) rotate([90,0,90]) linear_extrude(aussen.x-12-2*i) offset(delta=-i)
    polygon([[0,deck-i*3],[0,deck+3],[pult[1]-1,deck+pult[2]],[pult[1]+3,deck+pult[2]],[pult[1]+3,deck-i*3]]);
module auf_schirm() translate([modul.x,pult[0],deck]) rotate([neigung,0,0]) children();
module pultschale() difference() { keil(); keil(2);
    auf_schirm() translate([-17,3.6,-6]) cube([34,41,12]);
    translate([kopf.x-12,pult[0]+10,deck+30]) cube([24,12,20]); }
module glas() auf_schirm() translate([-16.8,3.8,-1.6]) cube([33.6,40.6,.9]);

module arm() difference() {
    union() {
        translate([kopf.x,pult[0]+pult[1]-6,deck+pult[2]-14]) linear_extrude(linse-pult[2]+34) eck(46, 15, 4);
        hull() for (z=[0,18]) translate([kopf.x,0,deck+linse+(z?18:0)]) linear_extrude(.01) offset(z?-1.5:0) hull() { translate([0,kopf.y]) circle(33); translate([0,pult[0]+pult[1]-6]) eck(46,15,4); }
    }
    translate([kopf.x,kopf.y,deck+linse-.1]) difference() { cylinder(r=36,h=4.1); translate([0,0,-1]) cylinder(r=19.6,h=9); }
    translate([kopf.x,kopf.y,deck+linse-.1]) cylinder(d1=16,d2=9,h=4);
    translate([kopf.x,kopf.y,deck+linse+3]) cylinder(d=26,h=12);
    translate([kopf.x-9,kopf.y,deck+linse+4]) cube([18,46,9]);
    translate([kopf.x-9,pult[0]+pult[1]-9.5,deck+20]) cube([18,7,linse-8]);
}
// Auflicht: acht einzeln schaltbare Felder rund um die Linse, bis zum Rand des Kamerakopfs.
// Zum Fotografieren weiß, danach als Signal: grün = in Ordnung, gelb = teilweise, rot = defekt
module ring() translate([kopf.x,kopf.y,deck+linse+.2]) for (i=[0:7]) rotate(i*45+2) rotate_extrude(angle=41,$fn=96) translate([20.2,0]) square([12.6,3.6]);
// Streiflicht: vier flache Leuchten, Licht knapp über der Oberkante des Bauteils
module leuchten() for (x=[-1,1],y=[-1,1]) translate([kopf.x+x*42,kopf.y+y*21,deck+.4]) rotate(atan2(-y*21,-x*42)) difference() {
    linear_extrude(20) eck(8, 11, 1.5); translate([2.4,-4,14]) cube([6,8,4.6]); }
module streiflicht() for (x=[-1,1],y=[-1,1]) translate([kopf.x+x*42,kopf.y+y*21,deck+.4]) rotate(atan2(-y*21,-x*42)) translate([2.5,-3.9,14.1]) cube([1.1,7.8,4.4]);
module kopfplatte() translate([kopf.x,kopf.y,0]) difference() {
    translate([0,0,deck-6]) linear_extrude(9) eck(kopfmass.x-.6,kopfmass.y-.6,3);
    translate([-30,-13,deck+1]) cube([60,26,10]); }
module schrift() translate([-aussen.x/2+16,-aussen.y/2+.2,24]) rotate([90,0,0]) linear_extrude(.6) text("PART_SPY",size=6.4,valign="center",font="Bahnschrift:style=SemiBold",spacing=1.12);
module tastenring() translate([modul.x,-43,deck]) difference() { cylinder(d=20,h=1.6); translate([0,0,-1]) cylinder(d=17.2,h=4); }

// nur zur Ansicht
module sockel() translate([kopf.x,kopf.y,deck+1]) difference() {
    translate([-29,-12.4,0]) cube([58,24.8,10]);
    for (i=[0:11], s=[-1,1]) translate([-21+i*2.54,s*5.8-2.6,7]) cube([1.2,5.2,9]); }
module hebel() translate([kopf.x+25,kopf.y-9,deck+10]) rotate([0,-28,0]) { cylinder(d=2.2,h=15); translate([0,0,15]) sphere(d=5); }
module ic() translate([kopf.x-18,kopf.y-3.3,deck+11.4]) cube([20,6.6,3.6]);
module icpins() translate([kopf.x-8,kopf.y,deck+10]) for (i=[0:7],s=[-1,1]) translate([-9.2+i*2.54,s*3.9-.3,0]) cube([.7,.6,3]);
module espplatte() translate([modul.x-13,modul.y-26,deck-1]) cube([26,52,1.6]);
module espchip() translate([modul.x,modul.y,deck+.6]) { translate([-8,1,0]) cube([16,17,3]); translate([-4.5,-27,0]) cube([9,7.5,3.2]); }
module schacht() translate([modul.x-modulmass.x/2,modul.y-modulmass.y/2,deck-8]) cube([modulmass.x,modulmass.y,5]);
module rote() for (x=[buchsen[0],buchsen[1]]) buchse(x);
module schwarze() for (x=[buchsen[2],buchsen[3]]) buchse(x);
module buchse(x) translate([x,-42,deck-4]) difference() { cylinder(d=12,h=8); translate([0,0,2]) cylinder(d=4.2,h=9); }
module taste() translate([modul.x,-43,deck-3]) cylinder(d=16,h=5.4);
module passt() intersection() {   // muss leer sein: Platine samt 8 mm hoher Bauteile gegen das Gehäuse
    translate([-platine.x/2,-platine.y/2,10.1]) cube([platine.x,platine.y,9.5]); union() { oben(); unten(); } }

if (teil=="alles") { oben(); unten(); pultschale(); arm(); color("#33363b") { fuge(); blende(); leuchten(); kopfplatte(); glas(); }
    ring(); streiflicht(); schrift(); tastenring(); sockel(); hebel(); ic(); icpins(); espplatte(); espchip(); rote(); schwarze(); taste(); }
if (teil=="oben") oben();
if (teil=="unten") unten();
if (teil=="fuge") fuge();
if (teil=="blende") blende();
if (teil=="pultschale") pultschale();
if (teil=="glas") glas();
if (teil=="arm") arm();
if (teil=="ring") ring();
if (teil=="leuchten") leuchten();
if (teil=="streiflicht") streiflicht();
if (teil=="kopfplatte") kopfplatte();
if (teil=="statuslinie")
if (teil=="schrift") schrift();
if (teil=="tastenring") tastenring();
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
if (teil=="passt") passt();
