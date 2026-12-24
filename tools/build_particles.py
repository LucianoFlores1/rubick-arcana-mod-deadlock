"""Pasa los efectos de Sinclair a los verdes de Rubick cambiando solo los colores guardados. build_particles.py <carpeta_salida>"""
import sys, os, glob, struct, colorsys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kv3bin import *
SRC = os.path.join(HERE, '..', 'assets', 'particles_src')
def tone(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255); d = h*360
    if s < .12: return r, g, b
    if 170 <= d < 330: h, s = 122+(d-255)*.12, min(1, s*1.05)     # violetas y azules -> verde
    elif d < 75 or d >= 330: h, s = 88+((d+30) % 360)*.12, s       # naranjas y rojos -> lima
    else: h = d
    q = colorsys.hsv_to_rgb(h/360, s, v); return tuple(max(0, min(255, round(c*255))) for c in q)
def recolor(k):
    n = [0, 0]
    def walk(v, key=''):
        if isinstance(v, dict): [walk(b, a) for a, b in v.items()]
        elif isinstance(v, list):
            if len(v) in (3, 4) and all(isinstance(q, Num) and isinstance(q.v, int) and not isinstance(q.v, bool) for q in v) and 'olor' in key:
                new = tone(*[q.v for q in v[:3]]); n[1] += 1
                if new != tuple(q.v for q in v[:3]):
                    assert all([k.put(q, c) for q, c in zip(v, new)]); n[0] += 1
            else: [walk(q, key) for q in v]
    walk(k.root); return n
def patch(x):
    _, hv, ver, bo, bc = struct.unpack_from('<IHHII', x); E = 8+bo; bl = []; n = (0, 0)
    for i in range(bc):
        p = E+12*i; o, s = struct.unpack_from('<II', x, p+4); d = x[p+4+o:p+4+o+s]
        if x[p:p+4] == b'DATA': k = KV3(d); assert k.ok; n = recolor(k); d = k.out(); assert KV3(d).ok
        bl.append(d)
    out = bytearray(x[:E+12*bc])
    for i, d in enumerate(bl): out += b'\0'*(-len(out) % 16); struct.pack_into('<II', out, E+12*i+4, len(out)-(E+12*i+4), len(d)); out += d
    struct.pack_into('<I', out, 0, len(out)); return bytes(out), n
if __name__ == '__main__':
    t = [0, 0, 0]
    for f in glob.glob(SRC+'/**/*.vpcf_c', recursive=True):
        y, n = patch(open(f, 'rb').read()); o = os.path.join(sys.argv[1], os.path.relpath(f, SRC)); os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'wb').write(y); t = [t[0]+1, t[1]+n[0], t[2]+n[1]]
    print(t[0], 'efectos,', t[1], 'colores cambiados de', t[2])
