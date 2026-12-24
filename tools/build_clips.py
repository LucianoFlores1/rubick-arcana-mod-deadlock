"""Convierte y compila el lote de clips. build_clips.py <dir_decompilado_magician_v2> <F:/wr-toolchain>  (variable CLIPS = filtro opcional)"""
import sys, os, re, glob, shutil, subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retarget import *
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'clips_glb')+'/'; REL = 'models/heroes_staging/magician_v2'
D8 = {'n': 0, 'ne': -45, 'e': -90, 'se': -135, 's': 180, 'sw': 135, 'w': 90, 'nw': 45, 'center': None}   # hacia donde se mueve (grados, + = izquierda)
A = 'rbck_arc_'; RUN, SOAR, HASTE = '@rbck_arc_run_short', A+'steal_mk_treejump_soar', A+'run_haste'; IDS = src.dur(IDLE)
PG = float(gb['pelvis'][1]); REP = 3   # la carrera dura 3 ciclos de Sinclair; los pasos se repiten para que suenen igual que siempre
def ax(axis, deg): h = np.radians(np.asarray(deg, float))/2; a = np.asarray(axis, float); return np.concatenate([np.sin(h)[..., None]*a, np.cos(h)[..., None]], -1)
def still(n, t=0.): return pose(IDLE, np.full(n, t))
def loop(a, cyc=1, t1=None):
    d = t1 or src.dur(a); return lambda ts: pose(a, ((ts/max(ts[-1], 1e-6)*cyc) % 1.)*d if cyc else np.zeros(len(ts)))
def seg(a, t0, t1, out=None, into=None, k0=.5):
    """tramo t0..t1 de un clip; out: termina en el reposo; into: arranca desde el reposo"""
    def f(ts):
        u = ts/ts[-1]; o = pose(a, t0+(t1-t0)*u); r = still(len(ts))
        if out: o = mix(o, r, ease((u-k0)/(1-k0)))
        if into: o = mix(r, o, ease(u/into))
        return o
    return f
def upper(k): return not k.startswith(LEG) and k not in ('pel', 'low')
def calm(f, w):   # acerca el torso al reposo para que apunte firme
    def g(ts): o = f(ts); r = still(len(ts)); m = mix(o, r, np.full(len(ts), w)); return {k: m[k] if upper(k) else o[k] for k in o}
    return g
def spin(f, w):   # w: hueso -> giro (n,4) o (4,)
    def g(ts):
        o = f(ts)
        for k in list(o):
            q = w(k, ts)
            if q is not None and k[:2] not in ('w_', 'q_', 'p_'): o[k] = qrot(np.broadcast_to(q, (len(ts), 4)), o[k]) if k in ('pel',) else qmul(np.broadcast_to(q, (len(ts), 4)), o[k])
        return o
    return g
def tilt(f, a, hip=13., leg=19., chest=6.):
    """se inclina hacia donde vuela y las piernas quedan atras"""
    r = np.radians(a); lat = [np.cos(r), 0, -np.sin(r)]
    def w(k, ts): d = hip if k == 'pelvis' else leg if k.startswith(LEG) else chest*1.3 if k == 'spine_0' else 0 if k in ('pel', 'head', 'neck_0') else chest; return ax(lat, d)
    return spin(f, w)
def heading(f, a):   # cadera y piernas miran hacia el avance; el torso sigue de frente
    return spin(f, lambda k, ts: ax([0, 1, 0], a*(1. if k.startswith(LEG) or k == 'pel' else {'spine_0': .66, 'spine_1': .33}.get(k, 0.))))
def fold(f, py, thigh=(62, 48), shin=(-34, -52)):
    """agachado: flota bajo con las piernas recogidas. py = altura de la cadera"""
    def w(k, ts):
        j = 0 if k.endswith('_L') else 1; return ax([1, 0, 0], -thigh[j]) if k.startswith('leg_upper') else ax([1, 0, 0], -thigh[j]-shin[j]+(62 if j == 0 else 74)) if k.startswith(('leg_lower', 'ankle', 'ball')) else None
    g = spin(f, w)
    def h(ts): o = g(ts); o['pel'] = o['pel']-[0, HOV, 0]+[0, py-PG, 0]; return o
    return h
def height(f, y, mixy=1.):   # y(u) = altura de la cadera sobre el piso
    def g(ts): o = f(ts); yy = np.interp(ts/ts[-1], *y); o['pel'] = np.stack([o['pel'][:, 0], yy-PG+(o['pel'][:, 1]-HOV)*mixy, o['pel'][:, 2]], 1); return o
    return g
def chain(*parts):   # (cuerpo, u0, u1, cruce)
    def g(ts):
        u = ts/ts[-1]; o = None
        for f, u0, u1, x in parts:
            p = f(np.linspace(0, 1, len(ts))) if u1 <= u0 else {k: v for k, v in f(np.concatenate([np.clip((u-u0)/(u1-u0), 0, 1), [1.]])).items()}; p = {k: v[:len(ts)] for k, v in p.items()}
            o = p if o is None else mix(o, p, ease((u-u0)/x))
        return o
    return g
