/* Parametric, flat-print book stand. Dimensions in millimetres.
   Change `view` to "plate", "assembly", "side", "crossbar", or "panel". */
view = "plate"; // [plate, assembly, side, crossbar, panel]

// Stand geometry
stand_width = 150;          // overall crossbar length
stand_height = 180;         // overall height
stand_depth = 110;          // foot length, front to back
shelf_depth = 50;           // useful depth before inclined back
back_lean = 30;             // horizontal offset from shelf to top
lip_height = 30;            // book-retaining front lip, above table
part_thickness = 4;         // flat-print height and joint material thickness
beam_width = 8;
foot_height = 12;
side_inset = 10;            // crossbar end to each side centreline
front_joint = 20;           // joint positions measured from front of foot
rear_joint = 100;
fit_clearance = 0.30;       // added to slot width, calibrate to your printer
joint_extra_depth = 0.15;   // added to each half-slot depth
panel_height = 150;          // separate perforated book support
panel_thickness = 1.2;
panel_border = 8;
panel_rib = 8;
tie_hole_diameter = 3.2;
plate_gap = 5;
$fn = 32;

back_rise = stand_height - foot_height;
back_length = sqrt(back_rise*back_rise + back_lean*back_lean);
// Shelf slopes down towards the back, perpendicular to the leaning back.
shelf_front_z = foot_height + (shelf_depth-beam_width/2)*back_lean/back_rise;
slot_width = part_thickness + fit_clearance;
slot_depth = foot_height/2 + joint_extra_depth;
assert(stand_width > 2*side_inset + slot_width, "Crossbar is too short");
assert(stand_depth > rear_joint + slot_width/2, "Rear joint must fit on foot");
assert(front_joint > slot_width/2 && rear_joint > front_joint + slot_width, "Invalid joint positions");
assert(shelf_depth + back_lean < stand_depth, "Back apex must be inside the foot");
assert(foot_height > 2*joint_extra_depth && lip_height > shelf_front_z+beam_width/2, "Lip must rise above the shelf");
assert(panel_height < back_length, "Panel must fit between shelf and back apex");
assert(panel_border > tie_hole_diameter, "Panel border must accommodate tie holes");

module strut(a, b, w) {
    hull() { translate(a) circle(d=w); translate(b) circle(d=w); }
}

module side_2d() {
    difference() {
        union() {
            square([stand_depth, foot_height]);
            // Rounded structural members join the continuous base.
            strut([shelf_depth, foot_height-beam_width/2],
                  [shelf_depth+back_lean, stand_height-beam_width/2], beam_width);
            strut([stand_depth-beam_width/2, foot_height-beam_width/2],
                  [shelf_depth+back_lean, stand_height-beam_width/2], beam_width);
            // This upper edge is perpendicular to the back. The lower base
            // remains flat on the table and carries the half-lap joints.
            strut([beam_width/2, shelf_front_z], [shelf_depth, foot_height], beam_width);
            square([beam_width, lip_height]);
        }
        // Open from the bottom. The mating crossbar slots open from the top.
        for (x = [front_joint, rear_joint])
            translate([x-slot_width/2, -0.01]) square([slot_width, slot_depth+0.01]);
    }
}

module bar_2d() {
    difference() {
        square([stand_width, foot_height]);
        for (x = [side_inset, stand_width-side_inset])
            translate([x-slot_width/2, foot_height-slot_depth])
                square([slot_width, slot_depth+0.01]);
    }
}
module panel_2d() {
    difference() {
        square([stand_width, panel_height]);
        // Four broad openings leave a rim and a cross-shaped support.
        for (x = [panel_border, (stand_width+panel_rib)/2])
            for (y = [panel_border, (panel_height+panel_rib)/2])
                translate([x,y]) square([(stand_width-2*panel_border-panel_rib)/2,
                                        (panel_height-2*panel_border-panel_rib)/2]);
        // One hole at each side of the panel for a loop around each side strut.
        for (x = [side_inset, stand_width-side_inset])
            for (y = [panel_border/2, panel_height-panel_border/2])
                translate([x,y]) circle(d=tie_hole_diameter);
    }
}
module panel() { linear_extrude(height=panel_thickness) panel_2d(); }
module side() { linear_extrude(height=part_thickness) side_2d(); }
module bar() { linear_extrude(height=part_thickness) bar_2d(); }

module plate() {
    side();
    translate([stand_depth+plate_gap, 0, 0]) side();
    translate([0, stand_height+plate_gap, 0]) bar();
    translate([0, stand_height+foot_height+2*plate_gap, 0]) bar();
}
module assembly() {
    // Map the side profiles into the vertical X-Z plane.
    for (y = [side_inset-part_thickness/2, stand_width-side_inset-part_thickness/2])
        multmatrix([[1,0,0,0], [0,0,1,y], [0,1,0,0], [0,0,0,1]]) side();
    // Panel lies against the front of the inclined back. The panel's local X
    // is stand width, local Y runs up the back, and local Z points forward.
    multmatrix([[0,back_lean/back_length,-back_rise/back_length,shelf_depth-beam_width/2],
                [1,0,0,0],
                [0,back_rise/back_length,back_lean/back_length,foot_height+beam_width/2],
                [0,0,0,1]]) color("lightblue",0.8) panel();
    // Map the crossbars into the vertical Y-Z plane at the two joint positions.
    for (x = [front_joint-part_thickness/2, rear_joint-part_thickness/2])
        multmatrix([[0,0,1,x], [1,0,0,0], [0,1,0,0], [0,0,0,1]]) bar();
}
if (view == "plate") plate();
else if (view == "assembly") assembly();
else if (view == "side") side();
else if (view == "crossbar") bar();
else if (view == "panel") panel();
else assert(false, "Unknown view");
