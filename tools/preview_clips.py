"""Exporta clips convertidos a glb para mirarlos, y compara marcha y cadencia con los de Sinclair. preview_clips.py <salida> <clip> [clip...]"""
import sys, os, json, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_clips import *
def write_glb(c, ts, TN, RN, out):
    g = json.loads(json.dumps(c.g)); b = bytearray(c.B); g['animations'] = [{'name': 'a', 'channels': [], 'samplers': []}]; A = g['animations'][0]
    def acc(v, ty):
        while len(b) % 4: b.append(0)
        v = np.asarray(v, np.float32); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(b), 'byteLength': v.nbytes}); b.extend(v.tobytes()); a = {'bufferView': len(g['bufferViews'])-1, 'componentType': 5126, 'count': len(v), 'type': ty}
        if ty == 'SCALAR': a.update(min=[float(v.min())], max=[float(v.max())])
        g['accessors'].append(a); return len(g['accessors'])-1
    t = acc(ts, 'SCALAR')
    for i in c.par:
        for v, ty, p in ((TN[:, i], 'VEC3', 'translation'), (RN[:, i], 'VEC4', 'rotation')): A['samplers'].append({'input': t, 'output': acc(v, ty), 'interpolation': 'LINEAR'}); A['channels'].append({'sampler': len(A['samplers'])-1, 'target': {'node': i, 'path': p}})
    while len(b) % 4: b.append(0)
    g['buffers'][0]['byteLength'] = len(b); j = json.dumps(g).encode(); j += b' '*(-len(j) % 4); open(out, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(b))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(b), 0x4E4942)+bytes(b))
def stats(c, ts, PN, QN):
    v = []; dt = ts[1]-ts[0]
    for a in ('ankle_L', 'ankle_R'): p = PN[:, c.idx[a]]; low = p[:-1, 1] < p[:, 1].min()+.03; v.append((np.diff(p, axis=0)/dt)[low].mean(0))
    v = -np.mean(v, 0); q = QN[:, c.idx['spine_3']]; w = np.degrees(2*np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)), 0, 1)))/dt; lr = PN[:, c.idx['ankle_L'], 2]-PN[:, c.idx['ankle_R'], 2]
    s = lr[:-1]-lr[:-1].mean(); n = int(np.abs(np.fft.rfft(s))[1:6].argmax()+1)   # ciclos de pasos dentro del clip
    return f'{ts[-1]:.2f}s {2*n/ts[-1]*60:.0f} pasos/min v=({v[0]:+.1f},{v[2]:+.1f}) torso {w.mean():.0f} g/s, cierre {np.linalg.norm(PN[0]-PN[-1], axis=1).max():.3f} m, pie izq {lr.argmax()/(len(ts)-1):.2f}'
if __name__ == '__main__':
    for k in sys.argv[2:]:
        g = G+os.path.basename(k)+'.glb'; c, ts, TN, RN, PN, QN = convert(k); write_glb(c, ts, TN, RN, f'{sys.argv[1]}/{os.path.basename(k)}.glb'); o = Glb(g); t0 = np.linspace(0, o.dur(), len(ts)); print(k, '| Sinclair', stats(o, t0, *o.fk(*o.sample(None, t0))), '| Rubick', stats(c, ts, PN, QN))