def turn(f, clip, y0=25.):   # sigue el giro de cadera del clip del juego
    c = Glb(clip)
    def g(ts):
        P, Q = c.fk(*c.sample(None, ts*(c.dur()/ts[-1]))); q = qmul(Q[:, c.idx['pelvis']], qinv(GB['pelvis'][1])); v = qrot(q, np.repeat([[0, 0, 1.]], len(ts), 0)); y = np.degrees(np.unwrap(np.arctan2(v[:, 0], v[:, 2])))-y0; o = f(ts); r = ax([0, 1, 0], y)
        return {k: v if k[:2] in ('w_', 'q_', 'p_') else qrot(r, v) if k == 'pel' else qmul(r, v) for k, v in o.items()}
    return g
def c_(k): return A+k
idle = loop(IDLE); soar = loop(SOAR); J = {}   # clip: (cuerpo, opciones)
CR = .86   # altura de cadera agachado (Sinclair: .87)
for k in ('weapon_stand_idle', 'item_stand_idle'): J['ag2/'+k] = (idle, dict(dur=IDS))
J['ag2/ui_pose'] = (loop(c_('loadout')), dict(dur=src.dur(c_('loadout'))))
for k in ('weapon_crouch_idle', 'item_crouch_idle'): J['ag2/'+k] = (fold(idle, CR), dict(dur=IDS))
for x, a in D8.items():
    fwd = calm(heading(loop(RUN), a), .4) if a is not None and abs(a) < 60 else None; b = fwd or calm(tilt(soar, a) if a is not None else soar, .5)
    for k in ('weapon_run_', 'item_run_'): J[f'ag2/{k}{x}'] = (b, dict(rep=REP))
    if a is not None: J[f'ag2/weapon_crouch_run_{x}'] = (fold(calm(tilt(soar, a, 9, 9, 5), .5), CR), {})   # estos clips avanzan: se respeta su duracion
for s in ('left', 'right'):
    J[f'ag2/turn_{s}'] = (turn(loop(IDLE, 0), G+f'turn_{s}.glb'), {}); J[f'ag2/turn_{s}_crouch'] = (turn(fold(loop(IDLE, 0), CR), G+f'turn_{s}_crouch.glb'), {})
FB, CH, ST, AT, AB, AC = map(c_, ('cast_fadebolt', 'channel', 'stun', 'attack', 'attack_b', 'attack_c'))
prone = height(loop(HASTE, 1, src.dur(HASTE)/4), ([0, 1], [.62, .62]), .5); PD = src.dur(HASTE)/4
J.update({'ag2/shoot_idle': (seg(FB, .25, 1.0, 1), {}), 'ag2/shoot_alt_idle': (seg(FB, .25, 1.0, 1), {}),
  'ag2/generic_cast_start': (seg(c_('cast_spell_steal'), 0, .5), {}), 'ag2/generic_cast_end': (seg(c_('cast_spell_steal'), .5, 1.27, 1, None, .6), {}),
  'ag2/generic_cast_channeling_start': (seg(CH, 0, 0, None, 1.), {}), 'ag2/generic_cast_channeling_loop': (loop(CH), dict(dur=1.3)), 'ag2/generic_cast_channeling_end': (seg(CH, 0, 0, 1, None, 0.), {}),
  'ag2/reload_stand_idle': (seg(c_('steal_shadow_shaman_voodoo'), 0, 1.23, 1, .12, .8), {}), 'ag2/item_throw': (seg(c_('steal_lfinger'), 0, 1.3, 1, .22, .7), {}),
  'crouching_stunned': (loop(ST, 2), {}), 'stun_medium_forward': (seg(ST, 0, .667, 1, .2, .6), {}), 'stagger_n': (seg(ST, .3, 1.3, 1, .15, .5), {}), 'ag2/lift_loop': (loop(c_('flail'), 2), dict(dur=1.28)),
  'ag2/in_air_loop': (soar, {}), 'ag2/jump_ground': (height(seg(SOAR, 0, .87, None, .3), ([0, .12, .4, 1], [PG+HOV-.22, PG+HOV+.1, PG+HOV+.3, PG+HOV+.18])), {}),
  'ag2/ground_dash': (chain((seg(c_('forcestaff_start'), 0, .46, None, .6), 0, .32, .01), (seg(c_('forcestaff_end'), 0, .46, 1, None, .6), .55, 1, .14)), {}),
  'ag2/slide_start': (chain((idle, 0, 1, .01), (prone, 0, 1.*1, .3)), {}), 'ag2/slide_loop': (prone, dict(dur=PD)), 'ag2/slide_getup': (lambda ts: mix(prone(ts), still(len(ts)), ease(ts/ts[-1]/.75)), {}),
  'genman_retarget/melee_start': (seg(AT, 0, .35), {}), 'genman_retarget/melee_dash': (seg(AT, .35, .45), {}), 'genman_retarget/melee_hit': (seg(AT, .45, 1.13), {}), 'genman_retarget/melee_quick_1': (seg(AB, .12, 1.13), {}),
  'genman_retarget/melee_in_air_start': (seg(AC, 0, .35), {}), 'genman_retarget/melee_in_air_dash': (seg(AC, .35, .45), {}), 'genman_retarget/melee_in_air_hit': (seg(AC, .45, 1.13), {}),
  'genman_retarget/parry_to_idle': (seg(c_('cast_null_field'), .3, 1.27, 1, None, .6), {}), 'genman_retarget/parry_to_success': (seg(c_('generic_cast_b'), .25, 1.27, 1, None, .6), {})})
