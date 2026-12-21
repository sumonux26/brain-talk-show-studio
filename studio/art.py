"""Brain Talk Show v2 drawing helpers: easing, props drawn for the show (cupcake, drinks, balloons, confetti, meters,
thought bubbles, check rows, magnifier, music notes), the cream background, the hook banner and word captions."""
import math, random
import numpy as np
import cairocffi as cairo
from draw import brain as _brain, prop_icon, badge, rrect, fill_stroke, text, pill, fit, hexc, INK, back, ease, PROPS

W, H, FPS = 1080, 1920, 30
RED, GREEN, BLUE, PURPLE, GOLD = '#F2475E', '#35C46A', '#3D6BE0', '#7A4CE0', '#FFE14D'

def brain(c, x, y, s, *a, **k):
    if s > 0.01: _brain(c, x, y, s, *a, **k)
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, u): return a + (b - a) * u
def pop(t, t0, d=0.3): return back((t - t0) / d) if t >= t0 else 0.0

# ------------------------------------------------------------------ props drawn here
def cupcake(c, x, y, s, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-80, 0); c.line_to(80, 0); c.line_to(60, 110); c.line_to(-60, 110); c.close_path(); fill_stroke(c, '#FF9EC0', lw=8)
    for k in range(-2, 3): c.move_to(k * 30, 8); c.line_to(k * 24, 102); c.set_source_rgba(*hexc(INK, 0.35)); c.set_line_width(5); c.stroke()
    c.new_path(); c.arc(0, -10, 95, math.pi, 2 * math.pi); c.curve_to(95, 20, -95, 20, -95, -10); fill_stroke(c, '#FFF3E6', lw=8)
    c.new_path(); c.arc(0, -105, 22, 0, 2 * math.pi); fill_stroke(c, RED, lw=6)
    for k, (dx, dy, col) in enumerate(((-50, -40, BLUE), (30, -55, GREEN), (55, -20, GOLD), (-15, -30, PURPLE), (-60, -5, RED))):
        c.save(); c.translate(dx, dy); c.rotate(k); rrect(c, -12, -4, 24, 8, 4); c.set_source_rgba(*hexc(col)); c.fill(); c.restore()
    c.restore()
def cup(c, x, y, s, sugar):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-90, -110); c.line_to(90, -110); c.line_to(70, 120); c.line_to(-70, 120); c.close_path(); fill_stroke(c, '#FFFFFF', lw=9)
    c.move_to(-82, -60); c.line_to(82, -60); c.line_to(72, 110); c.line_to(-72, 110); c.close_path(); c.set_source_rgba(*hexc('#FF8A3D' if sugar else '#8FD3FF')); c.fill()
    c.move_to(40, -150); c.line_to(20, -40); c.set_source_rgba(*hexc(INK)); c.set_line_width(12); c.stroke()
    if sugar:
        for k in range(2): c.save(); c.translate(-30 + k * 50, -150 - k * 30); c.rotate(0.3 * k); rrect(c, -26, -26, 52, 52, 8); fill_stroke(c, '#FFFFFF', lw=6); c.restore()
    else: text(c, '0', 0, 40, 110, '#FFFFFF', font='Anton', stroke=INK, sw=10)
    c.restore()
def balloon(c, x, y, s, col, t, k):
    sw = math.sin(t * 2 + k) * 12
    c.move_to(x + sw, y + 95 * s); c.curve_to(x + sw - 20, y + 200 * s, x + sw + 20, y + 260 * s, x + sw, y + 330 * s); c.set_source_rgba(*hexc(INK)); c.set_line_width(4); c.stroke()
    c.save(); c.translate(x + sw, y); c.scale(s * 0.85, s); c.new_path(); c.arc(0, 0, 100, 0, 2 * math.pi); c.restore(); fill_stroke(c, col, lw=7)
    c.new_path(); c.arc(x + sw - 30 * s, y - 35 * s, 18 * s, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.6); c.fill()
def confetti(c, t, t0):
    if t < t0: return
    r = random.Random(3)
    for k in range(60):
        x = r.uniform(0, W); sp = r.uniform(250, 520); y = -50 + (t - t0) * sp + r.uniform(-400, 0)
        if y > H: continue
        c.save(); c.translate(x + 30 * math.sin(t * 3 + k), y); c.rotate(t * 4 + k); rrect(c, -10, -5, 20, 10, 3)
        c.set_source_rgba(*hexc([RED, BLUE, GOLD, GREEN, PURPLE][k % 5])); c.fill(); c.restore()
