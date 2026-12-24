"""Mide en los clips compilados: capa bajo el piso y saltos bruscos entre cuadros. check_clips.py <dir_glb>"""
import sys, glob, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from retarget import *
r = []
for f in glob.glob(sys.argv[1]+'/**/*.glb', recursive=True):
    c = Glb(f)
    if 'coattail_1_L' not in c.idx: continue
    n = max(int(round(c.dur()*30))+1, 2); PN, QN = c.fk(*c.sample(None, np.linspace(0, c.dur(), n))); y0 = PN[:, c.idx['root_motion'], 1]; q = QN[:, c.idx['coattail_1_L']]; r.append((round(float((cape_low(c, PN, QN)-y0).min()), 3), round(float(np.degrees(2*np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)), 0, 1))).max())), os.path.basename(f)))
print(len(r), 'clips; capa mas baja (m):', sorted(r)[:8]); print('mayor giro de capa entre cuadros (grados):', sorted(r, key=lambda x: -x[1])[:8])
