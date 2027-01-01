// AutoScan OBD2 — Parametric Anti-Slip Protective Enclosure (OpenSCAD Source)
// Compatible with 48 x 38 mm AutoScan OBD2 PCB + Standard J1962 16-Pin Male Plug
// Recommended Material: PETG or ABS (>= 85C cabin temperature resistance)
// License: MIT (Copyright 2026 Creative Guild Contributors)

$fn = 48;

wall = 2.0;
pcb_w = 48.4;   // 48.0mm PCB + 0.4mm clearance
pcb_h = 20.0;   // Internal height for J1962 + ESP32-C3 + buck inductor
body_w = pcb_w + 2 * wall;
body_h = pcb_h + 2 * wall;
collar_len = 11.0;
body_len = 39.0;

module chamfer_box(w, h, l, c = 2.6) {
    linear_extrude(height = l)
        offset(r = c) offset(delta = -c)
            square([w, h], center = true);
}

module obd2_body() {
    difference() {
        union() {
            // Front J1962 collar
            chamfer_box(44.0, 21.6, collar_len + 3.0, 2.0);
            // Main ergonomic body
            translate([0, 0, collar_len + 2.0])
                chamfer_box(body_w, body_h, body_len - 2.0, 3.0);
            // Anti-slip side grip ribs (left & right)
            for (z = [18, 28, 38]) {
                for (sx = [-1, 1]) {
                    translate([sx * (body_w / 2 - 0.3), 0, z])
                        scale([0.9, 1.0, 1.0])
                            cylinder(h = 4.2, r = 1.4, center = true);
                }
            }
        }
        // J1962 front opening
        translate([0, 0, -0.5])
            chamfer_box(40.2, 17.6, collar_len + 4.0, 1.4);
        // Main PCB bay cavity
        translate([0, 0, collar_len + 2.5])
            chamfer_box(pcb_w, pcb_h, body_len + 2.0, 1.6);
        // 3x LED light-pipe holes (Power / CAN / BLE)
        for (x = [-11, 0, 11]) {
            translate([x, body_h / 2 - 1.0, 36.0])
                rotate([90, 0, 0])
                    cylinder(h = 4.0, r = 1.8, center = true);
        }
        // USB-C debug/flashing port cutout on side
        translate([body_w / 2 - 1.0, 0, 41.0])
            rotate([0, 90, 0])
                chamfer_box(4.0, 9.6, 4.0, 1.2);
    }
}

module obd2_pull_cap() {
    union() {
        // Inner snap-fit plug
        chamfer_box(pcb_w - 0.4, pcb_h - 0.4, 3.2, 1.6);
        // Flared pull-tab lip for easy removal
        translate([0, 0, 3.0])
            chamfer_box(body_w + 2.0, body_h + 1.4, 5.2, 3.2);
    }
}

// Render assembled preview (comment out one to export individually)
obd2_body();
translate([0, 0, 47.0]) obd2_pull_cap();
