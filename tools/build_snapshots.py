"""Nubes de puntos de la capa de la arcana: conserva los pesos de Valve, mueve los puntos con la malla y cambia los nombres de hueso. build_snapshots.py <F:/wr-toolchain>"""
import sys, os, glob, struct, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from port_effects import *; from rubick_map import *
G = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]); IN = 39.3701; low = {n.lower(): n for n in MAP}
F = sorted(glob.glob(FX+'/snap/*.vsnap_c')); z = np.load(HERE+'/../assets/refit.npz'); V = z['back_lo_P']
T = dict(blocks(open(F[0], 'rb').read())); tmpl = T[b'DATA']; k0 = KV3(tmpl)   # molde
def plain(v): return {a: plain(b) for a, b in v.items()} if isinstance(v, dict) else [plain(x) for x in v] if isinstance(v, list) else v.v if isinstance(v, Num) else v
def strings(f):   # lista exacta, del volcado del bloque DATA (Source2Viewer-CLI -b DATA)
    m = re.search(r'string_list =\s*\[(.*?)\]', open(f[:-8]+'.txt', encoding='utf8', errors='replace').read(), re.S); return re.findall(r'"([^"]*)"', m.group(1))
out = f'{sys.argv[1]}/game/dota_addons/ra_deadlock_build/particles/rubick_arcana/'; os.makedirs(out, exist_ok=True)
chk = KV3(kv4(plain(k0.root), tmpl)); assert chk.ok and plain(chk.root) == plain(k0.root), 'el codificador no reproduce el original'; print('codificador igual al original:', kv4(plain(k0.root), tmpl)[28:52].hex() == tmpl[28:52].hex())
for f in F:
    x = open(f, 'rb').read(); B = dict(blocks(x)); d = unblock(B[b'SNAP']); n = len(d)//36; assert len(d) == 36*n; S_ = strings(f)
    P = np.frombuffer(d, '<f4', 3*n).reshape(n, 3).astype(float); sk = np.frombuffer(d[12*n:], np.dtype([('i', '<u2', 4), ('w', '<f4', 4)])); L = S_; assert sk['i'].max() < len(L)
    q = mp(np.stack([P[:, 1], P[:, 2], P[:, 0]], 1)*.0254); o = np.zeros_like(q); tot = np.zeros(n)
    for c in range(4):
        for i in np.unique(sk['i'][:, c]):
            m = (sk['i'][:, c] == i) & (sk['w'][:, c] > 0)
            if m.any() and L[i]: b = low[mname(L[i]).lower()]; o[m] += sk['w'][m, c, None]*xf(b, 'back')(q[m]); tot[m] += sk['w'][m, c]
    o /= tot[:, None]; dist = np.array([np.linalg.norm(V-p, axis=1).min() for p in o]); names = [MAP[low[mname(s).lower()]] if s else '' for s in L]
    raw = (o@G.T*IN*SIZE).astype('<f4').tobytes()+d[12*n:]; snap = struct.pack('<I', len(raw) | 0x80000000)+raw
    data = kv4({'num_particles': n, 'attributes': [{'name': 'position', 'type': 'float3', 'data_offset': 0, 'data_size': 12*n}, {'name': 'skinning', 'type': 'skinning', 'data_offset': 12*n, 'data_size': 24*n}], 'string_list': names}, tmpl); assert KV3(data).ok
    h = bytearray(x[:16]); h[8:16] = struct.pack('<II', 8, 2); y = h+bytearray(24)   # sin RED2: solo datos y puntos
    for i, (nm, b) in enumerate(((b'DATA', data), (b'SNAP', snap))): y += b'\0'*(-len(y) % 16); struct.pack_into('<4sII', y, 16+12*i, nm, len(y)-(20+12*i), len(b)); y += b
    struct.pack_into('<I', y, 0, len(y)); open(out+os.path.basename(f), 'wb').write(y); print(os.path.basename(f), n, 'puntos; a la capa (cm): media', round(dist.mean()*100, 1), 'max', round(dist.max()*100, 1), sorted(set(names)))
