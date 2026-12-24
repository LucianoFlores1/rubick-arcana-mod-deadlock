"""Mide los clips convertidos: saltos entre cuadros, cierre de los ciclos y partes del cuerpo bajo el piso. check_poses.py <n> <de>  (reparte el trabajo)"""
import sys, glob, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_clips import *
D = os.path.dirname(os.path.abspath(__file__))+'/../assets/decompilado/dmx/animation'; K = sorted(os.path.relpath(f, D).replace('\\', '/')[:-8] for f in glob.glob(D+'/**/*.vnmclip', recursive=True) if 'non_additive' not in f and 'm_additiveType' not in open(f, encoding='utf8').read())
a, b = map(int, sys.argv[1:3])
for k in K[a::b]:
    c, ts, TN, RN, PN, QN = convert(k); i = c.idx; q = QN[:, [i[n] for n in ('pelvis', 'spine_3', 'head', 'arm_upper_L', 'arm_upper_R', 'coattail_0_L', 'coattail_1_R')]]; j = np.degrees(2*np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)), 0, 1))).max() if len(ts) > 1 else 0
    low = min((PN[:, i[n], 1]-PN[:, i['root_motion'], 1]).min() for n in ('ball_L', 'ball_R', 'hand_L', 'hand_R', 'head', 'pelvis')); l = 'loop' in k or 'idle' in k and 'shoot' not in k and 'reload' not in k and 'parry' not in k or 'run_' in k; cl = np.linalg.norm(PN[0]-PN[-1], axis=1).max() if l else 0
    bad = j > 45 or cl > .02 or low < -.02; print('REVISAR' if bad else 'bien', k, f'salto {j:.0f} g, cierre {cl:.3f}, mas bajo {low:.2f}')
