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
def video_bg(c, rx=W / 2, ry=H * 0.45):
    """the same warm cream/peach as the videos, with soft rays and the dot pattern"""
    g = cairo.RadialGradient(W / 2, H * 0.42, 100, W / 2, H * 0.5, H * 0.75)
    g.add_color_stop_rgba(0, *hexc('#FFF1D6')); g.add_color_stop_rgba(1, *hexc('#FFD2B0')); c.set_source(g); c.paint()
    rays(c, rx, ry, 0.3)
    c.set_source_rgba(1, 1, 1, 0.35)
    for yy in range(0, H + 90, 90):
        for xx in range(0, W + 90, 90): c.arc(xx + (45 if (yy // 90) % 2 else 0), yy, 5, 0, 2 * math.pi); c.fill()
def box_head(c, l1, l2, y, acc, w=W - 100):
    """white box with a coloured frame: small line on top, big line in the pillar colour"""
    l1, l2 = U(l1), U(l2); s2 = fit(c, l2, 130, w - 80, 'Anton'); s1 = fit(c, l1, 84, w - 80, 'Anton') if l1 else 0
    hh = s2 * 1.2 + (s1 * 1.1 if l1 else 0) + 70
    rrect(c, W / 2 - w / 2, y - hh / 2, w, hh, 36); fill_stroke(c, '#FFFFFF', stroke=acc, lw=14)
    if l1: text(c, l1, W / 2, y - hh / 2 + 35 + s1 * 0.55, s1, INK, font='Anton')
    text(c, l2, W / 2, y + hh / 2 - 35 - s2 * 0.6, s2, acc, font='Anton', stroke=INK, sw=s2 * 0.1)

def stat_of(ep):
    for s in ep.get('story', []):
        if s.get('layout') == 'stat' and re.search(r'\d', s.get('big', '')) and len(s.get('big', '')) <= 8: return s
def prop_of(ep):
    for s in ep.get('story', []):
        if s.get('layout') == 'prop' and s.get('prop') in PROPS: return s['prop']
    return (ep.get('do') or {}).get('prop') if (ep.get('do') or {}).get('prop') in PROPS else None

def fits(ep):
    """the looks this episode has material for"""
    h = ep.get('hook') or {}; out = []
    if ep.get('pillar') == 'myth' or U(h.get('stamp')) in ('DEBUNKED', 'MYTH', 'BUSTED', 'FALSE'): out.append('myth')
    if h.get('bubble') and re.search(r"STOP SAYING|DON'?T SAY|NEVER SAY", U(h.get('top'))): out.append('quote')   # crossed-out words only for 'stop saying'
    if stat_of(ep): out.append('stat')
    if (ep.get('not') or {}).get('prop') and (ep.get('do') or {}).get('prop'): out.append('split')
    out.append('prop')
    return out

def style_of(ep, recent=()):
    """the look for this cover: the one the topic asks for (myth, stop saying) when it was not used lately, otherwise one the
    episode has material for, never the same as the last cover and, when possible, not one of the last two"""
    h = ep.get('hook') or {}; ok = fits(ep); recent = [r for r in recent if r][-2:]
    want = 'myth' if 'myth' in ok else ('quote' if U(h.get('top')).startswith('STOP SAYING') else None)
    if want and want not in recent: return want
    free = [x for x in ok if x not in recent and x != 'myth'] or [x for x in ok if x != (recent[-1] if recent else None) and x != 'myth'] or ok
    return free[int(hashlib.md5(ep.get('title', '').encode()).hexdigest(), 16) % len(free)]

# ------------------------------------------------------------------ the five looks (all on the video's own colours)
def s_stat(c, ep, a, b, g1):
    st = stat_of(ep); h = ep['hook']
    video_bg(c, W / 2, 720)
    two_lines(c, h.get('big') or ep['title'], W / 2, 240, 120, '#FFFFFF')
    glow(c, W / 2, 720, 440, (1, 1, 1), 0.9)
    big(c, st['big'], W / 2, 720, 430, RED, maxw=980, sw=30)
    tag(c, st.get('label') or st.get('headline'), W / 2, 1020, 58, b)
    brain(c, X(W / 2 - 170), 1420, 1.05, 0.3, 'shock', 'cheer', look=(0.5 * SIDE, -1))
    brain(c, X(W / 2 + 270), 1500, 0.7, 1.1, 'shock', 'cheer', look=(-SIDE, -1), skin=g1)
    brand(c)

def s_split(c, ep, a, b, g1):
    h = ep['hook']; n, d = ep['not'], ep['do']
    video_bg(c, W / 2, 800)
    box_head(c, h.get('top'), h.get('big'), 250, b)
    for x, side, ok in ((W * 0.25, n, False), (W * 0.75, d, True)):
        col = GREEN if ok else RED
        rrect(c, x - 205, 520, 410, 560, 40); fill_stroke(c, '#FFFFFF', stroke=col, lw=16)
        c.save(); c.translate(x, 740); c.scale(1.25, 1.25); prop_icon(c, side.get('prop', 'bulb') if side.get('prop') in PROPS else 'bulb', 0.4); c.restore()
        lab = U(side.get('prop_label')); text(c, lab, x, 975, fit(c, lab, 62, 360, 'Anton'), col, font='Anton', stroke=INK, sw=7)
        badge(c, x + 170, 540, 1.15, ok)
        tag(c, 'DO THIS' if ok else 'NOT THIS', x, 1150, 54, col)
    c.arc(W / 2, 790, 78, 0, 2 * math.pi); fill_stroke(c, GOLD, lw=10); text(c, 'VS', W / 2, 792, 78, INK, font='Anton')
    brain(c, W * 0.25, 1500, 0.8, 0.3, 'sad', 'hold', look=(1, -0.5), skin=g1)
    brain(c, W * 0.75, 1500, 0.8, 0.9, 'proud', 'cheer', look=(-1, -0.5))
    brand(c)

def s_myth(c, ep, a, b, g1):
    h = ep['hook']; acc = PAL['myth'][1]
    video_bg(c, W / 2, 790)
    tag(c, 'MYTH OR FACT?', W / 2, 190, 74, acc, rot=-0.03)
    two_lines(c, h.get('big') or ep['title'], W / 2, 390, 140, '#FFFFFF')
    glow(c, W / 2, 790, 330, (1, 1, 1), 0.9)
    icon(c, (ep.get('not') or {}).get('prop') or prop_of(ep) or 'bulb', W / 2, 790, 2.2)
    stamp(c, h.get('stamp') or 'BUSTED', W / 2, 1050, 150, RED, rot=-0.18 * SIDE, maxw=760)
    brain(c, W / 2, 1460, 1.1, 0.3, 'shock', 'shrug', look=(0, -1))
    brand(c)

def s_prop(c, ep, a, b, g1):
    h = ep['hook']; kind = prop_of(ep) or 'bulb'
    video_bg(c, W / 2, 700)
    glow(c, W / 2, 700, 430, (1, 1, 1), 0.95)
    icon(c, kind, W / 2, 700, 3.0)
    stamp(c, h.get('stamp'), X(W / 2 + 230), 360, 110, RED, rot=0.16 * SIDE, maxw=520)
    brain(c, 270, 1230, 0.9, 0.3, 'think', 'point', look=(1, -1))
    box_head(c, h.get('top'), h.get('big'), 1610, b)

def s_quote(c, ep, a, b, g1):
    h = ep['hook']; q = U(h.get('bubble') or h.get('big')).rstrip('!.') + '!'
    video_bg(c, W / 2, 1300)
    tag(c, U(h.get('top')) or 'STOP SAYING', W / 2, 220, 92, RED, rot=-0.03)
    c.save(); c.translate(W / 2, 640); c.rotate(-0.04 * SIDE)
    parts = wrap2(c, '"' + q + '"', 120, 860); sz = min(fit(c, p, 120, 860, 'Anton') for p in parts)
    hh = sz * 1.15 * len(parts) + 120
    rrect(c, -480, -hh / 2, 960, hh, 60); fill_stroke(c, '#FFFFFF', stroke=b, lw=14)
    c.move_to(-200 * SIDE, hh / 2 - 6); c.line_to(-280 * SIDE, hh / 2 + 110); c.line_to(-100 * SIDE, hh / 2 - 6); fill_stroke(c, '#FFFFFF', stroke=b, lw=12)
    c.rectangle(-210 if SIDE > 0 else 90, hh / 2 - 24, 120, 30); c.set_source_rgba(1, 1, 1, 1); c.fill()
    for j, p in enumerate(parts): text(c, p, 0, (j - (len(parts) - 1) / 2) * sz * 1.15, sz, BLUE, font='Anton')
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(-430, hh / 2 - 40); c.line_to(430, -hh / 2 + 40); c.set_source_rgba(*hexc(RED)); c.set_line_width(26); c.stroke()
    c.restore()
    stamp(c, h.get('stamp'), X(W / 2 + 230), 1000, 100, RED, rot=-0.16 * SIDE, maxw=520)
    brain(c, X(W / 2 - 150), 1380, 1.2, 0.3, 'sad', 'shrug', look=(0.5 * SIDE, -1))
    brain(c, X(W / 2 + 270), 1470, 0.78, 1.2, 'shock', 'cheer', look=(-SIDE, -1), skin=g1)
    brand(c)

LOOKS = {'stat': s_stat, 'split': s_split, 'myth': s_myth, 'prop': s_prop, 'quote': s_quote}
SIDE = 1
def X(x): return W / 2 + SIDE * (x - W / 2)       # mirrored placement for the flipped variant

def make(ep, out, look=None, recent=()):
    """draw the cover to out -> the look used. A look is drawn mirrored (characters, stamp, bubble on the other side) every
    other time, and never twice in a row, so covers next to each other never look the same"""
    global SIDE
    cast = ep.get('cast') or {}; g1 = cast.get('guest', 'blue') if cast.get('guest') in ('blue', 'yellow') else 'blue'
    a, b = PAL.get(ep.get('pillar'), ('#9BB8FF', '#5B5BD6'))
    look = look or style_of(ep, recent)
    SIDE = -1 if int(hashlib.md5((ep.get('title', '') + look).encode()).hexdigest(), 16) % 2 else 1
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    try: LOOKS[look](c, ep, a, b, g1)
    finally: SIDE = 1
    surf.write_to_png(out); return look
