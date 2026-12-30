/* One-piece book stand. Print in the default "print" orientation, lying on
   one side. All dimensions in mm. Each layer follows the side profile. */
view = "print"; // [print, assembly]
stand_width = 150;
stand_height = 180;
stand_depth = 110;
shelf_depth = 50;
back_lean = 30;
wall = 3.2;
lip_height = 14;       // measured perpendicular to shelf
window_end_margin = 8; // side edges across the stand width
window_height_margin = 10;
back_window_columns = 4;
back_window_rows = 4;
window_web = 6;          // material between neighboring openings
$fn = 32;

// Model coordinates: x = depth, y = vertical, z = across the width.
back_base = [shelf_depth, 5];
back_top = [shelf_depth + back_lean, stand_height-wall/2];
back_rise = back_top[1]-back_base[1];
back_length = sqrt(back_lean*back_lean + back_rise*back_rise);
bx = back_lean/back_length;
by = back_rise/back_length;
// Unit vector from the back toward the front of the shelf, at 90 degrees.
sx = -by;
sy = bx;
shelf_front = [back_base[0]+shelf_depth*sx, back_base[1]+shelf_depth*sy];
rear_bottom = [stand_depth-wall/2,wall/2];
rear_length = sqrt(pow(back_top[0]-rear_bottom[0],2)+pow(back_top[1]-rear_bottom[1],2));
assert(stand_width > 2*window_end_margin, "Increase width or reduce window margins");
assert(back_length > 2*window_height_margin, "Back is too short for the window");

module strut(a,b,w) {
    hull() { translate(a) circle(d=w); translate(b) circle(d=w); }
}
module profile() {
    union() {
        strut(back_base,back_top,wall);
        strut(rear_bottom,back_top,wall);
        strut(back_base,shelf_front,wall);
        // Lip is parallel to the back, and perpendicular to the shelf.
        strut(shelf_front,[shelf_front[0]+lip_height*bx,shelf_front[1]+lip_height*by],wall);
    }
}
// Diamond cuts through a wall. Local X runs up the wall, local Y across
// the stand width (the print Z axis), local Z through the wall thickness.
// Closing slope at the far end is at most 45 degrees from vertical.
module window(a,b) {
    dx=b[0]-a[0]; dy=b[1]-a[1]; len=sqrt(dx*dx+dy*dy);
    half_z=(stand_width-2*window_end_margin)/2;
    half_x=min(half_z, (len-2*window_height_margin)/2);
    multmatrix([[dx/len,0,-dy/len,a[0]],
                [dy/len,0, dx/len,a[1]],
                [0,1,0,0], [0,0,0,1]])
        translate([0,0,-wall*2])
            linear_extrude(height=wall*4)
                polygon([[len/2-half_x,stand_width/2],
                         [len/2,window_end_margin],
                         [len/2+half_x,stand_width/2],
                         [len/2,stand_width-window_end_margin]]);
}
// Smaller diamond openings preserve a more continuous book-support surface.
module back_windows(a,b) {
    dx=b[0]-a[0]; dy=b[1]-a[1]; len=sqrt(dx*dx+dy*dy);
    cell_x=(len-2*window_height_margin)/back_window_rows;
    cell_z=(stand_width-2*window_end_margin)/back_window_columns;
    opening=min(cell_x-window_web,cell_z-window_web);
    assert(opening > 0, "Reduce window count or web width");
    multmatrix([[dx/len,0,-dy/len,a[0]],
                [dy/len,0, dx/len,a[1]],
                [0,1,0,0], [0,0,0,1]])
        translate([0,0,-wall*2])
            linear_extrude(height=wall*4)
                for (i=[0:back_window_rows-1], j=[0:back_window_columns-1])
                    let(cx=window_height_margin+(i+0.5)*cell_x,
                        cz=window_end_margin+(j+0.5)*cell_z)
                    polygon([[cx-opening/2,cz],[cx,cz-opening/2],
                             [cx+opening/2,cz],[cx,cz+opening/2]]);
}
module stand() {
    difference() {
        linear_extrude(height=stand_width) profile();
        back_windows(back_base,back_top);
        window(rear_bottom,back_top);
    }
}
if (view == "print") stand();
else if (view == "assembly")
    // Rotate to show it standing on the table.
    multmatrix([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) stand();
else assert(false,"Unknown view");
