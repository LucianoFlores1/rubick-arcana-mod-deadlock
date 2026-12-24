"""Ajusta los retratos e iconos de Rubick (de Dota 2) a los tamanos de la interfaz de Deadlock y los compila.
blender -b --factory-startup --python build_ui.py -- <F:/wr-toolchain>"""
import bpy, sys, os, struct, subprocess, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from s2res import VT
tool = sys.argv[sys.argv.index('--')+1]; U = HERE+'/../assets/ui/panorama/images/'; C = tool+'/content/dota_addons/ra_deadlock_build/'; H = 'panorama/images/heroes/'; A = 'panorama/images/hud/abilities/magician/magician_'
def load(p): im = bpy.data.images.load(U+p+'.png'); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
def fit(a, w, h, top=0.):   # recorta a la proporcion pedida y escala con interpolacion bicubica suave
    q, r = a.shape[:2]; cw = min(r, q*w/h); ch = cw*h/w; x0 = (r-cw)/2; y0 = (q-ch)*top
    def ax(n, o, s, m): c = o+(np.arange(n)+.5)*s/n-.5; i = np.floor(c).astype(int); f = c-i; k = lambda t: np.where(np.abs(t) < 1, 1.5*np.abs(t)**3-2.5*t**2+1, np.where(np.abs(t) < 2, -.5*np.abs(t)**3+2.5*t**2-4*np.abs(t)+2, 0)); return np.clip(i[:, None]+np.arange(-1, 3), 0, m-1), np.stack([k(f+1), k(f), k(f-1), k(f-2)], 1)
    iy, wy = ax(h, y0, ch, q); ix, wx = ax(w, x0, cw, r); t = (a[iy]*wy[:, :, None, None]).sum(1); return np.clip((t[:, ix]*wx[None, :, :, None]).sum(2), 0, 1).astype(np.float32)
def glyph(p, dark):   # silueta blanca a partir del icono: la parte clara, o la figura oscura
    a = fit(load(p), 137, 137); l = a[..., :3].max(-1); m = np.clip((.30-l)/.14, 0, 1) if dark else np.clip((l-.55)/.25, 0, 1); yy, xx = np.mgrid[-1:1:137j, -1:1:137j]; m = m*np.clip((.98-np.hypot(xx, yy*(1 if not dark else np.where(yy > 0, .8, 1))))/.1 if dark else (1-np.maximum(np.abs(xx), np.abs(yy)))/.06, 0, 1); return np.dstack([np.ones((137, 137, 3)), m]).astype(np.float32)
card = load('heroes/selection/npc_dota_hero_rubick_alt_png'); mini = load('heroes/icons/npc_dota_hero_rubick_alt_png'); face = fit(card, 128, 128, .22)
F = {H+'magician_card_psd': fit(card, 280, 380), H+'magician_card_gloat_psd': fit(card, 280, 380), H+'magician_card_critical_psd': fit(card, 280, 380)*np.array([1, .55, .5, 1], np.float32), H+'magician_vertical_psd': fit(card, 120, 200), H+'magician_sm_psd': face, H+'magician_sm_psd_2489d4ee': face, H+'magician_mm_psd': fit(mini, 50, 50),
     A+'magicbolt_psd': glyph('spellicons/rubick/arcana/rubick_fade_bolt_arcana_png', False), A+'copyult_psd': glyph('spellicons/rubick/arcana/rubick_spell_steal_arcana_png', True), A+'cloneturret_psd': glyph('spellicons/rubick/arcana/rubick_telekinesis_arcana_png', True)}
def save(k, a): h, w = a.shape[:2]; os.makedirs(os.path.dirname(C+k), exist_ok=True); im = bpy.data.images.new('x', w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels = a[::-1].ravel(); im.filepath_raw = C+k+'.png'; im.file_format = 'PNG'; im.save(); open(C+k+'.vtex', 'w').write((VT % (k+'.png', 'srgb', 'srgb')).replace('"m_bNoLod" "bool" "0"', '"m_bNoLod" "bool" "1"'))
for k, a in F.items(): save(k, a)
def mips(a, w, h, n):   # del mas chico al mas grande, BGRA de 8 bits, como los guarda el juego
    return b''.join((np.clip(fit(a, max(w >> m, 1), max(h >> m, 1)) if m else a, 0, 1)*255+.5).astype(np.uint8)[..., [2, 1, 0, 3]].tobytes() for m in reversed(range(n)))
def put(k):
    """cambia solo los pixeles del archivo original del juego"""
    f = HERE+'/../assets/ui_src/'+k+'.vtex_c'; x = open(f, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x)
    for i in range(bc):
        p = 8+bo+12*i
        if x[p:p+4] == b'DATA': w, h, d, fm, n = struct.unpack_from('<HHHBB', x, p+4+struct.unpack_from('<I', x, p+4)[0]+20)
    a = F[k]; assert a.shape[:2] == (h, w), (k, a.shape, w, h); o = f'{tool}/game/dota_addons/ra_deadlock_build/{k}.vtex_c'; os.makedirs(os.path.dirname(o), exist_ok=True)
    if fm != 28: r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(C+k+'.vtex')], capture_output=True, text=True, errors='replace').stdout; return 'OK: 1 compiled' in r
    b = mips(a, w, h, n); assert len(b) == len(x)-fs, k; open(o, 'wb').write(x[:fs]+b); return True
R = {k: put(k) for k in F}; print('RES imagenes listas', sum(R.values()), 'de', len(F), [k for k in R if not R[k]])
