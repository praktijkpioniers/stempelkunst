// ============================================================
// CLAY MEDALLION / COIN PRESS MOLD
// Tres partes:
// 1. Annulus lateralis
// 2. Lamina inferior cum facie A
// 3. Pressorium superius cum facie B
//
// Nomina codicis Anglica sunt; commentarii Latine scripti sunt.
// ============================================================

$fn = 160;


// ============================================================
// GENERAL PARAMETERS
// ============================================================

// Mensura principalis nummi vel numismatis
coin_diameter = 50;

// Annulus exterior
ring_wall = 5;
ring_height = 15;

// Spatium mechanicum inter partes mobiles
clearance = 0.35;

// Crassitudines partium
base_height = 4;
die_height = 4;
plunger_height = 4;

// Altitudo vel profunditas formae in facie
relief_depth = 0.8;

// Spatium inter partes in praevisione
preview_gap = 10;

// Parva superpositio ad errores booleanos vitandos
boolean_bite = 0.05;


// ============================================================
// OUTPUT SELECTION
// ============================================================

// Optiones:
// "preview"       = omnes partes separatae
// "ring"          = solus annulus
// "bottom_plate"  = sola pars inferior
// "top_plunger"   = solum pressorium superius
// "assembled"     = simul compositum ad inspiciendum

//output_part = "preview";
//output_part = "bottom_plate";
output_part = "top_plunger";
//output_part = "ring";


// ============================================================
// FACE METHOD CONFIGURATION
// ============================================================

// Modi faciei:
// "text"
// "svg"
// "heightmap"
// "stl"
// "simple_test"

face_A_method = "heightmap";
//face_B_method = "text";
face_B_method = "heightmap";


// Modi formae:
// "engraved" = cavum in forma; in argilla erit elevatum
// "raised"   = elevatum in forma; in argilla erit depressum

face_A_mode = "engraved";
face_B_mode = "engraved";

// Si verum, ars speculatur ut impressio finalis recte legatur
face_A_mirror_x = true;
face_A_mirror_y = false;
face_A_mirror_z = false;

face_B_mirror_x = true;
face_B_mirror_y = false;
face_B_mirror_z = false;


// ============================================================
// TEXT PARAMETERS
// ============================================================

face_A_text = "FACE A";
face_B_text = "TEST";

face_A_text_size = 7.5;
face_B_text_size = 7.5;

face_A_text_font = "Noto Sans Symbols 2:style=Bold"; //"Liberation Sans:style=Bold";
face_B_text_font = "Liberation Sans:style=Bold";


// ============================================================
// SVG PARAMETERS
// ============================================================

face_A_svg = "face_a.svg";
face_B_svg = "face_b.svg";

face_A_svg_scale_x = 1;
face_A_svg_scale_y = 1;
face_A_svg_rotate_z = 0;
face_A_svg_offset_x = 0;
face_A_svg_offset_y = 0;

face_B_svg_scale_x = 1;
face_B_svg_scale_y = 1;
face_B_svg_rotate_z = 0;
face_B_svg_offset_x = 0;
face_B_svg_offset_y = 0;


// ============================================================
// HEIGHTMAP PARAMETERS
// ============================================================

// Nota: surface() rudis est; imago saepe opus habet praeparatione.
face_A_heightmap = "waterlinie_museum_coin_512.png";
face_B_heightmap = "waterlinie_museum_coin_256.png";
//face_B_heightmap = "water_museums_global_network_rounf_logo.png";

// Scala XY ad imaginem circiter in nummo aptandam
face_A_heightmap_scale_x = coin_diameter / 512;
face_A_heightmap_scale_y = coin_diameter / 512;
face_A_heightmap_scale_z = relief_depth / 20;

face_B_heightmap_scale_x = coin_diameter / 255;
face_B_heightmap_scale_y = coin_diameter / 255;
face_B_heightmap_scale_z = relief_depth / 60;

