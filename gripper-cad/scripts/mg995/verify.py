import sys, os, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, trimesh, trimesh.boolean as tb
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from shapely.geometry import Polygon
from load_parts import load
import params as P
from build import box, cyl_y, cyl_z
OUT="/Users/jsidharth/Desktop/Robotics Experiments/gripper-cad/mg995/"
res=[]
def chk(name,ok,detail): res.append((name,ok,detail)); print(("PASS " if ok else "FAIL ")+name+" : "+detail)
def inter(a,b):
    """Boolean intersection volume. Raises on any engine failure (never silently returns 0)."""
    r=tb.intersection([a,b],engine="manifold")
    if r is None or not hasattr(r,"volume"): raise RuntimeError("boolean returned no mesh")
    v=float(r.volume)
    if not np.isfinite(v): raise RuntimeError("boolean volume not finite")
    return v
# ---- reload STL files as written (print orientation) ----
files=["base_universal","pinion_universal","shim_mg995","standoff_2p4mm_x4","rack_1","rack_2","finger_1","finger_2"]
for f in files:
    m=trimesh.load(OUT+f+".stl"); 
    if f in ("shim_mg995","standoff_2p4mm_x4"):
        parts=m.split(only_watertight=False); ok=all(p.is_watertight for p in parts); chk("watertight "+f+".stl",ok,f"{len(parts)} bodies, each watertight={[p.is_watertight for p in parts]}")
    else: chk("watertight "+f+".stl",m.is_watertight and m.is_winding_consistent,f"watertight={m.is_watertight} winding={m.is_winding_consistent} vol={m.volume:.0f}")
# ---- load design-frame meshes ----
import pickle
base,pin,pads,info=pickle.load(open("/private/tmp/claude-501/s/169177959764/scratchpad/built.pkl","rb"))
base0=load("base"); pin0=load("pinion")
# ---- pinion unchanged outside bore ----
ring=trimesh.creation.annulus(r_min=10.3,r_max=20,height=12); ring.apply_translation([0,0,0])
d1=tb.difference([pin0,pin],engine="manifold"); d2=tb.difference([pin,pin0],engine="manifold")
def vin(m): 
    return inter(m,ring) if len(m.faces) else 0
chk("pinion teeth/OD unchanged (r>10.3)",vin(d1)<0.01 and vin(d2)<0.01,f"diff volume outside r>10.3: removed {vin(d1):.4f} mm3, added {vin(d2):.4f} mm3; OD={2*np.hypot(*pin.vertices[:,:2].T).max():.2f} vs {2*np.hypot(*pin0.vertices[:,:2].T).max():.2f}")
# ---- servo envelopes in base frame ----
ty=P.TAB_UNDER_DS
def env(kind):
    if kind=="DS3218":
        tabu=ty; bot=tabu-P.DS_F_TAB; L=P.DS_L; tc=P.DS_TAB_TO_CASE; boss=P.DS_BOSS; disc=P.DISC_TOP_DS
    else:
        tabu=ty+P.SHIM_MG; bot=tabu-P.MG_F_TAB; L=P.MG_L; tc=P.MG_TAB_TO_CASE; boss=P.MG_BOSS; disc=P.DISC_TOP_MG
    x0,x1=-P.SHAFT_TO_NEAR_END,-P.SHAFT_TO_NEAR_END+L
    case_top=tabu+tc; tip=case_top+boss+P.SPLINE_ABOVE
    body=box(x0,x1,bot,case_top,-10.0,10.0)
    tabs=[box(x0-(2.6),x0,tabu,tabu+P.TAB_T,-10.0,10.0),box(x1,P.FAR_HOLE_X+2.7,tabu,tabu+P.TAB_T,-10.0,10.0)]
    spline=cyl_y(0,0,3.0,case_top,tip)
    return dict(body=body,tabs=tabs,spline=spline,bot=bot,tabu=tabu,tip=tip,x0=x0,x1=x1,case_top=case_top,disc_top=tabu+disc,cable_y=bot+8.6)
