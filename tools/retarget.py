"""Lleva los clips existentes de la arcana de Rubick (Dota 2) al esqueleto de Sinclair. La arcana flota: la altura la da HOV, no el piso.
Conserva root motion, eventos y dedos sin uso del clip del juego."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rubick_map import *; import staff, datamodel as dm
IN = 39.3701; ONE = np.array([0, 0, 0, 1.])
_sj = staff._j[next(k for k in staff._j if k.lower().startswith('staff_1'))]; SFQ = norm(m2q(staff.SF))
SP_ = {'pelvis': ('Root_0', 'Root_0', 0), 'spine_0': ('Root_0', 'Spine_0', .35), 'spine_1': ('Root_0', 'Spine_0', .7), 'spine_2': ('Spine_0', 'Spine_0', 0), 'spine_3': ('Spine_3', 'Spine_3', 0), 'neck_0': ('Head_0', 'Head_0', 0), 'head': ('Head_1', 'Head_1', 0)}
LI = {}; COAT = {}
for s in 'LR':
    for o, t in (('clavicle', 'clavicle'), ('bicep', 'arm_upper'), ('elbow', 'arm_lower'), ('wrist', 'hand'), ('index_0', 'finger_index_0'), ('index_1', 'finger_index_1'), ('ring_0', 'finger_ring_0'), ('thumb_0', 'finger_thumb_0'), ('thigh', 'leg_upper'), ('knee', 'leg_lower'), ('ankle', 'ankle'), ('toeBase', 'ball')):
        r = ROT.get(f'{o}_{s}'); LI[f'{t}_{s}'] = (f'{o}_{s}', qinv(norm(m2q(r))) if r is not None else ONE)
    COAT[f'coattail_0_{s}'] = f'cape_bot_0_{s}'; COAT[f'coattail_1_{s}'] = f'cape_top_0_{s}'
FOLLOW = {'arm_L_IKTARGET': 'hand_L', 'arm_R_IKTARGET': 'hand_R', 'leg_L_IKTARGET': 'ankle_L', 'leg_R_IKTARGET': 'ankle_R'}
LEG = ('pelvis', 'leg', 'ankle', 'ball'); SC = (YT[3]-YT[1])/(YS[3]-YS[1])
def ease(w): w = np.clip(w, 0, 1); return w*w*(3-2*w)
def mix(a, b, w):
    o = {}
    for k in a: o[k] = slerp(a[k], b[k], w) if a[k].shape[-1] == 4 else a[k]*(1-w[:, None])+b[k]*w[:, None]
    return o
HOV, BOB, IDLE = .05, .42, 'rbck_arc_idle'   # altura extra de la cadera (m) y cuanto se conserva del balanceo original
Y0 = src.fk(*src.sample(IDLE, np.linspace(0, src.dur(IDLE), 40)))[0][:, src.idx['Root_0'], 1].mean()
def soft(v, m): return m*np.tanh(v/m)
def pose(anim, t, drift=True):
    """giros globales por hueso de Sinclair + baston relativo a la mano + capa relativa al pecho"""
    t = np.asarray(t, float); SP, SQ = src.fk(*src.sample(anim, t)); i = src.idx; n = len(t); de = lambda o: qmul(SQ[:, i[o]], qinv(SB[o][1])); o = {}
    for k, (a, b, m) in SP_.items(): o[k] = qmul(slerp(de(a), de(b), np.full(n, m)) if m else de(a), GB[k][1])
    for k, (a, q) in LI.items(): o[k] = qmul(qmul(de(a), q), GB[k][1])
    ds = qmul(SQ[:, i['Staff_1']], qinv(_sj[1])); g = SP[:, i['Staff_1']]+qrot(ds, np.repeat((staff.G0-_sj[0])[None], n, 0)); ih = qinv(o['hand_R'])
    o['w_q'] = norm(qmul(ih, qmul(ds, SFQ))); o['w_p'] = qrot(ih, (g-SP[:, i['wrist_R']])*K); d3 = qinv(de('Spine_3'))
    for c, r in COAT.items(): o['q_'+c] = norm(qmul(d3, de(r))); o['p_'+c] = qrot(d3, (SP[:, i[r]]-SP[:, i['Spine_3']])*K)
    h = SP[:, i['Root_0']].copy(); D = src.dur(anim); e = src.fk(*src.sample(anim, [0, D-1e-4]))[0][:, i['Root_0']]; v = (e[1]-e[0])*[1, 0, 1]
    if np.linalg.norm(v) > 1: h -= v*(t/D)[:, None]
    o['pel'] = np.stack([soft((h[:, 0]-sb['Root_0'][0])*K*.5, .18), HOV+soft((h[:, 1]-Y0)*SC*BOB, .2), soft((h[:, 2]-sb['Root_0'][2])*K*.4, .22)], 1); return o
def run(clip, body, cape=None, legs=False, slide=0., dur=None):
    """body(ts)->pose o None (cuerpo de Sinclair); cape(ts)->pose de donde sale la capa; legs: cadera y piernas de Sinclair; slide: corre el baston por la mano (m)"""
    c = Glb(clip); D = dur or c.dur(); n = max(int(round(D*30))+1, 1); ts = np.linspace(0, D, n); T, R = c.sample(None, ts*(c.dur()/D)); Pp, Q = c.fk(T, R); ci = c.idx; b = body(ts) if body else None; k = b if b is not None else {}; cp = cape(ts) if cape else b
    PN, QN = Pp.copy(), Q.copy(); rm = ci['root_motion']; W3 = {}
    for i in c.order:
        b_, p = c.names[i], c.par.get(i)
        if p is None or i == rm: continue
        PN[:, i] = PN[:, p]+qrot(QN[:, p], T[:, i]); nat = b is None or (legs and b_.startswith(LEG)); has = b_ in k and not nat
        if b_ == 'pelvis':
            QN[:, i] = k[b_] if has else Q[:, i]
            if has: off = b['pel'].copy(); PN[:, i] = Pp[:, rm]+gb['pelvis']+off
        elif legs and b is not None and b_ == 'spine_0': QN[:, i] = slerp(QN[:, p], k['spine_1'], np.full(n, .4))
        elif has: QN[:, i] = k[b_]
        elif b is not None and nat and b_.startswith(LEG): QN[:, i] = Q[:, i]
        else: QN[:, i] = qmul(QN[:, p], R[:, i])
        if b is None and b_ in ('finger_index_0_R', 'finger_index_1_R', 'finger_ring_0_R', 'finger_thumb_0_R'): QN[:, i] = qmul(QN[:, ci['hand_R']], np.repeat(staff.FING[b_][None], n, 0))   # puno cerrado sobre el baston, como en el reposo
        if b_ == 'weapon_hand_R':
            h = ci['hand_R']; wq, wp = (b['w_q'], b['w_p']) if b is not None else (np.repeat(staff.QGRIP[None], n, 0), np.repeat(staff.PALM[None], n, 0))
            QN[:, i] = qmul(QN[:, h], wq); PN[:, i] = PN[:, h]+qrot(QN[:, h], wp)+qrot(QN[:, i], np.repeat([[0, slide, 0.]], n, 0))
        if b_ in COAT:
            s3 = ci['spine_3']
            if not W3:   # el pecho puede venir despues en el orden: se resuelve su cadena primero
                ch = []; j = s3
                while j != ci['pelvis']: ch.append(j); j = c.par[j]
                for j in ch[::-1]:
                    q_ = c.par[j]; nm = c.names[j]; PN[:, j] = PN[:, q_]+qrot(QN[:, q_], T[:, j])
                    QN[:, j] = slerp(QN[:, q_], k['spine_1'], np.full(n, .4)) if (legs and b is not None and nm == 'spine_0') else k[nm] if nm in k else qmul(QN[:, q_], R[:, j])
                W3['d'] = qmul(QN[:, s3], qinv(GB['spine_3'][1]))
            d = W3['d']; r = COAT[b_]; w0 = xf(r)(sb[r]); dq = qmul(d, cp['q_'+b_]); pt = PN[:, s3]+qrot(d, (w0-gb['spine_3'])+(cp['p_'+b_]-(sb[r]-sb['Spine_3'])*K)*CAPE_S); QN[:, i] = qmul(dq, GB[b_][1]); PN[:, i] = pt+qrot(dq, np.repeat((gb[b_]-w0)[None], n, 0))
    if b is not None and not legs:   # flota: solo se corrige si algo del cuerpo tocaria el piso
        lowest = np.min([PN[:, ci[j], 1]-m for j, m in (('ball_L', .07), ('ball_R', .07), ('ankle_L', .1), ('ankle_R', .1), ('leg_lower_L', .12), ('leg_lower_R', .12), ('hand_L', .1), ('hand_R', .1), ('head', .16))], 0)-Pp[:, rm, 1]
        dy = np.maximum(0, -lowest)
        if n > 6 and dy.any(): dy = np.max([np.pad(dy, 2, mode='edge')[j:j+n] for j in range(5)], 0); dy = np.convolve(np.pad(dy, 2, mode='edge'), np.array([1, 2, 3, 2, 1.])/9, 'valid')
        for i in c.order:
            j = i
            while j is not None and j != ci['pelvis']: j = c.par.get(j)
            if j is not None: PN[:, i, 1] += dy
    floor(c, PN, QN, Pp[:, rm, 1])
    for i in c.order:
        b_ = c.names[i]
        if b_ in FOLLOW: a = ci[FOLLOW[b_]]; r = qmul(QN[:, a], qinv(Q[:, a])); PN[:, i] = PN[:, a]+qrot(r, Pp[:, i]-Pp[:, a]); QN[:, i] = qmul(r, Q[:, i])
    TN, RN = T.copy(), R.copy()
    for i in c.order:
        p = c.par.get(i)
        if p is None: continue
        iq = qinv(QN[:, p]); TN[:, i] = qrot(iq, PN[:, i]-PN[:, p]); RN[:, i] = norm(qmul(iq, QN[:, i]))
    return c, ts, TN, RN, PN, QN
_z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'refit.npz')); _nm = _z['names'].tolist(); CAPE = []
for _b, _o in COAT.items():   # vertices de la capa que cuelgan de cada raiz, para saber donde toca el piso
    _k = [j for j, x in enumerate(_nm) if re.match(('cape_bot' if 'bot' in _o else 'cape_top')+r'_\d_'+_b[-1], x)]; _w = (_z['back_lo_W']*np.isin(_z['back_lo_J'], _k)).sum(1); CAPE += [(_b, _z['back_lo_P'][_w > .5])]
def cape_low(c, PN, QN):
    return np.min([(PN[:, c.idx[b], None]+qrot(qmul(QN[:, c.idx[b]], qinv(GB[b][1]))[:, None], (v-gb[b])[None]))[..., 1].min(1) for b, v in CAPE], 0)
def floor(c, PN, QN, y0, gap=.015):
    """levanta la capa hacia atras y corre el baston por la mano para que no atraviesen el piso"""
    n = len(PN); ci = c.idx; s3 = ci['spine_3']; lat = np.repeat([[1., 0, 0]], n, 0); piv = (PN[:, ci['coattail_0_L']]+PN[:, ci['coattail_0_R']])/2; ids = [ci[b] for b in COAT]; P0, Q0 = PN[:, ids].copy(), QN[:, ids].copy()
    def put(a):
        q = np.concatenate([lat*np.sin(a/2)[:, None], np.cos(a/2)[:, None]], 1)[:, None]; PN[:, ids] = piv[:, None]+qrot(q, P0-piv[:, None]); QN[:, ids] = qmul(q, Q0)
    gs = np.radians(np.arange(-180, 180, 5.)); lo = []
    for g in gs: put(np.full(n, g)); lo.append(cape_low(c, PN, QN)-y0-gap)
    lo = np.array(lo); best = np.zeros(n); prev = 0.
    for k in range(n):   # el angulo libre de piso mas cercano al reposo y al cuadro anterior
        ok = lo[:, k] >= min(0, lo[:, k].max()-.02); cost = np.abs(gs)*.5+np.abs(gs-prev)+np.where(gs < 0, .35, 0); best[k] = prev = gs[np.where(ok, cost, 99).argmin()]
    if n > 4 and best.any(): best = np.convolve(np.pad(best, 2, mode='edge'), np.array([1, 2, 3, 2, 1.])/9, 'valid')
    put(best); w = ci['weapon_hand_R']; ax = qrot(QN[:, w], np.repeat([[0, 1., 0]], n, 0)); lo = PN[:, w, 1]+ax[:, 1]*staff.END; up = np.where(ax[:, 1] > .25, np.clip((y0+.02-lo)/np.maximum(ax[:, 1], .25), 0, .9), 0); PN[:, w] += ax*up[:, None]; return np.degrees(best).max(), up.max()
_o = pose(IDLE, [0.]); staff.set_grip(_o['w_p'][0], _o['w_q'][0], {b: qmul(qinv(_o['hand_R']), _o[b])[0] for b in ('finger_index_0_R', 'finger_index_1_R', 'finger_ring_0_R', 'finger_thumb_0_R')})
CY = np.array([-.5, -.5, -.5, .5])
def write_dmx(template, out, c, ts, TN, RN, check=False):
    d = dm.load(template); ch = {e.name: e for e in d.elements if e.type == 'DmeChannel'}; err = 0
    for b, i in c.idx.items():
        if b == 'root_motion' or b is None or b+'_p' not in ch: continue
        t, r = TN[:, i]*IN*(1 if check else SIZE), RN[:, i]   # el avance (root_motion) no se toca: camina y corre igual que siempre
        if c.names[c.par[i]] == 'root_motion': t, r = qrot(CY, t), qmul(CY, r)
        r = r.copy()
        for k in range(1, len(r)):
            if r[k]@r[k-1] < 0: r[k] *= -1
        if check: l = ch[b+'_p']['log']['layers'][0]['values']; err = max(err, np.abs(np.array(list(l[0]))-t[0]).max()); l = ch[b+'_o']['log']['layers'][0]['values']; err = max(err, 1-abs(np.array(list(l[0]))@r[0])); continue
        for suf, v, cls in (('_p', t, dm.Vector3), ('_o', r, dm.Quaternion)): l = ch[b+suf]['log']['layers'][0]; l['times'] = dm.make_array([dm.Time(x) for x in ts], dm.Time); l['values'] = dm.make_array([cls(x.tolist()) for x in v], cls)
    if check: return err
    for e in d.elements:
        if e.type == 'DmeTimeFrame': e['duration'] = dm.Time(float(ts[-1]))
    d.write(out, 'binary', 9)
