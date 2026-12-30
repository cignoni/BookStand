// Four instances in the sideways print orientation of experiment 08.
for(i=[0:1],j=[0:1])
    translate([124*i,46*j,0]) import("exports/silhouette.stl");