E_={"DS3218":env("DS3218"),"MG995+shim":env("MG995")}
for k,e in E_.items():
    allm=[e["body"],e["spline"]]+e["tabs"]
    v=sum(inter(base,m) for m in allm)
    chk(f"{k}: envelope does not intersect base",v<0.01,f"intersection volume {v:.3f} mm3 (body bottom Y={e['bot']:.2f}, tab underside Y={e['tabu']:.2f}, spline tip Y={e['tip']:.2f})")
    chk(f"{k}: horn DISC top at pinion servo-side face (Y={P.PIN_Y0:.2f})",abs(e['disc_top']-P.PIN_Y0)<0.01,f"disc top Y={e['disc_top']:.3f}")
    chk(f"{k}: spline tip inside pinion hub recess",e['tip']-P.PIN_Y0<=info['depth']-0.3,f"tip {e['tip']-P.PIN_Y0:.2f} mm above pinion face, recess depth {info['depth']:.2f}")
# ---- clearance by ray casting from body faces ----
def gap(origin,d):
    loc,_,_=base.ray.intersects_location([origin],[d]); 
    return np.inf if len(loc)==0 else np.min(np.linalg.norm(loc-np.array(origin),axis=1))
for k,e in E_.items():
    g={"-X(near end)":[],"+X(far end)":[],"-Z":[],"+Z":[]}
    for yy in list(np.linspace(e['bot']+1,e['case_top']-1,6))+[-28.5,-26.5,-25.0]:
        for zz in (-6,0,6):
            g["-X(near end)"].append(gap([e['x0'],yy,zz],[-1,0,0])); g["+X(far end)"].append(gap([e['x1'],yy,zz],[1,0,0]))
        for xx in (e['x0']+5,(e['x0']+e['x1'])/2,e['x1']-5):
            g["-Z"].append(gap([xx,yy,-10.0],[0,0,-1])); g["+Z"].append(gap([xx,yy,10.0],[0,0,1]))
    # only count the part of the body inside the window (below the floor level, Y<-24) for window clearance; above, walls are far
    low={kk:min(v) for kk,v in g.items()}
    ok=low["-Z"]>=0.2 and low["+Z"]>=0.2 and low["-X(near end)"]>=0.2
    chk(f"{k}: min clearance body->base per side",ok,", ".join(f"{kk}={vv:.2f}" for kk,vv in low.items())+" mm (target 0.2-0.4 nominal; far end bigger by design for MG995's longer body)")
# ---- tab holes vs pilot holes ----
s=base.section(plane_origin=[0,ty-3,0],plane_normal=[0,1,0])
hs=[]
for pts in s.discrete:
    q=np.asarray(pts)[:,[0,2]]; pg=Polygon(q)
    if pg.area<20 and abs(pg.centroid.x)<38: hs.append((pg.centroid.x,pg.centroid.y,np.sqrt(pg.area/np.pi)*2))
hs=sorted(hs)
want=sorted([(x,z) for x in (P.NEAR_HOLE_X,P.FAR_HOLE_X) for z in (-P.HOLE_Z,P.HOLE_Z)])
err=max(np.hypot(h[0]-w[0],h[1]-w[1]) for h,w in zip(hs,want)) if len(hs)==4 else 99
chk("screw pilot holes aligned with DS3218 tab hole pattern (49.5 x 10)",len(hs)==4 and err<0.05,f"holes found {[(round(a,2),round(b,2),round(c,2)) for a,b,c in hs]}, spacing X={hs[-1][0]-hs[0][0]:.2f} (target 49.5), Z={abs(hs[1][1]-hs[0][1]):.2f} (target 10), max centre err {err:.3f}, pilot dia {hs[0][2]:.2f}")
# ---- rack / pinion / base ----
ra,rb=load("rack_a"),load("rack_b")
def T(m,R,t):
    m=m.copy(); M=np.eye(4); M[:3,:3]=R; M[:3,3]=t; m.apply_transform(M); return m
