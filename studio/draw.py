"""Drawing kit for the Brain Talk Show look: the brain characters, props and text helpers (cairo, 1080x1920)."""
import math
import numpy as np
import cairocffi as cairo

W, H = 1080, 1920

def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def back(u):  # ease-out-back (overshoot pop)
    u = min(1, max(0, u)); c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def hexc(h, a=1.0): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

INK = '#3B1F3A'

# ------------------------------------------------------------------ drawing helpers
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def fill_stroke(c, fill, stroke=INK, lw=8):
    c.set_source_rgba(*hexc(fill)); c.fill_preserve(); c.set_source_rgba(*hexc(stroke)); c.set_line_width(lw); c.stroke()

def text(c, s, x, y, size, color='#FFFFFF', font='Inter Black', anchor='c', stroke=None, sw=10, alpha=1.0):
    c.select_font_face(font); c.set_font_size(size)
    xb, yb, tw, th, xa, ya = c.text_extents(s)
    ox = {'c': -tw / 2 - xb, 'l': -xb, 'r': -tw - xb}[anchor]
    c.move_to(x + ox, y - yb - th / 2); c.text_path(s)
    if stroke: c.set_source_rgba(*hexc(stroke, alpha)); c.set_line_width(sw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*hexc(color, alpha)); c.fill()
    return tw

def pill(c, s, x, y, size, bg, fg='#FFFFFF', scale=1.0, alpha=1.0):
    if scale <= 0.01: return
    c.save(); c.translate(x, y); c.scale(scale, scale)
    c.select_font_face('Inter Black'); c.set_font_size(size)
    tw = c.text_extents(s)[2]; pw, ph = tw + size * 1.0, size * 1.6
    rrect(c, -pw / 2, -ph / 2, pw, ph, ph / 2); c.set_source_rgba(*hexc(bg, alpha)); c.fill_preserve()
    c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(7); c.stroke()
    text(c, s, 0, 0, size, fg, alpha=alpha); c.restore()

# ------------------------------------------------------------------ the mascot
LOBES = [(-120, -40, 95), (-60, -105, 95), (30, -120, 100), (110, -70, 95), (140, 20, 85), (90, 85, 90),
         (-5, 105, 95), (-100, 80, 90), (-150, 15, 80), (0, -10, 120)]
