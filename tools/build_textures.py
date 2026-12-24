"""Texturas de la arcana de Rubick para Deadlock: color ampliado a 2048 con detalle propio, relieve hemi-octaedrico + rugosidad,
mascaras de brillo (ojos, gemas, savia del baston) y tono de sombra.
blender -b --factory-startup --python build_textures.py -- <png de Dota> <salida> <parte>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, texlib as X
X.D, O, part = sys.argv[sys.argv.index('--')+1:][:3]; X.O = O; os.makedirs(O, exist_ok=True)
from texlib import *
rng = np.random.default_rng(7)
def sm(a, lo, hi): t = np.clip((a-lo)/(hi-lo), 0, 1); return t*t*(3-2*t)
def big(a, H):
    while a.shape[0] < H: s = min(4, H//a.shape[0]); X.S = s; a = X.enlarge(a)
    return a
def bigm(a, H): s = H//a.shape[0]; r = X.up(a, s) if s > 1 else a; return np.clip(r, 0, 1)
def bign(n, H): s = H//n.shape[0]; r = X.up(n, s); return r/np.maximum(np.linalg.norm(r, axis=2, keepdims=True), 1e-6)
def save4(a, al, n):
    h, w = a.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    b = np.empty((h, w, 4), np.float32); b[..., :3] = np.clip(a, 0, 1); b[..., 3] = np.clip(al, 0, 1); im.pixels.foreach_set(b[::-1].ravel()); im.filepath_raw = O+'/'+n+'.png'; im.file_format = 'PNG'; im.save(); print('RES', n, w, h)
def rgba(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy()
KEY, H = dict(base=('base', 2048), back=('back', 2048), cube=('cube', 1024))[part]; A = 'rubick_arcana_'+KEY
c0 = load(one(A+'_color_psd_'+{'cube': 'b893194e'}.get(part, '*')+'.png')); n0 = normal(A+'_normal_psd_*.png')
m1 = rgba(one(A+'_detailmask_psd_'+{'cube': '7847f8f7'}.get(part, '*')+'.png')); m2 = rgba(one(A+'_specmask_psd_'+{'cube': '626345d2'}.get(part, '*')+'.png'))   # m1: detalle, -, metal, brillo propio; m2: especular
sg = 1 if curl(n0, 1) < curl(n0, -1) else -1; print('RES', part, 'signo del relieve', sg)
c = big(c0, H); n = bign(n0, H) if n0.shape[0] < H else n0; L = c@LUM; up_ = lambda a: bigm(a[..., None], H)[..., 0]
ill, met, spec, det = up_(m1[..., 3]), up_(m1[..., 2]), up_(m2[..., 0]), up_(m1[..., 0]); hsv_s = (c.max(2)-c.min(2))/np.maximum(c.max(2), .02)
gold = sm(c[..., 0]-c[..., 2], .10, .30)*sm(c[..., 0]-c[..., 1], .02, .12)*sm(L, .10, .25)          # bordes naranjas y crema: metal pintado
bone = sm(L, .40, .60)*(1-sm(hsv_s, .45, .65)); green = sm(c[..., 1]-np.maximum(c[..., 0], c[..., 2]), .08, .30)
metal = np.clip(gold*.55, 0, 1) if part != 'cube' else np.full_like(L, .25)
yy, xx = np.mgrid[0:H, 0:H].astype(np.float32); per = 6.; weave = np.sin(2*np.pi*(xx+yy)/per)*np.sin(2*np.pi*(xx-yy)/per); noise = blur(rng.standard_normal((H, H, 1)).astype(np.float32), 2)[..., 0]*4
hard = np.clip(gold+bone, 0, 1) if part != 'cube' else np.ones_like(L); cloth = (1-hard)*(L > .01); micro = cloth*weave*.012+hard*noise*.018
hp = L-blur(L[..., None], 4)[..., 0]; hgt = hp*.7*(1-ill*.7)+micro; gy, gx = np.gradient(hgt)
m = np.dstack([n[..., 0]-gx*2.2, n[..., 1]+sg*gy*2.2, np.maximum(n[..., 2], .05)]); m /= np.linalg.norm(m, axis=2, keepdims=True)
X.FLIP = sg; rough = np.clip(.86-.34*spec-.30*gold-.12*bone-hp*.4+noise*.02*hard, .24, .96); X.save(X.enc(m, rough), part+'_n')
k = np.power(np.clip(c, 0, 1), .84)*(1+micro[..., None]*1.5); Lk = (k@LUM)[..., None]; k = Lk+(k-Lk)*1.05
save4(k, metal, part+'_c'); Lk = (k@LUM)[..., None]; X.save(np.clip((Lk+(k-Lk)*1.25)*np.array([.50, .56, .66], np.float32), 0, 1), part+'_t')
X.save(np.dstack([np.clip(1-np.maximum(-hp, 0)*3., .45, 1)]*3), part+'_a')
gem = green*sm(c[..., 1], .45, .8)
e = {'base': np.maximum(ill*.9, gem*.35), 'back': ill, 'cube': np.clip(.16+.95*sm(c[..., 1], .36, .62), 0, 1)}[part]
X.save(np.dstack([np.clip(e, 0, 1)]*3), part+'_e'); print('RES', part, 'metal', metal.mean().round(3), 'brillo', float(e.mean()).__round__(3), 'canales m1', m1.reshape(-1, 4).mean(0).round(2), 'm2', m2.reshape(-1, 4).mean(0).round(2))