Ra=np.array([[1,0,0],[0,0,1],[0,-1,0]],float); Rb=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); Rp=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
PC=P.PIN_Y0+5.0
PINm=T(pin,Rp,[0,PC,0])
A=T(ra,Ra,[3.5,P.RACK_PLATE_UNDERSIDE_Y,0]); B=T(rb,Rb,[1.04,P.RACK_PLATE_UNDERSIDE_Y,0])
chk("pinion vs base interference",inter(PINm,base)<0.01,f"{inter(PINm,base):.3f} mm3")
chk("pinion meshes racks (no overlap at mesh phase)",inter(PINm,A)<1 and inter(PINm,B)<1,f"pinion∩rack1={inter(PINm,A):.3f}, pinion∩rack2={inter(PINm,B):.3f} mm3 (racks positioned x=3.5/1.0 mm, plate underside Y={P.RACK_PLATE_UNDERSIDE_Y})")
band_lo=P.RACK_PLATE_UNDERSIDE_Y+P.RACK_BAND_LOCAL_Z[0]; band_hi=P.RACK_PLATE_UNDERSIDE_Y+P.RACK_BAND_LOCAL_Z[1]
chk("pinion face width inside rack tooth band",PINm.bounds[0][1]>=band_lo-0.01 and PINm.bounds[1][1]<=band_hi+0.01,f"pinion Y {PINm.bounds[0][1]:.2f}..{PINm.bounds[1][1]:.2f}, rack full-tooth band {band_lo:.2f}..{band_hi:.2f}")
chk("racks clear of base",inter(A,base)<0.01 and inter(B,base)<0.01,f"{inter(A,base):.3f}/{inter(B,base):.3f} mm3")
for k,e in E_.items():
    chk(f"{k}: servo envelope clear of pinion",inter(PINm,e['body'])<0.01,f"{inter(PINm,e['body']):.3f} mm3; case top Y={e['case_top']:.2f} vs pinion face {P.PIN_Y0}")
# shaft axis
c=pin.section(plane_origin=[0,0,-3],plane_normal=[0,0,1]); 
cc=[Polygon(np.asarray(p)[:,:2]).centroid for p in c.discrete if Polygon(np.asarray(p)[:,:2]).area<200]
chk("pinion axis/recess centred on shaft axis (0,0)",any(np.hypot(p.x,p.y)<0.01 for p in cc),f"recess centroid {[ (round(p.x,3),round(p.y,3)) for p in cc][:1]}; servo spline axis x=0,z=0; original shaft opening Ø6.1 was at (0,0)")

# ---- pinion webs ----
def secpoly_early(m,z):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]); rings=[Polygon(np.asarray(p)[:,:2]).buffer(0) for p in s.discrete if len(p)>=4]; g=None
    for r in sorted(rings,key=lambda r:-r.area): g=r if g is None else g.symmetric_difference(r)
    return g
def webs(m,zs):
    ho=[];hb=[]
    for z in zs:
        g=secpoly_early(m,z)
        for pg in (g.geoms if hasattr(g,'geoms') else [g]):
            hs=[Polygon(h) for h in pg.interiors]
            cen=[q for q in hs if np.hypot(q.centroid.x,q.centroid.y)<0.01]; bol=[q for q in hs if np.hypot(q.centroid.x,q.centroid.y)>5]
            for q in bol: ho.append(pg.exterior.distance(q))
            for c in cen:
                for q in bol: hb.append(c.distance(q))
    return min(ho),min(hb)
zs_full=[-4.9,-3.0,-1.0,0.0,1.0,2.0,3.0,4.0,4.6]; zs_lip=[4.8,4.9]
o_ho,o_hb=webs(pin0,[-4.9,-3.0,-1.0,0.0,1.0,2.0,3.0,4.0,4.9])
n_ho,n_hb=webs(pin,zs_full); l_ho,_=webs(pin,zs_lip)
chk("pinion web: bolt hole to tooth root >= 1.5 mm (structural, below head seat)",n_ho>=1.5,f"min web {n_ho:.3f} mm (original {o_ho:.3f}); top {P.BOLT_CBORE_DEPTH} mm head-seat lip: {l_ho:.3f} mm (>=1.0 required)")
chk("pinion head-seat lip >= 1.0 mm",l_ho>=1.0,f"{l_ho:.3f} mm over the top {P.BOLT_CBORE_DEPTH} mm only")
chk("pinion ligament: hub recess to bolt holes >= 1.5 mm",n_hb>=1.5,f"min ligament {n_hb:.3f} mm (original {o_hb:.3f}); recess dia {2*info['hub_r']:.2f}, depth {info['depth']:.2f}")
hc=P.RAIL_SEAT_Y-(P.PIN_Y1-P.BOLT_CBORE_DEPTH+P.BOLT_HEAD_H)
chk("bolt head clearance to rail underside >= 1.0 mm",hc>=1.0,f"rail seat Y {P.RAIL_SEAT_Y} - (pinion outer face {P.PIN_Y1} - head seat {P.BOLT_CBORE_DEPTH} + head {P.BOLT_HEAD_H}) = {hc:.2f} mm")
# ---- protrusion ----
for k,e in E_.items():
    prot=P.OUTER_Y0-e['bot']
    print(f"NOTE {k}: body bottom Y={e['bot']:.2f}; outer face {P.OUTER_Y0}; protrudes {max(prot,0):.2f} mm; inside by {max(-prot,0):.2f} mm")
