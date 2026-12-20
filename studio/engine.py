"""Turns an episode (script + one voice clip per line) into a finished 1080x1920 cartoon short.
Every episode uses the same beats: hook -> story (2-3) -> NOT THIS -> DO THIS -> WHY -> recap -> follow -> question (held ~1 s)."""
import json, math, os, subprocess, sys, wave
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import *

FPS, SR = 30, 24000
LEAD, GAP, TAIL = 0.10, 0.30, 1.0
SHOW = 'BRAIN TALK SHOW'
FOLLOW_LINE = 'Follow the Brain Talk Show for more.'
RED, GREEN, BLUE, PURPLE, GOLD = '#F2475E', '#35C46A', '#3D6BE0', '#7A4CE0', '#FFE14D'

BG = {'hook': ('#FFF1D6', '#FFD2B0'), 'story0': ('#EAF2FF', '#C9DCFF'), 'story1': ('#F0E8FF', '#D6C4FF'), 'story2': ('#EAF2FF', '#C9DCFF'),
      'not': ('#FFE6E6', '#FFC2C7'), 'do': ('#E4F8EA', '#BDEFCB'), 'why': ('#FFF4CC', '#FFE08A'),
      'recap': ('#FFF1D6', '#FFD2B0'), 'follow': ('#F0E8FF', '#D6C4FF'), 'question': ('#EAF2FF', '#C9DCFF')}

def U(s): return (s or '').upper().strip()

# ------------------------------------------------------------------ episode -> timed lines
def lines_of(ep):
    """the spoken lines, in order, each with the scene that shows it"""
    L = [dict(t=ep['hook']['say'], scene='hook', d=ep['hook'])]
    for i, s in enumerate(ep['story'][:3]): L.append(dict(t=s['say'], scene='story%d' % i, d=s))
    for k in ('not', 'do', 'why', 'recap'): L.append(dict(t=ep[k]['say'], scene=k, d=ep[k]))
    L.append(dict(t=FOLLOW_LINE, scene='follow', d={}))
    L.append(dict(t=ep['question']['say'], scene='question', d=ep['question']))
    return L

