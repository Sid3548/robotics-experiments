import sys, trimesh, numpy as np
s = trimesh.load(sys.argv[1])
geoms = s.geometry if hasattr(s,'geometry') else {'mesh':s}
for name,g in geoms.items():
    b=g.bounds; e=b[1]-b[0]
    print(f"{name:30s} verts={len(g.vertices):7d} ext=({e[0]:.1f},{e[1]:.1f},{e[2]:.1f}) min=({b[0][0]:.1f},{b[0][1]:.1f},{b[0][2]:.1f}) watertight={g.is_watertight} vol={g.volume:.0f}")
