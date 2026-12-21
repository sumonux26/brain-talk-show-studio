"""Cute flat people for the Brain Talk Show, drawn in the same style as the brains (thick dark outline, soft colours,
big eyes, blush): mom, dad, kid, scientist. y is the ground line; returns the right hand position."""
import math
import cairocffi as cairo
from draw import rrect, fill_stroke, hexc, INK

LOOK = {
    'woman':     dict(h=1.0, skin='#F6C9A4', shirt='#FF8FB1', pants='#5B6CC9', hair='#5A3A2A', hair_kind='bob', coat=False),
    'man':       dict(h=1.05, skin='#E9B48C', shirt='#5DA9E9', pants='#3D3F5C', hair='#2E2420', hair_kind='short', coat=False),
    'boy':       dict(h=0.66, skin='#F8D2B0', shirt='#FFD23F', pants='#4FB286', hair='#7A4A2A', hair_kind='kid', coat=False),
    'girl':      dict(h=0.64, skin='#D9A07A', shirt='#9B7BFF', pants='#3D6BE0', hair='#2A1E18', hair_kind='pony', coat=False),
    'teen':      dict(h=0.85, skin='#E8B996', shirt='#35C46A', pants='#3D3F5C', hair='#3A2A20', hair_kind='kid', coat=False),
    'teacher':   dict(h=1.0, skin='#E2AE88', shirt='#7FD1B9', pants='#4A4E6E', hair='#6B4226', hair_kind='bob', coat=False, glasses=True),
    'boss':      dict(h=1.05, skin='#F0C29C', shirt='#3D3F5C', pants='#2A2C40', hair='#4A3A30', hair_kind='short', coat=False, tie=True),
    'grandma':   dict(h=0.95, skin='#F3CFB0', shirt='#C9A0DC', pants='#6E5A8A', hair='#D8D8D8', hair_kind='bob', coat=False, glasses=True),
    'grandpa':   dict(h=1.0, skin='#E9B48C', shirt='#C2A27A', pants='#5A4A3A', hair='#D8D8D8', hair_kind='short', coat=False, glasses=True),
    'mom':       dict(h=1.0, skin='#F6C9A4', shirt='#FF8FB1', pants='#5B6CC9', hair='#5A3A2A', hair_kind='bob', coat=False),
    'dad':       dict(h=1.05, skin='#E9B48C', shirt='#5DA9E9', pants='#3D3F5C', hair='#2E2420', hair_kind='short', coat=False),
    'kid':       dict(h=0.66, skin='#F8D2B0', shirt='#FFD23F', pants='#4FB286', hair='#7A4A2A', hair_kind='kid', coat=False),
    'kid2':      dict(h=0.64, skin='#D9A07A', shirt='#9B7BFF', pants='#3D6BE0', hair='#2A1E18', hair_kind='pony', coat=False),
    'scientist': dict(h=1.0, skin='#F2C6A0', shirt='#8FD3FF', pants='#3D3F5C', hair='#9A9A9A', hair_kind='short', coat=True),
}

def _limb(c, x0, y0, x1, y1, w, col):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgba(*hexc(INK)); c.set_line_width(w + 12); c.stroke()
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgba(*hexc(col)); c.set_line_width(w); c.stroke()

