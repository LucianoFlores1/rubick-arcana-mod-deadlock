"""Que sonido de Rubick ocupa el lugar de cada sonido de Sinclair. (patron del destino, grupos de Rubick en orden, ganancia extra en dB)"""
import re
V = 'vo/rubick/rubick_'; F = 'weapons/hero/rubick/'
MAP = [(r'vexingbolt_cast_0', [F+'fade_bolt_cast'], 0), (r'vexingbolt_impact_0', [F+'fade_bolt_target'], 0), (r'vexingbolt_redirect_0', [F+'telekinesis_target'], 0),
  (r'copyult_cast_01', [F+'spell_steal_cast_arc'], 0), (r'copyult_cast_hit_01', [F+'spell_steal_target'], 0), (r'copyult_copied_activate_01', [F+'spell_steal_complete'], 0),
  (r'spectralassist_cast_01', [F+'telekinesis_cast'], 0), (r'spectralassist_clone_start_01', [F+'null_field_allies'], 0), (r'spectralassist_swap_01', [F+'telekinesis_stun'], 0),
  (r'(savannah|henry)_pain_death', [V+'death'], 0), (r'(savannah|henry)_pain_low_health', [V+'underattack', V+'failure'], 0), (r'(savannah|henry)_pain', [V+'pain'], 0),
  (r'(savannah|henry)_effort_melee', [V+'attack', V+'anger'], 0), (r'(savannah|henry)_effort', [V+'pain'], -7),
  (r'_hs_select|savannah_select|henry_select', [V+'spawn', V+'battlebegins', V+'respawn'], 0), (r'(savannah|henry)_respawn', [V+'respawn'], 0),
  (r'use_power1', [V+'fadebolt', V+'cast_'], 0), (r'use_power2', [V+'illus', V+'blink', V+'telekinesis_up', V+'happy'], 0), (r'use_power3', [V+'nullfield', V+'laugh', V+'telekinesis_down'], 0), (r'use_power4', [V+'castsstolenspell', V+'spellsteal_'], 0),
  (r'ping_thank', [V+'thanks'], 0)]
SHORT = r'effort'   # aca importa que sea corto
def pick(targets, sources, dur):
    """{destino: origen} repartiendo las lineas sin repetir mientras alcancen"""
    out = {}; used = {}
    for t in sorted(targets):
        if '_lp_' in t: continue
        for i, (pat, groups, g) in enumerate(MAP):
            if re.search(pat, t):
                c = [s for q in groups for s in sorted(sources) if re.match(re.escape(q)+(r'\d*$' if q.endswith('_') else r'_?\d*$'), s)]
                if not c: break
                if re.search(SHORT, t): c = sorted(c, key=lambda s: dur[s])[:max(6, len(c)//2)]
                k = used.get(i, 0); used[i] = k+1; out[t] = (c[k % len(c)], g); break
    return out