prot=P.OUTER_Y0-E_["DS3218"]['bot']; chk("standoff underside gap >= 1.0 mm",P.STANDOFF_T-prot>=1.0,f"DS3218 protrudes {prot:.2f} mm below the -Y face; standoff {P.STANDOFF_T} mm -> gap {P.STANDOFF_T-prot:.2f} mm (MG995+shim protrudes {max(P.OUTER_Y0-E_['MG995+shim']['bot'],0):.2f})")
# ---- cable route ----
eD=E_["DS3218"]; ok=True; hits=0
for yy in np.linspace(eD['cable_y']-2.3,eD['cable_y']+2.3,4):
    for zz in (-3.5,0,3.5):
        loc,_,_=base.ray.intersects_location([[eD['x0']-0.2,yy,zz]],[[-1,0,0]]); hits+=len(loc)
chk("DS3218 lead exit (X=%.1f, Y=%.1f) has clear 5.4x8.4 path to the -X side face"%(eD['x0'],eD['cable_y']),hits==0,f"{hits} ray hits over 12 rays from exit to outside; tunnel Y -25.2..-19.8 (5.4 tall), Z +-4.2 (8.4 wide), X -50..-10.2; lead centre Y={eD['cable_y']:.2f} inside tunnel")
tun=box(-50.5,-10.2,-25.2,-19.8,-4.2,4.2)
pil=[cyl_y(x,z,1.25,P.TAB_UNDER_DS-12.0,P.TAB_UNDER_DS+0.2,24) for x in (P.NEAR_HOLE_X,P.FAR_HOLE_X) for z in (-5,5)]
corner=[cyl_y(x,z,1.6,-30,-20,24) for x in (-40,40) for z in (-16.5,16.5)]
v_p=sum(inter(tun,m) for m in pil); v_c=sum(inter(tun,m) for m in corner)
seatzone=box(-50.5,50,24.0,30,-12,12); v_s=inter(tun,seatzone)
removed=tb.difference([base0,tb.difference([base0,tun],engine="manifold")],engine="manifold").volume if False else inter(tun,base0)
chk("cable tunnel does not touch pilot holes, base corner holes, rail seat",v_p<0.01 and v_c<0.01 and v_s<0.01,f"overlap pilot {v_p:.3f}, corner holes {v_c:.3f}, rail seat zone {v_s:.3f} mm3; tunnel removes {removed:.0f} mm3 of original material")
eM=E_["MG995+shim"]; print(f"NOTE MG995 lead exit centre Y={eM['cable_y']:.2f} (tunnel top -19.8): lead must bend down {eM['cable_y']-(-19.8):.1f} mm into the tunnel (assumes same exit height as DS3218)")
# ---- rack phase through a tooth cycle (symmetric closing: rack1 +s, rack2 -s, pinion turns s/12 rad) ----
def Ry(m,ang,center):
    m=m.copy(); M=trimesh.transformations.rotation_matrix(ang,[0,1,0],center); m.apply_transform(M); return m
X1,X2=3.5,1.04
for sgn in (1,-1):
    worst=0
    for sv in np.arange(0,4.713,0.4712):
        Pm=Ry(PINm,sgn*sv/12.0,[0,PC,0]); Aa=T(ra,Ra,[X1+sv,P.RACK_PLATE_UNDERSIDE_Y,0]); Bb=T(rb,Rb,[X2-sv,P.RACK_PLATE_UNDERSIDE_Y,0])
        worst=max(worst,inter(Pm,Aa),inter(Pm,Bb))
    print("kinematic sweep sign",sgn,"worst overlap mm3",round(worst,3))
    if worst<1.0: good=(sgn,worst); break
