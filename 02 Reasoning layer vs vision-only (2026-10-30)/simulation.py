"""Headless two-finger MuJoCo assay, extended from grip_v1_reference.py."""
import numpy as np
import mujoco

G = 9.81
DT = .001
STEPS = 3000

def scene(o, mass, mu):
    hw, hd, hh = (o[x]/2 for x in ('width_m','depth_m','height_m'))
    gap = hw + .012
    # Negative solref is acceleration-space stiffness, NOT a material spring.
    # Retain reference's contact proxy; report effective contact compliance caveat.
    k = o['stiffness_N_per_m']
    sol = f'solref="-{k:.9g} -{2*np.sqrt(k):.9g}"' if k < 1e6 else 'solref=".004 1"'
    # Explicit pairs prevent MuJoCo's max(geom friction) from replacing low mu.
    pairs=''.join(f'<pair geom1="obj" geom2="{pad}" friction="{mu} {mu} .005 .0001 .0001" {sol}/>' for pad in ('padL','padR'))
    return f'''<mujoco>
<option timestep="{DT}" gravity="0 0 -9.81" cone="elliptic" impratio="10" noslip_iterations="10"/>
<worldbody>
<geom name="floor" type="plane" size="1 1 .1" friction=".5"/>
<body name="obj" pos="0 0 {hh}"><freejoint/><geom name="obj" type="box" size="{hw} {hd} {hh}" mass="{mass}" friction="{mu} .005 .0001"/></body>
<body name="hand" pos="0 0 {hh}">
<joint name="lift" type="slide" axis="0 0 1"/>
<geom type="box" size=".01 .01 .01" pos="0 0 {hh+.06}" mass=".2" contype="0" conaffinity="0"/>
<body name="fL" pos="{-gap} 0 0"><joint name="jL" type="slide" axis="1 0 0" range="-.05 {hw+.01}"/><geom name="padL" type="box" size=".005 {min(.02,hd)} {min(.02,hh)}" mass=".05" friction=".1"/></body>
<body name="fR" pos="{gap} 0 0"><joint name="jR" type="slide" axis="-1 0 0" range="-.05 {hw+.01}"/><geom name="padR" type="box" size=".005 {min(.02,hd)} {min(.02,hh)}" mass=".05" friction=".1"/></body>
</body></worldbody><contact>{pairs}</contact>
<actuator><motor name="squeezeL" joint="jL" ctrllimited="true" ctrlrange="0 500"/><motor name="squeezeR" joint="jR" ctrllimited="true" ctrlrange="0 500"/>
<position name="lift" joint="lift" kp="3000" kv="150" forcerange="-200 200"/></actuator>
</mujoco>'''

def run_trial(o, mass, mu, force):
    model=mujoco.MjModel.from_xml_string(scene(o,mass,mu)); data=mujoco.MjData(model)
    geom=lambda n: mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n)
    obj,pl,pr=geom('obj'),geom('padL'),geom('padR')
    # Begin with pads 0.1 mm from surface: avoid ballistic closing impact.
    data.joint('jL').qpos[0]=.0069; data.joint('jR').qpos[0]=.0069
    mujoco.mj_forward(model,data)
    f6=np.zeros(6); normals=[]; rises=[]; slips=[]; contact_counts=[]
    max_squash=0.; peak_normal=0.; initial_z=o['height_m']/2
    # Five physics steps per observation (5 ms); dynamics always 1 ms.
    for step in range(0,STEPS,5):
        t=step*DT
        data.ctrl[:2]=force*min(1.,max(0.,(t-.2)/.3))
        data.ctrl[2]=0. if t<.8 else min(.10,(t-.8)*.10)
        mujoco.mj_step(model,data,nstep=5)
        if not np.isfinite(data.qpos).all(): raise RuntimeError('non-finite MuJoCo state')
        if t>=.5:
            left=right=0.
            for idx in range(data.ncon):
                c=data.contact[idx]
                if obj in (c.geom1,c.geom2):
                    pad=c.geom2 if c.geom1==obj else c.geom1
                    if pad in (pl,pr):
                        mujoco.mj_contactForce(model,data,idx,f6)
                        if pad==pl: left+=abs(f6[0])
                        else: right+=abs(f6[0])
            peak_normal=max(peak_normal,left,right)
            if left>.001 and right>.001:
                aperture=data.geom_xpos[pr,0]-data.geom_xpos[pl,0]-.010
                max_squash=max(max_squash,o['width_m']-aperture)
            if t>=2.5:
                rise=data.body('obj').xpos[2]-initial_z
                hand=float(data.joint('lift').qpos[0])
                normals.append((left+right)/2);rises.append(rise)
                slips.append(hand-rise);contact_counts.append(left>.001 and right>.001)
    # 10 cm nominal target, 1 cm absolute tolerance, <=1 cm relative slip,
    # bilateral support throughout last .5 s. Resting on table never passes.
    success=min(rises)>=.09 and max(slips)<=.01 and all(contact_counts)
    damage_force=force>o['max_safe_squeeze_N']+1e-9
    damage_squash=o['max_squash_mm']>0 and max_squash*1000>o['max_squash_mm']
    damage=damage_force or damage_squash
    warnings=sum(int(x.number) for x in data.warning)
    return dict(success=int(success),damage=int(damage),success_without_damage=int(success and not damage),
                damage_force=int(damage_force),damage_squash=int(damage_squash),
                force_N=force,mean_normal_N=float(np.mean(normals)),peak_normal_N=peak_normal,
                max_squash_mm=max_squash*1000,object_rise_m=float(np.mean(rises)),
                min_final_rise_m=min(rises),max_final_slip_m=max(slips),bilateral_hold=int(all(contact_counts)),
                hand_rise_m=float(data.joint('lift').qpos[0]),excess_force_ratio=force/(mass*G/(2*mu)),
                physics_warnings=warnings)
