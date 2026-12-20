"""Brain Talk Show Short covers. Five different looks, chosen from what the episode is about, so a viewer can tell the kind of
video at a glance: STAT (one big number), SPLIT (not this / do this), MYTH (busted), PROP (one big object) and QUOTE (stop saying).
Colours follow the episode's pillar (love = pink, family = green, focus = blue, money = gold, people = orange, myth = purple)."""
import hashlib, math, re
import cairocffi as cairo
from draw import *

W, H = 1080, 1920
RED, GREEN, BLUE, PURPLE, GOLD = '#F2475E', '#35C46A', '#3D6BE0', '#7A4CE0', '#FFE14D'
PAL = {'love': ('#FF9EC0', '#E0245E'), 'family': ('#8BE8BC', '#159A63'), 'focus': ('#8FB2FF', '#3437B8'), 'memory': ('#8FB2FF', '#3437B8'),
       'habits': ('#A9A2FF', '#4B33C2'), 'own': ('#A9A2FF', '#4B33C2'), 'money': ('#FFE98A', '#F09A00'), 'mmw': ('#FFE98A', '#F09A00'),
       'people': ('#FFC795', '#F0652E'), 'myth': ('#6A46B8', '#1E0E45')}
def U(s): return (s or '').upper().strip()

def grad(c, a, b):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *hexc(a)); g.add_color_stop_rgba(1, *hexc(b)); c.set_source(g); c.paint()
def rays(c, x, y, alpha=0.22, n=22):
    c.save(); c.translate(x, y)
    for q in range(n):
        a0 = q / n * 2 * math.pi; c.move_to(0, 0); c.arc(0, 0, 2400, a0, a0 + math.pi / n); c.close_path(); c.set_source_rgba(1, 1, 1, alpha); c.fill()
    c.restore()