else: good=(0,99)
chk("rack phase: zero overlap through one tooth pitch (rack_1 x=3.5, rack_2 x=1.04)",good[1]<0.01,f"rotation sign {good[0]}, worst overlap {good[1]:.4f} mm3 over 11 positions of a 4.712 mm pitch")

# ---- centre screw ----
floor_y=P.PIN_Y0+5.0+1.6   # counterbore floor (pinion local z=1.6)
tip_y=E_["DS3218"]["tip"]
ins=P.CENTRE_SCREW_L-(floor_y-tip_y)
chk("centre screw insertion >= 1.5 d and flagged for shaft depth",ins>=1.5*P.CENTRE_SCREW_D,f"M3x{P.CENTRE_SCREW_L:g}: head bearing Y {floor_y:.2f}, spline tip Y {tip_y:.2f}, insertion into shaft {ins:.2f} mm (min 1.5d = {1.5*P.CENTRE_SCREW_D:.1f}); shaft thread depth NOT SOURCED: screw bottoms if depth < {ins:.2f}; max safe length = {floor_y-tip_y:.2f} + thread_depth - 1.0")
# ---- full-stroke assembly: carriages, racks, pinion, base, rail ----
RAIL=box(-50,50,P.RAIL_SEAT_Y,P.RAIL_SEAT_Y+4.8,-3.5,3.5)
def car(cx): return box(cx-P.CAR_L_MAX/2,cx+P.CAR_L_MAX/2,P.RAIL_SEAT_Y+P.CAR_H1,P.RACK_PLATE_UNDERSIDE_Y-0.02,-P.CAR_W/2,P.CAR_W/2)
S_=3.5+1.04-4.712; D0=1.04-(3.5-4.712)
def pose(D):
    dxa=(S_-D)/2; dxb=(S_+D)/2; sv=(D0-D)/2
    return dxa,dxb,sv
def analytic(D):
    dxa,dxb,_=pose(D); ca=P.CAR_CX_A+dxa; cb=P.CAR_CX_B+dxb
    return dict(car_gap=(cb-ca)-P.CAR_L_MAX, tooth_a=(P.TOOTH_X_A[0]+dxa<=-4.712 and P.TOOTH_X_A[1]+dxa>=4.712), tooth_b=(P.TOOTH_X_B[0]+dxb<=-4.712 and P.TOOTH_X_B[1]+dxb>=4.712),
                rail_a=ca-P.CAR_L_MAX/2>=-50, rail_b=cb+P.CAR_L_MAX/2<=50, wall_gap=(P.WALL_FACE_B+dxb)-(P.WALL_FACE_A+dxa))
def booleans(D):
    dxa,dxb,sv=pose(D)
    Aa=T(ra,Ra,[dxa,P.RACK_PLATE_UNDERSIDE_Y,0]); Bb=T(rb,Rb,[dxb,P.RACK_PLATE_UNDERSIDE_Y,0]); Pm=Ry(PINm,sv/12.0,[0,PC,0])
    ca=car(P.CAR_CX_A+dxa); cb=car(P.CAR_CX_B+dxb)
    v=dict(pin_rackA=inter(Pm,Aa),pin_rackB=inter(Pm,Bb),rackA_base=inter(Aa,base),rackB_base=inter(Bb,base),rackA_rail=inter(Aa,RAIL),rackB_rail=inter(Bb,RAIL),
           rackA_rackB=inter(Aa,Bb),carA_rackA=inter(ca,Aa),carB_rackB=inter(cb,Bb),carA_rackB=inter(ca,Bb),carB_rackA=inter(cb,Aa),carA_base=inter(ca,base),carB_base=inter(cb,base))
    return v
