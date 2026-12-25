"""Correspondencia de la arcana de Rubick (espejado: baston en la derecha) -> esqueleto de Sinclair. La usan la malla y las animaciones."""
import os, re, numpy as np
from rig import *
A_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'glb'); K = .43
def mname(n):
    if n is None: return n
    m = re.match(r'^(.*)_([LR])$', n)
    if m: return m.group(1)+'_'+('R' if m.group(2) == 'L' else 'L')
    m = re.match(r'^skirt_([LR])_(.*)$', n)
    if m: return f"skirt_{'R' if m.group(1) == 'L' else 'L'}_{m.group(2)}"
    m = re.match(r'^([LR])(BRobe|FRobe|Tabord)(.*)$', n); return ('R' if m.group(1) == 'L' else 'L')+m.group(2)+m.group(3) if m else n
mp = lambda p: np.asarray(p)*np.array([-1, 1, 1.])
mq = lambda q: np.asarray(q)*np.array([1, -1, -1, 1.])
class MGlb(Glb):
    """glb reflejado en X con los nombres izquierda/derecha cambiados"""
    def __init__(s, p):
        super().__init__(p); s.raw = list(s.names); s.names = [mname(n) for n in s.names]; s.idx = {}
        for i, x in enumerate(s.names): s.idx.setdefault(x, i)
    def bind(s): return {k: (mp(v[0]), mq(v[1])) for k, v in super().bind().items()}
    def sample(s, name, ts): T, R = super().sample(name, ts); return mp(T), mq(R)
src = MGlb(A_+'/arcana.glb'); sinc = Glb(A_+'/sinclair.glb'); SB, GB = src.bind(), sinc.bind()
sb = {k: v[0] for k, v in SB.items()}; gb = {k: v[0] for k, v in GB.items()}
YS = np.array([0, .19, 1.40, 2.605, 3.49, 4.34, 4.78, 5.45, 7.]); YT = np.array([.081, .163, .735, 1.327, 1.655, 1.971, 2.145, 2.415, 3.05]); ZO = -.225
# tamano: el esqueleto no cambia (golpes y mira), se achica lo que tapa la camara, que va detras
CAPE_S, CAPE_P = np.array([.48, .68, .48]), np.array([0, 1.93, -.22])   # escala de la capa y punto del que cuelga
HEAD_S, HEAD_P = .85, np.array([0, 2.16, -.10]); TRAIN = (-.38, .45)       # cabeza; desde donde y cuanto se acorta la cola del faldon
def warp(p):
    p = np.asarray(p, float); z = p[..., 2]*K+ZO; z = np.where(z < TRAIN[0], TRAIN[0]+(z-TRAIN[0])*TRAIN[1], z); return np.stack([p[..., 0]*K, np.interp(p[..., 1], YS, YT), z], -1)
def warp_cape(p): p = np.asarray(p, float); return CAPE_P+(np.stack([p[..., 0]*K, np.interp(p[..., 1], YS, YT), p[..., 2]*K+ZO], -1)-CAPE_P)*CAPE_S
def warp_head(p): return HEAD_P+(warp(p)-HEAD_P)*HEAD_S
def mat(q): return np.stack([qrot(q, e) for e in np.eye(3)], 1)
def base(f, up): f = f/np.linalg.norm(f); x = np.cross(up, f); x /= np.linalg.norm(x); return np.stack([x, np.cross(f, x), f], 1)
I = np.eye(3); ROT = {}; X = {}; TW = {}   # ROT: giro de la malla por hueso de Rubick; X: funcion de posicion
for s in 'LR':
    c = lambda n: sb[n+'_'+s]; t = lambda n: gb[n+'_'+s]
    hs = base((c('index_0')+c('ring_0'))/2-c('wrist'), c('index_0')-c('ring_0')); ht = base((t('finger_index_0')+t('finger_ring_0'))/2-t('hand'), t('finger_index_0')-t('finger_ring_0')); H = ht@hs.T
    def seg(o, oc, a, b): return mat(qbetween(c(oc)-c(o), t(b)-t(a)))
    Rb, Re = seg('bicep', 'elbow', 'arm_upper', 'arm_lower'), seg('elbow', 'wrist', 'arm_lower', 'hand')
    ax = t('hand')-t('arm_lower'); ax /= np.linalg.norm(ax); q = m2q(H@Re.T); tw = 2*np.arctan2(q[:3]@ax, q[3]); tw = (tw+np.pi)%(2*np.pi)-np.pi; TW[s] = np.degrees(tw)
    Re = mat(np.append(ax*np.sin(tw*.25), np.cos(tw*.25)))@Re
    ROT.update({f'bicep_{s}': Rb, f'elbow_{s}': Re, f'wrist_{s}': H})
    for o, a, oc, b in (('bicep', 'arm_upper', 'elbow', 'arm_lower'), ('elbow', 'arm_lower', 'wrist', 'hand')):
        u = c(oc)-c(o); L = np.linalg.norm(u); u = u/L; k = np.linalg.norm(t(b)-t(a))/L; M = ROT[f'{o}_{s}']@(K*(I-np.outer(u, u))+k*np.outer(u, u)); X[f'{o}_{s}'] = (lambda M, a0, b0: lambda p: (p-a0)@M.T+b0)(M, c(o), t(a))
    X[f'wrist_{s}'] = (lambda M, a0, b0: lambda p: (p-a0)@M.T+b0)(H*K, c('wrist'), t('hand'))
    for o, a in (('thigh', 'leg_upper'), ('knee', 'leg_lower'), ('ankle', 'ankle'), ('toeBase', 'ankle')): X[f'{o}_{s}'] = (lambda d: lambda p: warp(p)+d)((t(a)-warp(c(o if o != 'toeBase' else 'ankle')))*[1, 0, 1])
