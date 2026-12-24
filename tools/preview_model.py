"""Arma un glb con la malla ajustada, los huesos nuevos y las texturas, para mirarlo sin abrir el juego. preview_model.py <salida.glb> [_lo o -] [clip...]"""
import sys, os, json, struct; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rubick_map import *; import staff
def main(out, tag='', *clips):
    tag = tag.replace('-', '')
    z = np.load(HERE+'/../assets/refit.npz'); names = z['names'].tolist(); g = sinc; keep = ['root_motion']; N = []; ix = {}
    def add(n, p, wp, wq, par): lp = qrot(qinv(par[1]), wp-par[0]); lq = norm(qmul(qinv(par[1]), wq)); N.append({'name': n, 'translation': lp.tolist(), 'rotation': lq.tolist(), 'children': []}); ix[n] = len(N)-1; W[n] = (wp, wq); (N[ix[p]]['children'].append(ix[n]) if p else None)
    W = {}; P, Q = g.fk(g.T[None], g.R[None]); B = {}
    for i in g.order:
        n = g.names[i]
        if n is None or n.startswith('$') or n.startswith('magician'): continue
        p = g.names[g.par[i]] if i in g.par else None; p = p if p in ix else None; w = GB.get(n, (P[0, i], Q[0, i])); add(n, p, w[0], w[1], W[p] if p else (np.zeros(3), np.array([0, 0, 0, 1.])))
    todo = dict(PAR)
    while todo:
        for n, p in list(todo.items()):
            if p in ix: add(n, p, NEW[n], np.array([0, 0, 0, 1.]), W[p]); todo.pop(n)
    J = [i for i in range(len(N))]; b = bytearray(); bv = []; ac = []; ms = []; mats = []; tex = []; im = []
    def buf(d):
        while len(b) % 4: b.append(0)
        bv.append({'buffer': 0, 'byteOffset': len(b), 'byteLength': len(d)}); b.extend(d); return len(bv)-1
    def acc(v, ty, ct=5126):
        v = np.ascontiguousarray(v); a = {'bufferView': buf(v.tobytes()), 'componentType': ct, 'count': len(v), 'type': ty}
        if ty == 'VEC3': a.update(min=v.min(0).tolist(), max=v.max(0).tolist())
        ac.append(a); return len(ac)-1
    M = np.zeros((len(N), 4, 4), np.float32)
    for n, i in ix.items(): m = np.eye(4); m[:3, :3] = mat(W[n][1]); m[:3, 3] = W[n][0]; M[i] = np.linalg.inv(m).T
    ibm = acc(M.reshape(-1, 16), 'MAT4')
    def img(f): im.append({'bufferView': buf(open(f, 'rb').read()), 'mimeType': 'image/png'}); tex.append({'source': len(im)-1}); return len(tex)-1
    for k in ('base', 'back', 'head', 'shld', 'stff'):
        kk = k+tag; p, n, u, jj, w, f = (z[kk+x] for x in ('_P', '_N', '_U', '_J', '_W', '_F')); jm = np.array([ix.get(x, 0) for x in names])
        if k == 'stff': o = W['weapon_hand_R']; p = qrot(o[1], staff.local(p))+o[0]; n = qrot(o[1], n@staff.SF); jn = np.full((len(p), 4), ix['weapon_hand_R']); w = np.tile([1., 0, 0, 0], (len(p), 1))
        else: jn = np.where(w > 1e-4, jm[jj], 0); w = np.where(w > 1e-4, w, 0); w = w/w.sum(1, keepdims=True)
        T = HERE+'/../assets/tex/'+k; mats.append({'name': k, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': img(T+'_c.png')}, 'metallicFactor': .15, 'roughnessFactor': .7}, 'emissiveTexture': {'index': img(T+'_e.png')}, 'emissiveFactor': [.1, .8, .2]})
        ms.append({'attributes': {'POSITION': acc(p.astype(np.float32), 'VEC3'), 'NORMAL': acc((n/np.linalg.norm(n, axis=1, keepdims=True)).astype(np.float32), 'VEC3'), 'TEXCOORD_0': acc(u.astype(np.float32)*[1, 1], 'VEC2') if False else acc(u.astype(np.float32), 'VEC2'), 'JOINTS_0': acc(jn.astype(np.uint16), 'VEC4', 5123), 'WEIGHTS_0': acc(w.astype(np.float32), 'VEC4')}, 'indices': acc(f.astype(np.uint32).ravel(), 'SCALAR', 5125), 'material': len(mats)-1})
    for x in N:
        if not x['children']: del x['children']
    roots = [i for i in range(len(N)) if not any(i in x.get('children', []) for x in N)]; N.append({'name': 'malla', 'mesh': 0, 'skin': 0})
    g_ = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': roots+[len(N)-1]}], 'nodes': N, 'meshes': [{'primitives': ms}], 'skins': [{'joints': J, 'inverseBindMatrices': ibm}], 'materials': mats, 'textures': tex, 'images': im, 'accessors': ac, 'bufferViews': bv, 'buffers': [{'byteLength': len(b)}]}
    if clips:
        from build_clips import convert; g_['animations'] = []
        for k in clips:
            c, ts, TN, RN, PN, QN = convert(k); a = {'name': os.path.basename(k), 'channels': [], 'samplers': []}; tt = acc(ts.astype(np.float32), 'SCALAR'); ac[tt].update(min=[float(ts[0])], max=[float(ts[-1])])
            for n, i in c.idx.items():
                if n not in ix: continue
                tv, rv = (PN[:, i]*[0, 1, 0], QN[:, i]) if n == 'root_motion' else (TN[:, i], RN[:, i])   # la raiz va en el mundo, sin avance
                for v, ty, path in ((tv, 'VEC3', 'translation'), (rv, 'VEC4', 'rotation')): a['samplers'].append({'input': tt, 'output': acc(v.astype(np.float32), ty), 'interpolation': 'LINEAR'}); a['channels'].append({'sampler': len(a['samplers'])-1, 'target': {'node': ix[n], 'path': path}})
            g_['animations'].append(a)
    while len(b) % 4: b.append(0)
    g_['buffers'][0]['byteLength'] = len(b); j = json.dumps(g_).encode(); j += b' '*(-len(j) % 4); open(out, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(b))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(b), 0x4E4942)+bytes(b)); print(out, len(b)//1048576, 'MB', len(N), 'nodos')
if __name__ == '__main__': main(*sys.argv[1:])