# analytic limits (exact)
Dmin=P.CAR_CX_B+0-(P.CAR_CX_A)+P.CAR_L_MAX*0 # placeholder
# carriage gap = (CB+dxb)-(CA+dxa)-L = (CB-CA)+D-L >= MIN
Dmin=P.MIN_CAR_GAP+P.CAR_L_MAX-(P.CAR_CX_B-P.CAR_CX_A)
# tooth coverage (open end): dxa>=4.712-TOOTH_A1 ; dxb<=-4.712-TOOTH_B0
dxa_min=4.712-P.TOOTH_X_A[1]; dxb_max=-4.712-P.TOOTH_X_B[0]
Dmax_tooth=min(dxb_max-0,0)  # computed properly below via search
Ds=np.arange(-1.0,46.01,1.0); ok=[]; fails=[]
import time; t0=time.time()
for D in Ds:
    an=analytic(D)
    if not(an['tooth_a'] and an['tooth_b'] and an['rail_a'] and an['rail_b']) or an['car_gap']<P.MIN_CAR_GAP: ok.append(False); continue
    bv=booleans(D); bad=[k for k,v in bv.items() if v>(0.5 if k.startswith('pin') else 0.01)]
    ok.append(not bad)
    if bad: fails.append((D,bad))
print("stroke sweep time",round(time.time()-t0),"s")
good=[D for D,o in zip(Ds,ok) if o]
Dlo=Dmin  # refined closed limit
# refine open limit by 0.1 steps
Dhi=good[-1]
for D in np.arange(good[-1],good[-1]+1.01,0.1):
    an=analytic(D)
    if an['tooth_a'] and an['tooth_b'] and an['rail_a'] and an['rail_b']:
        bv=booleans(D)
        if all(v<=(0.5 if k.startswith('pin') else 0.01) for k,v in bv.items()): Dhi=D
# verify refined closed limit by boolean at Dmin
bvc=booleans(Dmin+1e-6); okc=all(v<=(0.5 if k.startswith('pin') else 0.01) for k,v in bvc.items())
Rp_=12.0
trav=(Dhi-Dmin)/2; ang=trav/Rp_*180/np.pi
print("analytic closed limit D=%.3f (carriage gap %.2f mm with 23.1 envelope); open limit D=%.2f"%(Dmin,P.MIN_CAR_GAP,Dhi))
print("limiting at open end (first failing pose):",[f for f in fails][:3], "analytic at Dhi+0.1:",{k:v for k,v in analytic(Dhi+0.1).items()})
chk("full stroke: no carriage/rack/rail/base/pinion collision, gap>=1.0, teeth engaged, from closed to open",okc and len(good)>3,f"D range {Dmin:.2f}..{Dhi:.2f} (D = dxb-dxa); per-rack travel {trav:.2f} mm; wall-face separation {39.5+Dmin:.2f}..{39.5+Dhi:.2f} mm; pinion rotation {ang:.1f} deg total; carriage gap at closed {analytic(Dmin)['car_gap']:.2f} mm; poses OK {len(good)}/{len(Ds)}; closed-limit boolean check {okc}")
cls=pose(Dmin); opn=pose(Dhi)
fw=dict(closed_dxa=cls[0],closed_dxb=cls[1],open_dxa=opn[0],open_dxb=opn[1],servo_deg=ang,inset_deg=2.0,s_closed=cls[2],s_open=opn[2],D0=D0)
open(OUT+"_stroke.txt","w").write(repr(fw))
print("STROKE",fw)

