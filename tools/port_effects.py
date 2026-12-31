"""Lleva efectos de la arcana (Dota 2, desarmados a texto) a Deadlock: tamano, colores, puntos de control y nubes de puntos de la capa.
Los suma a los efectos de Sinclair y compila. port_effects.py <F:/wr-toolchain> <particle_dota.vpk extraido con las texturas>"""
import sys, os, re, glob, struct, subprocess, shutil; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build_particles import tone; from kv3bin import *; from s2res import lz4c
FX = HERE+'/../assets/fx'; AR = 'particles/econ/items/rubick/rubick_arcana/'; OUT = 'particles/rubick_arcana/'; SCALE = .45   # los heroes de Dota miden ~200 unidades; Sinclair ~95
HEAD = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:%s -->\n'; CUBE = 'models/rubick_arcana/cube.vmdl'
# ---- KV3 de texto
TOK = re.compile(r'\s+|//[^\n]*|<!--.*?-->|(resource:"[^"]*"|"(?:[^"\\]|\\.)*"|[\[\]{}=,]|[^\s\[\]{}=,]+)', re.S)
def parse(t):
    T = [m.group(1) for m in TOK.finditer(t) if m.group(1)]; i = 0
    def val():
        nonlocal i; c = T[i]; i += 1
        if c == '{':
            d = {}
            while T[i] != '}':
                k = T[i]; assert T[i+1] == '=', T[i:i+4]; i += 2; d[k] = val()
                if T[i] == ',': i += 1
            i += 1; return d
        if c == '[':
            l = []
            while T[i] != ']':
                l.append(val())
                if T[i] == ',': i += 1
            i += 1; return l
        return c
    return val()
def text(v, n=0):
    p = '\t'*n
    if isinstance(v, dict): return '{\n'+''.join(f'{p}\t{k} = {text(b, n+1)}\n' for k, b in v.items())+p+'}'
    if isinstance(v, list): return '[ '+', '.join(v)+' ]' if all(isinstance(x, str) for x in v) else '[\n'+''.join(f'{p}\t{text(b, n+1)},\n' for b in v)+p+']'
    return v
def walk(v, f, key=''):
    if isinstance(v, dict):
        for k in list(v):
            v[k] = f(k, v[k], v); walk(v[k], f, k)
    elif isinstance(v, list): [walk(x, f, key) for x in v]
num = lambda s: isinstance(s, str) and re.fullmatch(r'-?\d+(\.\d+)?(e-?\d+)?', s) is not None
def mul(v, k): return [mul(x, k) for x in v] if isinstance(v, list) else {a: mul(b, k) if a in ('m_flLiteralValue', 'm_flRandomMin', 'm_flRandomMax', 'm_flOutput0', 'm_flOutput1', 'm_vLiteralValue') else b for a, b in v.items()} if isinstance(v, dict) else f'{float(v)*k:.6g}' if num(v) else v
LEN = re.compile(r'm_flConstantRadius$|m_fRadius(Min|Max)$|m_flRadius(Min|Max)$|m_vecOutput(Min|Max)$|m_LocalCoordinateSystemSpeed(Min|Max)$|m_fSpeed(Min|Max)$|m_Gravity$|m_(Max|Min)Force$|m_Offset(Min|Max)$|m_flRange$|m_flMaxLength$|m_flMinLength$|m_flTextureVWorldSize$|m_vecVelocity\w*|m_fForceAmount$|m_flForceScale$|m_CP1Pos$')
DROP = {'"C_OP_HSVShiftToCP"', '"C_OP_DistanceToCP"', '"C_INIT_RemapCPtoVector"', '"C_OP_RemapCPOrientationToYaw"'}   # tenido por el hechizo robado: Deadlock no lo tiene
def recolor(k, v, o):
    if 'olor' in k and isinstance(v, list) and len(v) in (3, 4) and all(num(x) and '.' not in x for x in v): return [str(c) for c in tone(*map(int, v[:3]))]+v[3:]
    return v
