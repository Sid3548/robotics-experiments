"""Load parts from the 3MF unzip folder in their object-local frame (NOT plate frame)."""
import re, numpy as np, trimesh
UNZ="/Users/jsidharth/Desktop/Robotics Experiments/gripper-cad/src/unz/3D/Objects/"
FILES={"base":"object_10.model","rack_a":"object_12.model","rack_b":"object_13.model","finger":"object_8.model","pinion":"object_14.model"}
def load(name):
    txt=open(UNZ+FILES[name]).read()
    v=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',txt),float)
    f=np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',txt),int)
    return trimesh.Trimesh(v,f,process=True)