def glow(c, x, y, r, col=(1, 1, 1), a=0.8):
    g = cairo.RadialGradient(x, y, 10, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
def big(c, s, x, y, size, col, maxw=980, sw=None, rot=0.0):
    s = U(s); sz = fit(c, s, size, maxw, 'Anton'); c.save(); c.translate(x, y); c.rotate(rot)
    text(c, s, 0, 0, sz, col, font='Anton', stroke=INK, sw=sw or sz * 0.14); c.restore(); return sz
def two_lines(c, s, x, y, size, col, maxw=980):
    s = U(s); parts = wrap2(c, s, size, maxw)
    if len(parts) == 1: big(c, parts[0], x, y, size, col, maxw); return
    sz = min(fit(c, p, size * 0.85, maxw, 'Anton') for p in parts)
    for j, p in enumerate(parts): text(c, p, x, y + (j - 0.5) * sz * 1.08, sz, col, font='Anton', stroke=INK, sw=sz * 0.14)
def tag(c, s, x, y, size, bg, fg='#FFFFFF', rot=0.0):
    s = U(s); c.save(); c.translate(x, y); c.rotate(rot); pill(c, s, 0, 0, fit(c, s, size, 900 - size), bg, fg); c.restore()
def stamp(c, s, x, y, size, col=RED, rot=-0.2, maxw=700):
    s = U(s); sz = fit(c, s, size, maxw, 'Anton'); c.save(); c.translate(x, y); c.rotate(rot)
    c.select_font_face('Anton'); c.set_font_size(sz); tw = c.text_extents(s)[4]
    rrect(c, -tw / 2 - 34, -sz * 0.8, tw + 68, sz * 1.6, 22); c.set_source_rgba(1, 1, 1, 0.92); c.fill_preserve()
    c.set_source_rgba(*hexc(col)); c.set_line_width(14); c.stroke(); text(c, s, 0, 0, sz, col, font='Anton'); c.restore()
def icon(c, kind, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s); prop_icon(c, kind if kind in PROPS else 'bulb', 0.4); c.restore()
def brand(c, y=1830): pill(c, 'BRAIN TALK SHOW', W / 2, y, 40, PURPLE)

def stat_of(ep):
    for s in ep.get('story', []):
        if s.get('layout') == 'stat' and re.search(r'\d', s.get('big', '')) and len(s.get('big', '')) <= 8: return s
def prop_of(ep):
    for s in ep.get('story', []):
        if s.get('layout') == 'prop' and s.get('prop') in PROPS: return s['prop']
    return (ep.get('do') or {}).get('prop') if (ep.get('do') or {}).get('prop') in PROPS else None

def style_of(ep):
    h = ep.get('hook') or {}
    if ep.get('pillar') == 'myth' or U(h.get('stamp')) in ('DEBUNKED', 'MYTH', 'BUSTED', 'FALSE'): return 'myth'
    if U(h.get('top')).startswith('STOP SAYING'): return 'quote'
    cands = []
    if stat_of(ep): cands.append('stat')
    if (ep.get('not') or {}).get('prop') and (ep.get('do') or {}).get('prop'): cands.append('split')
    if prop_of(ep): cands.append('prop')
    if not cands: return 'quote'
    return cands[int(hashlib.md5(ep.get('title', '').encode()).hexdigest(), 16) % len(cands)]

# ------------------------------------------------------------------ the five looks
def s_stat(c, ep, a, b, g1):
    st = stat_of(ep); h = ep['hook']
    grad(c, b, '#160B2E'); rays(c, W / 2, 760, 0.07)
    two_lines(c, h.get('big') or ep['title'], W / 2, 250, 120, '#FFFFFF')
    glow(c, W / 2, 740, 460, (1, 0.85, 0.2), 0.45)
    big(c, st['big'], W / 2, 740, 430, GOLD, maxw=980, sw=30)
    tag(c, st.get('label') or st.get('headline'), W / 2, 1040, 58, RED)
    brain(c, W / 2 - 170, 1420, 1.05, 0.3, 'shock', 'cheer', look=(0.5, -1))
    brain(c, W / 2 + 270, 1500, 0.7, 1.1, 'shock', 'cheer', look=(-1, -1), skin=g1)
    brand(c)

def s_split(c, ep, a, b, g1):
    h = ep['hook']; n, d = ep['not'], ep['do']
    c.save(); c.move_to(0, 0); c.line_to(W / 2 + 60, 0); c.line_to(W / 2 - 60, H); c.line_to(0, H); c.close_path(); c.clip()
    grad(c, '#FF7A8A', '#B5122E'); c.restore()
    c.save(); c.move_to(W / 2 + 60, 0); c.line_to(W, 0); c.line_to(W, H); c.line_to(W / 2 - 60, H); c.close_path(); c.clip()
    grad(c, '#6EE89A', '#148A45'); c.restore()
    c.move_to(W / 2 + 60, 0); c.line_to(W / 2 - 60, H); c.set_source_rgba(1, 1, 1, 1); c.set_line_width(14); c.stroke()
    rrect(c, 50, 110, W - 100, 280, 36); fill_stroke(c, '#FFFFFF', lw=10)
    text(c, U(h.get('top')), W / 2, 185, fit(c, U(h.get('top')), 80, 900, 'Anton'), INK, font='Anton')
    big(c, h.get('big'), W / 2, 300, 120, RED, maxw=920)
    for x, side, ok in ((W * 0.26, n, False), (W * 0.74, d, True)):
        prop_card(c, x, 760, 1.0, side.get('prop', 'bulb'), U(side.get('prop_label')), GREEN if ok else RED, 0.4)
        badge(c, x + 120, 590, 1.1, ok)
        tag(c, 'DO THIS' if ok else 'NOT THIS', x, 1030, 54, GREEN if ok else RED)
    c.arc(W / 2, 800, 80, 0, 2 * math.pi); fill_stroke(c, GOLD, lw=10); text(c, 'VS', W / 2, 802, 80, INK, font='Anton')
    brain(c, W * 0.26, 1440, 0.82, 0.3, 'sad', 'hold', look=(1, -0.5), skin=g1)
    brain(c, W * 0.74, 1440, 0.82, 0.9, 'proud', 'cheer', look=(-1, -0.5))
    brand(c)

def s_myth(c, ep, a, b, g1):
    h = ep['hook']; a, b = PAL['myth']
    grad(c, a, b); rays(c, W / 2, 900, 0.08)
    tag(c, 'MYTH OR FACT?', W / 2, 200, 70, GOLD, INK, rot=-0.03)
    two_lines(c, h.get('big') or ep['title'], W / 2, 400, 140, '#FFFFFF')
    glow(c, W / 2, 790, 330, (1, 1, 1), 0.55)
    icon(c, (ep.get('not') or {}).get('prop') or prop_of(ep) or 'bulb', W / 2, 790, 2.2)
    stamp(c, h.get('stamp') or 'BUSTED', W / 2, 1050, 150, RED, rot=-0.18, maxw=760)
    brain(c, W / 2, 1450, 1.1, 0.3, 'shock', 'shrug', look=(0, -1))
    brand(c)

def s_prop(c, ep, a, b, g1):
    h = ep['hook']; kind = prop_of(ep) or 'bulb'
    grad(c, a, b); rays(c, W / 2, 700, 0.2)
    glow(c, W / 2, 700, 420, (1, 1, 1), 0.85)
    icon(c, kind, W / 2, 700, 3.0)
    stamp(c, h.get('stamp'), W / 2 + 230, 380, 110, RED, rot=0.16, maxw=520)
    brain(c, 270, 1230, 0.9, 0.3, 'shock' if 'shock' in str(ep) else 'think', 'point', look=(1, -1))
    rrect(c, 40, 1440, W - 80, 330, 40); fill_stroke(c, '#FFFFFF', lw=10)
    text(c, U(h.get('top')), W / 2, 1530, fit(c, U(h.get('top')), 84, 940, 'Anton'), INK, font='Anton')
    big(c, h.get('big'), W / 2, 1660, 140, b, maxw=960)

def s_quote(c, ep, a, b, g1):
    h = ep['hook']; q = U(h.get('bubble') or h.get('big')).rstrip('!.') + '!'
    grad(c, a, b); rays(c, W / 2, 1300, 0.16)
    tag(c, U(h.get('top')) or 'STOP SAYING', W / 2, 220, 92, RED, rot=-0.03)
    c.save(); c.translate(W / 2, 640); c.rotate(-0.04)
    parts = wrap2(c, '"' + q + '"', 120, 860); sz = min(fit(c, p, 120, 860, 'Anton') for p in parts)
    hh = sz * 1.15 * len(parts) + 120
    rrect(c, -480, -hh / 2, 960, hh, 60); fill_stroke(c, '#FFFFFF', lw=12)
    c.move_to(-200, hh / 2 - 6); c.line_to(-280, hh / 2 + 110); c.line_to(-100, hh / 2 - 6); fill_stroke(c, '#FFFFFF', lw=10)
    c.rectangle(-210, hh / 2 - 22, 120, 26); c.set_source_rgba(1, 1, 1, 1); c.fill()
    for j, p in enumerate(parts): text(c, p, 0, (j - (len(parts) - 1) / 2) * sz * 1.15, sz, BLUE, font='Anton')
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(-430, hh / 2 - 40); c.line_to(430, -hh / 2 + 40); c.set_source_rgba(*hexc(RED)); c.set_line_width(26); c.stroke()
    c.restore()
    stamp(c, h.get('stamp'), W / 2 + 230, 1000, 100, RED, rot=-0.16, maxw=520)
    brain(c, W / 2 - 150, 1380, 1.2, 0.3, 'sad', 'shrug', look=(0.5, -1))
    brain(c, W / 2 + 270, 1470, 0.78, 1.2, 'shock', 'cheer', look=(-1, -1), skin=g1)
    brand(c)

LOOKS = {'stat': s_stat, 'split': s_split, 'myth': s_myth, 'prop': s_prop, 'quote': s_quote}
def make(ep, out, look=None):
    cast = ep.get('cast') or {}; g1 = cast.get('guest', 'blue') if cast.get('guest') in ('blue', 'yellow') else 'blue'
    a, b = PAL.get(ep.get('pillar'), ('#9BB8FF', '#5B5BD6'))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    LOOKS[look or style_of(ep)](c, ep, a, b, g1); surf.write_to_png(out); return out
