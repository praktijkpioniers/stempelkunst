/*
Eenvoudige Romeinse medaillon-mal voor boetseerklei
Ontwerp: laurierkrans met tekst "Fectio"

Wat deze versie doet:
- Minder details, dus beter printbaar en beter bruikbaar met klei.
- Alle symbolen steken POSITIEF omhoog in de mal.
- Als je klei erin drukt, komt de tekst en krans bol/duidelijk in de klei.
- Medaillon-afdruk: 60 mm doorsnee.
*/

$fn = 96;

// ---------- INSTELLINGEN ----------
mal_diameter = 80;      // totale buitenmaat van de mal
mal_height   = 10;      // dikte/hoogte van de mal

cavity_d     = 62;      // ronde uitsparing waar klei in gaat
cavity_depth = 4.0;     // diepte van de uitsparing

relief_h     = 2.8;     // hoogteverschil reliëf, goed zichtbaar in klei
base_z       = mal_height - cavity_depth + 0.25;


// ---------- HULPVORMEN ----------

// afgeronde ovale vorm, gebruikt voor laurierblaadjes
module rounded_oval(d=5, sx=1, sy=1, h=2.5, r=0.45){
    minkowski(){
        scale([sx, sy, 0.25])
            cylinder(d=d, h=max(0.4, h-r), $fn=48);
        sphere(r=r, $fn=18);
    }
}

// afgeronde ring
module raised_ring(d_outer, d_inner, h=1.5){
    difference(){
        rounded_oval(d=d_outer, sx=1, sy=1, h=h, r=0.35);
        translate([0,0,-2])
            cylinder(d=d_inner, h=h+6, $fn=120);
    }
}

// 1 laurierblad links of rechts
module laurel_leaf(angle, side=1){
    rotate([0,0,angle])
    translate([side*22,0,0])
    rotate([0,0,side*35])
        rounded_oval(d=4.2, sx=2.1, sy=0.62, h=2.4, r=0.38);

}


// ---------- Uitsparing voor klei ----------

module medallion_cavity(){
    // licht schuin, zodat klei makkelijker loskomt
    translate([0,0,mal_height-cavity_depth])
        cylinder(d1=cavity_d, d2=cavity_d-2.0, h=cavity_depth+0.3, $fn=160);
}


// ---------- Eenvoudig positief medaillonreliëf ----------

module simple_medallion_relief(){
    // rand om het medaillon
    translate([0,0,0])
        raised_ring(56, 53, h=1.6);

    translate([0,0,0.1])
        raised_ring(47, 45, h=1.2);

// laurierkrans rondom, maar onder en midden iets vrijer
for(a=[20:14:160]){
    rotate([0,0,a])
    translate([22,0,0])
    rotate([0,0,35])
        rounded_oval(d=4.6, sx=2.3, sy=0.72, h=2.8, r=0.48);
}

for(a=[200:14:340]){
    rotate([0,0,a])
    translate([22,0,0])
    rotate([0,0,35])
        rounded_oval(d=4.6, sx=2.3, sy=0.72, h=2.8, r=0.48);
}


    // centrale tekst
    // Let op: tekst wordt positief in de mal gezet.
    // In de klei-afdruk wordt dit reliëf zichtbaar.
translate([0,-1,-2.6])
minkowski(){

    linear_extrude(height=2.2)
        offset(r=0.6)

            mirror([1,0,0])
                text("Fectio",
                     size=16,
                     font="Liberation Sans:style=Bold",
                     halign="center",
                     valign="center");

    sphere(r=0.45,$fn=18);
}
    offset(r=0.9)
        text("Fectio",
             size=16,
             font="Liberation Sans:style=Bold",
             halign="center",
             valign="center");

    // klein kettinggaatje bovenaan:
    // dit paaltje maakt een gat/doordruk in de klei
    translate([0,27.2,0])
    difference(){
        rounded_oval(d=8.5, sx=1, sy=1, h=3.2, r=0.55);
        translate([0,0,-2])
            cylinder(d=3.8, h=8, $fn=48);
    }
}


// ---------- Complete mal ----------

module mold(){
    difference(){
        // stevige buitenvorm
        cylinder(d=mal_diameter, h=mal_height, $fn=180);

        // ronde uitsparing voor klei
        medallion_cavity();

        // negatieve details: deze vallen naar binnen in de mal
        translate([0,0,base_z-0.05])
            simple_medallion_relief();
    }
}

mold();