def port(name, cp, scale, tag, done):
    """texto de un efecto de Dota y sus hijos; cp: punto de control de Dota -> de Sinclair"""
    key = name+tag
    if key in done: return OUT+key+'.vpcf'
    done[key] = None; r = parse(open(f'{FX}/dota/{AR}{name}.vpcf', encoding='utf8').read()); r.pop('m_controlPointConfigurations', None); r['m_nBehaviorVersion'] = r.get('m_nBehaviorVersion', '12')
    def f(k, v, o):
        if isinstance(v, list): v = [x for x in v if not (isinstance(x, dict) and x.get('_class') in DROP)]
        if k == 'm_ChildRef': return 'resource:"%s"' % port(os.path.basename(v.split('"')[1])[:-5], cp, scale, tag, done)
        if re.search(r'ControlPoint|CP', k) and num(v) and int(float(v)) in cp and 'Snapshot' not in k: return str(cp[int(float(v))])
        if LEN.match(k): return mul(v, scale)
        if k == 'm_InputValue' and o.get('_class') == '"C_INIT_InitFloat"' and o.get('m_nOutputField', '3') == '3': return mul(v, scale)
        if k in ('m_RateMin', 'm_RateMax') and o.get('_class') == '"C_OP_OscillateVector"': return mul(v, scale)
        if k == 'm_hSnapshot' or (isinstance(v, str) and v.endswith('.vsnap"')): return 'resource:"%s"' % ('particles/rubick_arcana/'+os.path.basename(v.split('"')[1]))
        if isinstance(v, str) and v.startswith('resource:') and v.endswith('.vmdl"'): return f'resource:"{CUBE}"'
        return recolor(k, v, o)
    # permanentes: nada puede nacer en el punto de enganche (los pies). Cubos y cuadrados de la estela salen de la tela, como el resto
    if name in SKIN:
        cpn, old = SKIN[name]; I_ = r['m_Initializers']; i = [x['_class'].strip('"') for x in I_].index(old); I_[i] = {'_class': '"C_INIT_InitSkinnedPositionFromCPSnapshot"', 'm_nSnapshotControlPointNumber': cpn, 'm_bRandom': 'true'}
        if any('PositionLock' in x['_class'] for x in r['m_Operators']): r['m_Operators'] = [x for x in r['m_Operators'] if 'PositionLock' not in x['_class']]; I_.append({'_class': '"C_INIT_InheritVelocity"', 'm_flVelocityScale': '0.6'})
    for o in r.get('m_Operators', []):   # radios dentro de operadores generales
        q = {'"C_OP_ClampScalar"': ('m_nFieldOutput', '3', ('m_flOutputMin', 'm_flOutputMax')), '"C_OP_OscillateScalar"': ('m_nField', '7', ('m_RateMin', 'm_RateMax'))}.get(o.get('_class'))
        if q and o.get(q[0], q[1]) == '3': o.update({k: mul(o[k], scale) for k in q[2] if k in o})
    if 'm_PreEmissionOperators' in r: r['m_PreEmissionOperators'] = [x for x in r['m_PreEmissionOperators'] if x.get('_class') not in DROP]
    walk(r, f)
    def g(k, v, o): return v
    def clean(v):
        if isinstance(v, dict): v.pop('m_nHSVShiftControlPoint', None); [clean(x) for x in v.values()]
        elif isinstance(v, list): [clean(x) for x in v]
    clean(r); done[key] = HEAD % 'vpcf45:version{73c3d623-a141-4df2-b548-41dd786e6300}'+text(r); return OUT+key+'.vpcf'
# efecto de Sinclair: [(efecto de la arcana, puntos de control, escala)]
M = 'particles/abilities/magician/magician_'
ADD = {M+'bolt': [('rbck_arc_skeletonking_hellfireblast_trail_cubes', {3: 0}, .5)],
  M+'bolt_explosion': [('rbck_arc_skeletonking_hellfireblast_explosion', {1: 0, 3: 0, 9: 0}, .55), ('rubick_arcana_hex_poof_cubes', {}, .6)],
  M+'bolt_redirect': [('rubick_arcana_hex_poof_cubes', {}, .45)],
  M+'hex_aoe': [('rubick_arcana_hex_poof', {}, .8), ('rubick_arcana_hex_poof_end_ring_a', {}, .8)],
  M+'escape': [('rubick_arcana_hex_poof', {}, .5), ('rbck_arcana_void_spirit_dissimilate_exit', {}, .45)],
  M+'cloneturret_deploy': [('rubick_arcana_hex_poof', {}, .5)],
  M+'ultimate_tether': [('rubick_arc_spell_steal_default_cubes', {}, .5), ('rubick_arc_spell_steal_default_cubes_b', {}, .5), ('rubick_arc_spell_steal_default_squares', {}, .5)],
  M+'ultimate_copied_active': [('rbck_arc_skywrath_mage_mystic_flare_ambient_cubes', {3: 0}, .4)]}