SKINS = {'pink': ('#FFB3C6', '#FF7FA2', '#E05A84', '#FFC2D1'), 'blue': ('#BFE3FF', '#7CC0FF', '#4F95D9', '#CFEAFF'), 'yellow': ('#FFE7A3', '#FFC94D', '#D99A1E', '#FFEFC2')}
def brain(c, x, y, s, tt, mood='happy', pose='idle', look=(0, 0), squash=1.0, talk=0.0, skin='pink', mic=False):
    bob = math.sin(tt * 2 * math.pi * 1.4) * 9
    # ground shadow (does not bob)
    c.save(); c.translate(x, y + 245 * s); c.scale(1, 0.16); c.arc(0, 0, 175 * s * (1 - bob / 200), 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*hexc(INK, 0.16)); c.fill()
    c.save(); c.translate(x, y + bob); c.scale(s * (2 - squash), s * squash)
    # legs
    for lx in (-55, 55):
        c.move_to(lx, 150); c.line_to(lx + (6 if lx > 0 else -6), 215); c.set_source_rgba(*hexc(INK)); c.set_line_width(14)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        c.save(); c.translate(lx + (16 if lx > 0 else -16), 222); c.scale(1.6, 1); c.arc(0, 0, 17, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*hexc('#5B8DEF')); c.fill_preserve(); c.set_source_rgba(*hexc(INK)); c.set_line_width(6); c.stroke()
    # arms
    wave = math.sin(tt * 2 * math.pi * 2.2)
    arms = {'idle': [(-185, 40, -265, 150), (185, 40, 265, 150)],
            'wave': [(-185, 40, -265, 150), (185, 0, 290, -140 + wave * 30)],
            'point': [(-185, 40, -265, 150), (185, 0, 320, -80)],
            'hold': [(-180, 60, -150, 200), (180, 60, 150, 200)],
            'cheer': [(-180, 0, -290, -150 - wave * 18), (180, 0, 290, -150 + wave * 18)],
            'shrug': [(-180, 30, -300, -20), (180, 30, 300, -20)]}[pose]
    for ax, ay, hx, hy in arms:
        c.move_to(ax, ay); c.curve_to((ax + hx) / 2, ay + 10, (ax + hx) / 2, hy, hx, hy)
        c.set_source_rgba(*hexc(INK)); c.set_line_width(14); c.stroke()
        c.arc(hx, hy, 22, 0, 2 * math.pi); fill_stroke(c, SKINS[skin][3], lw=6)
    if mic:
        hx, hy = arms[1][2], arms[1][3]
        c.save(); c.translate(hx, hy - 10); c.rotate(-0.35)
        rrect(c, -12, -10, 24, 90, 10); fill_stroke(c, '#3A3550', lw=5)
        c.arc(0, -30, 30, 0, 2 * math.pi); fill_stroke(c, '#B9B9C9', lw=6)
        c.set_source_rgba(*hexc('#8A8AA0')); c.set_line_width(3)
        for q in range(-20, 25, 10): c.move_to(q, -55); c.line_to(q, -5); c.stroke()
        c.restore()
    # body: outline pass then fill pass gives one clean union outline
    c.set_source_rgba(*hexc(INK))
    for bx, by, r in LOBES: c.arc(bx, by, r + 9, 0, 2 * math.pi); c.fill()
    grad = cairo.LinearGradient(0, -220, 0, 200); grad.add_color_stop_rgba(0, *hexc(SKINS[skin][0])); grad.add_color_stop_rgba(1, *hexc(SKINS[skin][1]))
    c.set_source(grad)
    for bx, by, r in LOBES: c.arc(bx, by, r, 0, 2 * math.pi); c.fill()
    # folds
    c.set_source_rgba(*hexc(SKINS[skin][2])); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for p in [((-150, -40), (-110, -80), (-70, -40), (-40, -80)), ((40, -150), (70, -110), (110, -140), (140, -100)),
              ((120, 60), (150, 90), (120, 120), (90, 140)), ((-150, 70), (-120, 110), (-80, 100), (-60, 140)),
              ((0, -175), (-10, -140), (10, -120), (0, -95))]:
        c.move_to(*p[0]); c.curve_to(*p[1], *p[2], *p[3]); c.stroke()
    # soft shine
    c.save(); c.translate(-95, -125); c.rotate(-0.5); c.scale(1.6, 0.8); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, 0.32); c.fill()
    # face
    blink = 1.0
    ph = (tt % 3.7) / 3.7
    if ph > 0.96: blink = 0.12
    if mood == 'sleepy': blink = min(blink, 0.38)
    for ex in (-62, 62):
        c.save(); c.translate(ex, 0); c.scale(1, blink); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore()
        fill_stroke(c, '#FFFFFF', lw=6)
        if blink > 0.3:
            c.arc(ex + look[0] * 12, look[1] * 10 + 4, 19 if mood != 'shock' else 13, 0, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.fill()
            c.arc(ex + look[0] * 12 + 7, look[1] * 10 - 4, 6, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 1); c.fill()
    # brows
    c.set_source_rgba(*hexc(INK)); c.set_line_width(9)
    dy, sl = {'happy': (0, 0), 'shock': (-18, 0), 'sad': (0, 12), 'sleepy': (8, 0), 'proud': (-10, 0), 'think': (0, -6)}.get(mood, (0, 0))
    for ex in (-62, 62):
        sg = 1 if ex > 0 else -1; inner, outer = ex - 32 * sg, ex + 32 * sg
        c.move_to(outer, -62 + dy); c.line_to(inner, -62 + dy - sl); c.stroke()
    # cheeks
    for ex in (-105, 105):
        c.save(); c.translate(ex, 55); c.scale(1.4, 0.8); c.arc(0, 0, 18, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*hexc('#FF5C8A', 0.55)); c.fill()
    # mouth (opens with the voice)
    c.set_line_width(9); c.set_source_rgba(*hexc(INK))
    if mood == 'shock':
        c.save(); c.translate(0, 75); c.scale(0.8, 1.1 + 0.3 * talk); c.arc(0, 0, 26, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#B5304F', lw=8)
    elif mood == 'sleepy':
        c.move_to(-25, 78); c.line_to(25, 78); c.stroke()
    elif talk > 0.06:
        hh = 12 + 46 * talk; ww = 44 + 8 * talk
        y0 = 62 if mood != 'sad' else 70
        c.move_to(-ww, y0); c.curve_to(-ww * 0.7, y0 + hh * 1.3, ww * 0.7, y0 + hh * 1.3, ww, y0)
        c.curve_to(ww * 0.5, y0 - (6 if mood != 'sad' else -4), -ww * 0.5, y0 - (6 if mood != 'sad' else -4), -ww, y0); c.close_path()
        fill_stroke(c, '#B5304F', lw=8)
        c.save(); c.translate(0, y0 + hh * 0.75); c.scale(1, 0.5); c.arc(0, 0, ww * 0.45, math.pi, 2 * math.pi); c.restore()
        c.set_source_rgba(*hexc('#FF7A95')); c.fill()
    elif mood in ('happy', 'proud'):
        c.move_to(-42, 58); c.curve_to(-25, 100, 25, 100, 42, 58); c.close_path()
        fill_stroke(c, '#B5304F', lw=8)
    elif mood == 'sad':
        c.move_to(-35, 90); c.curve_to(-15, 62, 15, 62, 35, 90); c.stroke()
    else:
        c.move_to(-30, 70); c.curve_to(-10, 85, 10, 85, 30, 70); c.stroke()
    c.restore()

# ------------------------------------------------------------------ props
def book(c, x, y, s, open_=True, hi=False):
    c.save(); c.translate(x, y); c.scale(s, s)
    for sg in (-1, 1):
        c.move_to(0, -70); c.curve_to(sg * 60, -95, sg * 130, -90, sg * 160, -75); c.line_to(sg * 160, 80); c.curve_to(sg * 130, 65, sg * 60, 70, 0, 95); c.close_path()
        fill_stroke(c, '#FFFFFF', lw=7)
        for j in range(5):
            yy = -45 + j * 25; c.move_to(sg * 30, yy); c.line_to(sg * 135, yy - 5)
            c.set_source_rgba(*hexc('#C9B8D6')); c.set_line_width(6); c.stroke()
            if hi and j in (1, 2, 3):
                c.move_to(sg * 30, yy); c.line_to(sg * 135, yy - 5); c.set_source_rgba(*hexc('#FFE14D', 0.75)); c.set_line_width(16); c.stroke()
    c.restore()

def badge(c, x, y, s, ok):
    if s <= 0.01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.arc(0, 0, 70, 0, 2 * math.pi); fill_stroke(c, '#35C46A' if ok else '#F2475E', lw=8)
    c.set_source_rgba(1, 1, 1, 1); c.set_line_width(18); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if ok: c.move_to(-30, 2); c.line_to(-8, 26); c.line_to(32, -24)
    else: c.move_to(-26, -26); c.line_to(26, 26); c.move_to(26, -26); c.line_to(-26, 26)
    c.stroke(); c.restore()

def curve_graph(c, x, y, prog, alpha=1.0):
    w, h = 640, 380
    c.save(); c.translate(x - w / 2, y - h / 2)
    rrect(c, -30, -40, w + 60, h + 110, 36); c.set_source_rgba(*hexc('#FFFFFF', 0.92 * alpha)); c.fill_preserve()
    c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(7); c.stroke()
    c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(7)
    c.move_to(40, 0); c.line_to(40, h); c.line_to(w, h); c.stroke()
    pts = [(40 + (w - 60) * u, h - (h - 30) * (0.28 + 0.72 * math.exp(-5.2 * u))) for u in np.linspace(0, 1, 60)]
    n = max(2, int(len(pts) * prog))
    c.move_to(*pts[0])
    for p in pts[1:n]: c.line_to(*p)
    c.set_source_rgba(*hexc('#F2475E', alpha)); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.arc(*pts[n - 1], 14, 0, 2 * math.pi); c.set_source_rgba(*hexc('#F2475E', alpha)); c.fill()
    text(c, '100%', 40, -2, 34, INK, anchor='l', alpha=alpha)
    if prog > 0.9: text(c, '1/3 left', w - 20, h - 120, 40, '#F2475E', anchor='r', alpha=alpha)
    text(c, 'MEMORY', 70, 40, 30, '#8A7A95', anchor='l', alpha=alpha)
    text(c, '1 DAY', w - 30, h + 40, 32, '#8A7A95', anchor='r', alpha=alpha)
    c.restore()

def test_paper(c, x, y, s, prog):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -150, -190, 300, 380, 24); fill_stroke(c, '#FFFFFF', lw=7)
    text(c, 'QUIZ', 0, -140, 48, INK)
    for j in range(3):
        yy = -70 + j * 85
        text(c, f'{j + 1}.', -115, yy, 36, '#8A7A95', anchor='l')
        ln = max(0, min(1, prog * 3 - j))
        if ln > 0:
            c.move_to(-70, yy + 6)
            for q in np.linspace(0, ln, 12)[1:]: c.line_to(-70 + 180 * q, yy + 6 + math.sin(q * 20) * 7)
            c.set_source_rgba(*hexc('#3D6BE0')); c.set_line_width(7); c.stroke()
    # pencil at the writing tip
    j = min(2, int(prog * 3)); q = max(0, min(1, prog * 3 - j))
    px, py = -70 + 180 * q, -70 + j * 85
    c.save(); c.translate(px + 20, py - 50); c.rotate(0.55)
    rrect(c, -14, -90, 28, 110, 6); fill_stroke(c, '#FFC94D', lw=5)
    c.move_to(-14, 20); c.line_to(0, 48); c.line_to(14, 20); c.close_path(); fill_stroke(c, '#F5DEB3', lw=5)
    c.restore(); c.restore()

def bulb(c, x, y, s, glow):
    if s <= 0.01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    if glow > 0:
        rg = cairo.RadialGradient(0, 0, 10, 0, 0, 150); rg.add_color_stop_rgba(0, 1, 0.92, 0.4, 0.6 * glow); rg.add_color_stop_rgba(1, 1, 0.92, 0.4, 0)
        c.set_source(rg); c.arc(0, 0, 150, 0, 2 * math.pi); c.fill()
    c.arc(0, -10, 55, math.radians(140), math.radians(40)); c.line_to(22, 55); c.line_to(-22, 55); c.close_path(); fill_stroke(c, '#FFE14D', lw=7)
    rrect(c, -24, 55, 48, 30, 8); fill_stroke(c, '#B9B9C9', lw=6)
    c.restore()

def bars(c, x, y, prog, alpha):
    data = [('TESTED', 61, '#35C46A'), ('RE-READ', 40, '#F2475E')]
    c.save(); c.translate(x, y)
    rrect(c, -330, -330, 660, 560, 36); c.set_source_rgba(*hexc('#FFFFFF', 0.92 * alpha)); c.fill_preserve()
    c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(7); c.stroke()
    text(c, 'REMEMBERED AFTER 1 WEEK', 0, -280, 34, INK, alpha=alpha)
    for i, (lab, v, col) in enumerate(data):
        bx = -160 + i * 320; hh = 380 * v / 70 * ease(prog - i * 0.15)
        if hh > 2:
            rrect(c, bx - 85, 150 - hh, 170, hh, 18); c.set_source_rgba(*hexc(col, alpha)); c.fill_preserve()
            c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(7); c.stroke()
            text(c, f'{int(v * min(1, ease(prog - i * 0.15)))}%', bx, 150 - hh - 45, 64, col, stroke=INK, sw=8, alpha=alpha)
        text(c, lab, bx, 195, 36, INK, alpha=alpha)
    c.restore()

def calendar(c, x, y, s, lab, done):
    if s <= 0.01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -105, -110, 210, 220, 26); fill_stroke(c, '#FFFFFF', lw=7)
    c.new_path(); rrect(c, -105, -110, 210, 62, 26); c.set_source_rgba(*hexc('#F2475E')); c.fill()
    c.rectangle(-105, -70, 210, 22); c.fill()
    c.set_source_rgba(*hexc(INK)); c.set_line_width(7); rrect(c, -105, -110, 210, 220, 26); c.stroke()
    n, unit = lab.split(' ')
    text(c, n, 0, 15, 92, INK); text(c, unit, 0, 80, 30, '#8A7A95')
    if done: badge(c, 85, -95, 0.55, True)
    c.restore()