face_A_heightmap_rotate_x = 0;
face_A_heightmap_rotate_y = 0;
face_A_heightmap_rotate_z = 0;

face_B_heightmap_rotate_x = 0;
face_B_heightmap_rotate_y = 0;
face_B_heightmap_rotate_z = 0;

face_A_heightmap_offset_x = 0;
face_A_heightmap_offset_y = 0;
face_A_heightmap_offset_z = 0;

face_B_heightmap_offset_x = 0;
face_B_heightmap_offset_y = 0;
face_B_heightmap_offset_z = 0;

face_A_heightmap_invert = true; //false;
face_B_heightmap_invert = false;


// ============================================================
// STL RELIEF PARAMETERS
// ============================================================

// Haec via optima est pro sculptura ex Blender exportata.
face_A_stl = "face_a_relief.stl";
face_B_stl = "ceasar.stl";

// Scala separata per axem
face_A_stl_scale_x = 1;
face_A_stl_scale_y = 1; 
face_A_stl_scale_z = 1;

face_B_stl_scale_x = 0.9;
face_B_stl_scale_y = 0.9;
face_B_stl_scale_z = 0.20; 

// Rotatio gradibus
face_A_stl_rotate_x = 0;
face_A_stl_rotate_y = 0;
face_A_stl_rotate_z = 0;

face_B_stl_rotate_x = 0;
face_B_stl_rotate_y = 0;
face_B_stl_rotate_z = 0; 

// Translatio post scalationem et rotationem  
face_A_stl_offset_x = 0;
face_A_stl_offset_y = 0;
face_A_stl_offset_z = 0;

face_B_stl_offset_x = 0;
face_B_stl_offset_y = -6;
face_B_stl_offset_z = 0;

// Secare intra circulum nummi
face_A_stl_clip_to_coin = false; //true;
face_B_stl_clip_to_coin = false; //true;


// ============================================================
// SIMPLE TEST PARAMETERS
// ============================================================

face_A_test_label = "𐆘"; //"𐆖";
face_B_test_label = "B";


// ============================================================
// DERIVED PARAMETERS
// ============================================================

ring_inner_d = coin_diameter + 2 * clearance;
ring_outer_d = ring_inner_d + 2 * ring_wall;

bottom_die_d = coin_diameter;
top_die_d = ring_inner_d - 2 * clearance;
plunger_d = ring_inner_d - 2 * clearance;


// ============================================================
// BASIC HELPERS
// ============================================================

module coin_clip_3d(d = coin_diameter, h = 20) {
    // Cylindrus ad res intra faciem nummi secandas
    cylinder(d = d, h = h, center = false);
}


module apply_mirror_3d(mx = false, my = false, mz = false) {
    // Speculum per axes, cum scala negativa si opus est
    scale([
        mx ? -1 : 1,
        my ? -1 : 1,
        mz ? -1 : 1
    ])
        children();
}


module apply_mirror_2d(mx = false, my = false) {
    // Speculum planum pro arte 2D
    scale([
        mx ? -1 : 1,
        my ? -1 : 1
    ])
        children();
}


// ============================================================
// 2D FACE SOURCES
// ============================================================

module face_text_2d(label_text = "TEXT", text_size = 8, font_name = "Liberation Sans:style=Bold") {
    // Textus planus ad extrusionem
    text(
        label_text,
        size = text_size,
        halign = "center",
        valign = "center",
        font = font_name
    );
}


module face_svg_2d(
    svg_file = "face.svg",
    scale_x = 1,
    scale_y = 1,
    rotate_z = 0,
    offset_x = 0,
    offset_y = 0
) {
    // Imago SVG importata atque posita
    translate([offset_x, offset_y])
        rotate(rotate_z)
            scale([scale_x, scale_y])
                import(svg_file, center = true);
}


module face_simple_test_2d(label_text = "TEST") {
    // Signum simplex ad probationem celerem
    union() {
        difference() {
            circle(d = coin_diameter * 0.82);
            circle(d = coin_diameter * 0.76);
        }

