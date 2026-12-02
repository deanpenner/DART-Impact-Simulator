import json, numpy as np
from shapes import post_model, mass_props, INSIDE, AX, IMPACT_PT, E_B, D_IN
rows=[]
pre=mass_props(INSIDE)
rows.append(dict(cut=0.0, I=pre['I'].tolist(), com=pre['com'].tolist(), V=pre['V'], ab=pre['ab'], bc=pre['bc'], frac=0.0, t0=0.0, w1=0, w2=0))
for d in np.arange(2.5, 40.1, 2.5):
    m=post_model(float(d))
    rows.append(dict(cut=float(d), I=m['I'].tolist(), com=m['com'].tolist(), V=m['V'], ab=m['ab'], bc=m['bc'], frac=m['frac_removed'], t0=m['blanket_t0'], w1=m['facet_width_1'], w2=m['facet_width_2']))
    print(d, m['ab'], m['bc'])
json.dump(dict(rows=rows, AX=AX.tolist(), impact_pt=IMPACT_PT.tolist(), E_B=E_B.tolist(), D_IN=D_IN.tolist()), open('out_shape_table.json','w'))
