"""Brain Talk Show v2: the episode is a list of spoken beats, and every beat says what to show on which word
("enter" a person, a "prop", a "meter" that rises, a big "number", a cross on the cupcake ...). This module lays the
scene out by itself (who stands where, where props and meters go, when the camera moves in), voices it, and renders it.
1080x1920, 40-45 s. The host brain opens alone with the hook title; rooms (lab, home, party ...) come with the people."""
import json, math, os, re, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
import art
from art import *
from people import person, LOOK
import snd2 as snd

VSR = 24000
ROOMS = ('none', 'lab', 'home', 'party', 'school', 'office', 'park', 'bedroom', 'kitchen')
WHO = [k for k in LOOK if k not in ('mom', 'dad', 'kid', 'kid2')]
ALIAS = {'mom': 'woman', 'mother': 'woman', 'dad': 'man', 'father': 'man', 'kid': 'boy', 'child': 'boy', 'son': 'boy', 'daughter': 'girl',
         'student': 'teen', 'worker': 'man', 'partner': 'woman', 'friend': 'man', 'doctor': 'scientist', 'researcher': 'scientist'}
PROPS2 = list(PROPS) + ['cupcake', 'soda', 'water', 'balloon']
ACTIONS = ('enter', 'leave', 'mood', 'say', 'think', 'prop', 'no', 'yes', 'meter', 'number', 'equal', 'jump', 'party', 'check', 'source', 'look', 'sleep')
MOODS = ('happy', 'shock', 'sad', 'think', 'proud', 'angry')
POSES = ('idle', 'wave', 'point', 'cheer', 'think', 'hold', 'shrug', 'cross')
FLOOR = 1420

def norm_word(w): return re.sub(r"[^a-z0-9%'-]", '', w.lower())

