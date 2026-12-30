// Willow • millimetres. Print Z runs across the book.
view = "print"; // [print, display, profile, batch, four, nested]
width = 150;
height = 180;
wall = 2.4;
lean = 10;
rear_angle = 7;
shelf = 50; // distance between the back and lip centre planes
lip = 15;   // measured from the shelf centre plane
bend = 5;   // shelf and lip centreline radius
crown = 7;  // top centreline radius
leaves = true;
rows = 5;
gap = 9;
clearance = 2.6;

/* [Hidden] */
r = wall/2;
function dir(a) = [cos(a),sin(a)];
u = dir(90-lean);
n = dir(-lean);
C = [shelf-bend,bend+r];
L = C-(shelf-2*bend)*n;
B = C+bend*n;
A = L-bend*n+(lip-bend)*u;
T = B+(height-r-crown+crown*sin(lean)-B.y)/u.y*u;
O = T+crown*n;
D = O+crown*dir(rear_angle);
F = D+(D.y-r)/cos(rear_angle)*dir(rear_angle-90);
assert(min(bend,crown)>r && shelf>2*bend && lip>bend);
assert(lean>0 && lean<35 && rear_angle>0 && rear_angle<35);
assert(T.y>B.y && D.y>r && width>40 && rows>=1 && floor(rows)==rows);

// Concentric inside and outside arcs join the tangent straight runs.
function arc(p,radius,a,b) =
    [for(i=[0:64]) p+radius*dir(a+(b-a)*i/64)];
function edge(k) = concat([A-k*n],
    arc(L,bend+k,180-lean,270-lean),
    arc(C,bend+k,270-lean,360-lean),
    arc(O,crown-k,180-lean,rear_angle),
    [F-k*dir(rear_angle)]);
module profile(){
    inner=edge(-r);
    polygon(concat(edge(r),[for(i=[len(inner)-1:-1:0]) inner[i]]));
    for(p=[A,F]) translate(p) circle(r=r,$fn=80);
}

// A sine lens with unequal sides bows toward the crown.
// Maximum sideways travel per mm of print height is bounded by 0.94.
module leaf(x,z,span,h,bow){
    function point(t,s) = [x+(bow+s*h)*sin(180*t),z+span*t];
    polygon(concat([for(i=[0:48]) point(i/48,1)],
                   [for(i=[47:-1:1]) point(i/48,-1)]));
}
module openings(p,q,front){
    v=(q-p)/norm(q-p);
    count=front ? rows : 3;
    pitch=(norm(q-p)-18)/count;
    span=front ? (width-22)/2 : width-16;
    assert(pitch>12 && span>8);
    // Keep the perforations on the straight portions of each wall.
    multmatrix([[v.x,0,-v.y,p.x],[v.y,0,v.x,p.y],[0,1,0,0],[0,0,0,1]])
        translate([0,0,-wall]) linear_extrude(2*wall)
        for(i=[0:count-1]){
            h=min((pitch-6)/2,0.94*span/PI/(front?1.52:1.28));
            bow=h*(front?0.52:0.28);
            x=9+(i+0.5)*pitch-bow;
            if(front) for(z=[7,width-7-span]) leaf(x,z,span,h,bow);
            else leaf(x,8,span,h,bow);
        }
}
module stand(){
    difference(){
        linear_extrude(width) profile();
        if(leaves){
            openings(B,T,true);
            openings(F,D,false);
        }
    }
}
module display(){
    translate([0,width,0]) rotate([90,0,0]) stand();
}
depth=F.x-L.x+bend+wall;
step=max(lip+wall+clearance,(wall+clearance)/sin(min(lean,rear_angle)));
if(view=="print") stand();
else if(view=="batch") for(i=[0:1]) translate([i*(depth+gap),0,0]) stand();
else if(view=="four") for(i=[0:1],j=[0:1]) translate([i*(depth+gap),j*step,0]) stand();
else if(view=="profile") profile();
else if(view=="display") color("#368981") display();
else if(view=="nested")
    for(i=[0:2]) translate([0,0,i*step])
        color(["#235759","#42978C","#96CDB0"][i]) display();
else assert(false,"Unknown view");