def person(c, x, y, s, t, who='mom', mood='happy', pose='idle', look=(0, 0), talk=0.0, jump=0.0, flip=False, walk=None):
    if s <= 0.01: return (x, y)
    P = LOOK[who]; k = P['h']; bob = math.sin(t * 2 * math.pi * 1.1) * 4 if walk is None else -abs(math.sin(walk)) * 14
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    c.save(); c.translate(0, 8); c.scale(1, 0.18); c.new_path(); c.arc(0, 0, 120 * (1 - jump * 0.3), 0, 2 * math.pi); c.restore(); c.set_source_rgba(*hexc(INK, 0.15)); c.fill()
    c.translate(0, -jump * 120 + bob)
    leg = 150 * k; hip = -leg; th = 210 * k; top = hip - th; hr = 92 if who not in ('kid', 'kid2', 'boy', 'girl') else 100
    # legs + shoes
    for sd in (-1, 1):
        sw = math.sin(walk + (0 if sd < 0 else math.pi)) * 42 if walk is not None else 0
        lift = max(0, math.cos(walk + (0 if sd < 0 else math.pi))) * 18 if walk is not None else 0
        fx, fy = sd * 40 + sw, -22 - lift
        _limb(c, sd * 34, hip, fx, fy, 46, P['pants'])
        c.new_path(); c.save(); c.translate(fx + 6 + 12, fy + 8); c.scale(1.45, 0.8); c.arc(0, 0, 26, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#3A3550', lw=7)
    # arms (behind the body when down)
    wave = math.sin(t * 2 * math.pi * 2.0)
    arms = {'idle': ((-95, 40), (95, 40)), 'wave': ((-95, 40), (120, -200 + wave * 25)), 'point': ((-95, 40), (175, -100)),
            'cheer': ((-130, -190 - wave * 15), (130, -190 + wave * 15)), 'think': ((-95, 40), (35, -th * 0.95)),
            'hold': ((-70, -60), (70, -60)), 'shrug': ((-150, -90), (150, -90)), 'cross': ((40, -60), (-40, -60))}[pose]
    sh = top + 40; hands = []
    def draw_arms():
        for sd, (ax, ay) in zip((-1, 1), arms):
            hx, hy = ax, top + 40 + ay + th * 0.55
            if pose == 'idle': hx, hy = sd * 105 + (math.sin(walk + (math.pi if sd < 0 else 0)) * 40 if walk is not None else 0), hip - 10
            _limb(c, sd * 72, sh, hx, hy, 40, P['shirt'] if not P['coat'] else '#FFFFFF')
            c.new_path(); c.arc(hx, hy, 24, 0, 2 * math.pi); fill_stroke(c, P['skin'], lw=7); hands.append((hx, hy))
    if pose == 'idle': draw_arms()
    # torso
    c.new_path(); rrect(c, -88, top, 176, th + 14, 52); fill_stroke(c, P['shirt'], lw=9)
    if P['coat']:
        c.new_path(); rrect(c, -92, top - 2, 184, th + 30, 52); fill_stroke(c, '#FFFFFF', lw=9)
        c.move_to(0, top + 20); c.line_to(0, hip + 10); c.set_source_rgba(*hexc(INK, 0.4)); c.set_line_width(5); c.stroke()
        c.new_path(); rrect(c, 25, top + 70, 45, 50, 8); fill_stroke(c, '#E6F2FF', lw=5)
        c.move_to(-60, top + 5); c.line_to(0, top + 80); c.line_to(60, top + 5); c.set_source_rgba(*hexc(P['shirt'])); c.set_line_width(18); c.stroke()
    if pose != 'idle': draw_arms()
    if P.get('tie'):
        c.move_to(-14, top + 6); c.line_to(14, top + 6); c.line_to(8, top + 30); c.line_to(18, top + 130); c.line_to(0, top + 150); c.line_to(-18, top + 130); c.line_to(-8, top + 30); c.close_path()
        fill_stroke(c, '#F2475E', lw=5)
    # head
    hy0 = top - hr * 0.78
    if hk_ := P['hair_kind'] == 'pony':
        sw_ = math.sin(t * 4) * 0.15; c.save(); c.translate(-hr + 10, hy0 - 10); c.rotate(0.5 + sw_)
        c.new_path(); c.save(); c.scale(0.55, 1); c.arc(0, 60, 55, 0, 2 * math.pi); c.restore(); fill_stroke(c, P['hair'], lw=7); c.restore()
    c.new_path(); c.arc(0, hy0, hr, 0, 2 * math.pi); fill_stroke(c, P['skin'], lw=9)
    hc = P['hair']; hk = P['hair_kind']
    c.save(); c.new_path()
    if hk == 'bob':
        c.arc(0, hy0 - 8, hr + 10, math.pi * 0.95, math.pi * 2.05); c.line_to(hr + 14, hy0 + 55); c.line_to(hr - 10, hy0 + 60); c.line_to(hr - 20, hy0 - 25)
        c.curve_to(30, hy0 - 70, -40, hy0 - 60, -hr + 20, hy0 - 20); c.line_to(-hr + 8, hy0 + 60); c.line_to(-hr - 14, hy0 + 55); c.close_path()
    elif hk == 'kid':
        c.arc(0, hy0 - 6, hr + 6, math.pi * 1.0, math.pi * 2.0)
        for j in range(5): c.line_to(hr - j * (2 * hr / 4) * 0.9 - 5, hy0 - 30 - (18 if j % 2 else 0))
        c.close_path()
    elif hk == 'pony':
        c.arc(0, hy0 - 6, hr + 6, math.pi * 1.0, math.pi * 2.0); c.curve_to(hr, hy0 - 40, -20, hy0 - 50, -hr - 6, hy0 - 6); c.close_path()
    else:
        c.arc(0, hy0 - 10, hr + 4, math.pi * 1.05, math.pi * 1.95); c.curve_to(hr - 10, hy0 - 40, -hr + 10, hy0 - 40, -hr + 5, hy0 - 30); c.close_path()
    fill_stroke(c, hc, lw=8); c.restore()
    # face
    lx, ly = look; blink = 0.12 if (t % 3.4) < 0.12 else 1.0
    for ex in (-34, 34):
        c.save(); c.translate(ex, hy0 + 5); c.scale(1, blink); c.new_path(); c.arc(0, 0, 22, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#FFFFFF', lw=6)
        if blink > 0.5:
            pr = 11 if mood != 'shock' else 7
            c.new_path(); c.arc(ex + lx * 7, hy0 + 6 + ly * 6, pr, 0, 2 * math.pi); c.set_source_rgba(*hexc('#2B2140')); c.fill()
            c.new_path(); c.arc(ex + lx * 7 + 4, hy0 + 2 + ly * 6, 4, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 1); c.fill()
    if who == 'scientist' or P.get('glasses'):
        for ex in (-34, 34): c.new_path(); c.arc(ex, hy0 + 5, 30, 0, 2 * math.pi); c.set_source_rgba(*hexc(INK)); c.set_line_width(6); c.stroke()
        c.move_to(-4, hy0 + 5); c.line_to(4, hy0 + 5); c.stroke()
    brow = {'think': (-6, 0.15), 'shock': (-14, 0), 'sad': (-4, -0.2), 'angry': (-4, 0.25)}.get(mood, (0, 0))
    for ex in (-34, 34):
        sg = 1 if ex > 0 else -1; c.move_to(ex - 16, hy0 - 30 + brow[0] - brow[1] * 20 * sg); c.line_to(ex + 16, hy0 - 30 + brow[0] + brow[1] * 20 * sg)
        c.set_source_rgba(*hexc(INK)); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    for ex in (-58, 58): c.save(); c.translate(ex, hy0 + 38); c.scale(1.3, 0.75); c.new_path(); c.arc(0, 0, 13, 0, 2 * math.pi); c.restore(); c.set_source_rgba(*hexc('#FF6B9A', 0.5)); c.fill()
    my = hy0 + 52; op = max(talk, 0.0)
    c.new_path()
    if mood == 'shock' or op > 0.35:
        c.save(); c.translate(0, my); c.scale(1, 0.6 + op * 0.8 if mood != 'shock' else 1.3); c.arc(0, 0, 14, 0, 2 * math.pi); c.restore(); fill_stroke(c, '#C2405A', lw=6)
    elif mood == 'sad':
        c.move_to(-18, my + 8); c.curve_to(-6, my - 6, 6, my - 6, 18, my + 8); c.set_source_rgba(*hexc(INK)); c.set_line_width(7); c.stroke()
    elif mood in ('think', 'angry'):
        c.move_to(-14, my); c.line_to(14, my); c.set_source_rgba(*hexc(INK)); c.set_line_width(7); c.stroke()
    else:
        c.move_to(-22, my - 4); c.curve_to(-10, my + 16, 10, my + 16, 22, my - 4); c.set_source_rgba(*hexc(INK)); c.set_line_width(7); c.stroke()
    c.restore()
    hx, hy = hands[1]; m = -1 if flip else 1
    return (x + m * hx * s, y + (hy - jump * 120 + bob) * s)
