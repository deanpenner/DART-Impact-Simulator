"""Measure Dimorphos's orbit angle and silhouette orientation in Hera AFC frames (ESA GIF, 13 Nov 2026)."""
from PIL import Image
import numpy as np, json
from scipy import ndimage
g=Image.open('hera_orbit_south.gif')
F=[]
for k in range(g.n_frames):
    g.seek(k); F.append(np.array(g.convert('L')).astype(float))
real=[0]
for k in range(1,len(F)):
    if np.abs(F[k][30:]-F[real[-1]][30:]).mean()>0.5: real.append(k)
print('real frames',len(real))
rows=[]
for i,k in enumerate(real):
    a=F[k].copy(); a[:40,:340]=0          # mask header text
    m=a>28
    lab,n=ndimage.label(m)
    sizes=ndimage.sum(m,lab,range(1,n+1))
    order=np.argsort(sizes)[::-1]
    if n<2: continue
    big=order[0]+1; small=order[1]+1
    if sizes[order[1]]<300: continue
    def mom(lbl):
        ys,xs=np.where(lab==lbl); w=a[ys,xs]
        # fill holes / shadows: use the binary silhouette (filled) for geometry
        cx,cy=xs.mean(),ys.mean()
        x=xs-cx; y=ys-cy
        C=np.cov(np.vstack([x,y]))
        ev,V=np.linalg.eigh(C)
        ang=np.degrees(np.arctan2(V[1,1],V[0,1]))   # major axis angle (image coords, y down)
        return cx,cy,ang%180,np.sqrt(ev[1]/ev[0]),len(xs)
    bx,by,bang,bratio,bn=mom(big); sx,sy,sang,sratio,sn=mom(small)
    rows.append(dict(i=i,frame=k,t_min=2.0*i,didy=[bx,by],dimo=[sx,sy],sep_px=float(np.hypot(sx-bx,sy-by)),
                     orb_ang=float(np.degrees(np.arctan2(-(sy-by),sx-bx))),dimo_pa=float(sang),dimo_ratio=float(sratio),dimo_npx=int(sn),didy_npx=int(bn)))
json.dump(rows,open('../sim/out_hera_gif.json','w'),indent=0)
for r in rows[::4]: print(f"{r['t_min']:5.0f} min sep {r['sep_px']:6.1f}px ({r['sep_px']*2.7:6.0f} m) orbit {r['orb_ang']:7.2f} dimoPA {r['dimo_pa']:6.1f} ratio {r['dimo_ratio']:.3f} npx {r['dimo_npx']}")