# ------------------------------------------------------------------ timeline
class Show:
    def __init__(self, ep, vo_dir):
        self.ep = ep; B = ep['beats']; art.THEME[0] = ep.get('theme', 'cream')
        self.aud = [sf.read(os.path.join(vo_dir, f'{i:02d}.wav'))[0].astype(np.float32) for i in range(len(B))]
        t = 0.05; self.beats = []
        for i, b in enumerate(B):
            d = len(self.aud[i]) / VSR; ws = b['say'].split(); tot = sum(len(w) + 2 for w in ws); x = t; words = []
            for w in ws: dd = d * (len(w) + 2) / tot; words.append((w, x, x + dd)); x += dd
            self.beats.append(dict(a=t, b=t + d, w=words, room=b.get('room', 'none'), show=b.get('show', []), i=i))
            t += d + (0.15 if i == 0 else 0.7)
        self.T = round(t + 1.0, 2); self.NF = int(self.T * FPS)
        # every action gets its moment: the word it names, or a little after the beat starts
        self.acts = []
        for bt in self.beats:
            for k, a in enumerate(bt['show']):
                tt = bt['a'] + 0.25 + 0.35 * k; want = norm_word(str(a.get('at', '')))
                if want:
                    for w, s0, _ in bt['w']:
                        if norm_word(w).startswith(want) or (len(want) > 3 and want.startswith(norm_word(w)) and norm_word(w)):
                            tt = s0; break
                self.acts.append(dict(a, t=tt, beat=bt['i']))
        # scenes: runs of beats in the same room
        self.scenes = []
        for bt in self.beats:
            if self.scenes and self.scenes[-1]['room'] == bt['room']: self.scenes[-1]['beats'].append(bt['i'])
            else: self.scenes.append(dict(room=bt['room'], beats=[bt['i']]))
        for si, sc in enumerate(self.scenes):
            sc['a'] = self.beats[sc['beats'][0]]['a'] - 0.15; sc['acts'] = [a for a in self.acts if a['beat'] in sc['beats']]
            self.layout(sc)
        self.hook_off = next((self.beats[i]['a'] - 0.2 for i in range(1, len(self.beats)) if self.beats[i]['room'] != 'none'), None)
        self.hook_off = min(self.hook_off or 1e9, self.beats[min(1, len(self.beats) - 1)]['b'] + 0.3)
        self.shots = []
        for a in self.acts:
            if a['do'] in ('no', 'yes', 'meter', 'number'):
                x, y = self.where(a); self.shots.append((a['t'] - 0.1, a['t'] + 1.2, x, y, 1.1))

    def layout(self, sc):
        """fixed spots for this scene's people and props, decided from everything that will happen in it"""
        cast = []
        for a in sc['acts']:
            w = a.get('who')
            if w and w not in cast and a['do'] != 'leave': cast.append(w)
        host = sc['room'] == 'none'; sc['host'] = host; n = len(cast)
        if host: xs = {0: [], 1: [800], 2: [700, 930], 3: [640, 820, 980]}[min(n, 3)]
        else: xs = {0: [], 1: [540], 2: [290, 800], 3: [210, 540, 870]}[min(n, 3)]
        sc['pos'] = {w: (xs[i] if i < len(xs) else 540, (1 if xs and (xs[i] if i < len(xs) else 540) < 540 else -1)) for i, w in enumerate(cast[:3])}
        sc['scale'] = (0.72 if host else (1.0 if n <= 2 else 0.82))
        props = [a for a in sc['acts'] if a['do'] == 'prop'][:3]; has_meter = any(a['do'] == 'meter' for a in sc['acts'])
        slots = {1: [(820, 680)], 2: [(260, 700), (820, 700)], 3: [(200, 700), (540, 700), (880, 700)]}.get(len(props), [])
        if has_meter: slots = {1: [(360, 700)], 2: [(220, 700), (560, 700)], 3: [(180, 700), (420, 700), (660, 700)]}.get(len(props), [])
        if host and n == 0: slots = [(800, 760), (800, 760), (800, 760)][:len(props)] if len(props) == 1 else slots
        for a, p in zip(props, slots): a['pos'] = p
        sc['meter_x'] = 930

    def scene_at(self, t):
        return max([i for i, s in enumerate(self.scenes) if s['a'] <= t] or [0])

    def where(self, a):
        """a screen spot for the camera to look at for this action"""
        sc = next(s for s in self.scenes if a['beat'] in s['beats'])
        if a['do'] == 'meter': return sc['meter_x'] - 200, 860
        if a['do'] == 'number': return 540, 800
        tgt = self.target(sc, a)
        if tgt and tgt[0] == 'prop': return tgt[1]['pos'][0], tgt[1]['pos'][1] + 100
        if tgt and tgt[0] == 'who': return sc['pos'][tgt[1]][0], FLOOR - 300
        return 540, 950

    def target(self, sc, a):
        """what a yes/no/look points at: the named person or prop, else the newest prop, else the newest person"""
        what = (a.get('what') or a.get('who') or '').lower()
        if what in sc['pos']: return ('who', what)
        props = [p for p in sc['acts'] if p['do'] == 'prop' and 'pos' in p and p['t'] <= a['t'] + 0.01]
        for p in reversed(props):
            if p.get('prop') == what: return ('prop', p)
        if a['do'] != 'look' and props: return ('prop', props[-1])
        people = [p for p in sc['acts'] if p.get('who') in sc['pos'] and p['t'] <= a['t'] + 0.01]
        return ('who', people[-1]['who']) if people else None

    def talk(self, t):
        for i, l in enumerate(self.beats):
            if l['a'] <= t < l['b']:
                k = int((t - l['a']) * VSR); s_ = self.aud[i][max(0, k - 500):k + 500]
                return min(1.0, float(np.sqrt(np.mean(s_ ** 2))) * 9) if len(s_) else 0.0
        return 0.0

    # -------------------------------------------------------------- one frame
    def focus(self, t):
        cx, cy, z = W / 2, 950, 1.0
        for a, b, x, y, zz in self.shots:
            k = ease((t - a) / 0.35) * (1 - ease((t - b) / 0.35))
            if k > 0: cx, cy, z = lerp(cx, x, k), lerp(cy, y, k), lerp(z, zz, k)
        return cx, cy, z

    def frame(self, c, t, caps=True, banner=None):
        si = self.scene_at(t); sc = self.scenes[si]; u = t - sc['a']
        bg(c, t)
        cx, cy, z = self.focus(t); zoom = 1 + 0.03 * ease(u / 3.0)
        c.save(); c.translate(W / 2, 950); c.scale(zoom * z, zoom * z); c.translate(-cx, -cy)
        if si > 0 and u < 0.4:
            k = ease(u / 0.4); c.push_group(); c.translate(cx, cy); c.scale(1 - 0.2 * k, 1 - 0.2 * k); c.translate(-cx, -cy)
            self.draw_scene(c, si - 1, t); c.pop_group_to_source(); c.paint_with_alpha(1 - k)
        self.draw_scene(c, si, t)
        c.restore()
        h = self.ep['hook']; hk = 1.0 - ease((t - self.hook_off) / 0.4) if banner is None else banner
        hook_banner(c, hk, h.get('top', ''), h.get('big', ''))
        if caps: captions(c, self.beats, t)
        if t > self.T - 0.5: c.set_source_rgba(1, 1, 1, seg(t, self.T - 0.5, self.T)); c.paint()

    def draw_scene(self, c, si, t):
        sc = self.scenes[si]; acts = [a for a in sc['acts'] if a['t'] <= t]; talk = self.talk(t)
        draw_room(c, sc['room'], t)
        if sc['room'] != 'none' and art.THEME[0] != 'cream':   # the room takes on the video's colour too
            c.save(); c.set_operator(cairo.OPERATOR_HSL_COLOR); c.set_source_rgba(*hexc(art.THEMES[art.THEME[0]][1], 0.55)); c.paint(); c.restore()
        last = lambda kind: [a for a in acts if a['do'] == kind]
        for a in last('source')[-1:]: pill(c, str(a.get('text', ''))[:34].upper(), W / 2, 380, 36, BLUE, scale=pop(t, a['t'], 0.35))
        # party, sleep
        for a in last('party')[-1:]:
            confetti(c, t, a['t'] - 0.2)
            for k, (x, col) in enumerate(((150, RED), (390, BLUE), (690, GOLD), (930, GREEN))):
                balloon(c, x, lerp(2100, 470 + (k % 2) * 80, ease((t - a['t'] - k * 0.1) / 1.0)), 0.85, col, t, k)
        for a in last('sleep')[-1:]: moon(c, 880, 330, pop(t, a['t'], 0.4))
        # props, crossed or ticked
        for a in [p for p in acts if p['do'] == 'prop' and 'pos' in p]:
            x, y = a['pos']; q = pop(t, a['t'], 0.4)
            if q > 0.01: glow(c, x, y + 20, 200 * q)
            draw_prop(c, a.get('prop', 'bulb'), x, y, q, t)
        # number, checklist, meter
        for a in last('number')[-1:]:
            q = pop(t, a['t'], 0.4); val = str(a.get('value', ''))[:8]; m = re.match(r'^(\D*)(\d+)(.*)$', val)
            if m and q > 0.01:
                n = int(m.group(2)); shown = m.group(1) + str(int(round(n * ease((t - a['t']) / 1.0)))) + m.group(3)
            else: shown = val
            if q > 0.01:
                c.save(); c.translate(540, 760); c.scale(q, q); glow(c, 0, 0, 380); text(c, shown, 0, 0, fit(c, shown, 300, 900, 'Anton'), RED, font='Anton', stroke=INK, sw=24); c.restore()
                pill(c, str(a.get('label', '')).upper()[:28], 540, 980, 46, PURPLE, scale=pop(t, a['t'] + 0.3, 0.35))
        for k, a in enumerate(last('check')[:3]):
            check_row(c, W / 2, 520 + k * 240, lambda cc, a=a: draw_icon(cc, a.get('prop', ''), t), str(a.get('text', '')).upper()[:16], pop(t, a['t'], 0.4), t - a['t'] - 0.2)
        for a in last('meter')[-1:]:
            lo, hi = clamp(float(a.get('from', 30)) / 100), clamp(float(a.get('to', 90)) / 100)
            lvl = lerp(lo, hi, ease((t - a['t'] - 0.3) / 1.1))
            vbar(c, sc['meter_x'], 860, 330, lvl, RED if lvl > 0.6 else GREEN, str(a.get('label', '')).upper()[:12], pop(t, a['t'], 0.4), pct=bool(a.get('real')))
        # people
        for who, (x, side) in sc['pos'].items():
            ent = next((a for a in sc['acts'] if a.get('who') == who and a['do'] in ('enter', 'mood', 'say', 'think', 'jump')), None)
            t0 = ent['t'] - 0.5 if ent and ent['do'] == 'enter' else (sc['a'] if ent is None else ent['t'] - 0.5)
            if t < t0: continue
            lv = next((a for a in sc['acts'] if a.get('who') == who and a['do'] == 'leave' and a['t'] <= t), None)
            fx = x
            if lv: fx = lerp(x, (-250 if x < 540 else W + 250), ease((t - lv['t']) / 0.9))
            frm = -250 if side > 0 else W + 250
            px, wph, _ = walk_in(t, t0, frm, fx, 0.9) if not lv else (fx, (t - lv['t']) * 11, 1)
            md = [a for a in acts if a.get('who') == who and a['do'] in ('mood', 'enter', 'jump', 'say', 'think')]
            mood = next((a.get('mood') for a in reversed(md) if a.get('mood') in MOODS), 'happy')
            pose = next((a.get('pose') for a in reversed(md) if a.get('pose') in POSES), 'idle')
            jumping = bool(md) and md[-1]['do'] == 'jump'
            if jumping: pose = 'cheer'; mood = md[-1].get('mood', 'happy') if md[-1].get('mood') in MOODS else 'happy'
            says = [a for a in acts if a.get('who') == who and a['do'] == 'say']
            speaking = bool(says) and says[-1]['beat'] == self.beat_at(t)
            kid = LOOK[who]['h'] < 0.9; s = sc['scale'] * (0.85 if kid else 1.0)
            person(c, px, FLOOR, s, t, who, mood, pose if wph is None else 'idle', look=(-side * 0.6 if sc['host'] else (1 if x < 540 else -1), -0.2),
                   talk=talk if speaking else 0, jump=abs(math.sin(t * 7)) if jumping else 0, flip=(side < 0 and not sc['host']) or (sc['host']), walk=wph)
            top = FLOOR - (560 if not kid else 430) * s
            for a in says[-1:]:
                if a['beat'] == self.beat_at(t) or t - a['t'] < 2.5: speech(c, clamp(px, 260, 820), top - 110, str(a.get('text', ''))[:22], pop(t, a['t'], 0.35))
            for a in [a for a in acts if a.get('who') == who and a['do'] == 'think'][-1:]:
                tx = clamp(px + 170 * (1 if px < 440 else -1), 230, 850); q = pop(t, a['t'], 0.45); thought(c, tx, top - 160, 0.9, q)
                if q > 0.3: draw_prop(c, a.get('prop', 'bulb'), tx, top - 160, 0.62 * q, t, box=False)
        # equal sign, magnifier, ticks and crosses
        for a in last('equal')[-1:]:
            xs = sorted(x for x, _ in sc['pos'].values())[:2] or [540, 540]; q = pop(t, a['t'], 0.4)
            if q > 0.01: c.save(); c.translate(sum(xs) / len(xs) if len(xs) > 1 else 540, FLOOR - 230); c.scale(q, q); text(c, '=', 0, 0, 220, GOLD, font='Anton', stroke=INK, sw=20); c.restore()
        for a in last('look')[-1:]:
            tg = self.target(sc, a)
            if tg and tg[0] == 'who':
                x0 = 540 if len(sc['pos']) < 2 else min(x for x, _ in sc['pos'].values()); x1 = sc['pos'][tg[1]][0]
                magnifier(c, lerp(x0, x1, ease((t - a['t']) / 1.0)), FLOOR - 330 * sc['scale'], pop(t, a['t'], 0.45))
        for a in acts:
            if a['do'] not in ('yes', 'no'): continue
            tg = self.target(sc, a); q = back((t - a['t']) / 0.35)
            if not tg: badge(c, 540, 760, q * 1.2, a['do'] == 'yes'); continue
            if tg[0] == 'prop': badge(c, tg[1]['pos'][0] + 95, tg[1]['pos'][1] - 85, q, a['do'] == 'yes')
            else:
                x = sc['pos'][tg[1]][0]; kid = LOOK[tg[1]]['h'] < 0.9; badge(c, x + 110, FLOOR - (600 if not kid else 470) * sc['scale'], q * 0.85, a['do'] == 'yes')
        # the host
        if sc['host']:
            checks = bool(last('check')); n = len(sc['pos'])
            if checks: brain(c, W / 2, 1230, 0.85, t, 'proud', 'point', look=(0, -1), talk=talk)
            elif n == 0 and not [a for a in acts if a['do'] in ('prop', 'number')]: brain(c, W / 2, 1180, 1.15, t, 'happy', 'idle', talk=talk)
            elif n == 0: brain(c, 300, 1200, 1.0, t, 'happy', 'point', look=(1, -0.3), talk=talk)
            else: brain(c, 300, 1180, 0.95, t, 'happy', 'point' if t - sc['a'] < 2 else 'idle', look=(1, 0), talk=talk)

    def beat_at(self, t):
        return max([b['i'] for b in self.beats if b['a'] - 0.15 <= t] or [0])

    # -------------------------------------------------------------- sound
    def audio(self, path):
        T = self.T; mx = snd.Mixer(T); SR = snd.SR; n = int(T * SR)
        vo = np.zeros(n, np.float32)
        for i, l in enumerate(self.beats):
            x = self.aud[i]; up = np.interp(np.arange(int(len(x) * SR / VSR)) * VSR / SR, np.arange(len(x)), x).astype(np.float32)
            s0 = int(l['a'] * SR); vo[s0:s0 + len(up)] += up[:n - s0]
        FX = {'enter': ('step', 0.3), 'prop': ('pop', 0.5), 'no': ('clunk', 0.5), 'yes': ('ding', 0.45), 'meter': ('whistle', 0.4), 'number': ('bars', 0.4),
              'equal': ('ding', 0.4), 'jump': ('boing', 0.45), 'party': ('tada', 0.45), 'check': ('ding', 0.45), 'look': ('scan', 0.4), 'think': ('twinkle', 0.4),
              'say': ('pop', 0.3), 'sleep': ('shimmer', 0.4)}
        for a in self.acts:
            if a['do'] in FX: k, g = FX[a['do']]; mx.sfx(a['t'] - (0.3 if a['do'] == 'enter' else 0), k, g)
        for sc in self.scenes[1:]: mx.sfx(sc['a'], 'whoosh', 0.22)
        bed = pad(n, T, SR)
        duck = np.convolve((np.abs(vo) > 0.02).astype(np.float32), np.ones(8000) / 8000, 'same')
        bed = bed * (1 - 0.6 * np.clip(duck * 3, 0, 1)); bed = bed / (np.max(np.abs(bed)) + 1e-9) * 0.07
        fx = mx.fx / (np.max(np.abs(mx.fx)) + 1e-9) * 0.18
        a1 = 1 - np.exp(-2 * math.pi * 6500 / SR); y = 0.0; out_v = np.empty_like(vo)    # one-pole low-pass: softer, less hiss
        for i in range(0, n, 4096):
            seg_ = vo[i:i + 4096]; o = np.empty_like(seg_)
            for j in range(len(seg_)): y += a1 * (seg_[j] - y); o[j] = y
            out_v[i:i + 4096] = o
        vo = np.tanh(out_v / (np.max(np.abs(out_v)) + 1e-9) * 1.3) / np.tanh(1.3) * 0.85
        out = vo + bed + fx; out *= np.clip((T - np.arange(n) / SR) / 0.6, 0, 1)
        sf.write(path, (out / max(1.0, np.max(np.abs(out)) / 0.95)).astype(np.float32), SR, subtype='PCM_16')