for s in 'LR':
    for f in ('index_0', 'index_1', 'ring_0', 'thumb_0'): X[f'{f}_{s}'] = X[f'wrist_{s}']; ROT[f'{f}_{s}'] = ROT[f'wrist_{s}']
# hueso de Rubick -> hueso de Sinclair (o hueso nuevo con fisica)
MAP = {'Root_0': 'pelvis', 'Spine_0': 'spine_2', 'Spine_3': 'spine_3', 'Head_0': 'neck_0', 'Head_1': 'head', 'PonyTail0_0': 'pony_0', 'FrontCloth1_0': 'spine_3', 'origin_JNT': 'pelvis'}
for s in 'LR':
    MAP.update({f'clavicle_{s}': f'clavicle_{s}', f'bicep_{s}': f'arm_upper_{s}', f'elbow_{s}': f'arm_lower_{s}', f'wrist_{s}': f'hand_{s}', f'index_0_{s}': f'finger_index_0_{s}', f'index_1_{s}': f'finger_index_1_{s}', f'ring_0_{s}': f'finger_ring_0_{s}', f'thumb_0_{s}': f'finger_thumb_0_{s}',
      f'thigh_{s}': f'leg_upper_{s}', f'knee_{s}': f'leg_lower_{s}', f'ankle_{s}': f'ankle_{s}', f'toeBase_{s}': f'ball_{s}', f'index_2_{s}': f'finger_index_1_{s}', f'ring_1_{s}': f'finger_ring_0_{s}', f'thumb_1_{s}': f'finger_thumb_0_{s}', f'{s}Tabord_R0C0': 'spine_3',
      # Dota anima solo la raiz de cada tramo de tela; el resto lo mueve la fisica. Aca igual: raices en los faldones de Sinclair y huesos nuevos
      f'cape_bot_0_{s}': f'coattail_0_{s}', f'cape_top_0_{s}': f'coattail_1_{s}', **{f'cape_{a}_{i}_{s}': f'cape_{a}_{i}_{s}' for a in ('bot', 'top') for i in (1, 2, 3)},
      **{f'sleeve_{i}_{s}': f'sleeve_{i}_{s}' for i in (0, 1)}, **{f'sleeve_scarf_{i}_{s}': f'scarf_{i}_{s}' for i in range(3)}, **{f'skirt_{s}_0{i}_JNT': f'skirt_{i}_{s}' for i in (1, 2, 3)}, f'collar_0_{s}': f'collar_0_{s}', f'collar_1_{s}': f'collar_0_{s}', f'collar_2_{s}': f'collar_0_{s}'})
MAP.update({'LBRobe_R0C0': 'spine_3', 'RBRobe_R0C0': 'spine_3', 'LTabord_R1C0': 'tab_1_L', 'LTabord_R2C0': 'tab_2_L', 'RTabord_R1C0': 'tab_1_R'})
for s in 'LR':   # mangas y cintas cuelgan del antebrazo: su malla gira con el
    for n in ('sleeve_0', 'sleeve_1', 'sleeve_end', 'sleeve_scarf_0', 'sleeve_scarf_1', 'sleeve_scarf_2', 'sleeve_scarf_end'): X[f'{n}_{s}'] = X[f'elbow_{s}']; ROT[f'{n}_{s}'] = ROT[f'elbow_{s}']
    o_ = X[f'elbow_{s}'](sb[f'sleeve_scarf_0_{s}'])
    for n in ('0', '1', '2', 'end'): X[f'sleeve_scarf_{n}_{s}'] = (lambda f, o: lambda p: o+(f(p)-o)*.5)(X[f'elbow_{s}'], o_)   # cintas a la mitad
    for n, a in (('index_2', 'wrist'), ('ring_1', 'wrist'), ('thumb_1', 'wrist')): X[f'{n}_{s}'] = X[f'{a}_{s}']; ROT[f'{n}_{s}'] = ROT[f'{a}_{s}']
for s in 'LR':
    for a in ('bot', 'top'):
        for n in ('0', '1', '2', '3', 'end'): X[f'cape_{a}_{n}_{s}'] = warp_cape
for n in ('Head_1', 'PonyTail0_0'): X[n] = warp_head
def xf(n, part=''): return warp_cape if part == 'back' else X.get(n, warp)
NEWP = ('cape_', 'sleeve_', 'scarf_', 'skirt_', 'collar_', 'tab_', 'pony_')
NEW = {}   # huesos nuevos con fisica
for n, t in MAP.items():
    if t.startswith(NEWP) and t not in NEW and n in sb: NEW[t] = xf(n)(sb[n])
TIPS = {f'{t}_{s}': xf(f'{o}_{s}')(sb[f'{o}_{s}']) for s in 'LR' for t, o in (('cape_bot_3', 'cape_bot_end'), ('cape_top_3', 'cape_top_end'), ('sleeve_1', 'sleeve_end'), ('scarf_2', 'sleeve_scarf_end'), ('collar_0', 'collar_end'))}   # hasta donde llega el ultimo hueso
def par(n):
    if n == 'pony_0': return 'head'
    a, i, s = re.match(r'(.*)_(\d)_([LR])$', n).groups(); i = int(i); first = {'cape_bot': (1, f'coattail_0_{s}'), 'cape_top': (1, f'coattail_1_{s}'), 'sleeve': (0, f'arm_lower_{s}'), 'scarf': (0, f'arm_lower_{s}'), 'skirt': (1, 'pelvis'), 'collar': (0, 'spine_3'), 'tab': (1, 'spine_3')}[a]
    return first[1] if i == first[0] else f'{a}_{i-1}_{s}'
PAR = {n: par(n) for n in NEW}