        difference() {
            circle(d = coin_diameter * 0.56);
            circle(d = coin_diameter * 0.52);
        }

        for (a = [0:45:315]) {
            rotate(a)
                translate([0, coin_diameter * 0.33])
                    circle(d = coin_diameter * 0.045);
        }

        text(
            label_text,
            size = coin_diameter * 0.22,
            halign = "center",
            valign = "center",
            font = "Noto Sans Symbols 2:style=Bold"
        );
    }
}


// ============================================================
// 3D FACE SOURCES
// ============================================================

module extruded_2d_relief(
    method = "text",
    label_text = "TEXT",
    text_size = 8,
    font_name = "Liberation Sans:style=Bold",
    svg_file = "face.svg",
    svg_scale_x = 1,
    svg_scale_y = 1,
    svg_rotate_z = 0,
    svg_offset_x = 0,
    svg_offset_y = 0,
    test_label = "TEST"
) {
    // Ars 2D in solidum tenue extruditur
    linear_extrude(height = relief_depth+0.01 + boolean_bite)
        if (method == "text") {
            face_text_2d(label_text, text_size, font_name);
        }
        else if (method == "svg") {
            face_svg_2d(
                svg_file,
                svg_scale_x,
                svg_scale_y,
                svg_rotate_z,
                svg_offset_x,
                svg_offset_y
            );
        }
        else if (method == "simple_test") {
            face_simple_test_2d(test_label);
        }
        else {
            face_simple_test_2d("?");
        }
}


module heightmap_relief(
    heightmap_file = "face.png",
    scale_x = coin_diameter / 100,
    scale_y = coin_diameter / 100,
    scale_z = relief_depth / 20,
    rotate_x = 0,
    rotate_y = 0,
    rotate_z = 0,
    offset_x = 0,
    offset_y = 0,
    offset_z = 0,
    invert_image = false,
    clip_to_coin = true,
    clip_d = coin_diameter
) {
    // Imago raster ad superficiem 3D convertitur
    module raw_heightmap() {
        translate([offset_x, offset_y, offset_z])
            rotate([rotate_x, rotate_y, rotate_z])
                scale([scale_x, scale_y, scale_z])
                    surface(file = heightmap_file, center = true, invert = invert_image);
    }

    if (clip_to_coin) {
        intersection() {
            coin_clip_3d(d = clip_d, h = relief_depth * 8 + 10);
            raw_heightmap();
        }
    }
    else {
        raw_heightmap();
    }
}


module imported_stl_relief(
    stl_file = "relief.stl",

    scale_x = 1,
    scale_y = 1,
    scale_z = 1,

    rotate_x = 0,
    rotate_y = 0,
    rotate_z = 0,

    offset_x = 0,
    offset_y = 0,
    offset_z = 0,

    mirror_x = false,
    mirror_y = false,
    mirror_z = false,

    clip_to_coin = true,
    clip_d = coin_diameter,
    clip_height = 50
) {
    // STL ex Blender vel alio instrumento importatur
    module raw_import() {
        translate([offset_x, offset_y, offset_z])
            rotate([rotate_x, rotate_y, rotate_z])
                scale([
                    mirror_x ? -scale_x : scale_x,
                    mirror_y ? -scale_y : scale_y,
                    mirror_z ? -scale_z : scale_z
                ])
                    import(stl_file, convexity = 10);
    }

    if (clip_to_coin) {
        intersection() {
            coin_clip_3d(d = clip_d, h = clip_height);
            raw_import();
        }
    }
    else {
        raw_import();
    }
}


// ============================================================
// FACE DISPATCHER
// ============================================================

