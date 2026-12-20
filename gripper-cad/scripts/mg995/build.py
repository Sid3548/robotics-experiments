import sys, os, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, trimesh
import trimesh.boolean as tb
from load_parts import load
import params as P
OUT = "/Users/jsidharth/Desktop/Robotics Experiments/gripper-cad/mg995/"

def box(x0,x1,y0,y1,z0,z1):
    m = trimesh.creation.box(extents=[x1-x0,y1-y0,z1-z0]); m.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return m
def cyl_y(x,z,r,y0,y1,sec=48):   # cylinder along Y
    m = trimesh.creation.cylinder(radius=r,height=y1-y0,sections=sec)
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))  # z->-y? set below
    m.apply_translation([x,(y0+y1)/2,z]); return m
def cyl_z(x,y,r,z0,z1,sec=64):
    m = trimesh.creation.cylinder(radius=r,height=z1-z0,sections=sec); m.apply_translation([x,y,(z0+z1)/2]); return m
def U(*a): return tb.union(list(a),engine="manifold")
def D(a,*b): return tb.difference([a]+list(b),engine="manifold")

# ================= BASE =================
def build_base():
    b = load("base")
    # 1. plug the four STS3215 screw holes (8.3/32.75, +-10.25) so the new window/ledges are clean
    plugs=[cyl_y(x,z,2.6,-29.9,-23.5) for x in (8.30,32.75) for z in (10.25,-10.25)]
    b = U(b,*plugs)
    # 2. window through the -Y wall for the servo body (also removes old shaft hole + boss)
    win = box(P.WIN_X0,P.WIN_X1,-31.0,-20.5,-P.WIN_Z,P.WIN_Z)
    b = D(b,win)
    # 3. ledge blocks that carry the tabs (top = MG995 tab underside)
    ty = P.TAB_UNDER_DS
    near = box(-24.5,-10.6,-24.5,ty,-9.0,9.0)
    far  = box(31.7,35.9,-24.5,ty,-9.0,9.0)
    b = U(b,near,far)
    # 4. open-top slot in the +X wall for the far tab
    slot = box(35.4,38.0,ty,26.0,-10.3,10.3)
    b = D(b,slot)
    # 4b. cable tunnel: 8.4 wide x 4.5 tall, from the servo's near-end lead exit, through ledge block and left wall, out the -X side face
    tun = box(-50.5,-10.2,-25.2,-19.8,-P.CABLE_W/2,P.CABLE_W/2)
    b = D(b,tun)
    # 5. self-tapping pilot holes (M3 -> 2.5 mm), 12 mm deep, below the tab plane
    pil=[cyl_y(x,z,1.25,ty-12.0,ty+0.2,24) for x in (P.NEAR_HOLE_X,P.FAR_HOLE_X) for z in (-P.HOLE_Z,P.HOLE_Z)]
    b = D(b,*pil)
    return b

# ================= PINION =================
# --- parametric horn interface (measure the real plastic horn, edit, rerun) ---
HORN = dict(
    disc_d=20.0,      # horn disc OD (retailer value for 25T round horns; PLASTIC HORN NOT MEASURED)
    disc_t=P.HORN_DISC_T,  # disc thickness (ASSUMED) -> also sets ledge height / shim via params.py
    hub_d=7.0,        # hub OD standing above the disc (ASSUMED); recess = hub_d+fit_clr, limited so ligament to bolt holes >= min_lig
    hub_h=2.0,        # hub height above disc top (ASSUMED)
    min_lig=1.5,      # min material between hub recess and bolt holes
    min_web_outer=1.5,# min material between bolt hole and tooth-root circle
    cbore_d=P.BOLT_CBORE_D, cbore_depth=P.BOLT_CBORE_DEPTH,  # shallow head seat only (deeper/wider breaks the tooth-root web)
    n_holes=4, pcd=14.0, hole_angle0=49.2,   # original pinion pattern (measured), matches 14 mm 4xM3 horn listings
    screw_d=2.0,       # horn screw (hole = +0.2); M2 assumed so heads can be ~1.1 mm
    fit_clr=0.4,      # diametral clearance
    min_wall=0.8,     # min wall between disc recess and tooth root
)
ROOT_R = 10.126
def build_pinion(h=HORN, info=None):
    p = load("pinion")
    # restore solid in the old bore + old horn-hole pattern (inside root circle, teeth untouched)
    fills=[cyl_z(0,0,3.4,-5.0,5.0)]
    for k in range(4):
        a=np.radians(49.2+90*k); fills.append(cyl_z(7*np.cos(a),7*np.sin(a),2.9,-5.0,5.0))
    p = U(p,*fills)
    cuts=[]
    # hub recess on the servo-facing (-Z) side
    bolt_r=h["pcd"]/2-(h["screw_d"]+0.2)/2
    hub_r=min((h["hub_d"]+h["fit_clr"])/2, bolt_r-h["min_lig"])
    tip_above_disc=P.SPLINE_ABOVE-(P.HORN_GAP+h["disc_t"])          # spline tip above horn disc top
    depth=max(h["hub_h"],tip_above_disc)+0.5                          # recess must swallow hub and spline tip
    if info is not None: info.update(hub_r=hub_r,depth=depth,tip_above_disc=tip_above_disc,bolt_r=bolt_r)
    cuts.append(cyl_z(0,0,hub_r,-5.1,-5.0+depth))
    # disc recess only if it leaves a printable wall at the tooth roots
    rr=(h["disc_d"]+h["fit_clr"])/2
    if rr <= ROOT_R-h["min_wall"]:
        cuts.append(cyl_z(0,0,rr,-5.1,-5.0+h["disc_t"])); disc="recessed"
    else: disc="NOT recessed (disc+clearance > tooth-root circle); horn seats on the flat servo-side face"
    if info is not None: info["disc"]=disc
    # centre screw: through hole + head counterbore on +Z side (kept from original)
    cuts.append(cyl_z(0,0,1.6,-5.1,5.1)); cuts.append(cyl_z(0,0,2.75,1.6,5.1))
    for k in range(h["n_holes"]):
        a=np.radians(h["hole_angle0"]+360.0/h["n_holes"]*k); x,y=h["pcd"]/2*np.cos(a),h["pcd"]/2*np.sin(a)
        cuts.append(cyl_z(x,y,(h["screw_d"]+0.2)/2,-5.1,5.1,32))
        if h["cbore_d"]>0: cuts.append(cyl_z(x,y,h["cbore_d"]/2,5.0-h["cbore_depth"],5.1,32))
    return D(p,*cuts)

