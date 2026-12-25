"""Ajusta la malla de la arcana de Rubick al esqueleto de Sinclair con sus pesos originales y la suaviza.
blender -b --factory-startup --python refit_mesh.py -- <salida.npz>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np; from rubick_map import *
OUT = sys.argv[sys.argv.index('--')+1]; PARTS = [('arcana', 'base', 1), ('rubick_head', 'head', 2), ('shoulder', 'shld', 1), ('arcana_back', 'back', 1), ('rubick_staff', 'stff', 2)]
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(w, i): a = w.g['accessors'][i]; v = w.g['bufferViews'][a['bufferView']]; n = NC[a['type']]; return np.frombuffer(w.B, CT[a['componentType']], a['count']*n, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, n)
names = sorted(set(MAP.values())|{'spine_0', 'spine_1'}); ni = {n: i for i, n in enumerate(names)}; low = {n.lower(): n for n in MAP}; out = {}
print('RES torsion mano-antebrazo', {k: round(v) for k, v in TW.items()}); bpy.ops.wm.read_factory_settings(use_empty=True)
for fn, tag, lev in PARTS:
    w = MGlb(f'{A_}/{fn}.glb'); P, U, W, F = [], [], [], []; off = 0; seen = {}
    for n in w.g['nodes']:
        if 'mesh' not in n: continue
        J = [w.names[j] for j in w.g['skins'][n['skin']]['joints']]
        for p in w.g['meshes'][n['mesh']]['primitives']:
            A = p['attributes']; k = A['POSITION']
            if k not in seen:
                seen[k] = off; q = mp(acc(w, k).astype(float)); jo = acc(w, A['JOINTS_0']); wt = acc(w, A['WEIGHTS_0']).astype(float); wt /= np.maximum(wt.sum(1, keepdims=True), 1e-9); V = np.zeros_like(q); D = np.zeros((len(q), len(names)))
                if tag == 'stff': V = q.copy(); D[:, ni['hand_R']] = 1
                else:
                    for c in range(4):
                        for j in np.unique(jo[:, c]):
                            m = (jo[:, c] == j) & (wt[:, c] > 0)
                            if m.any(): b = low[J[j].lower()]; V[m] += wt[m, c, None]*xf(b, tag)(q[m]); D[m, ni[MAP[b]]] += wt[m, c]
                P.append(V); U.append(acc(w, A['TEXCOORD_0']).astype(float)); W.append(D); off += len(q)
            F.append(acc(w, p['indices']).reshape(-1, 3).astype(int)[:, ::-1]+seen[k])
    P, U, W, F = map(np.vstack, (P, U, W, F)); y = P[:, 1]
    if tag != 'stff':   # Dota tiene 2 huesos entre cadera y pecho; se reparte entre los 4 de Sinclair
        pv = W[:, ni['pelvis']].copy(); a = np.clip((y-1.36)/.18, 0, 1); W[:, ni['pelvis']] = pv*(1-a); W[:, ni['spine_0']] += pv*a*.5; W[:, ni['spine_1']] += pv*a*.5
        s2 = W[:, ni['spine_2']].copy(); a = np.clip((1.72-y)/.20, 0, 1); W[:, ni['spine_2']] = s2*(1-a*.8); W[:, ni['spine_1']] += s2*a*.8
    for lv in (0, lev):
        me = bpy.data.meshes.new(tag); me.from_pydata(P.tolist(), [], F.tolist()); uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', U[F.ravel()].ravel()); ob = bpy.data.objects.new(tag, me); bpy.context.scene.collection.objects.link(ob)
        for n in names: ob.vertex_groups.new(name=n)
        for vi, ci in zip(*np.nonzero(W > 1e-4)): ob.vertex_groups[int(ci)].add([int(vi)], float(W[vi, ci]), 'REPLACE')
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4 if tag != 'stff' else 5e-4); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        if lv: bmesh.ops.join_triangles(bm, faces=bm.faces, cmp_uvs=True, angle_face_threshold=.6, angle_shape_threshold=.7)
        for e in bm.edges:
            if e.is_manifold and e.calc_face_angle(0) > (1.0 if tag == 'shld' else 1.25): e.smooth = False
        if lv:
            cr = bm.edges.layers.float.new('crease_edge')
            for e in bm.edges:
                if not e.smooth: e[cr] = .55
        bm.to_mesh(me); bm.free(); me.update()
        for f in me.polygons: f.use_smooth = True
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        if lv: md = ob.modifiers.new('s', 'SUBSURF'); md.levels = lv; md.uv_smooth = 'PRESERVE_BOUNDARIES'; md.boundary_smooth = 'PRESERVE_CORNERS'
        m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m2.calc_loop_triangles(); m2.calc_tangents(uvmap='UV'); vw = np.zeros((len(m2.vertices), len(names)))
        for v in m2.vertices:
            for g in v.groups: vw[v.index, g.group] = g.weight
        lvx = np.array([l.vertex_index for l in m2.loops]); ln = np.array([n.vector[:] for n in m2.corner_normals]); lt = np.array([l.tangent[:]+(l.bitangent_sign,) for l in m2.loops]); lu = np.array([d.uv[:] for d in m2.uv_layers['UV'].data]); co = np.array([v.co[:] for v in m2.vertices])
        key = np.round(np.hstack([lvx[:, None], lu*4096, ln*200]), 0).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        T = inv[np.array([t.loops[:] for t in m2.loop_triangles])]; vv = lvx[first]; ww = vw[vv]; o = np.argsort(-ww, 1)[:, :4]; w4 = np.take_along_axis(ww, o, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9); k = tag+('_lo' if not lv else '')
        out.update({k+'_P': co[vv], k+'_N': ln[first], k+'_T': lt[first], k+'_U': lu[first], k+'_F': T, k+'_J': o, k+'_W': w4}); print('RES', k, 'tri', len(T), 'vert', len(vv), 'min', co.min(0).round(2), 'max', co.max(0).round(2)); bpy.data.objects.remove(ob)
np.savez(OUT, names=np.array(names), **out)