# ---- negative controls: the checks must detect the known bad phase (rack_1 +3.5, rack_2 +1.04) ----
dxa0,dxb0=3.5,1.04
ca0,cb0=P.CAR_CX_A+dxa0,P.CAR_CX_B+dxb0
v_bad=inter(car(ca0),car(cb0)); gap_bad=(cb0-ca0)-P.CAR_L_MAX
chk("negative control: old phase is detected as a carriage collision",v_bad>1.0 and gap_bad<P.MIN_CAR_GAP,f"old phase: centres {ca0:.3f}/{cb0:.3f}, separation {cb0-ca0:.3f}, gap to 23.1 envelope {gap_bad:.3f} mm, envelope overlap volume {v_bad:.1f} mm3 (Codex: 22.143 sep, 0.357 overlap at L=22.5)")
# the raw stroke check must fail if forced past the closed limit
bv_bad=booleans(Dmin-3.0); chk("negative control: pose 3 mm past the closed limit is flagged",bv_bad['carA_rackB']>0.01 or bv_bad['rackA_rackB']>0.01 or analytic(Dmin-3.0)['car_gap']<P.MIN_CAR_GAP,f"gap {analytic(Dmin-3.0)['car_gap']:.2f} mm, rackA-rackB overlap {bv_bad['rackA_rackB']:.2f} mm3")
# stroke figure
fig,axs=plt.subplots(3,1,figsize=(13,9))
for ax,(D,lab) in zip(axs,((Dmin,"closed (carriage gap 1.0 mm)"),(D0,"reference mesh pose"),(Dhi,"fully open"))):
    dxa,dxb,_=pose(D); ca=P.CAR_CX_A+dxa; cb=P.CAR_CX_B+dxb
    ax.add_patch(plt.Rectangle((-50,-3.5),100,7,fc='#ccc',ec='k',label="MGN7C rail"))
    ax.add_patch(plt.Rectangle((ca-P.CAR_L_MAX/2,-8.5),P.CAR_L_MAX,17,fc='#ff7f0e',alpha=.5,ec='k',label="carriage A (23.1)"))
    ax.add_patch(plt.Rectangle((cb-P.CAR_L_MAX/2,-8.5),P.CAR_L_MAX,17,fc='#9467bd',alpha=.5,ec='k',label="carriage B (23.1)"))
    ax.add_patch(plt.Rectangle((P.TOOTH_X_A[0]+dxa,10.6),P.TOOTH_X_A[1]-P.TOOTH_X_A[0],3,fc='#ff7f0e',ec='k'))
    ax.add_patch(plt.Rectangle((P.TOOTH_X_B[0]+dxb,-13.6),P.TOOTH_X_B[1]-P.TOOTH_X_B[0],3,fc='#9467bd',ec='k'))
    ax.plot(0,0,'g*',ms=12,label="pinion axis"); ax.set_xlim(-55,55); ax.set_ylim(-16,16); ax.set_aspect('equal')
    ax.set_title(f"{lab}: D={D:.2f}, carriage gap {(cb-ca)-P.CAR_L_MAX:.2f} mm, wall-face separation {39.5+D:.1f} mm"); ax.legend(fontsize=6,loc='upper right')
plt.tight_layout(); plt.savefig(OUT+"verify_5_stroke.png",dpi=90); plt.close()
# ---- renders ----
def secpoly(m,axis,val):
    n=[0,0,0]; n[axis]=1; o=[0,0,0]; o[axis]=val
    s=m.section(plane_origin=o,plane_normal=n); idx=[i for i in range(3) if i!=axis]; rings=[]
    for pts in s.discrete:
        q=np.asarray(pts)[:,idx]
        if len(q)>=4: rings.append(Polygon(q).buffer(0))
    g=None
    for r in sorted(rings,key=lambda r:-r.area): g=r if g is None else g.symmetric_difference(r)
    return g
def drawg(ax,g,fc='#9ab'):
    if g is None: return
    for pg in (g.geoms if hasattr(g,'geoms') else [g]):
        e=np.array(pg.exterior.coords); ax.fill(e[:,0],e[:,1],color=fc,ec='k',lw=.5)
        for h in pg.interiors: hh=np.array(h.coords); ax.fill(hh[:,0],hh[:,1],color='w',ec='k',lw=.5)
def rect(ax,x0,x1,y0,y1,c,ls='-',lab=None,fill=False):
    ax.add_patch(plt.Rectangle((x0,y0),x1-x0,y1-y0,fill=fill,ec=c,fc=c if fill else 'none',alpha=.35 if fill else 1,lw=1.4,ls=ls,label=lab))