def zzz(c, x, y, tt):
    for k in range(3):
        ph = (tt * 0.8 + k / 3) % 1
        text(c, 'z', x + ph * 70, y - ph * 160, 40 + 30 * k, '#7A68C9', alpha=max(0, 1 - ph))

def phone(c, x, y, s, rot=0.0, face_down=False, glow=1.0, notifs=0, tt=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -85, -160, 170, 320, 30); fill_stroke(c, '#2B2340', lw=8)
    if not face_down:
        g = cairo.LinearGradient(0, -140, 0, 140); g.add_color_stop_rgba(0, *hexc('#6FA8FF')); g.add_color_stop_rgba(1, *hexc('#8E6CFF'))
        rrect(c, -70, -140, 140, 280, 20); c.set_source(g); c.fill()
        for j in range(3):
            rrect(c, -55, -110 + j * 70, 110, 50, 14); c.set_source_rgba(1, 1, 1, 0.85); c.fill()
            c.arc(-32, -85 + j * 70, 13, 0, 2 * math.pi); c.set_source_rgba(*hexc(['#F2475E', '#35C46A', '#FFB020'][j])); c.fill()
        if glow > 0:
            rg = cairo.RadialGradient(0, 0, 40, 0, 0, 260); rg.add_color_stop_rgba(0, 0.6, 0.7, 1, 0.35 * glow); rg.add_color_stop_rgba(1, 0.6, 0.7, 1, 0)
            c.set_source(rg); c.arc(0, 0, 260, 0, 2 * math.pi); c.fill()
    else:
        c.arc(0, -100, 14, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.35); c.fill()
    for j in range(notifs):  # red notification dots popping out
        ph = (tt * 1.1 + j * 0.37) % 1
        nx, ny = 70 + j * 18 + ph * 40, -150 - ph * 140 - j * 20
        c.arc(nx, ny, 26 * (1 - ph * 0.3), 0, 2 * math.pi); c.set_source_rgba(*hexc('#F2475E', 1 - ph)); c.fill()
        text(c, str(j + 1), nx, ny, 28, '#FFFFFF', alpha=1 - ph)
    c.restore()

