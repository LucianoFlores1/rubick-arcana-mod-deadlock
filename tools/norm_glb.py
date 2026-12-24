"""Pasa un glb nuevo de Source 2 Viewer (pulgadas, Z arriba, matriz en la raiz) al formato que usan las herramientas (metros, Y arriba).
norm_glb.py <entrada.glb> <salida.glb> [expresion de clips a conservar]"""
import sys, os, json, struct, re, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rig import *
C = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]]); U = .0254; CQ = m2q(C); CT = {5121: 1, 5123: 2, 5125: 4, 5126: 4}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def main(a, b, keep='.'):
    g = Glb(a); J = g.g; root = next(i for i in g.order if i not in g.par and 'matrix' in J['nodes'][i]); out = bytearray(); acc = []; bv = []; memo = {}
    def raw(i): x = J['accessors'][i]; v = J['bufferViews'][x['bufferView']]; n = CT[x['componentType']]*NC[x['type']]; st = v.get('byteStride', n); o = v.get('byteOffset', 0)+x.get('byteOffset', 0); d = np.frombuffer(g.B, np.uint8, st*(x['count']-1)+n, o); return np.lib.stride_tricks.as_strided(d, (x['count'], n), (st, 1)).copy()
    def put(i, how=''):
        if (i, how) in memo: return memo[i, how]
        x = {k: v for k, v in J['accessors'][i].items() if k in ('componentType', 'count', 'type', 'min', 'max', 'normalized')}; d = raw(i)
        if how:
            f = d.reshape(-1).view(np.float32).reshape(x['count'], -1).astype(float)
            if how == 'pos': f = f@C.T*U
            elif how == 'dir': f[:, :3] = f[:, :3]@C.T
            elif how == 'len': f = f*U
            elif how == 'ibm':
                M = np.linalg.inv(f.reshape(-1, 4, 4).transpose(0, 2, 1)); M[:, :3, 3] = M[:, :3, 3]@C.T*U; M[:, :3, :3] = C@M[:, :3, :3]; f = np.linalg.inv(M).transpose(0, 2, 1).reshape(-1, 16)
            f = f.astype(np.float32); d = f
            if 'min' in x: x['min'], x['max'] = f.min(0).tolist(), f.max(0).tolist()
        while len(out) % 4: out.append(0)
        bv.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': d.nbytes}); out.extend(d.tobytes()); x['bufferView'] = len(bv)-1; acc.append(x); memo[i, how] = len(acc)-1; return len(acc)-1
    for m in J['meshes']:
        for p in m['primitives']:
            p['attributes'] = {k: put(v, {'POSITION': 'pos', 'NORMAL': 'dir', 'TANGENT': 'dir'}.get(k, '')) for k, v in p['attributes'].items()}; p.pop('targets', None)
            if 'indices' in p: p['indices'] = put(p['indices'])
        m.pop('weights', None); m.pop('extras', None)
    for s in J.get('skins', []): s['inverseBindMatrices'] = put(s['inverseBindMatrices'], 'ibm')
    J['animations'] = [x for x in J.get('animations', []) if re.search(keep, x['name'])]
    for x in J['animations']:
        x['channels'] = [c for c in x['channels'] if c['target']['path'] in ('translation', 'rotation')]; used = {c['sampler']: c['target']['path'] for c in x['channels']}; new = []; mp_ = {}
        for i, q in enumerate(x['samplers']):
            if i in used: mp_[i] = len(new); new.append({'input': put(q['input']), 'output': put(q['output'], 'len' if used[i] == 'translation' else ''), 'interpolation': q.get('interpolation', 'LINEAR')})
        for c in x['channels']: c['sampler'] = mp_[c['sampler']]; assert c['target']['node'] != root
        x['samplers'] = new
    if not J['animations']: del J['animations']
    for i, n in enumerate(J['nodes']):
        if i == root: n.pop('matrix'); n['rotation'] = CQ.tolist(); n['name'] = 'rubick'
        elif 'translation' in n and i in g.par: n['translation'] = [v*U for v in n['translation']]
        assert 'matrix' not in n, n
    J['accessors'], J['bufferViews'], J['buffers'] = acc, bv, [{'byteLength': len(out)}]
    while len(out) % 4: out.append(0)
    J['buffers'][0]['byteLength'] = len(out); j = json.dumps(J).encode(); j += b' '*(-len(j) % 4)
    open(b, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(out))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(out), 0x4E4942)+bytes(out)); print(os.path.basename(b), os.path.getsize(b)//1024, 'KB', len(J.get('animations', [])), 'clips')
main(*sys.argv[1:])
