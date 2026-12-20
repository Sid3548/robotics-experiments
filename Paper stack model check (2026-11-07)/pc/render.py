import os, mujoco, numpy as np
from PIL import Image
layers=""
for i in range(10):
    dx=((i*37)%5-2)*0.0008; dy=((i*53)%5-2)*0.0008
    layers+=f'<geom type="box" size="0.1485 0.105 0.0005" pos="{dx} {dy} {0.0005+i*0.001+0.0001*i}" rgba="0.97 0.97 0.95 1"/>\n'
xml=f"""
<mujoco><visual><global offwidth="1024" offheight="768"/><headlight ambient="0.5 0.5 0.5" diffuse="0.6 0.6 0.6"/></visual>
<asset><texture type="skybox" builtin="gradient" rgb1=".75 .85 .95" rgb2=".95 .95 .95" width="64" height="64"/>
<texture name="fl" type="2d" builtin="checker" rgb1=".55 .55 .55" rgb2=".5 .5 .5" width="64" height="64"/>
<material name="floor" texture="fl" texrepeat="8 8"/></asset>
<worldbody>
<light pos="0.3 -1 2.5" dir="-0.1 0.4 -1" diffuse="0.8 0.8 0.8"/>
<geom type="plane" size="4 4 .1" pos="0 0 0" material="floor"/>
<body pos="0 0 0">
 <geom type="box" size="0.5 0.3 0.02" pos="0 0 0.38" rgba="0.55 0.36 0.2 1"/>
 <geom type="box" size="0.5 0.004 0.02" pos="0 -0.304 0.38" rgba="0.3 0.18 0.08 1"/>
 <geom type="box" size="0.03 0.03 0.19" pos="0.45 0.25 0.19" rgba="0.3 0.3 0.3 1"/>
 <geom type="box" size="0.03 0.03 0.19" pos="-0.45 0.25 0.19" rgba="0.3 0.3 0.3 1"/>
 <geom type="box" size="0.03 0.03 0.19" pos="0.45 -0.25 0.19" rgba="0.3 0.3 0.3 1"/>
 <geom type="box" size="0.03 0.03 0.19" pos="-0.45 -0.25 0.19" rgba="0.3 0.3 0.3 1"/>
</body>
<body name="stack" pos="-0.1 0.0 0.4">{layers}</body>
<body name="gripper" pos="-0.1 0 0.62">
 <geom type="box" size="0.03 0.04 0.02" pos="0 0 0.05" rgba="0.2 0.2 0.25 1"/>
 <geom type="box" size="0.012 0.04 0.012" pos="0 0 0.02" rgba="0.2 0.2 0.25 1"/>
 <geom type="box" size="0.006 0.03 0.04" pos="0.045 0 -0.01" rgba="0.15 0.15 0.15 1"/>
 <geom type="box" size="0.006 0.03 0.04" pos="-0.045 0 -0.01" rgba="0.15 0.15 0.15 1"/>
 <geom type="box" size="0.05 0.02 0.006" pos="0 0 0.02" rgba="0.2 0.2 0.25 1"/>
 <geom type="cylinder" size="0.02 0.1" pos="0 0 0.17" rgba="0.6 0.6 0.65 1"/>
</body>
<body name="tgt" pos="-0.1 0 0.41"/>
<camera name="tq" mode="targetbody" target="stack" pos="0.45 -0.75 0.85" fovy="45"/>
<camera name="close" mode="targetbody" target="stack" pos="0.18 -0.38 0.56" fovy="45"/>
</worldbody></mujoco>"""
open("scene.xml","w").write(xml)
m=mujoco.MjModel.from_xml_string(xml); d=mujoco.MjData(m); mujoco.mj_forward(m,d)
r=mujoco.Renderer(m,768,1024)
for c in ["tq","close"]:
    r.update_scene(d,camera=c); Image.fromarray(r.render()).save(f"scene_{c}.png")
print("gl",os.environ.get("MUJOCO_GL"),"ok")