def icon(c, kind, x, y, s, col):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*hexc(col))
    if kind == 'heart':
        c.move_to(0, 30); c.curve_to(-60, -10, -30, -55, 0, -25); c.curve_to(30, -55, 60, -10, 0, 30); c.close_path(); fill_stroke(c, col, lw=6)
    elif kind == 'bell':
        c.move_to(-35, 20); c.curve_to(-30, -50, 30, -50, 35, 20); c.close_path(); fill_stroke(c, col, lw=6)
        c.arc(0, 28, 9, 0, 2 * math.pi); fill_stroke(c, col, lw=5)
    elif kind == 'chat':
        rrect(c, -40, -32, 80, 56, 18); fill_stroke(c, col, lw=6)
        c.move_to(-10, 22); c.line_to(-22, 42); c.line_to(6, 24); fill_stroke(c, col, lw=5)
    else:  # number badge
        c.arc(0, 0, 36, 0, 2 * math.pi); fill_stroke(c, col, lw=6); text(c, '9+', 0, 0, 30, '#FFFFFF')
    c.restore()

def slot_machine(c, x, y, s, tt, spin):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -260, -200, 520, 400, 40); fill_stroke(c, '#FFB020', lw=9)
    rrect(c, -220, -120, 440, 220, 24); fill_stroke(c, '#FFFFFF', lw=7)
    kinds = [('heart', '#F2475E'), ('bell', '#FFC94D'), ('chat', '#5B8DEF'), ('num', '#F2475E')]
    for r in range(3):
        rx = -145 + r * 145
        c.save(); rrect(c, rx - 62, -112, 124, 204, 16); c.clip()
        off = (tt * (9 - r * 2) * spin) % 1 if spin > 0 else 0
        idx = int(tt * (9 - r * 2) * spin) if spin > 0 else r
        for q in (-1, 0, 1):
            k = kinds[(idx + q + r) % 4]; icon(c, k[0], rx, -10 + (q + off) * 150, 1.1, k[1])
        c.restore()
        if r < 2: c.move_to(rx + 72, -110); c.line_to(rx + 72, 90); c.set_source_rgba(*hexc('#D8CFE6')); c.set_line_width(6); c.stroke()
    text(c, 'JACKPOT?', 0, -160, 40, INK)
    c.move_to(260, -40); c.line_to(320, -40); c.line_to(320, -150 + 60 * spin); c.set_source_rgba(*hexc(INK)); c.set_line_width(12); c.stroke()
    c.arc(320, -160 + 60 * spin, 28, 0, 2 * math.pi); fill_stroke(c, '#F2475E', lw=7)
    c.restore()

