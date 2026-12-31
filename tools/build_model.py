"""Escribe las mallas de la arcana de Rubick y magician.vmdl (huesos nuevos con fisica, baston, niveles de detalle) y compila.
build_model.py <refit.npz> <F:/wr-toolchain>"""
import sys, os, re, subprocess, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rubick_map import *; from staff import TIP, local; import datamodel as dm
npz, tool = sys.argv[1:3]; IN = 39.3701; z = np.load(npz); src = HERE+'/../assets/model'; REL = 'models/heroes_staging/magician_v2'; AD = tool+'/content/dota_addons/ra_deadlock_build/'+REL; names = z['names'].tolist()
G = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]); pos = lambda p: np.asarray(p)@G.T*IN
EX = {n: pos(p) for n, p in NEW.items()}; CH = {p: c for c, p in PAR.items() if p in EX}; os.makedirs(AD, exist_ok=True); local_ = {}
def build(out, parts, tag):
    d = dm.load(src+'/magician_magician_wand1.dmx'); mo = d.root['model']; W = {}; node = {}
    def walk(j, p, q):
        t = j['transform']
        if j.name == 'muzzle_fx': t['position'] = dm.Vector3([0, TIP*IN, 0]); 
        wp = p+qrot(q, np.array(list(t['position']))); wq = qmul(q, np.array(list(t['orientation']))); W[j.name] = (wp, wq); node[j.name] = j
        for k in j['children']:
            if k.type == 'DmeJoint': walk(k, wp, wq)
    for j in mo['children']:
        if j.type == 'DmeJoint': walk(j, np.zeros(3), np.array([0, 0, 0, 1.]))
    for t in mo['baseStates'][0]['transforms']:
        if t.name == 'muzzle_fx': t['position'] = dm.Vector3([0, TIP*IN, 0])
    for n in sorted(EX):
        p = PAR[n]; dr = EX[CH[n]]-EX[n] if n in CH else pos(TIPS[n])-EX[n] if n in TIPS else (EX[n]-EX[p] if p in EX else np.array([-3., 0, 9.]) if n == 'pony_0' else np.array([0, 0, -9.])); f = dr/np.linalg.norm(dr); s_ = np.cross([0, 1., 0], f); s_ /= np.linalg.norm(s_); wq = norm(m2q(np.stack([f, s_, np.cross(f, s_)], 1)))
        W[n] = (EX[n], wq); iq = qinv(W[p][1]); lp = qrot(iq, EX[n]-W[p][0]); lq = norm(qmul(iq, wq)); local_[n] = (lp, lq); j = d.add_element(n, 'DmeJoint'); tr = d.add_element(n, 'DmeTransform')
        for t in (tr, d.add_element(n, 'DmeTransform')): t['position'] = dm.Vector3(lp.tolist()); t['orientation'] = dm.Quaternion(lq.tolist()); bs = t
        j['transform'] = tr; j['shape'] = None; j['visible'] = True; j['children'] = dm.make_array([], dm.Element); node[p]['children'].append(j); node[n] = j; mo['jointList'].append(j); mo['baseStates'][0]['transforms'].append(bs)
    ji = {j.name: i for i, j in enumerate(mo['jointList'])}; A = [[] for _ in range(6)]; off = 0; FS = []
    for k in parts:
        kk = k+tag; p, n, t, u, jj, w, f = (z[kk+x] for x in ('_P', '_N', '_T', '_U', '_J', '_W', '_F')); t = t.copy()
        if k == 'stff':   # el baston se dibuja en el marco del arma, cuyo reposo esta en el origen
            from staff import SF; bq = qmul(m2q(G), np.array([0, 0, 0, 1.])); w0 = W['weapon_hand_R']; toW = lambda v: qrot(w0[1], v)
            p = toW(local(p)*IN)+w0[0]; n = toW(n@SF); t[:, :3] = toW(t[:, :3]@SF); idx = np.full((len(p), 4), ji['weapon_hand_R']); w = np.tile([1., 0, 0, 0], (len(p), 1))
        else: p = pos(p); n = n@G.T; t[:, :3] = t[:, :3]@G.T; idx = np.vectorize(lambda i: ji[names[i]])(jj)
        for a, v in zip(A, (p, n, t, u, idx, w)): a.append(v)
        FS.append((k, f+off)); off += len(p)
    p, n, t, u, idx, w = map(np.vstack, A); idx = np.where(w > 1e-4, idx, 0); w = np.where(w > 1e-4, w, 0); w /= w.sum(1, keepdims=True); sh = next(c for c in mo['children'] if c.type == 'DmeDag')['shape']; vd = sh['currentState']; seq = list(range(off)); vd['jointCount'] = 4
    for q, a, c in (('position$0', p, dm.Vector3), ('normal$0', n, dm.Vector3), ('tangent$0', t, dm.Vector4), ('texcoord$0', u, dm.Vector2)): vd[q] = dm.make_array([c(x) for x in a.tolist()], c); vd[q+'Indices'] = dm.make_array(seq, int)
    vd['blendindices$0'] = dm.make_array(idx.ravel().tolist(), int); vd['blendweights$0'] = dm.make_array(w.ravel().tolist(), float); fs0 = sh['faceSets'][0]; L = []
    for i, (k, f) in enumerate(FS):
        if i == 0: fs = fs0
        else: fs = d.add_element(k, 'DmeFaceSet'); mt = d.add_element(k, 'DmeMaterial'); fs['material'] = mt
        vm = REL+'/materials/rb_'+k; vm += '_'*(52-len(vm)); fs['material']['mtlName'] = vm+'.vmat'; fs['faces'] = dm.make_array(np.hstack([f, np.full((len(f), 1), -1)]).ravel().tolist(), int); L.append(fs)
    sh['faceSets'] = dm.make_array(L, dm.Element); d.write(AD+'/'+out, 'binary', 9); print(out, len(p), 'vertices', sum(len(f) for _, f in FS), 'triangulos'); return W
