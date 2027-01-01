// SolarAlert Radio - Rugged Outdoor Enclosure with Integrated Carry Handle
// Creative Guild Project #77 | 100% Original MIT Open-Source Hardware
// Compatible with 112x64mm SolarAlert Mainboard + 18650 + 40mm Speaker + 95x55mm 6V Solar Panel

$fn = 48;

body_w = 134;
body_h = 76;
body_d = 44;
wall   = 3.0;
corner_r = 7.0;

module rounded_box(w, h, d, r) {
    hull() {
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * (w/2 - r), sy * (h/2 - r), 0])
                cylinder(h = d, r = r, center = true);
        }
    }
}

module front_shell() {
    difference() {
        rounded_box(body_w, body_h, body_d/2, corner_r);
        // Inner cavity for 112x64mm PCB + speaker
        translate([0, 0, -wall])
            rounded_box(body_w - 2*wall, body_h - 2*wall, body_d/2, corner_r - wall);
        // 40mm Speaker acoustic aperture (left)
        translate([-30, -4, body_d/4])
            cylinder(h = wall*3, d = 38, center = true);
        // 0.96" OLED display window (center-top)
        translate([12, 14, body_d/4])
            cube([28, 16, wall*3], center = true);
        // EC11 rotary encoder shaft cutout (right-bottom)
        translate([44, -14, body_d/4])
            cylinder(h = wall*3, d = 7.4, center = true);
        // Tactile buttons (SOS, Band, Watch, Light)
        for (i = [0:3]) {
            translate([-2 + i*13, -16, body_d/4])
                cylinder(h = wall*3, d = 7.0, center = true);
        }
        // Left-side port bay (USB-C, USB-A 5V Out, 3.5mm TRS)
        translate([-body_w/2, 8, -2])  cube([wall*4, 10, 5], center = true);
        translate([-body_w/2, -6, -2]) cube([wall*4, 14, 7], center = true);
        translate([-body_w/2, -20, -2]) rotate([0, 90, 0]) cylinder(h = wall*4, d = 7.0, center = true);
        // Right-side 1W Spotlight & Dual SOS LED cutouts
        translate([body_w/2, 12, 0]) rotate([0, 90, 0]) cylinder(h = wall*4, d = 18, center = true);
        translate([body_w/2, -8, 2]) rotate([0, 90, 0]) cylinder(h = wall*4, d = 7, center = true);
        translate([body_w/2, -18, 2]) rotate([0, 90, 0]) cylinder(h = wall*4, d = 7, center = true);
    }
}

module back_shell() {
    difference() {
        rounded_box(body_w, body_h, body_d/2, corner_r);
        translate([0, 0, wall])
            rounded_box(body_w - 2*wall, body_h - 2*wall, body_d/2, corner_r - wall);
        // 95x55mm 6V Solar Panel flush recess
        translate([0, 0, -body_d/4 + 1.2])
            cube([96.5, 56.5, 3.2], center = true);
    }
    // 4x M3 PCB standoffs matching 112x64mm board mounting holes (101 x 53mm pitch)
    for (sx = [-1, 1], sy = [-1, 1]) {
        translate([sx * 50.5, sy * 26.5, 4])
            difference() {
                cylinder(h = 10, d = 7.0, center = true);
                cylinder(h = 12, d = 3.2, center = true);
            }
    }
}

module rugged_handle_bumper() {
    // Integrated top carry handle
    difference() {
        translate([0, body_h/2 + 12, 0])
            rounded_box(92, 26, 16, 8);
        translate([0, body_h/2 + 10, 0])
            rounded_box(68, 16, 22, 5);
    }
    // 4x Corner shock-absorbing TPU bumpers
    for (sx = [-1, 1], sy = [-1, 1]) {
        translate([sx * (body_w/2 - 5), sy * (body_h/2 - 5), 0])
            rounded_box(20, 20, body_d + 4, 8);
    }
}

// Render full assembly preview
color([0.16, 0.18, 0.21]) translate([0, 0, body_d/4]) front_shell();
color([0.13, 0.15, 0.18]) translate([0, 0, -body_d/4]) back_shell();
color([0.96, 0.36, 0.08]) rugged_handle_bumper();