def desk(c, x, y, w):
    rrect(c, x - w / 2, y, w, 40, 14); fill_stroke(c, '#C98B5A', lw=8)
    for lx in (x - w / 2 + 50, x + w / 2 - 50):
        c.rectangle(lx - 14, y + 40, 28, 220); fill_stroke(c, '#A86E42', lw=7)

def door(c, x, y, s, openness):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -130, -300, 260, 600, 18); fill_stroke(c, '#5B4A7A', lw=9)
    c.rectangle(-110, -280, 220, 580); c.set_source_rgba(*hexc('#2B2340')); c.fill()
    dw = 220 * (1 - 0.75 * openness)
    c.rectangle(-110, -280, dw, 580); fill_stroke(c, '#9C7BD6', lw=7)
    c.arc(-110 + dw - 30, 20, 14, 0, 2 * math.pi); fill_stroke(c, '#FFC94D', lw=5)
    c.restore()

def meter(c, x, y, w, lvl, label, alpha=1.0):
    h = 90
    rrect(c, x - w / 2 - 10, y - 10, w + 20, h + 20, 30); c.set_source_rgba(*hexc('#FFFFFF', alpha)); c.fill_preserve(); c.set_source_rgba(*hexc(INK, alpha)); c.set_line_width(8); c.stroke()
    col = '#35C46A' if lvl > 0.7 else ('#FFB020' if lvl > 0.45 else '#F2475E')
    if lvl > 0.02: rrect(c, x - w / 2, y, w * lvl, h, 22); c.set_source_rgba(*hexc(col, alpha)); c.fill()
    text(c, f'{label} {int(round(lvl * 100))}%', x, y + h / 2, 48, '#FFFFFF', stroke=INK, sw=9, alpha=alpha)