for x in os.listdir(src):
    if x.endswith('.dmx') and not os.path.exists(AD+'/'+x): shutil.copy(src+'/'+x, AD+'/'+x)
for f, tag in (('magician_magician_body.dmx', ''), ('magician_magician_body_lod12.dmx', ''), ('magician_magician_body_lod24.dmx', '_lo'), ('magician_magician_body_lod36.dmx', '_lo')): build(f, ('base', 'back', 'head', 'shld'), tag)
for f, tag in (('magician_magician_wand1.dmx', ''), ('magician_magician_wand_lod13.dmx', ''), ('magician_magician_wand_lod25.dmx', '_lo'), ('magician_magician_wand_lod37.dmx', '_lo')): W = build(f, ('stff',), tag)
def ang(q): m = mat(q); return np.degrees([np.arcsin(np.clip(-m[2, 0], -1, 1)), np.arctan2(m[1, 0], m[0, 0]), np.arctan2(m[2, 1], m[2, 2])])
def bone(n): lp, lq = local_[n]; a = ang(lq); kids = [bone(c) for c in sorted(PAR) if PAR[c] == n]; return '{ _class = "Bone" name = "%s" origin = [ %f, %f, %f ] angles = [ %f, %f, %f ] do_not_discard = true %s },' % (n, *lp, *a, 'children = [ '+' '.join(kids)+' ]' if kids else '')
v = open(src+'/magician.vmdl', encoding='utf8').read()
def cut(v, marker):   # quita el bloque { ... } que contiene al marcador
    i = v.index(marker); a = v.rindex('{', 0, i); n = 0; k = a
    while True:
        n += (v[k] == '{')-(v[k] == '}'); k += 1
        if n == 0: break
    return v[:a]+v[k:].lstrip(',') if v[k] == ',' else v[:a]+v[k:]