def vbar(c, x, y, h, lvl, col, label, a=1.0, pct=True):
    """a vertical meter that fills up to lvl (0..1) with its % on top"""
    if a <= 0.01: return
    c.save(); c.translate(x, y); c.scale(a, a)
    rrect(c, -55, -h, 110, h, 26); fill_stroke(c, '#FFFFFF', lw=8)
    if lvl > 0.02: rrect(c, -45, -h * lvl + 10 - 10, 90, h * lvl - 10, 20); c.set_source_rgba(*hexc(col)); c.fill()
    if pct: text(c, f'{int(round(lvl * 100))}%', 0, -h - 50, 60, col, font='Anton', stroke=INK, sw=8)
    else: text(c, '▲' if lvl >= 0.5 else '▼', 0, -h - 50, 60, col, stroke=INK, sw=6)
    text(c, label, 0, 50, 34, INK); c.restore()
def thought(c, x, y, s, q):
    if q <= 0.01: return
    c.save(); c.translate(x, y); c.scale(s * q, s * q)
    for dx, dy, r in ((-150, 170, 16), (-115, 125, 26)): c.new_path(); c.arc(dx, dy, r, 0, 2 * math.pi); fill_stroke(c, '#FFFFFF', lw=6)
    c.new_path()
    for k in range(9):
        a = k / 9 * 2 * math.pi; c.arc(math.cos(a) * 120, math.sin(a) * 85, 55, 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, 1); c.fill_preserve(); c.set_source_rgba(*hexc(INK)); c.set_line_width(7); c.stroke()
    c.new_path(); c.save(); c.scale(1.4, 1); c.arc(0, 0, 112, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, 1); c.fill()
    c.restore()
def check_row(c, x, y, icon_fn, label, q, ok):
    if q <= 0.01: return
    c.save(); c.translate(x, y); c.scale(q, q)
    rrect(c, -420, -95, 840, 190, 40); fill_stroke(c, '#FFFFFF', lw=8)
    c.save(); c.translate(-300, 0); icon_fn(c); c.restore()
    text(c, label, 30, 0, fit(c, label, 74, 440, 'Anton'), INK, font='Anton')
    if ok > 0: badge(c, 320, 0, back(ok / 0.3) * 0.9, True)
    c.restore()

# one soft colour per topic: the video background and its thumbnail share it
THEMES = {'cream': ('#FFF1D6', '#FFD2B0'), 'pink': ('#FFE8EF', '#FFB9CD'), 'blue': ('#E8F2FF', '#B3D2FF'), 'green': ('#EAF8E7', '#B5E3B0'),
          'peach': ('#FFEEDF', '#FFC29E'), 'lilac': ('#F1EBFF', '#CBB9FF'), 'yellow': ('#FFF8D6', '#FFE07D')}
TOPIC_THEME = {'love': 'pink', 'focus': 'blue', 'memory': 'blue', 'money': 'green', 'family': 'peach', 'people': 'peach',
               'stress': 'lilac', 'habits': 'lilac', 'myth': 'yellow', 'weird': 'yellow'}
THEME = ['cream']
def set_theme(pillar): THEME[0] = TOPIC_THEME.get(pillar, 'cream'); return THEME[0]

