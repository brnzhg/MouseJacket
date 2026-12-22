"""Constant-y cross-sections: jacket (blue), clay scan (red), mouse (gray) -> out/compare_clay.png"""
import numpy as np, trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
env=trimesh.load('reference/lift_envelope.stl'); sc=trimesh.load('data/scan_aligned.ply'); j=trimesh.load('out/jacket.stl')
ys=[-7,-3,8,14,17,19,21,24,28,32,36,42]
fig,axs=plt.subplots(3,4,figsize=(30,24))
for a,y in zip(axs.flat,ys):
    for m,c,w in [(env,'gray',1),(sc,'red',.8),(j,'blue',2)]:
        for s in trimesh.intersections.mesh_plane(m,[0,1,0],[0,y,0]): a.plot(s[:,0],s[:,2],c=c,lw=w)
    a.set_xlim(-45,45); a.set_ylim(5,78); a.set_aspect('equal'); a.grid(alpha=.4); a.set_xticks(range(-45,46,5)); a.set_yticks(range(5,80,5)); a.set_title(f'y={y}')
plt.tight_layout(); plt.savefig('out/compare_clay.png',dpi=50)