# ------------------------------------------------------------------ props and rooms
def glow(c, x, y, r):
    g = cairo.RadialGradient(x, y, 10, x, y, r); g.add_color_stop_rgba(0, 1, 1, 1, 0.9); g.add_color_stop_rgba(1, 1, 1, 1, 0); c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
def draw_icon(c, kind, t):
    c.scale(0.8, 0.8); draw_prop(c, kind or 'bulb', 0, 0, 0.55, t, box=False)
def draw_prop(c, kind, x, y, q, t, box=True):
    if q <= 0.01: return
    if kind == 'cupcake': cupcake(c, x, y, 1.0 * q); return
    if kind in ('soda', 'water'): cup(c, x, y, 0.85 * q, kind == 'soda'); return
    if kind == 'balloon': balloon(c, x, y - 60 * q, 0.9 * q, RED, t, 0); return
    c.save(); c.translate(x, y); c.scale(q * 1.15, q * 1.15); prop_icon(c, kind if kind in PROPS else 'bulb', t); c.restore()

def draw_room(c, room, t):
    if room in ('lab', 'home', 'party'): art.room(c, {'lab': 1, 'home': 2, 'party': 3}[room], t); return
    if room == 'none' or room not in ROOMS: return
    wall, floor = {'school': ('#E8F4E4', '#D9C7A6'), 'office': ('#E9ECF5', '#C9CEDC'), 'park': ('#CFEFFF', '#9BD98B'),
                   'bedroom': ('#E6E2FA', '#CDBFA8'), 'kitchen': ('#FFF3DC', '#E3D2B8')}[room]
    c.rectangle(-200, -200, W + 400, FLOOR + 200); c.set_source_rgba(*hexc(wall)); c.fill()
    c.rectangle(-200, FLOOR - 40, W + 400, H); c.set_source_rgba(*hexc(floor)); c.fill()
    c.move_to(-200, FLOOR - 40); c.line_to(W + 200, FLOOR - 40); c.set_source_rgba(*hexc(INK, 0.25)); c.set_line_width(6); c.stroke()
    if room == 'school':
        rrect(c, 180, 480, 720, 340, 14); fill_stroke(c, '#2F6B4F', stroke='#8A6A50', lw=14)
        for k in range(3): c.move_to(240, 560 + k * 80); c.line_to(560 + k * 60, 560 + k * 80); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(7); c.stroke()
    elif room == 'office':
        rrect(c, 700, 500, 300, 200, 12); fill_stroke(c, '#BFE6FF', stroke='#7A86A6', lw=10)
        for k in range(4): c.move_to(80 + k * 70, 480); c.line_to(80 + k * 70, 820); c.set_source_rgba(*hexc('#B8C0D8')); c.set_line_width(8); c.stroke()
    elif room == 'park':
        for k, x in enumerate((120, 960)):
            c.rectangle(x - 22, 900, 44, FLOOR - 940); c.set_source_rgba(*hexc('#8A6A50')); c.fill()
            c.new_path(); c.arc(x, 860, 150, 0, 2 * math.pi); fill_stroke(c, '#5DBB63', lw=8)
        c.new_path(); c.arc(880, 330, 70, 0, 2 * math.pi); fill_stroke(c, GOLD, lw=6)
    elif room == 'bedroom':
        rrect(c, 680, 470, 260, 280, 16); fill_stroke(c, '#3A3A6E', stroke='#C79B76', lw=12); moon(c, 810, 600, 0.6)
        rrect(c, 40, 1180, 360, 200, 30); fill_stroke(c, '#9FB7FF', lw=8); rrect(c, 50, 1150, 120, 70, 20); fill_stroke(c, '#FFFFFF', lw=6)
    elif room == 'kitchen':
        c.rectangle(-20, 1080, 420, 300); c.set_source_rgba(*hexc('#F2D6B3')); c.fill(); c.rectangle(-20, 1060, 420, 30); c.set_source_rgba(*hexc('#C79B76')); c.fill()
        rrect(c, 820, 700, 220, 680, 20); fill_stroke(c, '#FFFFFF', lw=8); c.move_to(820, 960); c.line_to(1040, 960); c.set_source_rgba(*hexc(INK)); c.set_line_width(6); c.stroke()