AMB = 'rubick_arc_ambient_default'
SKIN = {'rubick_arc_ambient_cubes': ('6', 'C_INIT_CreateFromParentParticles'), 'rubick_arc_ambient_default_trail_squares': ('8', 'C_INIT_CreateWithinSphere')}   # efecto: (nube de puntos, como nacia en Dota)
# ---- nubes de puntos pegadas a la capa
def unblock(b):   # compresion por bloques de Valve
    h, = struct.unpack_from('<I', b); n = h & 0x7fffffff
    if h >> 31: return bytes(b[4:4+n])
    o = bytearray(); i = 4
    while len(o) < n:
        m, = struct.unpack_from('<H', b, i); i += 2
        for k in range(16):
            if len(o) >= n: break
            if m >> k & 1:
                v, = struct.unpack_from('<H', b, i); i += 2; d = (v >> 4)+1
                for _ in range((v & 15)+3): o.append(o[-d])
            else: o.append(b[i]); i += 1
    assert len(o) == n; return bytes(o)
def kv4(root, tmpl):
    """arma un KV3 binario v4 con objetos, listas, textos y enteros, usando la cabecera de otro archivo"""
    S_, I4, T_ = [], [], []; no = na = 0
    def s(x):
        if x not in S_: S_.append(x)
        return S_.index(x)
    def v(x):
        nonlocal no, na
        if isinstance(x, dict):
            T_.append(9); I4.append(len(x)); no += 1
            for k, y in x.items(): I4.append(s(k)); v(y)
        elif isinstance(x, list): T_.append(8); I4.append(len(x)); na += 1; [v(y) for y in x]
        elif isinstance(x, str): T_.append(6); I4.append(-1 if not x else s(x))
        else: T_.append(11); I4.append(x)
    v(root); tail = b''.join(x.encode()+b'\0' for x in S_)+bytes(T_); body = struct.pack(f'<{len(I4)+1}i', len(S_), *I4); body += b'\0'*(-len(body) % 8)   # sin este relleno el juego rechaza el archivo ("Bad KV3 data")
    buf = body+tail+b'\x00\xdd\xee\xff'; c = lz4c(buf); h = bytearray(tmpl[:72]); struct.pack_into('<4I2H4I', h, 28, 0, len(I4)+1, 0, len(tail), no, na, len(buf), len(c), 0, 0); struct.pack_into('<I', h, 64, 0); return bytes(h)+c+tmpl[72+struct.unpack_from('<I', tmpl, 52)[0]:]
def blocks(x):
    bo, bc = struct.unpack_from('<II', x, 8)
    for i in range(bc): p = 8+bo+12*i; o, s = struct.unpack_from('<II', x, p+4); yield x[p:p+4], x[p+4+o:p+4+o+s]
if __name__ == '__main__':
    done = {}; port(AMB, {}, SCALE*.85*.82, '', done); par = {}   # CAPE_S y SIZE de rubick_map.py
    for f, L in ADD.items():
        r = parse(open(f'{FX}/sinclair/{f}.vpcf', encoding='utf8').read()); walk(r, recolor); hd = re.match(r'<!--.*?format:(\S+) -->', open(f'{FX}/sinclair/{f}.vpcf', encoding='utf8').read()).group(1)
        for n, cp, sc in L: r.setdefault('m_Children', []).append({'m_ChildRef': 'resource:"%s"' % port(n, cp, sc, '_'+f.split('magician_')[-1], done)})
        par[f+'.vpcf'] = HEAD % hd+text(r)
    par.update({OUT+k+'.vpcf': v for k, v in done.items()}); tool = sys.argv[1]; C = tool+'/content/dota_addons/ra_deadlock_build/'
    ref = {x for v in par.values() for x in re.findall(r'resource:"([^"]+)"', v)}; dl = {l.split()[0].lower() for l in open(HERE+'/../assets/trabajo/dl.txt', errors='replace') if l.strip()}
    print(len(done), 'efectos de la arcana,', len(ADD), 'de Sinclair ampliados; a traer:', sorted(x for x in ref if x not in par and x.lower()+'_c' not in dl))
    for f, v in par.items(): os.makedirs(os.path.dirname(C+f), exist_ok=True); open(C+f, 'w', encoding='utf8').write(v)
    rc = tool+'/game/bin/win64/resourcecompiler.exe'
    def comp(f): r = subprocess.run([rc, '-f', '-i', os.path.normpath(C+f)], capture_output=True, text=True, errors='replace').stdout; return f, 'OK: 1 compiled' in r, [l[:200] for l in r.split('\n') if re.search('error|unknown|warn', l, re.I)][:3]
    with ThreadPoolExecutor(5) as ex: R = list(ex.map(comp, par))
    print(sum(o for _, o, _ in R), 'de', len(R), 'compilados'); [print(f, o, l) for f, o, l in R if not o or l][:12]
