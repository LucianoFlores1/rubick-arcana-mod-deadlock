"""Baston de Rubick en los ejes de weapon_hand_R (y = eje, punta verde arriba) y como lo toma la mano."""
from rubick_map import *
_g = MGlb(A_+'/rubick_staff.glb'); _j = _g.bind(); J0 = _j[next(k for k in _j if k.lower().startswith('staff_1'))][0]   # empunadura en la pose de reposo
def _pts():
    n = next(n for n in _g.g['nodes'] if 'mesh' in n); a = _g.g['accessors'][_g.g['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']]; return mp(_g.acc(_g.g['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']))
V0 = _pts(); _u, _s, _v = np.linalg.svd(V0-V0.mean(0), full_matrices=False); AX = _v[0]*np.sign(_v[0][1]); C0 = V0.mean(0)
G0 = C0+AX*((J0-C0)@AX); LEN = .84      # empunadura sobre el eje; largo un poco menor para no atravesar el cuerpo
XA = np.cross(AX, [0, 0, 1.]); XA /= np.linalg.norm(XA); SF = np.stack([XA, AX, np.cross(XA, AX)], 1)   # marco del baston en la pose de Rubick
def local(p): return ((np.asarray(p)-G0)@SF)*K*np.array([1.05, LEN, 1.05])
L0 = local(V0); TIP, END = float(L0[:, 1].max()), float(L0[:, 1].min())
_h = GB['hand_R']; _R = ROT['wrist_R']
PALM = qrot(qinv(_h[1]), _R@((G0-sb['wrist_R'])*K))                 # empunadura en el marco de hand_R
QGRIP = norm(qmul(qinv(_h[1]), m2q(_R@SF)))                          # orientacion del baston en el marco de hand_R
def set_grip(wp, wq, fingers):
    global PALM, QGRIP, FING
    PALM, QGRIP, FING = wp, wq, fingers   # agarre tomado del reposo de la arcana
if __name__ == '__main__':
    print('punta', round(TIP, 3), 'base', round(END, 3), 'largo', round(TIP-END, 3), 'palma', PALM.round(3), 'grosor', np.abs(L0[:, [0, 2]]).max(0).round(3))
    c = Glb(os.path.join(os.path.dirname(__file__), '..', 'assets', 'clips_glb', 'weapon_stand_idle.glb')); P, Q = c.fk(*c.sample(None, np.zeros(1))); h, w = c.idx['hand_R'], c.idx['weapon_hand_R']
    rq = qmul(qinv(Q[0, h]), Q[0, w]); print('varita original: palma', qrot(qinv(Q[0, h]), P[0, w]-P[0, h]).round(3), 'eje en la mano', qrot(rq, [0, 1., 0]).round(2), 'eje del baston', qrot(QGRIP, [0, 1., 0]).round(2), 'angulo', np.degrees(np.arccos(qrot(rq, [0, 1., 0])@qrot(QGRIP, [0, 1., 0]))).round())