# ------------------------------------------------------------------ voice, render, covers
def synth(ep, vo_dir, voice_name='af_heart', speed=0.88):
    import voice
    os.makedirs(vo_dir, exist_ok=True)
    for i, b in enumerate(ep['beats']):
        p = os.path.join(vo_dir, f'{i:02d}.wav')
        if not os.path.exists(p): sf.write(p, voice._say(b['say'], speed, voice_name).astype(np.float32), VSR, subtype='PCM_16')

def _part(ep_path, vo_dir, f0, f1, out):
    show = Show(json.load(open(ep_path)), vo_dir)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        c.save(); c.set_line_join(cairo.LINE_JOIN_ROUND); show.frame(c, f / FPS); c.restore(); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError('encoder failed')

def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets:format=duration', '-of', 'json', path], capture_output=True, text=True)
    js = json.loads(r.stdout or '{}'); return float(js.get('format', {}).get('duration', 0)), int((js.get('streams') or [{}])[0].get('nb_read_packets', 0))

def render(ep_path, vo_dir, out, parts=None):
    show = Show(json.load(open(ep_path)), vo_dir); d = os.path.dirname(os.path.abspath(out))
    parts = parts or max(1, min(4, os.cpu_count() or 2)); cuts = [show.NF * i // parts for i in range(parts + 1)]
    names = [os.path.join(d, f'v2part{i}.mp4') for i in range(parts)]
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), 'part', ep_path, vo_dir, str(cuts[i]), str(cuts[i + 1]), names[i]]) for i in range(parts)]
    if any(p.wait() for p in ps): raise RuntimeError('render part failed')
    lst = os.path.join(d, 'v2parts.txt'); open(lst, 'w').write(''.join(f"file '{n}'\n" for n in names))
    wav = os.path.join(d, 'v2mix.wav'); show.audio(wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-c:v', 'copy', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    dur, nf = probe(out)
    if abs(nf - show.NF) > 2 or dur < show.T - 0.5: raise RuntimeError(f'video incomplete: {dur:.1f}s/{nf}, expected {show.T:.1f}s/{show.NF}')
    for n_ in names + [lst, wav]:
        try: os.remove(n_)
        except OSError: pass
    return show.T

# the cover: the hook in big coloured words + the big host brain with the video's first prop.
# the background is the video's topic colour (art.THEME). a look = text place x brain side x word colours x brain pose x tilt = 2 x 3 x 3 x 4 x 3 = 216 looks, each used once
PLACES, SIDES, TILTS = ('top', 'bottom'), ('left', 'center', 'right'), ('l', 'n', 'r')
PALETTES = {'wgr': ('#FFFFFF', GOLD, RED), 'wrg': ('#FFFFFF', RED, GOLD), 'gwr': (GOLD, '#FFFFFF', RED)}
POSES = {'point': ('happy', 'point'), 'wave': ('happy', 'wave'), 'cheer': ('proud', 'cheer'), 'shrug': ('shock', 'shrug')}
COVER_LOOKS = [f'{p}.{sd}.{pl}.{po}.{tl}' for p in PLACES for sd in SIDES for pl in PALETTES for po in POSES for tl in TILTS]

def pick_look(used, n=1):
    used = [u for u in used if u]; free = [k for k in COVER_LOOKS if k not in set(used)] or list(COVER_LOOKS)
    last = [u.split('.') for u in used[-2:] if u.count('.') == 4 and u in COVER_LOOKS]
    # the next cover must look different from the last two at a glance
    for need in (4, 3, 2, 0):
        ok = [k for k in free if all(sum(x != y for x, y in zip(k.split('.'), l)) >= need for l in last)]
        if ok: break
    return ok[((n or len(used) + 1) * 7919) % len(ok)]

def _words(c, s, cx, y, maxw, size, col, rot):
    c.select_font_face('Anton'); c.set_font_size(size)
    ws = s.split(); sp = size * 0.22; wid = [c.text_extents(w)[4] for w in ws]; tot = sum(wid) + sp * (len(ws) - 1)
    k = min(1.0, maxw / max(1, tot)); c.save(); c.translate(cx, y); c.rotate(rot); c.scale(k, k); x = -tot / 2
    for w, wd in zip(ws, wid):
        text(c, w, x + 10, 12, size, INK, font='Anton', anchor='l', stroke=INK, sw=size * 0.16)   # drop shadow
        text(c, w, x, 0, size, col, font='Anton', anchor='l', stroke=INK, sw=size * 0.13); x += wd + sp
    c.restore()

def hook_cover(out, top, big, prop='bulb', n=1, recent=(), theme=None):
    """draw a cover -> its look"""
    if theme: art.THEME[0] = theme
    look = pick_look(recent, n); place, side, pal, pose, tilt = look.split('.'); mood, arms = POSES.get(pose, ('happy', 'point'))
    c1, c2, c3 = PALETTES[pal]; rot = {'l': -0.035, 'n': 0.0, 'r': 0.035}[tilt]; t = 1.3
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf); c.set_line_join(cairo.LINE_JOIN_ROUND)
    bg(c, t)
    # the brain and its prop
    by = 1390 if place == 'top' else 590; bx = {'left': 430, 'center': 540, 'right': 650}[side]
    px, py = {'left': (870, by - 260), 'center': (880, by - 330), 'right': (210, by - 260)}[side]
    draw_prop(c, prop if prop in PROPS2 else 'bulb', px, py, 1.0 if side == 'center' else 1.1, t)
    c.save()
    if side == 'right': c.translate(bx, 0); c.scale(-1, 1); c.translate(-bx, 0)
    brain(c, bx, by, 1.38 if side != 'center' else 1.3, t, mood, arms, look=(1, -0.3), talk=0)
    c.restore()
    # the hook, as big as it fits
    bigw = (big or '').upper().split(); top = (top or '').upper()
    lines = [' '.join(bigw)]
    if len(bigw) >= 2 and len(lines[0]) > 8:   # two lines of about the same length
        k = min(range(1, len(bigw)), key=lambda i: max(len(' '.join(bigw[:i])), len(' '.join(bigw[i:])))); lines = [' '.join(bigw[:k]), ' '.join(bigw[k:])]
    y0 = 250 if place == 'top' else 1080
    if top: _words(c, top, W / 2, y0, 900, 190, c1, rot); y0 += 270
    for k, ln in enumerate(lines): _words(c, ln, W / 2, y0 + k * 280, 940, 300, (c2, c3)[k % 2], rot)
    if n: pill(c, f'BRAIN FACT #{n}', W / 2, 1830 if place == 'top' else 110, 50, PURPLE)
    surf.write_to_png(out); return look

def cover(ep_path, vo_dir, out, n=1, recent=()):
    """the thumbnail of a v2 episode: its hook + the brain with the first prop of the video -> the look"""
    ep = json.load(open(ep_path)); h = ep.get('hook', {})
    prop = next((a.get('prop') for b in ep.get('beats', []) for a in b.get('show', []) if a.get('do') == 'prop' and a.get('prop')), 'bulb')
    return hook_cover(out, h.get('top', ''), h.get('big', '') or ep.get('title', ''), prop, n, recent, ep.get('theme', 'cream'))

if __name__ == '__main__':
    if sys.argv[1] == 'part': _part(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
