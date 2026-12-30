// Prüft den Zusammenbau: schiebt jedes Teil auf seinem Einbauweg zurück und zeigt, was dabei im Weg ist.
// s = Abstand zur Endlage. Bei s = 0 muss alles leer sein. Kurz davor stoßen nur die Rastnasen an (wenige mm³), weiter weg wieder nichts.
// openscad -D 'weg="schalen"' -D s=1 -o x.stl einbau.scad
include <part_spy.scad>
teil = "nichts"; weg = "schalen"; s = 0;
module hoch() translate([0,0,s]) children();
module tief() translate([0,0,-s]) children();
module kippen() translate([0,kopf.y+1.5,deck]) rotate([s,0,0]) translate([0,-kopf.y-1.5,-deck]) children();      // s in Grad
module schraeg_raus(q) translate([q.x,q.y,deck-(schraeg-q.y)*tan(neigung)]) rotate([neigung,0,0]) translate([0,0,-s]) rotate([-neigung,0,0]) translate([-q.x,-q.y,-deck+(schraeg-q.y)*tan(neigung)]) children();
module an_schirm(r=1) if (r>0) auf_schraege(schirm) children(); else rotate([-neigung,0,0]) translate([-schirm.x,-schirm.y,-deck+(schraeg-schirm.y)*tan(neigung)]) children();
module pruef(n) if (weg==n) intersection() { children(0); children(1); }
pruef("schalen") { hoch() { oben(); bolzen(); schirmmodul(); tastenhalter(); } unten(); }
pruef("platine") { hoch() translate([platinenmitte-platine.x/2,-platine.y/2,unterkante]) difference() { cube([platine.x,platine.y,1.6]); for (q=platinenloch) translate([q.x-platinenmitte+platine.x/2,q.y+platine.y/2,-1]) cylinder(d=3.2,h=4,$fn=32); } unten(); }
pruef("kopfplatte") { hoch() kopfplatte(); oben(); }     // der Hebelsockel kommt erst danach hinein
pruef("saeule") { hoch() saeule(); oben(); }
pruef("adapter") { translate([0,s,0]) { adapterplatte(); adapterstecker(); } saeule(); }
pruef("rueckwand") { translate([0,s,0]) rueckwand(); saeule(); }
pruef("kopfdeckel") { translate([0,-s,0]) kopfdeckel(); saeule(); }
pruef("kamerakopf") { translate([0,-max(0,s-9.5),-min(s,9.5)]) { kamerakopf(); schlitten(); kameraboard(); } union() { kopfdeckel(); saeule(); } }      // 9,5 mm nach unten, dann nach vorn
pruef("schlitten") { hoch() { schlitten(); kameraboard(); boardteile(); } kamerakopf(); }
pruef("kameraboard") { hoch() kameraboard(); schlitten(); }
pruef("lichtring") { tief() ring(); kamerakopf(); }
pruef("lichtsaeule") { kippen() { leuchten(); } union() { oben(); kopfplatte(); } }
pruef("seitenstreifen") { seitenstreifen(s); leuchten(); }
pruef("armdeckel") { hoch() armdeckel(); leuchten(); }
pruef("tastenhalter") { schraeg_raus(taster) tastenhalter(); oben(); }
pruef("taste") { schraeg_raus(taster) taste(); oben(); }
pruef("ablage") { translate([0,s,0]) { ablage(); } union() { oben(); unten(); saeule(); rueckwand(); } }
pruef("unterbau") { tief() unterbau(); unten(); }
pruef("schublade") { translate([s,0,0]) { schublade(); kopfprobe(); } union() { unterbau(); unten(); } }
pruef("smdkopf") { hoch() smdoben("gross"); union() { oben(); kopfplatte(); sockel(); hebelflach(); leuchten(); } }
pruef("display") { an_schirm() translate([-modul.x/2,0,-6.5]) rotate([0,s,0]) translate([modul.x/2,0,6.5]) an_schirm(-1) schirmmodul(); oben(); }      // s in Grad: links einhaken, rechts hochdrücken