module face_relief_3d(
    side = "A",
    clip_d = coin_diameter
) {
    // Hic eligitur unde facies veniat: textus, SVG, heightmap, STL, probatio

    if (side == "A") {
        apply_mirror_3d(face_A_mirror_x, face_A_mirror_y, face_A_mirror_z) {
            if (face_A_method == "heightmap") {
                heightmap_relief(
                    heightmap_file = face_A_heightmap,
                    scale_x = face_A_heightmap_scale_x,
                    scale_y = face_A_heightmap_scale_y,
                    scale_z = face_A_heightmap_scale_z,
                    rotate_x = face_A_heightmap_rotate_x,
                    rotate_y = face_A_heightmap_rotate_y,
                    rotate_z = face_A_heightmap_rotate_z,
                    offset_x = face_A_heightmap_offset_x,
                    offset_y = face_A_heightmap_offset_y,
                    offset_z = face_A_heightmap_offset_z,
                    invert_image = face_A_heightmap_invert,
                    clip_to_coin = false, //true,
                    clip_d = clip_d
                );
            }
            else if (face_A_method == "stl") {
                imported_stl_relief(
                    stl_file = face_A_stl,
                    scale_x = face_A_stl_scale_x,
                    scale_y = face_A_stl_scale_y,
                    scale_z = face_A_stl_scale_z,
                    rotate_x = face_A_stl_rotate_x,
                    rotate_y = face_A_stl_rotate_y,
                    rotate_z = face_A_stl_rotate_z,
                    offset_x = face_A_stl_offset_x,
                    offset_y = face_A_stl_offset_y,
                    offset_z = face_A_stl_offset_z,
                    mirror_x = false,
                    mirror_y = false,
                    mirror_z = false,
                    clip_to_coin = face_A_stl_clip_to_coin,
                    clip_d = clip_d,
                    clip_height = relief_depth * 8 + 20
                );
            }
            else {
                intersection() {
                    coin_clip_3d(d = clip_d, h = relief_depth + boolean_bite + 1);

                    extruded_2d_relief(
                        method = face_A_method,
                        label_text = face_A_text,
                        text_size = face_A_text_size,
                        font_name = face_A_text_font,
                        svg_file = face_A_svg,
                        svg_scale_x = face_A_svg_scale_x,
                        svg_scale_y = face_A_svg_scale_y,
                        svg_rotate_z = face_A_svg_rotate_z,
                        svg_offset_x = face_A_svg_offset_x,
                        svg_offset_y = face_A_svg_offset_y,
                        test_label = face_A_test_label
                    );
                }
            }
        }
    }

    else if (side == "B") {
        apply_mirror_3d(face_B_mirror_x, face_B_mirror_y, face_B_mirror_z) {
            if (face_B_method == "heightmap") {
                heightmap_relief(
                    heightmap_file = face_B_heightmap,
                    scale_x = face_B_heightmap_scale_x,
                    scale_y = face_B_heightmap_scale_y,
                    scale_z = face_B_heightmap_scale_z,
                    rotate_x = face_B_heightmap_rotate_x,
                    rotate_y = face_B_heightmap_rotate_y,
                    rotate_z = face_B_heightmap_rotate_z,
                    offset_x = face_B_heightmap_offset_x,
                    offset_y = face_B_heightmap_offset_y,
                    offset_z = face_B_heightmap_offset_z,
                    invert_image = face_B_heightmap_invert,
                    clip_to_coin = false, //true,
                    clip_d = clip_d
                );
            }
            else if (face_B_method == "stl") {
                imported_stl_relief(
                    stl_file = face_B_stl,
                    scale_x = face_B_stl_scale_x,
                    scale_y = face_B_stl_scale_y,
                    scale_z = face_B_stl_scale_z,
                    rotate_x = face_B_stl_rotate_x,
                    rotate_y = face_B_stl_rotate_y,
                    rotate_z = face_B_stl_rotate_z,
                    offset_x = face_B_stl_offset_x,
                    offset_y = face_B_stl_offset_y,
                    offset_z = face_B_stl_offset_z,
                    mirror_x = false,
                    mirror_y = false,
                    mirror_z = false,
                    clip_to_coin = face_B_stl_clip_to_coin,
                    clip_d = clip_d,
                    clip_height = relief_depth * 8 + 20
                );
            }
            else {
                intersection() {
                    coin_clip_3d(d = clip_d, h = relief_depth + boolean_bite + 1);

                    extruded_2d_relief(
                        method = face_B_method,
                        label_text = face_B_text,
                        text_size = face_B_text_size,
                        font_name = face_B_text_font,
                        svg_file = face_B_svg,
                        svg_scale_x = face_B_svg_scale_x,
                        svg_scale_y = face_B_svg_scale_y,
                        svg_rotate_z = face_B_svg_rotate_z,
                        svg_offset_x = face_B_svg_offset_x,
                        svg_offset_y = face_B_svg_offset_y,
                        test_label = face_B_test_label
                    );
                }
            }
        }
    }
}