MOV = ('dash', 'slide', 'zipline', 'jump', 'in_air', 'wallattach', 'mantle')   # clips de Sinclair con la capa en movimiento
def convert(k):
    g = G+os.path.basename(k)+'.glb'
    if k in J:
        body, kw = J[k]; kw = dict(kw); rep = kw.pop('rep', 0)
        if rep: kw['dur'] = Glb(g).dur()*rep
        return run(g, body, None, **kw)
    return run(g, None, loop(RUN if any(m in k for m in MOV) else IDLE), slide=.45)
def repeat_events(doc, rep, frames):
    """copia cada evento en los ciclos siguientes, sin moverlo de su momento"""
    def many(m): return ''.join(re.sub(r'(m_flStartTime = )([\d.]+)', lambda x: f'{x.group(1)}{round(float(x.group(2))+frames*j, 3)}', m.group(0)) for j in range(rep))
    return re.sub(r'\t{4}\{\r?\n(?:\t{5}.*\r?\n)+?\t{4}\},\r?\n', many, doc)
def job(a):
    k, dec, C = a; vn = f'{dec}/dmx/animation/{k}.vnmclip'; g = G+os.path.basename(k)+'.glb'; doc = open(vn, encoding='utf8').read(); srcf = re.search(r'm_sourceFilename = "%s/([^"]+)"' % REL, doc).group(1)
    c, ts, TN, RN, PN, QN = convert(k); assert np.isfinite(TN).all() and np.isfinite(RN).all(), k
    out = 'dmx/animation/rb/'+k.replace('/', '_')+'.dmx'; write_dmx(f'{dec}/{srcf}', f'{C}/{out}', c, ts, TN, RN); sc = ts[-1]/Glb(g).dur()   # los eventos (pasos) van en cuadros: se corren si cambia la duracion
    rep = J[k][1].get('rep', 0) if k in J else 0
    if rep: doc = repeat_events(doc, rep, Glb(g).dur()*30)
    elif abs(sc-1) > 1e-3: doc = re.sub(r'(m_fl(?:StartTime|Duration) = )([\d.]+)', lambda m: f'{m.group(1)}{round(float(m.group(2))*sc, 3)}', doc)
    open(f'{C}/dmx/animation/{k}.vnmclip', 'w', encoding='utf8').write(doc.replace(f'{REL}/{srcf}', f'{REL}/{out}')); return k
if __name__ == '__main__':
    dec, tool = sys.argv[1:3]; flt = os.environ.get('CLIPS', ''); C = f'{tool}/content/dota_addons/ra_deadlock_build/{REL}'; rc = f'{tool}/game/bin/win64/resourcecompiler.exe'
    allc = [os.path.relpath(f, dec+'/dmx/animation').replace('\\', '/')[:-8] for f in glob.glob(dec+'/dmx/animation/**/*.vnmclip', recursive=True) if 'non_additive' not in f]
    todo = sorted(k for k in allc if 'm_additiveType' not in open(f'{dec}/dmx/animation/{k}.vnmclip', encoding='utf8').read() and re.search(flt, k)); print('sin clip en el juego:', [k for k in J if k not in allc])
    for d in {os.path.dirname(k) for k in todo} | {'rb'}: os.makedirs(f'{C}/dmx/animation/{d}', exist_ok=True)
    shutil.copy(f'{dec}/magician.vnmskel', f'{C}/magician.vnmskel'); os.makedirs(f'{C}/dmx/mesh', exist_ok=True); shutil.copy(f'{dec}/dmx/mesh/magician_skel.dmx', f'{C}/dmx/mesh/magician_skel.dmx')
    with ProcessPoolExecutor(5) as ex: ok = list(ex.map(job, [(k, dec, C) for k in todo]))
    print(len(ok), 'clips convertidos,', sum(k in J for k in ok), 'de la arcana', flush=True)
    def comp(k): r = subprocess.run([rc, '-f', '-i', os.path.normpath(f'{C}/dmx/animation/{k}.vnmclip')], capture_output=True, text=True, errors='replace'); return k, 'OK: 1 compiled' in r.stdout, r.stdout[-500:]
    res = [comp(ok[0])]
    with ThreadPoolExecutor(4) as ex: res += list(ex.map(comp, ok[1:]))
    res = [r if r[1] else comp(r[0]) for r in res]   # de a uno: dos procesos pueden pisarse al leer el esqueleto
    for k, o, l in res:
        if not o: print('FALLO', k, l)
    print(sum(o for _, o, _ in res), 'de', len(todo), 'compilados')