def sparkles(c, tt):
    for j in range(9):
        px = (j * 137 + tt * (12 + j * 3)) % (W + 100) - 50; py = 160 + (j * 211) % 1500 + math.sin(tt + j) * 20
        r = 9 + (j % 3) * 5; c.save(); c.translate(px, py); c.rotate(tt * 0.6 + j)
        c.move_to(0, -r * 2); c.line_to(r * 0.5, -r * 0.5); c.line_to(r * 2, 0); c.line_to(r * 0.5, r * 0.5); c.line_to(0, r * 2)
        c.line_to(-r * 0.5, r * 0.5); c.line_to(-r * 2, 0); c.line_to(-r * 0.5, -r * 0.5); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.45); c.fill(); c.restore()

# ------------------------------------------------------------------ captions (word by word)

# ------------------------------------------------------------------ text that always fits
def fit(c, s, size, maxw, font='Inter Black'):
    """largest size <= `size` at which `s` is at most `maxw` wide"""
    c.select_font_face(font); c.set_font_size(size); w = c.text_extents(s)[4]
    return size if w <= maxw else max(18, size * maxw / max(1, w))

def wrap2(c, s, size, maxw, font='Anton'):
    """split into at most two lines when one line would get too small"""
    if fit(c, s, size, maxw, font) >= size * 0.72 or ' ' not in s: return [s]
    ws = s.split(); best = None
    for i in range(1, len(ws)):
        a, b = ' '.join(ws[:i]), ' '.join(ws[i:])
        m = max(len(a), len(b))
        if best is None or m < best[0]: best = (m, [a, b])
    return best[1]

def arrow(c, x0, y0, x1, y1, col, w=16):
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgba(*hexc(col)); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    a = math.atan2(y1 - y0, x1 - x0)
    c.move_to(x1 + math.cos(a) * 18, y1 + math.sin(a) * 18)
    c.line_to(x1 + math.cos(a + 2.5) * 50, y1 + math.sin(a + 2.5) * 50); c.line_to(x1 + math.cos(a - 2.5) * 50, y1 + math.sin(a - 2.5) * 50)
    c.close_path(); c.fill()

# ------------------------------------------------------------------ prop icons (drawn in a 200x200 box around 0,0)
PROPS = ['phone', 'heart', 'broken_heart', 'coin', 'clock', 'chat', 'gift', 'bed', 'book', 'bulb', 'calendar', 'trophy',
         'house', 'cup', 'bag', 'puzzle_easy', 'puzzle_hard', 'test', 'dumbbell', 'storm', 'moon', 'star', 'ring', 'card']

def _poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()