# ================= SHIM (DS3218) =================
def build_shim():
    t=P.SHIM_MG; pads=[]
    for (x0,x1,xc) in ((-17.6,-11.0,P.NEAR_HOLE_X),(32.0,37.6,P.FAR_HOLE_X)):
        pad=box(x0,x1,0,t,-9.0,9.0)
        hs=[cyl_y(xc,z,1.7,-0.1,t+0.1,24) for z in (-P.HOLE_Z,P.HOLE_Z)]
        pads.append(D(pad,*hs))
    return pads

def to_print(m,kind):
    m=m.copy()
    if kind=="y_up":   # base/racks: +Y (open side) up  (x,y,z)->(x,-z,y)
        M=np.eye(4); M[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]; m.apply_transform(M)
    m.apply_translation([-m.bounds[0][0]*0,0,-m.bounds[0][2]]); return m

if __name__=="__main__":
    os.makedirs(OUT,exist_ok=True)
    base=build_base(); info={}; pin=build_pinion(info=info); pads=build_shim()
    np.save("/private/tmp/claude-501/s/169177959764/scratchpad/_dummy.npy",np.zeros(1))
    to_print(base,"y_up").export(OUT+"base_universal.stl")
    pp=pin.copy(); pp.apply_translation([0,0,-pp.bounds[0][2]]); pp.export(OUT+"pinion_universal.stl")
    sh=trimesh.util.concatenate([p.copy() for p in pads])
    # lay pads side by side
    pads[1].apply_translation([0,0,0]); sh=trimesh.util.concatenate(pads); sh.apply_translation([0,0,0]); 
    sh2=sh.copy(); M=np.eye(4); M[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]; sh2.apply_transform(M); sh2.apply_translation([0,0,-sh2.bounds[0][2]]); sh2.export(OUT+"shim_mg995.stl")
    so=[box(-4,4,0,1.6,-4,4) for _ in range(4)]
    so=[D(trimesh.creation.cylinder(radius=4.0,height=P.STANDOFF_T,sections=48),trimesh.creation.cylinder(radius=1.7,height=3,sections=24)) for _ in range(4)]
    for i,m in enumerate(so): m.apply_translation([i*10.0,0,P.STANDOFF_T/2])
    trimesh.util.concatenate(so).export(OUT+"standoff_2p4mm_x4.stl")
    for n,f in (("rack_a","rack_1"),("rack_b","rack_2")):
        to_print(load(n),"y_up").export(OUT+f+".stl")
    fg=load("finger"); fg.apply_translation([0,0,-fg.bounds[0][2]]); fg.export(OUT+"finger_1.stl"); fg.export(OUT+"finger_2.stl")
    import pickle; pickle.dump((base,pin,pads,info),open("/private/tmp/claude-501/s/169177959764/scratchpad/built.pkl","wb"))
    for n,m in (("base",base),("pinion",pin),("shim_pad_a",pads[0]),("shim_pad_b",pads[1])):
        print(n,"watertight",m.is_watertight,"winding",m.is_winding_consistent,"vol",round(m.volume,1),"bounds",m.bounds.round(2).tolist())
    print(info)