v = cut(v, '_class = "ClothProxyMeshList"')
k = v.rindex('_class = "Folder"', 0, v.index('_class = "ClothNode"')); mk = '_class = "FOLDER_TELA"'; v = v[:k]+mk+v[k+len('_class = "Folder"'):]; v = cut(v, mk)
i0 = v.index('_class = "Skeleton"'); i = v.index('name = "muzzle_fx"', i0); j = v.index('origin = [', i); e = v.index(']', j); v = v[:j]+f'origin = [ 0.0, {TIP*IN:.4f}, 0.0 '+v[e:]
for p in sorted({q for q in PAR.values() if q not in PAR}):
    i0 = v.index('_class = "Skeleton"'); i = v.index('name = "%s"' % p, i0); i = v.index('[', v.index('children', i))+1; v = v[:i]+'\n'+'\n'.join(bone(n) for n in sorted(PAR) if PAR[n] == p)+v[i:]
# tela: masa, rigidez y freno en cada eje, y limites en grados. La capa y las cintas flotan; faldon, cuello y mangas acompanan
JIG = {'pony': (110, 120, 7, 120, 7, 30, 26, 26), 'tab': (140, 90, 7, 90, 7, 30, 24, 28), 'cape': (130, 62, 5.5, 62, 5.5, 26, 22, 24), 'scarf': (90, 48, 4.5, 48, 4.5, 36, 30, 32), 'sleeve': (110, 95, 7, 95, 7, 18, 15, 16), 'skirt': (140, 115, 8, 115, 8, 17, 14, 15), 'collar': (80, 210, 10, 210, 10, 8, 7, 7)}
def jig(n):
    L = np.linalg.norm(EX[CH[n]]-EX[n]) if n in CH else np.linalg.norm(pos(TIPS[n])-EX[n]) if n in TIPS else 9.
    m, ys, yd, ps, pd, al, y, p = next(v for k, v in JIG.items() if n.startswith(k))
    return f'{{ _class = "JiggleBone" name = "jiggle_{n}" jiggle_root_bone = "{n}" jiggle_type = 1 has_yaw_constraint = true has_pitch_constraint = true has_angle_constraint = true has_base_spring = false allow_flex_length = false\n length = {L:.2f} tip_mass = {m} yaw_stiffness = {ys} yaw_damping = {yd} pitch_stiffness = {ps} pitch_damping = {pd} angle_limit = {al} min_yaw = -{y} max_yaw = {y} min_pitch = -{p} max_pitch = {p} yaw_friction = 0.0 pitch_friction = 0.0 }},'
i = v.index('_class = "PhysicsShapeList"'); i = v.rindex('{', 0, i); v = v[:i]+'{ _class = "JiggleBoneList" children = [\n'+'\n'.join(jig(n) for n in sorted(EX))+'\n] },\n'+v[i:]
if os.path.exists(HERE+'/../assets/ambient.txt'):   # efectos permanentes: ruta|punto de enganche
    gd = ''.join('{ _class = "GenericGameData" name = "" game_class = "particle" game_keys = { name = resource:"%s" attachment_point = "%s" attachment_type = "%s" attachment_offset = null } },\n' % tuple(l.split('|')) for l in open(HERE+'/../assets/ambient.txt').read().split() if l)
    i = v.index('_class = "GameDataList"'); i = v.index('[', v.index('children', i))+1; v = v[:i]+'\n'+gd+v[i:]
# tamano parejo: malla, huesos, enganches y cajas de golpe juntos; las animaciones llevan el mismo factor (retarget.py)
i = v.index('_class = "BoneMarkupList"'); i = v.rindex('{', 0, i); v = v[:i]+'{ _class = "ModelModifierList" children = [ { _class = "ModelModifier_ScaleAndMirror" scale = %.4f mirror_x = false mirror_y = false mirror_z = false flip_bone_forward = false swap_left_and_right_bones = false } ] },\n' % SIZE+v[i:]
open(AD+'/magician.vmdl', 'w', encoding='utf8').write(v)
r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', (AD+'/magician.vmdl').replace('/', '\\')], capture_output=True, text=True, errors='replace', timeout=110).stdout
print('\n'.join(l for l in r.splitlines() if re.search('compiled,|ERROR|rror:|iggle|loth|nknown', l))[:2500])