class Show:
    def __init__(self, ep, vo_dir):
        self.ep = ep; self.L = lines_of(ep)
        cast = ep.get('cast') or {}
        self.g1 = cast.get('guest', 'blue') if cast.get('guest') in ('blue', 'yellow') else 'blue'
        self.g2 = 'yellow' if self.g1 == 'blue' else 'blue'
        t = LEAD
        for i, l in enumerate(self.L):
            a, sr = sf.read(os.path.join(vo_dir, f'{i:02d}.wav'), dtype='float32'); assert sr == SR
            l['audio'] = a; l['start'] = t; l['dur'] = len(a) / SR; t += l['dur'] + GAP
        self.TOTAL = t - GAP + TAIL; self.NF = int(self.TOTAL * FPS)
        self.ENV = self._env(); self.CH = self._chunks()

    def _env(self):
        n = int(self.TOTAL * SR); v = np.zeros(n, np.float32)
        for l in self.L:
            s0 = int(l['start'] * SR); a = l['audio']; v[s0:s0 + len(a)] += a[:n - s0]
        hop = SR // FPS; v = np.concatenate([v, np.zeros(hop * 4, np.float32)])
        e = np.array([np.sqrt(np.mean(v[i * hop:(i + 1) * hop] ** 2)) for i in range(self.NF + 2)])
        e = np.clip(e / (np.percentile(e[e > 0], 95) + 1e-6), 0, 1)
        out = np.zeros_like(e); a = 0
        for i, x in enumerate(e): a = max(x, a * 0.55); out[i] = a
        return out

    def _chunks(self):
        out = []
        for l in self.L:
            words = l['t'].split(); tot = sum(len(w) + 2 for w in words); t0 = l['start']; ws = []
            for w in words:
                d = l['dur'] * (len(w) + 2) / tot; ws.append((w, t0, t0 + d)); t0 += d
            for i in range(0, len(ws), 3):
                g = ws[i:i + 3]; out.append((g[0][1], g[-1][2] + (0.25 if i + 3 >= len(ws) else 0), g))
        return out

    def line_at(self, tt):
        k = 0
        for i, l in enumerate(self.L):
            if tt >= l['start'] - 0.12: k = i
        return k

    # -------------------------------------------------------------- pieces
    def background(self, c, k, tt):
        def paint(sc, alpha=1.0):
            a, b = BG.get(sc, BG['story0'])
            g = cairo.RadialGradient(W / 2, H * 0.42, 100, W / 2, H * 0.5, H * 0.75)
            g.add_color_stop_rgba(0, *hexc(a, alpha)); g.add_color_stop_rgba(1, *hexc(b, alpha)); c.set_source(g); c.paint()
        sc = self.L[k]['scene']; u = tt - (self.L[k]['start'] - 0.12)
        if k > 0 and u < 0.3 and BG.get(self.L[k - 1]['scene']) != BG.get(sc):
            paint(self.L[k - 1]['scene']); paint(sc, ease(u / 0.3))
        else: paint(sc)
        c.set_source_rgba(1, 1, 1, 0.3); off = (tt * 18) % 90
        for yy in range(-90, H + 90, 90):
            for xx in range(0, W + 90, 90):
                c.arc(xx + (45 if (yy // 90) % 2 else 0) - off, yy + off, 5, 0, 2 * math.pi); c.fill()
        sparkles(c, tt)

    def headline(self, c, s, col, u, y=270, size=86, maxw=960):
        q = back(u / 0.3)
        if q <= 0.01 or not s: return
        parts = wrap2(c, U(s), size, maxw)
        c.save(); c.translate(W / 2, y); c.scale(q, q)
        if len(parts) == 1:
            sz = fit(c, parts[0], size, maxw, 'Anton'); text(c, parts[0], 0, 0, sz, col, font='Anton', stroke=INK, sw=sz * 0.16)
        else:
            sz = min(fit(c, p, size * 0.8, maxw, 'Anton') for p in parts)
            for j, p in enumerate(parts): text(c, p, 0, (j - 0.5) * sz * 1.1, sz, col, font='Anton', stroke=INK, sw=sz * 0.16)
        c.restore()

    def bubble(self, c, s, x, y, size, col, q, tail=-1, maxw=620):
        if q <= 0.01 or not s: return
        s = U(s); size = fit(c, s, size, maxw)
        c.save(); c.translate(x, y); c.scale(q, q)
        c.select_font_face('Inter Black'); c.set_font_size(size); tw = c.text_extents(s)[4] + size * 1.2
        rrect(c, -tw / 2, -size * 1.0, tw, size * 2.0, size * 0.8); fill_stroke(c, '#FFFFFF', lw=8)
        c.move_to(tail * 40, size * 0.95); c.line_to(tail * 90, size * 1.9); c.line_to(tail * 95, size * 0.95); fill_stroke(c, '#FFFFFF', lw=7)
        c.rectangle(tail * 40 - (0 if tail > 0 else 55), size * 0.75, 55, 14); c.set_source_rgba(1, 1, 1, 1); c.fill()
        text(c, s, 0, 0, size, col); c.restore()

    def stamp(self, c, s, x, y, q, col):
        if q <= 0.01 or not s: return
        s = U(s); sz = fit(c, s, 90, 560, 'Anton')
        c.save(); c.translate(x, y); c.rotate(-0.18); c.scale(q, q)
        c.select_font_face('Anton'); c.set_font_size(sz); tw = c.text_extents(s)[4]
        rrect(c, -tw / 2 - 30, -sz * 0.78, tw + 60, sz * 1.56, 20); c.set_source_rgba(*hexc(col, 0.12)); c.fill_preserve()
        c.set_source_rgba(*hexc(col)); c.set_line_width(10); c.stroke()
        text(c, s, 0, 0, sz, col, font='Anton'); c.restore()

    def pillfit(self, c, s, x, y, size, bg, fg='#FFFFFF', scale=1.0, maxw=900):
        if not s: return
        s = U(s); pill(c, s, x, y, fit(c, s, size, maxw - size), bg, fg, scale=scale)

    def host(self, c, tt, talk, x=W / 2, y=1290, s=0.42, mood='happy', pose='idle', mic=True, look=(0, 0)):
        brain(c, x, y, s, tt, mood, pose, look=look, talk=talk, mic=mic)

    def card_row(self, c, u, y, ok, a1, a2, t0, col):
        q = back((u - t0) / 0.3)
        if q <= 0.01: return
        c.save(); c.translate(W / 2, y); c.scale(q, q)
        rrect(c, -460, -95, 920, 190, 36); fill_stroke(c, '#FFFFFF', lw=8); badge(c, -360, 0, 0.8, ok)
        a1, a2 = U(a1), U(a2)
        if a2:
            text(c, a1, -260, -36, fit(c, a1, 54, 680, 'Anton'), INK, font='Anton', anchor='l')
            text(c, '= ' + a2, -260, 38, fit(c, '= ' + a2, 44, 680), col, anchor='l')
        else:
            sz = fit(c, a1, 52, 680, 'Anton'); text(c, a1, 60, 0, sz, col, font='Anton', stroke=INK, sw=6)
        c.restore()

    # -------------------------------------------------------------- scenes
    def scene(self, c, l, u, tt, talk):
        sc, d, dur = l['scene'], l['d'], l['dur']; g1, g2 = self.g1, self.g2
        if sc == 'hook':
            brain(c, W / 2 + 170, 1060, 0.62, tt, 'shock' if tt > 1.0 else 'happy', 'cheer', look=(-1, -0.5), skin=g1)
            brain(c, W / 2 - 200, 980, 0.95, tt, 'happy', 'point', look=(1, 0.4), talk=talk, squash=1 - 0.12 * (1 - ease(tt / 0.4)))
            self.bubble(c, d.get('bubble'), W / 2 - 60, 640, 54, BLUE, back(tt / 0.3), tail=-1)
            self.stamp(c, d.get('stamp'), W / 2 + 170, 790, back((tt - 1.0) / 0.25), RED)
        elif sc.startswith('story'):
            lay = d.get('layout', 'prop')
            self.headline(c, d.get('headline'), '#FFFFFF', u, y=270)
            if lay == 'versus':
                t2 = dur * 0.45
                self.bubble(c, d.get('left'), W / 2 - 230, 480, 36, BLUE, back(u / 0.3), tail=-1, maxw=440)
                brain(c, W / 2 - 250, 850, 0.6, tt, d.get('left_mood', 'happy'), 'idle', look=(0, -1), skin=g1)
                self.bubble(c, d.get('right'), W / 2 + 220, 620, 36, GREEN, back((u - t2) / 0.3), tail=1, maxw=440)
                brain(c, W / 2 + 250, 890, 0.6, tt, d.get('right_mood', 'happy'), 'idle', look=(0, -1), skin=g2)
                for x, y, s in ((W / 2 - 250, 1040, d.get('left_label')), (W / 2 + 250, 1080, d.get('right_label'))):
                    if s: text(c, U(s), x, y, fit(c, U(s), 40, 400), INK)
                self.host(c, tt, talk)
            elif lay == 'stat':
                q = back((u - 0.3) / 0.35); big = U(d.get('big', ''))
                if q > 0.01 and big:
                    c.save(); c.translate(W / 2, 620); c.scale(q, q); sz = fit(c, big, 260, 900, 'Anton')
                    text(c, big, 0, 0, sz, GOLD, font='Anton', stroke=INK, sw=22); c.restore()
                self.pillfit(c, d.get('label'), W / 2, 820, 46, PURPLE, scale=back((u - 0.8) / 0.3))
                self.pillfit(c, d.get('source'), W / 2, 930, 30, BLUE, scale=back((u - 1.2) / 0.3))
                brain(c, W / 2 - 230, 1180, 0.55, tt, 'shock', 'cheer', look=(1, -0.5), skin=g1)
                self.host(c, tt, talk, x=W / 2 + 190, y=1200, s=0.5, pose='point', look=(-1, -0.5))
            elif lay == 'choice':
                prop_card(c, W / 2 - 230, 700, 0.85 * back((u - 0.3) / 0.3), d.get('left_prop', 'puzzle_easy'), U(d.get('left_label')), GREEN, tt)
                prop_card(c, W / 2 + 230, 700, 0.85 * back((u - dur * 0.35) / 0.3), d.get('right_prop', 'puzzle_hard'), U(d.get('right_label')), RED, tt)
                text(c, 'OR', W / 2, 700, 70, INK, font='Anton')
                self.host(c, tt, talk, y=1180, s=0.62, mood='think', pose='shrug', look=(math.sin(tt * 3), 0))
            else:  # prop
                prop_card(c, W / 2 + 210, 740, 0.9 * back((u - 0.4) / 0.3), d.get('prop', 'bulb'), U(d.get('prop_label')), d.get('color', GREEN), tt)
                brain(c, W / 2 - 190, 840, 0.68, tt, d.get('mood', 'think'), 'point', look=(1, 0), skin=g1)
                self.pillfit(c, d.get('source'), W / 2, 1110, 32, BLUE, scale=back((u - 0.3) / 0.3))
                self.host(c, tt, talk)
        elif sc in ('not', 'do'):
            ok = sc == 'do'; col = GREEN if ok else RED
            pill(c, 'DO THIS' if ok else 'NOT THIS', W / 2 - 60, 260, 62, col, scale=back(u / 0.35)); badge(c, W / 2 + (210 if ok else 230), 260, back((u - 0.1) / 0.35), ok)
            if d.get('quote'): self.bubble(c, '"' + U(d['quote']).strip('"') + '"', W / 2, 440, 40, col if ok else BLUE, back((u - 0.2) / 0.3), maxw=900)
            prop_card(c, W / 2 + 200, 800, 0.78, d.get('prop', 'bulb'), U(d.get('prop_label')), col, tt, glow=ease((u - 0.8) / 0.4) if ok else 0)
            arrow(c, W / 2 - 60, 810, W / 2 + 25, 810, INK, w=12)
            late = u > dur * 0.5
            if ok: brain(c, W / 2 - 230, 860, 0.62, tt, 'proud', 'cheer', look=(1, 0), skin=g2)
            else: brain(c, W / 2 - 230, 860, 0.62, tt, 'sad' if late else 'think', 'hold', look=(1, 0), skin=g1)
            if d.get('result') and u > dur * 0.5:
                self.pillfit(c, d['result'], W / 2, 1110, 44, INK if not ok else GREEN, GOLD if not ok else '#FFFFFF', scale=back((u - dur * 0.5) / 0.3))
            self.host(c, tt, talk, y=1300, s=0.4, mood='happy' if ok else 'sad')
        elif sc == 'why':
            self.headline(c, 'WHY?', '#FFFFFF', u, y=260, size=110)
            rows = (d.get('rows') or [])[:2]
            for i, r in enumerate(rows):
                self.card_row(c, u, 520 + i * 250, bool(r.get('good')), r.get('key', ''), r.get('value', ''), 0.4 + i * dur * 0.45, GREEN if r.get('good') else RED)
            self.host(c, tt, talk, y=1180, s=0.62, mood='think', pose='point')
        elif sc == 'recap':
            self.headline(c, 'QUICK RECAP', '#FFFFFF', u, y=280, size=110)
            self.card_row(c, u, 540, False, '"' + U(d.get('dont')).strip('"') + '"' if d.get('quoted') else U(d.get('dont')), '', 0.6, RED)
            self.card_row(c, u, 770, True, '"' + U(d.get('do')).strip('"') + '"' if d.get('quoted') else U(d.get('do')), '', dur * 0.45, GREEN)
            self.host(c, tt, talk, y=1190, s=0.6, pose='cheer')
        elif sc == 'follow':
            rrect(c, W / 2 - 420, 230, 840, 320, 44); fill_stroke(c, PURPLE, lw=9)
            text(c, 'FOLLOW', W / 2, 330, 120, GOLD, font='Anton', stroke=INK, sw=14)
            text(c, 'THE BRAIN TALK SHOW', W / 2, 460, 62, '#FFFFFF', font='Anton')
            self.host(c, tt, talk, y=1000, s=1.05, pose='wave')
        elif sc == 'question':
            self.headline(c, d.get('small'), '#FFFFFF', u, y=290, size=66)
            self.headline(c, d.get('big'), GOLD, u - 0.9, y=430, size=120)
            bub = back((u - 1.3) / 0.3)
            if bub > 0.01:
                c.save(); c.translate(W / 2 + 230, 760); c.scale(bub, bub)
                rrect(c, -190, -90, 380, 170, 40); fill_stroke(c, '#FFFFFF', lw=8)
                c.move_to(-80, 75); c.line_to(-120, 140); c.line_to(-20, 78); fill_stroke(c, '#FFFFFF', lw=7)
                text(c, 'COMMENT', 0, -12, 54, BLUE, font='Anton'); c.restore()
                by = 1080 + math.sin(tt * 8) * 18
                arrow(c, W / 2 + 230, by - 120, W / 2 + 230, by + 40, RED, w=20)
            brain(c, W / 2 - 170, 1000, 0.95, tt, 'think', 'point' if u > 1.3 else 'shrug', look=(1, 0.6) if u > 1.3 else (0, 0), talk=talk, mic=u <= 1.3)

    def hook_banner(self, c, tt):
        h = self.ep['hook']; l1, l2 = U(h.get('top')), U(h.get('big'))
        c.save(); c.translate(W / 2, 300); c.rotate(-0.025); q = 1 + 0.07 * (1 - ease(tt / 0.3)); c.scale(q, q)
        s2 = fit(c, l2, 110, 900, 'Anton'); s1 = fit(c, l1, 96, 900, 'Anton')
        c.select_font_face('Anton'); c.set_font_size(s2); tw = max(c.text_extents(l2)[4], 300)
        c.set_font_size(s1); tw = max(tw, c.text_extents(l1)[4])
        rrect(c, -tw / 2 - 40, -140, tw + 80, 290, 30); fill_stroke(c, GOLD, lw=9)
        text(c, l1, 0, -62, s1, INK, font='Anton'); text(c, l2, 0, 58, s2, RED, font='Anton', stroke=INK, sw=12); c.restore()

    def captions(self, c, tt):
        for a, b, g in self.CH:
            if a <= tt < b:
                sc = 0.86 + 0.14 * ease((tt - a) / 0.12)
                c.save(); c.translate(W / 2, 1470)
                c.select_font_face('Anton'); c.set_font_size(92)
                ws = [w.upper() for w, _, _ in g]; sp = 26
                widths = [c.text_extents(w)[4] for w in ws]; tot = sum(widths) + sp * (len(ws) - 1)
                k = min(1.0, 1000 / max(1, tot)); c.scale(sc * k, sc * k); x = -tot / 2
                for (w, s0, e0), ww, wd in zip(g, ws, widths):
                    act = s0 <= tt
                    text(c, ww, x, 0, 92, GOLD if act and tt < e0 + 0.05 else '#FFFFFF', font='Anton', anchor='l', stroke=INK, sw=16)
                    x += wd + sp
                c.restore(); break

    def frame(self, c, f):
        tt = f / FPS; k = self.line_at(tt); l = self.L[k]; u = tt - (l['start'] - 0.12)
        talk = float(self.ENV[min(f, len(self.ENV) - 1)])
        self.background(c, k, tt)
        z = 1.0 + 0.02 * ease(u / max(0.5, l['dur'])) + (0.16 * (1 - ease(tt / 0.6)) if k == 0 else 0)
        c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
        if k > 0 and u < 0.25:
            c.push_group(); c.translate(0, 70 * (1 - ease(u / 0.25))); self.scene(c, l, u, tt, talk); c.pop_group_to_source(); c.paint_with_alpha(ease(u / 0.2))
        else:
            self.scene(c, l, u, tt, talk)
        c.restore()
        if k == 0: self.hook_banner(c, tt)
        else:
            tag = SHOW + (' · EP %d' % self.ep['number'] if self.ep.get('number') else '')
            pill(c, tag, W / 2, 110, 32, PURPLE, alpha=0.95)
        self.captions(c, tt)
        text(c, SHOW, W / 2, 1640, 36, '#FFFFFF', font='Inter Black', stroke=INK, sw=8, alpha=0.8)
        if tt > self.TOTAL - 0.3:
            c.set_source_rgba(0, 0, 0, ease((tt - self.TOTAL + 0.3) / 0.3)); c.paint()

    # -------------------------------------------------------------- audio: voice + very quiet music bed
    def audio(self, path):
        TOTAL = self.TOTAL; n = int(TOTAL * SR); mix = np.zeros(n, np.float32)
        for l in self.L:
            s = int(l['start'] * SR); a = l['audio']; mix[s:s + len(a)] += a[:n - s]
        music = np.zeros(n, np.float32)
        chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
        beat = 60 / 100
        for b in range(int(TOTAL / beat) + 1):
            ch = chords[(b // 4) % 4]; f = ch[b % 3] * 2; s0 = int(b * beat * SR); m = min(n - s0, int(0.5 * SR))
            if m <= 0: continue
            tt = np.arange(m) / SR; env = np.exp(-tt * 7)
            music[s0:s0 + m] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * env * 0.011
            if b % 4 == 0:
                m2 = min(n - s0, int(beat * 4 * SR)); t2 = np.arange(m2) / SR
                for fq in ch: music[s0:s0 + m2] += np.sin(2 * np.pi * fq * t2) * 0.0025 * np.minimum(1, t2 * 4) * np.minimum(1, (beat * 4 - t2) * 4)
        voice = np.abs(mix) > 0.02
        duck = np.convolve(voice.astype(np.float32), np.ones(4800) / 4800, 'same')
        music *= 1 - 0.6 * np.clip(duck * 3, 0, 1)
        s0 = int((TOTAL - 1.6) * SR); m = n - s0
        if m > 0:
            tt = np.arange(m) / SR
            for fq in (261.6, 329.6, 392.0, 523.2): music[s0:] += np.sin(2 * np.pi * fq * tt) * 0.012 * np.exp(-tt * 1.2) * np.minimum(1, tt * 30)
        out = mix + music
        fo = int(0.7 * SR); out[-fo:] *= np.linspace(1, 0, fo) ** 1.5
        out /= max(1.0, np.abs(out).max() / 0.95)
        with wave.open(path, 'w') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

def _part(ep_path, vo_dir, f0, f1, out):
    show = Show(json.load(open(ep_path)), vo_dir)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        c.save(); c.set_operator(cairo.OPERATOR_OVER); show.frame(c, f); c.restore(); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError('encoder failed')

def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets:format=duration',
                        '-of', 'json', path], capture_output=True, text=True)
    js = json.loads(r.stdout or '{}')
    return float(js.get('format', {}).get('duration', 0)), int((js.get('streams') or [{}])[0].get('nb_read_packets', 0))

def render(ep_path, vo_dir, out, parts=None):
    """render in parallel parts, add the sound, and check the file is complete (never hand over a cut-off video)"""
    show = Show(json.load(open(ep_path)), vo_dir); d = os.path.dirname(os.path.abspath(out))
    parts = parts or max(1, min(4, os.cpu_count() or 2))
    cuts = [show.NF * i // parts for i in range(parts + 1)]
    names = [os.path.join(d, f'part{i}.mp4') for i in range(parts)]
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), 'part', ep_path, vo_dir, str(cuts[i]), str(cuts[i + 1]), names[i]]) for i in range(parts)]
    bad = [p.wait() for p in ps]
    if any(bad): raise RuntimeError(f'render part failed: {bad}')
    for i, nm in enumerate(names):
        _, nf = probe(nm)
        if abs(nf - (cuts[i + 1] - cuts[i])) > 1: raise RuntimeError(f'part {i} has {nf} frames, expected {cuts[i + 1] - cuts[i]}')
    lst = os.path.join(d, 'parts.txt'); open(lst, 'w').write(''.join(f"file '{n}'\n" for n in names))
    wav = os.path.join(d, 'mix.wav'); show.audio(wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-c:v', 'copy',
                    '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], check=True)
    dur, nf = probe(out)
    if abs(nf - show.NF) > 2 or dur < show.TOTAL - 0.5: raise RuntimeError(f'video incomplete: {dur:.1f}s/{nf} frames, expected {show.TOTAL:.1f}s/{show.NF}')
    for n in names + [lst, wav]:
        try: os.remove(n)
        except OSError: pass
    return show.TOTAL

def stills(ep_path, vo_dir, times, prefix):
    show = Show(json.load(open(ep_path)), vo_dir)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for t in times:
        c.save(); show.frame(c, int(t * FPS)); c.restore(); surf.write_to_png(f'{prefix}_{t:05.1f}.png')
    return show

if __name__ == '__main__':
    if sys.argv[1] == 'part': _part(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])

