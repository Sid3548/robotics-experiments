"""Two-finger gripper picks up a sponge, a knife handle and a 2 kg weight.
Compares a FIXED grip force (same squeeze for everything) with a PROPERTY-AWARE
grip force F = safety * m*g / (2*mu)  (the first-principles rule DeliGrasp uses,
with mass/friction that an LLM would estimate from the object's name).
Reports: squeeze force, lift force, whether it slipped, how much the sponge was squashed."""
import mujoco, numpy as np, sys

OBJECTS = {  # name: (mass kg, friction mu, half-width m, half-height m, soft?)
    "sponge": (0.05, 1.0, 0.030, 0.030, True),
    "knife":  (0.15, 0.5, 0.008, 0.050, False),   # gripping the handle
    "weight": (2.00, 0.6, 0.030, 0.030, False),
}

def xml(name):
    m, mu, hw, hh, soft = OBJECTS[name]
    # soft contact = squishy sponge (larger solref time constant -> more penetration)
    sol = 'solref="-800 -40"' if soft else ''  # sponge: ~800 N/m per contact point
    gap = hw + 0.012
    return f"""
<mujoco>
  <option timestep="0.001" gravity="0 0 -9.81" cone="elliptic" impratio="10" noslip_iterations="10"/>
  <worldbody>
    <geom type="plane" size="1 1 .1" friction="0.5"/>
    <body name="obj" pos="0 0 {hh}">
      <freejoint/>
      <geom name="obj" type="box" size="{hw} 0.03 {hh}" mass="{m}" friction="{mu} 0.005 0.0001" {sol}/>
    </body>
    <body name="hand" pos="0 0 {hh}">
      <joint name="lift" type="slide" axis="0 0 1"/>
      <geom type="box" size="0.01 0.01 0.01" pos="0 0 0.08" mass="0.2" contype="0" conaffinity="0"/>
      <body name="fL" pos="{-gap} 0 0">
        <joint name="jL" type="slide" axis="1 0 0" range="-0.05 0.05"/>
        <geom name="padL" type="box" size="0.005 0.02 0.02" mass="0.05" friction="0.1"/>
      </body>
      <body name="fR" pos="{gap} 0 0">
        <joint name="jR" type="slide" axis="-1 0 0" range="-0.05 0.05"/>
        <geom name="padR" type="box" size="0.005 0.02 0.02" mass="0.05" friction="0.1"/>
      </body>
    </body>
  </worldbody>
  <actuator>
    <motor name="squeezeL" joint="jL" ctrlrange="0 100"/>
    <motor name="squeezeR" joint="jR" ctrlrange="0 100"/>
    <position name="lift" joint="lift" kp="3000" kv="150" forcerange="-200 200"/>
  </actuator>
</mujoco>"""

def pad_normal_force(model, data, obj_id, pad_id):
    f6 = np.zeros(6); total = 0.0
    for i in range(data.ncon):
        c = data.contact[i]
        if {c.geom1, c.geom2} == {obj_id, pad_id}:
            mujoco.mj_contactForce(model, data, i, f6); total += abs(f6[0])
    return total

def run(name, grip):
    model = mujoco.MjModel.from_xml_string(xml(name)); data = mujoco.MjData(model)
    g = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, n)
    obj, pL, pR = g("obj"), g("padL"), g("padR")
    hw = OBJECTS[name][2]
    lift_target, squash, normal, liftF = 0.10, 0.0, [], []
    for step in range(3000):
        t = step * model.opt.timestep
        data.ctrl[0] = data.ctrl[1] = grip if t > 0.2 else 0.0
        data.ctrl[2] = 0.0 if t < 0.8 else min(lift_target, (t - 0.8) * 0.1)  # lift 10 cm over 1 s
        mujoco.mj_step(model, data)
        if t > 0.6:
            # sponge squash = how far the pads moved past the object's undeformed surface
            inner = (data.geom_xpos[pR][0] - 0.005) - (data.geom_xpos[pL][0] + 0.005)
            n = pad_normal_force(model, data, obj, pL); normal.append(n)
            if n > 0.05: squash = max(squash, 2 * hw - inner)  # only while actually holding
            liftF.append(data.actuator_force[2])
    hand_z = data.joint("lift").qpos[0]
    obj_rise = data.body("obj").xpos[2] - OBJECTS[name][3]
    slipped = obj_rise < 0.8 * hand_z
    return dict(squeeze_N=np.mean(normal[-500:]), lift_N=np.mean(liftF[-500:]),
                hand_up_cm=100 * hand_z, obj_up_cm=100 * obj_rise, slipped=slipped,
                squash_mm=1000 * squash)

if __name__ == "__main__":
    FIXED, SAFETY = 10.0, 2.0
    print(f"{'object':7} {'policy':15} {'grip cmd N':>10} {'squeeze N':>9} {'lift N':>7} {'obj up cm':>9} {'result':>8} {'squash mm':>9}")
    for name, (m, mu, *_) in OBJECTS.items():
        need = m * 9.81 / (2 * mu)
        for pol, F in (("fixed 10 N", FIXED), ("property-aware", SAFETY * need)):
            r = run(name, F)
            res = "DROPPED" if r["slipped"] else "lifted"
            print(f"{name:7} {pol:15} {F:10.2f} {r['squeeze_N']:9.2f} {r['lift_N']:7.2f} {r['obj_up_cm']:9.1f} {res:>8} {r['squash_mm']:9.1f}")
        print(f"{'':7} minimum squeeze to hold = m*g/(2*mu) = {need:.2f} N")