// ============================================================
// WORKING DIE
// ============================================================

module working_die(
    d = coin_diameter,
    h = die_height,
    side = "A",
    mode = "engraved"
) {
    // Una machina ad utramque faciem creandam
    if (mode == "raised") {
        union() {
            cylinder(d = d, h = h);

            translate([0, 0, h])
                face_relief_3d(side = side, clip_d = d);
        }
    }

    else if (mode == "engraved") {
        difference() {
            cylinder(d = d, h = h);

            // Cavum paulo altius intrat, ne facies coincidentes errores faciant
            translate([0, 0, h - relief_depth - boolean_bite])
                face_relief_3d(side = side, clip_d = d);
        }
    }

    else {
        // Si modus malus est, corpus nudum ostenditur
        cylinder(d = d, h = h);
    }
}


// ============================================================
// STRUCTURAL PARTS
// ============================================================

module ring() {
    // Annulus lateralis qui limbum argillae definit
    difference() {
        cylinder(d = ring_outer_d, h = ring_height);

        translate([0, 0, -0.1])
            cylinder(d = ring_inner_d, h = ring_height + 0.2);
    }
}


module bottom_plate() {
    // Pars inferior: basis lata et forma faciei A
    union() {
        cylinder(d = ring_outer_d, h = base_height);

        translate([0, 0, base_height])
            working_die(
                d = bottom_die_d,
                h = die_height,
                side = "A",
                mode = face_A_mode
            );
    }
}


module top_plunger() {
    // Pressorium superius: intrat annulum et faciem B deorsum premit
    translate([0,0,plunger_height])
    scale ([1,1,-1])
    union() {
        // Corpus quod intra annulum labitur
        translate([0, 0, die_height])
            cylinder(d = plunger_d, h = plunger_height);

        // Facies activa deorsum versa
        
        translate([0, 0, die_height])
        
            rotate([180, 0, 0])
                working_die(
                    d = top_die_d,
                    h = die_height,
                    side = "B",
                    mode = face_B_mode
                );
    }
}


module assembled_view() {
    // Visus compositus ad inspiciendam mechanicam
    bottom_plate();

    translate([0, 0, base_height + die_height])
        ring();

    translate([0, 0, base_height + die_height + ring_height + plunger_height + die_height])
        rotate([180, 0, 0])
            top_plunger();
}


module preview_layout() {
    // Partes separatae ad imprimendum vel inspiciendum
    translate([-ring_outer_d - preview_gap, 0, 0])
        bottom_plate();

    translate([0, 0, 0])
        ring();

    //scale ([1,1,-1])
    translate([ring_outer_d + preview_gap, 0, 0])
        top_plunger();
}


// ============================================================
// OUTPUT
// ============================================================

if (output_part == "preview") {
    preview_layout();
}
else if (output_part == "ring") {
    ring();
}
else if (output_part == "bottom_plate") {
    bottom_plate();
}
else if (output_part == "top_plunger") {
    
    top_plunger();
}
else if (output_part == "assembled") {
    assembled_view();
}
else {
    preview_layout();
}
