"""Cubo flotante de la arcana: glb -> obj -> vmdl. build_cube.py <F:/wr-toolchain>"""
import sys, os, subprocess, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import *
C = sys.argv[1]+'/content/dota_addons/ra_deadlock_build/models/rubick_arcana'; os.makedirs(C, exist_ok=True); g = Glb(HERE+'/../assets/glb/arcana_cube_simple.glb'); p = g.g['meshes'][0]['primitives'][0]; a = p['attributes']; MAT = 'models/heroes_staging/magician_v2/materials/rb_cube_.vmat'
def acc(i): A = g.g['accessors'][i]; v = g.g['bufferViews'][A['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[A['type']]; return np.frombuffer(g.B, {5123: '<u2', 5125: '<u4', 5126: '<f4'}[A['componentType']], A['count']*n, v.get('byteOffset', 0)+A.get('byteOffset', 0)).reshape(-1, n)
P, N, U, F = acc(a['POSITION'])*39.3701*.43, acc(a['NORMAL']), acc(a['TEXCOORD_0']), acc(p['indices']).reshape(-1, 3)+1
open(C+'/cube.obj', 'w').write(''.join('v %.5f %.5f %.5f\n' % tuple(x) for x in P)+''.join('vt %.5f %.5f\n' % (x[0], 1-x[1]) for x in U)+''.join('vn %.4f %.4f %.4f\n' % tuple(x) for x in N)+'usemtl cube\n'+''.join('f '+' '.join(f'{i}/{i}/{i}' for i in f)+'\n' for f in F))
open(C+'/cube.vmdl', 'w').write('''<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->
{ rootNode = { _class = "RootNode" children = [
 { _class = "MaterialGroupList" children = [ { _class = "DefaultMaterialGroup" remaps = [ { from = "cube.vmat" to = "%s" }, ] use_global_default = true global_default_material = "%s" }, ] },
 { _class = "RenderMeshList" children = [ { _class = "RenderMeshFile" filename = "models/rubick_arcana/cube.obj" import_scale = 1.0 }, ] },
] model_archetype = "" primary_associated_entity = "" anim_graph_name = "" } }''' % (MAT, MAT))
r = subprocess.run([sys.argv[1]+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(C+'/cube.vmdl')], capture_output=True, text=True, errors='replace').stdout; print([l[:200] for l in r.split('\n') if 'OK' in l or 'WARN' in l.upper() or 'ERR' in l.upper()][:8])
f = C.replace('/content/', '/game/')+'/cube.vmdl_c'; x = open(f, 'rb').read(); print(len(x), 'bytes; material correcto', MAT.encode() in x, '; caras', len(F), 'lado', np.ptp(P, 0).round(1))