def thumbnail(ep_path, vo_dir, out):
    """the Short's cover, drawn for the shelf: a big headline banner, the two brains big and close, the speech bubble and a red stamp"""
    ep = json.load(open(ep_path)); h = ep.get('hook') or {}
    cast = ep.get('cast') or {}; g1 = cast.get('guest', 'blue') if cast.get('guest') in ('blue', 'yellow') else 'blue'
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    g = cairo.RadialGradient(W / 2, H * 0.55, 80, W / 2, H * 0.55, H * 0.8)
    g.add_color_stop_rgba(0, *hexc('#FFF4DE')); g.add_color_stop_rgba(1, *hexc('#FFAE7A')); c.set_source(g); c.paint()
    c.save(); c.translate(W / 2, 1080)
    for q in range(20):
        a0 = q / 20 * 2 * math.pi; c.move_to(0, 0); c.arc(0, 0, 2200, a0, a0 + math.pi / 20); c.close_path(); c.set_source_rgba(1, 1, 1, 0.28); c.fill()
    c.restore()
    c.set_source_rgba(1, 1, 1, 0.35)
    for yy in range(0, H + 90, 90):
        for xx in range(0, W + 90, 90): c.arc(xx + (45 if (yy // 90) % 2 else 0), yy, 5, 0, 2 * math.pi); c.fill()
    # headline banner
    l1, l2 = U(h.get('top')), U(h.get('big'))
    c.save(); c.translate(W / 2, 330); c.rotate(-0.03)
    s2 = fit(c, l2, 150, 940, 'Anton'); s1 = fit(c, l1, 110, 940, 'Anton')
    c.select_font_face('Anton'); c.set_font_size(s2); tw = max(c.text_extents(l2)[4], 300); c.set_font_size(s1); tw = max(tw, c.text_extents(l1)[4])
    rrect(c, -tw / 2 - 45, -s1 - 70, tw + 90, s1 + s2 + 150, 34); fill_stroke(c, GOLD, lw=12)
    text(c, l1, 0, -s2 * 0.42, s1, INK, font='Anton'); text(c, l2, 0, s1 * 0.62, s2, RED, font='Anton', stroke=INK, sw=16); c.restore()
    # the two brains, big
    brain(c, W / 2 + 255, 1340, 0.95, 1.4, 'shock', 'cheer', look=(-1, -0.5), skin=g1)
    brain(c, W / 2 - 170, 1250, 1.42, 0.2, 'happy', 'point', look=(1, 0.4), talk=0.7)
    ss = Show.__new__(Show)
    Show.bubble(ss, c, h.get('bubble'), W / 2 - 40, 790, 70, BLUE, 1.0, tail=-1, maxw=860)
    if h.get('stamp'):
        st = U(h['stamp']); sz = fit(c, st, 90, 560, 'Anton'); c.select_font_face('Anton'); c.set_font_size(sz)
        sw_ = c.text_extents(st)[4] + 60; k = min(1.3, 520 / sw_); x0 = min(W / 2 + 250, W - 40 - sw_ * k / 2)   # never past the right edge
        c.save(); c.translate(x0, 1010); c.scale(k, k); Show.stamp(ss, c, h['stamp'], 0, 0, 1.0, RED); c.restore()
    pill(c, 'BRAIN TALK SHOW', W / 2, 1780, 44, PURPLE)
    surf.write_to_png(out)
    return out