def bg(c, t):
    g = cairo.RadialGradient(W / 2, H * 0.42, 100, W / 2, H * 0.5, H * 0.75); a, b = THEMES[THEME[0]]
    g.add_color_stop_rgba(0, *hexc(a)); g.add_color_stop_rgba(1, *hexc(b)); c.set_source(g); c.paint()
    c.save(); c.translate(W / 2, 900); c.rotate(t * 0.05)
    for q in range(22):
        a0 = q / 22 * 2 * math.pi; c.move_to(0, 0); c.arc(0, 0, 2400, a0, a0 + math.pi / 22); c.close_path(); c.set_source_rgba(1, 1, 1, 0.22); c.fill()
    c.restore()
    c.set_source_rgba(1, 1, 1, 0.35); off = (t * 18) % 90
    for yy in range(-90, H + 90, 90):
        for xx in range(0, W + 90, 90): c.arc(xx + (45 if (yy // 90) % 2 else 0) - off, yy + off, 5, 0, 2 * math.pi); c.fill()

def magnifier(c, x, y, q):
    if q <= 0.01: return
    c.save(); c.translate(x, y); c.scale(q, q)
    c.move_to(95, 95); c.line_to(190, 190); c.set_source_rgba(*hexc(INK)); c.set_line_width(34); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.move_to(95, 95); c.line_to(190, 190); c.set_source_rgba(*hexc('#8A5530')); c.set_line_width(22); c.stroke()
    c.new_path(); c.arc(0, 0, 140, 0, 2 * math.pi); c.set_source_rgba(0.85, 0.95, 1, 0.25); c.fill_preserve(); c.set_source_rgba(*hexc(INK)); c.set_line_width(16); c.stroke()
    c.restore()
def note(c, x, y, s, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); c.new_path(); c.save(); c.scale(1.3, 1); c.arc(0, 0, 22, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*hexc(PURPLE, a)); c.fill(); c.rectangle(22, -90, 9, 90); c.fill(); c.restore()
def qtag(c, x, y, q):
    if q <= 0.01: return
    c.save(); c.translate(x, y); c.scale(q, q); rrect(c, -105, -140, 210, 280, 26); fill_stroke(c, '#E9DCC8', lw=8)
    text(c, '?', 0, 8, 190, PURPLE, font='Anton', stroke=INK, sw=10); c.restore()

FLOOR = 1430
def room(c, sc, t):
    """a soft room behind the people: lab for the study, living room for the moms, party room for the party"""
    if sc not in (1, 2, 3): return
    wall, floor = {1: ('#E4F3F7', '#CFE3EA'), 2: ('#FBE6D8', '#E9C9A6'), 3: ('#EFE4FB', '#DCC8F2')}[sc]
    c.rectangle(-200, -200, W + 400, FLOOR + 200); c.set_source_rgba(*hexc(wall)); c.fill()
    c.rectangle(-200, FLOOR - 40, W + 400, H); c.set_source_rgba(*hexc(floor)); c.fill()
    c.move_to(-200, FLOOR - 40); c.line_to(W + 200, FLOOR - 40); c.set_source_rgba(*hexc(INK, 0.25)); c.set_line_width(6); c.stroke()
    if sc == 1:     # lab: two shelves of bubbling flasks, kept low so the props above stay clear
        c.rectangle(-20, 1010, 300, 18); c.set_source_rgba(*hexc('#9FB7C2')); c.fill(); c.rectangle(800, 1010, 300, 18); c.fill()
        for k, (x, col) in enumerate(((40, '#7FE0B0'), (110, '#FF8FB1'), (180, '#FFD23F'), (860, '#8FB2FF'), (930, '#FF8A3D'), (1000, '#7FE0B0'))):
            c.move_to(x - 14, 930); c.line_to(x + 14, 930); c.line_to(x + 30, 1008); c.line_to(x - 30, 1008); c.close_path(); fill_stroke(c, col, lw=5)
            c.new_path(); c.arc(x, 1008 - 18 - 10 * math.sin(t * 3 + k), 5, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
    elif sc == 2:   # living room: a window, a picture, a lamp
        rrect(c, 60, 1000, 220, 250, 16); fill_stroke(c, '#BFE6FF', stroke='#C79B76', lw=12)
        c.move_to(170, 1000); c.line_to(170, 1250); c.move_to(60, 1125); c.line_to(280, 1125); c.set_source_rgba(*hexc('#C79B76')); c.set_line_width(10); c.stroke()
        rrect(c, 760, 1060, 70, 50, 8); fill_stroke(c, '#FFFFFF', stroke='#C79B76', lw=6)
        c.move_to(1000, FLOOR - 40); c.line_to(1000, 1050); c.set_source_rgba(*hexc('#8A6A50')); c.set_line_width(10); c.stroke()
        c.move_to(950, 1050); c.line_to(1050, 1050); c.line_to(1020, 970); c.line_to(980, 970); c.close_path(); fill_stroke(c, '#FFE9A6', lw=6)
    else:           # party room: a bunting garland and streamers
        for row, y0 in enumerate((260, 330)):
            c.move_to(-20, y0); c.curve_to(W * 0.3, y0 + 90, W * 0.7, y0 + 90, W + 20, y0); c.set_source_rgba(*hexc(INK, 0.6)); c.set_line_width(4); c.stroke()
            for k in range(9):
                x = 40 + k * 125 + row * 60; yy = y0 + 70 * math.sin(math.pi * x / W) * 1.0
                c.move_to(x - 34, yy); c.line_to(x + 34, yy); c.line_to(x, yy + 70); c.close_path(); fill_stroke(c, [RED, BLUE, GOLD, GREEN, PURPLE][(k + row) % 5], lw=4)

def walk_in(t, t0, x_from, x_to, d=0.9):
    """x position and walk phase for someone walking in from the side"""
    u = clamp((t - t0) / d); x = lerp(x_from, x_to, 1 - (1 - u) ** 2)
    return x, ((t - t0) * 11 if u < 1 else None), (1.0 if t >= t0 else 0.0)

def pad(n, T, SR):
    """a soft, warm chord bed: slow sine chords, no drums"""
    out = np.zeros(n, np.float32); bar = 4.0
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    for k in range(int(T / bar) + 1):
        s0 = int(k * bar * SR); m = min(n - s0, int((bar + 1.5) * SR))
        if m <= 0: break
        tt = np.arange(m) / SR; env = np.minimum(1, tt / 1.5) * np.clip((bar + 1.5 - tt) / 1.5, 0, 1)
        for f in chords[k % 4]:
            for det in (0.998, 1.002): out[s0:s0 + m] += (np.sin(2 * np.pi * f * det * tt) * env * 0.05).astype(np.float32)
    for k in range(int(T / 1.0)):   # a quiet music-box note every second
        s0 = int((k + 0.5) * SR); m = min(n - s0, int(0.9 * SR))
        if m <= 0: break
        tt = np.arange(m) / SR; f = [523.3, 659.3, 587.3, 784.0][k % 4]
        out[s0:s0 + m] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4) * 0.02).astype(np.float32)
    return out


def hook_banner(c, k, l1, l2, y=260, frame_col='#24124F'):
    if k <= 0.01: return
    l1, l2 = (l1 or '').upper(), (l2 or '').upper()
    c.push_group(); c.save(); c.translate(W / 2, y)
    s2 = fit(c, l2, 150, 900, 'Anton'); s1 = fit(c, l1, 96, 900, 'Anton') if l1 else 0
    hh = (s1 if l1 else 0) + s2 * 1.1 + 90; rrect(c, -480, -hh / 2, 960, hh, 40); fill_stroke(c, '#FFFFFF', stroke=frame_col, lw=14)
    if l1: text(c, l1, 0, -hh / 2 + 45 + s1 * 0.5, s1, INK, font='Anton')
    text(c, l2, 0, hh / 2 - 40 - s2 * 0.55, s2, RED, font='Anton', stroke=INK, sw=s2 * 0.1)
    c.restore(); c.pop_group_to_source(); c.paint_with_alpha(k)

def captions(c, beats, t, y=1665):
    """three words at a time, the spoken word in gold"""
    for l in beats:
        if not (l['a'] <= t < l['b'] + 0.1): continue
        ws = l['w']
        for g0 in range(0, len(ws), 3):
            g = ws[g0:g0 + 3]
            if g[0][1] <= t < (ws[g0 + 3][1] if g0 + 3 < len(ws) else l['b'] + 0.1):
                c.save(); c.translate(W / 2, y); c.select_font_face('Anton'); c.set_font_size(92)
                us = [w.upper() for w, _, _ in g]; sp = 26; wid = [c.text_extents(u)[4] for u in us]; tot = sum(wid) + sp * (len(us) - 1)
                k = min(1.0, 980 / max(1, tot)); c.scale(k, k); x = -tot / 2
                for (w, s0, e0), u, wd in zip(g, us, wid):
                    text(c, u, x, 0, 92, GOLD if s0 <= t < e0 + 0.05 else '#FFFFFF', font='Anton', anchor='l', stroke=INK, sw=16); x += wd + sp
                c.restore(); return

def moon(c, x, y, q):
    if q <= 0.01: return
    c.save(); c.translate(x, y); c.scale(q, q); c.push_group(); c.new_path(); c.arc(0, 0, 90, 0, 2 * math.pi); fill_stroke(c, GOLD, lw=8)
    c.set_operator(cairo.OPERATOR_CLEAR); c.new_path(); c.arc(50, -35, 78, 0, 2 * math.pi); c.fill(); c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source(); c.paint(); c.restore()

def speech(c, x, y, txt_, q, col=RED):
    if q <= 0.01 or not txt_: return
    txt_ = txt_.upper(); c.save(); c.translate(x, y); c.scale(q, q)
    sz = fit(c, txt_, 58, 380, 'Anton'); c.select_font_face('Anton'); c.set_font_size(sz); w = c.text_extents(txt_)[4] + 70
    rrect(c, -w / 2, -70, w, 140, 40); fill_stroke(c, '#FFFFFF', lw=8)
    c.move_to(-20, 66); c.line_to(10, 130); c.line_to(50, 66); fill_stroke(c, '#FFFFFF', lw=7); c.rectangle(-25, 52, 80, 26); c.set_source_rgba(1, 1, 1, 1); c.fill()
    text(c, txt_, 0, 0, sz, col, font='Anton'); c.restore()