def prop_icon(c, kind, tt=0.0):
    if kind == 'phone':
        phone(c, 0, 0, 0.55, tt=tt)
    elif kind in ('heart', 'broken_heart'):
        c.save(); c.scale(2.2, 2.2); c.translate(0, 5)
        c.move_to(0, 30); c.curve_to(-60, -10, -30, -55, 0, -25); c.curve_to(30, -55, 60, -10, 0, 30); c.close_path()
        fill_stroke(c, '#F2475E', lw=4); c.restore()
        if kind == 'broken_heart':
            c.move_to(0, -50); c.line_to(-18, -10); c.line_to(14, 15); c.line_to(-6, 70)
            c.set_source_rgba(*hexc(INK)); c.set_line_width(10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    elif kind == 'coin':
        for j in range(3):
            c.save(); c.translate(-20 + j * 20, 40 - j * 45); c.scale(1, 0.45); c.arc(0, 0, 75, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#FFC94D', lw=7)
        text(c, '$', 20, -50, 64, '#D99A1E', font='Anton')
    elif kind == 'clock':
        c.arc(0, 0, 85, 0, 2 * math.pi); fill_stroke(c, '#FFFFFF', lw=10)
        for k in range(12):
            a = k * math.pi / 6; c.move_to(math.cos(a) * 68, math.sin(a) * 68); c.line_to(math.cos(a) * 78, math.sin(a) * 78)
        c.set_source_rgba(*hexc(INK)); c.set_line_width(6); c.stroke()
        a = tt * 2.0
        c.move_to(0, 0); c.line_to(math.cos(a - 1.57) * 58, math.sin(a - 1.57) * 58); c.set_line_width(9); c.stroke()
        c.move_to(0, 0); c.line_to(math.cos(a / 12 - 0.5) * 38, math.sin(a / 12 - 0.5) * 38); c.set_line_width(12); c.stroke()
    elif kind == 'chat':
        rrect(c, -95, -75, 150, 100, 30); fill_stroke(c, '#7CC0FF', lw=7); c.move_to(-60, 22); c.line_to(-75, 60); c.line_to(-30, 25); fill_stroke(c, '#7CC0FF', lw=6)
        rrect(c, -20, -5, 120, 85, 28); fill_stroke(c, '#FFFFFF', lw=7)
        for k in range(3): c.arc(10 + k * 30, 37, 8, 0, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.fill()
    elif kind == 'gift':
        rrect(c, -80, -30, 160, 110, 10); fill_stroke(c, '#F2475E', lw=7); rrect(c, -90, -65, 180, 40, 10); fill_stroke(c, '#FF7FA2', lw=7)
        c.rectangle(-14, -65, 28, 145); fill_stroke(c, '#FFC94D', lw=5)
        for sg in (-1, 1):
            c.save(); c.translate(sg * 28, -82); c.rotate(sg * 0.5); c.scale(1.4, 0.8); c.arc(0, 0, 22, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#FFC94D', lw=5)
    elif kind == 'bed':
        rrect(c, -95, 0, 190, 50, 12); fill_stroke(c, '#9C7BD6', lw=7); rrect(c, -95, -60, 30, 130, 8); fill_stroke(c, '#5B4A7A', lw=7)
        rrect(c, -60, -25, 60, 30, 14); fill_stroke(c, '#FFFFFF', lw=6); rrect(c, -10, -18, 105, 22, 10); fill_stroke(c, '#7CC0FF', lw=6)
        zzz(c, 40, -60, tt)
    elif kind == 'book':
        book(c, 0, 0, 0.6)
    elif kind == 'bulb':
        bulb(c, 0, 10, 0.55, 0.6 + 0.4 * math.sin(tt * 4) ** 2)
    elif kind == 'calendar':
        calendar(c, 0, 0, 0.55, '21 DAYS', True)
    elif kind == 'trophy':
        c.move_to(-60, -80); c.line_to(60, -80); c.curve_to(60, 10, 20, 30, 0, 30); c.curve_to(-20, 30, -60, 10, -60, -80); c.close_path(); fill_stroke(c, '#FFC94D', lw=7)
        for sg in (-1, 1): c.arc(sg * 70, -45, 28, 0, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.set_line_width(9); c.stroke()
        c.rectangle(-14, 30, 28, 30); fill_stroke(c, '#D99A1E', lw=6); rrect(c, -55, 60, 110, 30, 8); fill_stroke(c, '#5B4A7A', lw=6)
    elif kind == 'house':
        _poly(c, [(-95, -10), (0, -95), (95, -10)]); fill_stroke(c, '#F2475E', lw=7)
        c.rectangle(-70, -10, 140, 100); fill_stroke(c, '#FFE7A3', lw=7); rrect(c, -18, 30, 36, 60, 6); fill_stroke(c, '#9C7BD6', lw=6)
        c.arc(0, -10, 0, 0, 0)
    elif kind == 'cup':
        rrect(c, -60, -40, 120, 120, 18); fill_stroke(c, '#FFFFFF', lw=7); c.arc(70, 20, 28, -1.5, 1.5); c.set_source_rgba(*hexc(INK)); c.set_line_width(9); c.stroke()
        for k in range(3):
            x = -30 + k * 30; c.move_to(x, -55); c.curve_to(x - 15, -75, x + 15, -90, x, -110 + math.sin(tt * 3 + k) * 5)
            c.set_source_rgba(*hexc(INK, 0.5)); c.set_line_width(6); c.stroke()
        rrect(c, -48, -30, 96, 20, 8); c.set_source_rgba(*hexc('#8A5A3C')); c.fill()
    elif kind == 'bag':
        rrect(c, -75, -40, 150, 130, 16); fill_stroke(c, '#FF7FA2', lw=7)
        c.arc(0, -40, 40, math.pi, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.set_line_width(9); c.stroke()
        text(c, 'SALE', 0, 25, 40, '#FFFFFF', font='Anton', stroke=INK, sw=6)
    elif kind in ('puzzle_easy', 'puzzle_hard'):
        n = 2 if kind == 'puzzle_easy' else 4; cell = 180 / n
        for i in range(n):
            for j in range(n):
                rrect(c, -90 + i * cell + 4, -90 + j * cell + 4, cell - 8, cell - 8, 8)
                c.set_source_rgba(*hexc(['#FFB3C6', '#BFE3FF', '#FFE7A3', '#C2EFD0'][(i + j) % 4])); c.fill()
    elif kind == 'test':
        test_paper(c, 0, 0, 0.5, 1.0)
    elif kind == 'dumbbell':
        rrect(c, -80, -10, 160, 20, 8); fill_stroke(c, '#B9B9C9', lw=6)
        for sg in (-1, 1): rrect(c, sg * 80 - 22, -55, 44, 110, 12); fill_stroke(c, '#5B4A7A', lw=7)
    elif kind == 'storm':
        for bx, by, r in ((-45, -20, 45), (10, -45, 55), (60, -10, 42), (0, 5, 50)):
            c.arc(bx, by, r, 0, 2 * math.pi); fill_stroke(c, '#8A8AA0', lw=7)
        for bx, by, r in ((-45, -20, 45), (10, -45, 55), (60, -10, 42), (0, 5, 50)):
            c.arc(bx, by, r - 3, 0, 2 * math.pi); c.set_source_rgba(*hexc('#A9A9BE')); c.fill()
        f = 0.5 + 0.5 * math.sin(tt * 9)
        _poly(c, [(5, 40), (-20, 95), (5, 90), (-10, 140), (35, 75), (10, 80), (25, 40)]); fill_stroke(c, '#FFE14D', lw=5)
        c.arc(0, 0, 0, 0, 0); c.set_source_rgba(1, 1, 0.5, 0.0 * f)
    elif kind == 'moon':
        c.arc(0, 0, 80, 0, 2 * math.pi); c.arc_negative(35, -25, 70, 2 * math.pi, 0); fill_stroke(c, '#FFE14D', lw=7)
        zzz(c, 40, -40, tt)
    elif kind == 'star':
        pts = [(math.cos(-math.pi / 2 + k * math.pi / 5) * (90 if k % 2 == 0 else 40), math.sin(-math.pi / 2 + k * math.pi / 5) * (90 if k % 2 == 0 else 40)) for k in range(10)]
        _poly(c, pts); fill_stroke(c, '#FFE14D', lw=8)
    elif kind == 'ring':
        c.arc(0, 25, 62, 0, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.set_line_width(26); c.stroke()
        c.arc(0, 25, 62, 0, 2 * math.pi); c.set_source_rgba(*hexc('#FFC94D')); c.set_line_width(14); c.stroke()
        _poly(c, [(-30, -45), (30, -45), (45, -70), (0, -100), (-45, -70)]); fill_stroke(c, '#BFE3FF', lw=6)
    elif kind == 'card':
        rrect(c, -100, -62, 200, 124, 16); fill_stroke(c, '#5B8DEF', lw=7); c.rectangle(-100, -35, 200, 24); c.set_source_rgba(*hexc(INK)); c.fill()
        rrect(c, -80, 15, 50, 32, 6); fill_stroke(c, '#FFC94D', lw=4)
    else:
        bulb(c, 0, 10, 0.55, 0.8)

def prop_card(c, x, y, s, kind, label, col, tt=0.0, glow=0.0):
    """a white card with an icon and a short label under it"""
    if s <= 0.01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    if glow > 0:
        rg = cairo.RadialGradient(0, 0, 60, 0, 0, 270); rg.add_color_stop_rgba(0, 1, 0.9, 0.3, 0.55 * glow); rg.add_color_stop_rgba(1, 1, 0.9, 0.3, 0)
        c.set_source(rg); c.arc(0, 0, 270, 0, 2 * math.pi); c.fill()
    rrect(c, -160, -180, 320, 360, 32); fill_stroke(c, '#FFFFFF', lw=8)
    c.save(); c.translate(0, -35); prop_icon(c, kind if kind in PROPS else 'bulb', tt); c.restore()
    if label:
        sz = fit(c, label, 52, 280, 'Anton'); text(c, label, 0, 128, sz, col, font='Anton', stroke=INK, sw=8)
    c.restore()
