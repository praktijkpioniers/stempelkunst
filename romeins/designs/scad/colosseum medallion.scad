//
// Colosseum medallion mal - 60 mm medaillon
// De afbeelding is als 5 mm diepe uitsparing in de bodem gemaakt.
// Daardoor komt het Colosseum verhoogd OP de klei te liggen.
//
// OpenSCAD: F6 renderen, daarna exporteren als STL.
//

$fn = 96;

// Afmetingen
medallion_diameter = 60;     // diameter van het klei-medaillon
outer_diameter = 72;         // buitenmaat van de mal
rim_height = 14;             // totale hoogte van de mal
base_thickness = 6;          // bodem onder de klei
clay_depth = 8;              // ruimte voor klei boven de bodem
relief_depth = 3;            // DIEPTE van het Colosseum in de mal

// Detailinstellingen
groove_width = 1.6;          // breder = beter zichtbaar in klei
colosseum_width = 48;
colosseum_height = 30;


// =============================
// MAL
// =============================

difference() {
    // stevige ronde mal
    cylinder(d = outer_diameter, h = rim_height);

    // ronde holte waar de klei in komt
    translate([0, 0, base_thickness])
        cylinder(d = medallion_diameter, h = clay_depth + 1);

    // 5 mm diepe Colosseum-uitsparing in de bodem van de mal
    // Deze uitsparing begint precies op de bodem van de kleiruimte.
    translate([0, 0, base_thickness - relief_depth])
        linear_extrude(height = relief_depth + 0.3)
            colosseum_2d();
}


// =============================
// 2D COLOSSEUM-TEKENING
// Dit zijn GROEVEN in de mal.
// In klei worden ze dus verhoogde lijnen.
// =============================

module colosseum_2d() {
    union() {
        // Buitencontour van het Colosseum
        ellipse_ring(colosseum_width, colosseum_height, groove_width);

        // Binnenste arenacontour
        ellipse_ring(25, 13, groove_width);

        // Horizontale verdiepingslijnen
        curved_band(42, 24, 0.72);
        curved_band(39, 21, 0.43);
        curved_band(36, 18, 0.14);
        curved_band(32, 15, -0.16);

        // Grote boogopeningen vooraan
        for (x = [-18, -12, -6, 0, 6, 12, 18]) {
            translate([x, -5, 0])
                arch_2d(4.2, 8.5, groove_width);
        }

        // Kleinere bovenbogen
        for (x = [-16, -10, -4, 2, 8, 14]) {
            translate([x, 5.5, 0])
                arch_2d(3.4, 6.3, groove_width * 0.9);
        }

        // Verticale scheidingen/kolommen
        for (x = [-21, -15, -9, -3, 3, 9, 15, 21]) {
            line_2d([x, -10], [x + 1.2, 9], groove_width * 0.8);
        }

        // Gebroken bovenrand, zodat het direct als Colosseum herkenbaar is
        line_2d([-20, 12], [-12, 14], groove_width);
        line_2d([-12, 14], [-3, 13], groove_width);
        line_2d([-3, 13], [6, 15], groove_width);
        line_2d([6, 15], [16, 12], groove_width);
        line_2d([16, 12], [22, 9], groove_width);

        // Schaduw/stenen details
        line_2d([-22, -1], [-18, 1], groove_width * 0.7);
        line_2d([17, -1], [21, 1], groove_width * 0.7);
        line_2d([-10, -12], [10, -12], groove_width * 0.8);
    }
}


// =============================
// HULPMODULES
// =============================

module ellipse_ring(w, h, t) {
    difference() {
        scale([w/2, h/2])
            circle(r = 1);
        scale([(w - 2*t)/2, (h - 2*t)/2])
            circle(r = 1);
    }
}

module curved_band(w, h, y) {
    intersection() {
        difference() {
            scale([w/2, h/2])
                circle(r = 1);
            scale([(w - 2*groove_width)/2, (h - 2*groove_width)/2])
                circle(r = 1);
        }
        translate([-w/2, y * h/2 - groove_width/2])
            square([w, groove_width * 2]);
    }
}

module line_2d(p1, p2, w) {
    hull() {
        translate(p1)
            circle(d = w);
        translate(p2)
            circle(d = w);
    }
}

module arch_2d(w, h, t) {
    // U-vormige Romeinse boog
    union() {
        line_2d([-w/2, -h/2], [-w/2, h/3], t);
        line_2d([ w/2, -h/2], [ w/2, h/3], t);

        // boog bovenaan
        difference() {
            translate([0, h/3])
                circle(d = w + t);
            translate([0, h/3])
                circle(d = w - t);
            translate([-(w+t), -h])
                square([(w+t)*2, h + h/3]);
        }
    }
}