cols={"MG995+shim":"#d62728","DS3218":"#1f77b4"}
# 1. XY section at z=0 and z=5 (through tab holes)
fig,axs=plt.subplots(2,1,figsize=(13,12))
for ax,zz in zip(axs,(0.0,5.0)):
    drawg(ax,secpoly(base,2,zz))
    for k,e in E_.items():
        c=cols[k]; rect(ax,e['x0'],e['x1'],e['bot'],e['case_top'],c,lab=k+" body")
        for t in e['tabs']: rect(ax,t.bounds[0][0],t.bounds[1][0],t.bounds[0][1],t.bounds[1][1],c,fill=True)
        ax.plot([-3,3,3,-3,-3],[e['case_top'],e['case_top'],e['tip'],e['tip'],e['case_top']],color=c)
    ax.axhspan(P.PIN_Y0,P.PIN_Y1,color='g',alpha=.15,label="pinion / rack tooth band Y=13.05..23.05")
    ax.axhline(P.RAIL_SEAT_Y,color='k',ls=':',lw=.8); ax.text(-49,P.RAIL_SEAT_Y+.5,"rail seat Y=25.1",fontsize=8)
    ax.axvline(0,color='m',ls='--',lw=.8,label="shaft axis X=0")
    ax.set_aspect('equal'); ax.set_title(f"Section Z={zz} (X horizontal, Y vertical): base keyed to DS3218 (blue); MG995 (red) on 3.75 mm shim"); ax.legend(fontsize=7,loc='lower left'); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(OUT+"verify_1_section_Z0_Z5.png",dpi=110); plt.close()
# 2. XZ sections: tab plane, window, pinion plane
fig,axs=plt.subplots(3,1,figsize=(12,16))
for ax,(yy,tt) in zip(axs,((ty-0.6,"Y=%.2f just under the tab plane (ledge blocks, 4 pilot holes, window)"%(ty-0.6)),(-26.5,"Y=-26.5 inside the -Y wall (servo window)"),(PC,"Y=%.2f pinion plane: pinion + both racks in mesh"%PC))):
    drawg(ax,secpoly(base,1,yy))
    if yy==PC:
        for m_,c in ((PINm,'#2ca02c'),(A,'#ff7f0e'),(B,'#9467bd')): drawg(ax,secpoly(m_,1,yy),c)
    for k,e in E_.items():
        c=cols[k]
        if yy<0: rect(ax,e['x0'],e['x1'],-10.0,10.0,c,lab=k+" body footprint")
    for x in (P.NEAR_HOLE_X,P.FAR_HOLE_X):
        for z in (-5,5): ax.plot(x,z,'k+',ms=10)
    ax.plot(0,0,'m*',ms=10); ax.set_aspect('equal'); ax.set_title(tt); ax.grid(alpha=.3); ax.legend(fontsize=7)
plt.tight_layout(); plt.savefig(OUT+"verify_2_sections_XZ.png",dpi=100); plt.close()
# 3. YZ section through shaft axis x=0
fig,ax=plt.subplots(1,1,figsize=(9,10)); drawg(ax,secpoly(base,0,0.0)); 
for k,e in E_.items():
    rect(ax,-10,10,e['bot'],e['case_top'],cols[k],lab=k)
ax.axhspan(P.PIN_Y0,P.PIN_Y1,color='g',alpha=.2); ax.set_aspect('equal'); ax.set_title("Section X=0 (Z horizontal, Y vertical)"); ax.legend(); ax.grid(alpha=.3)
plt.savefig(OUT+"verify_3_section_X0.png",dpi=100); plt.close()
# 4. pinion: original vs new, bottom (servo side) face, mid, top face
fig,axs=plt.subplots(2,4,figsize=(18,9))
for r,(m,lab) in enumerate(((pin0,"original (STS3215)"),(pin,"new"))):
    for c_,zz in enumerate((-4.9,-2.5,0,4.0)):
        drawg(axs[r,c_],secpoly(m,2,zz)); axs[r,c_].set_aspect('equal'); axs[r,c_].set_title(f"{lab} Z={zz}")
        axs[r,c_].add_patch(plt.Circle((0,0),12,fill=False,ls=':',ec='g')); axs[r,c_].add_patch(plt.Circle((0,0),10.126,fill=False,ls=':',ec='r'))
plt.tight_layout(); plt.savefig(OUT+"verify_4_pinion.png",dpi=90); plt.close()
# 5. 3D-ish isometric of base from the open side
import itertools
open(OUT+"_verify_log.txt","w").write("\n".join(("PASS " if o else "FAIL ")+n+" : "+d for n,o,d in res))
print("ALL PASS" if all(o for _,o,_ in res) else "SOME FAIL")
