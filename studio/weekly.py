"""Brain Talk Show weekly long video (16:9): the week's Brain Facts one after another. Each Short plays in the middle at full
height; on the left the week's list (the current fact highlighted), on the right its number and the host. A short intro and
an outro ask for the subscription. Plus a 1280x720 cover with the week's own covers fanned out."""
import json, math, os, subprocess, sys
import numpy as np, soundfile as sf, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
from art import bg as _bg, brain, pill, text, fit, rrect, fill_stroke, hexc, INK, RED, PURPLE, GOLD, BLUE, pad

LW, LH, FPS = 1920, 1080, 30
VX, VW = 656, 608                     # where the Short plays

def lbg(c):
    g = cairo.RadialGradient(LW / 2, LH * 0.45, 100, LW / 2, LH * 0.5, LW * 0.6)
    g.add_color_stop_rgba(0, *hexc('#FFF1D6')); g.add_color_stop_rgba(1, *hexc('#FFD2B0')); c.set_source(g); c.paint()
    c.save(); c.translate(LW / 2, LH / 2)
    for q in range(26):
        a0 = q / 26 * 2 * math.pi; c.move_to(0, 0); c.arc(0, 0, 2400, a0, a0 + math.pi / 26); c.close_path(); c.set_source_rgba(1, 1, 1, 0.22); c.fill()
    c.restore()

def short_title(s, n=30):
    s = s.split(' (')[0].split(':')[0].strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'

def panel(facts, cur, path):
    """the frame around the Short: the week's list on the left, the fact's number and the host on the right"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, LW, LH); c = cairo.Context(surf); lbg(c)
    pill(c, 'BRAIN FACTS OF THE WEEK', 330, 80, 40, PURPLE)
    n = len(facts); rowh = min(120, 900 / max(1, n))
    for i, (title, num) in enumerate(facts):
        y = 160 + i * rowh + rowh / 2; on = i == cur; done = i < cur
        rrect(c, 40, y - rowh / 2 + 8, 580, rowh - 16, 22); fill_stroke(c, '#FFFFFF' if on else '#FFF7EC', stroke=PURPLE if on else '#E6CFB8', lw=8 if on else 4)
        c.new_path(); c.arc(95, y, 30, 0, 2 * math.pi); fill_stroke(c, GOLD if on else ('#B9E6C7' if done else '#FFFFFF'), lw=5)
        text(c, str(i + 1), 95, y + 2, 34, INK, font='Anton')
        t_ = short_title(title, 28).upper(); text(c, t_, 140, y + 2, fit(c, t_, 34 if on else 30, 450, 'Anton'), INK if on else '#7A6A70', font='Anton', anchor='l')
    c.save(); c.translate(VX - 10, -10); rrect(c, 0, 0, VW + 20, LH + 20, 30); c.set_source_rgba(*hexc(INK)); c.fill(); c.restore()
    if cur is not None and 0 <= cur < n:
        text(c, f'FACT {cur + 1}', 1590, 170, 120, RED, font='Anton', stroke=INK, sw=14)
        pill(c, f'BRAIN FACT #{facts[cur][1]}', 1590, 290, 40, PURPLE)
        brain(c, 1590, 720, 0.95, 0.3, 'happy', 'point', look=(-1, 0))
    surf.write_to_png(path)

def card(path, big, small, sub=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, LW, LH); c = cairo.Context(surf); lbg(c)
    brain(c, 480, 620, 1.3, 0.3, 'happy', 'wave', look=(1, 0))
    c.save(); c.translate(1260, 360); c.rotate(-0.04); text(c, big, 0, 0, fit(c, big, 220, 1100, 'Anton'), RED, font='Anton', stroke=INK, sw=24); c.restore()
    text(c, small, 1260, 560, fit(c, small, 110, 1100, 'Anton'), INK, font='Anton', stroke='#FFFFFF', sw=18)
    if sub: pill(c, sub, 1260, 760, 54, PURPLE)
    surf.write_to_png(path)

def enc_still(png, wav, secs, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', png, '-i', wav, '-t', f'{secs:.2f}',
                    '-vf', 'format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-r', str(FPS),
                    '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '2', '-shortest', out], check=True)

def enc_short(png, mp4, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', png, '-i', mp4,
                    '-filter_complex', f'[1:v]scale={VW}:{LH},setsar=1,fps={FPS}[v];[0:v][v]overlay={VX}:0:shortest=1,format=yuv420p[o]',
                    '-map', '[o]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-r', str(FPS),
                    '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '2', out], check=True)

def music(path, secs):
    SR = 44100; n = int(secs * SR); x = pad(n, secs, SR); x = x / (np.max(np.abs(x)) + 1e-9) * 0.25
    x *= np.clip(np.arange(n) / (0.5 * SR), 0, 1) * np.clip((n - np.arange(n)) / (0.8 * SR), 0, 1)
    sf.write(path, np.stack([x, x], 1).astype(np.float32), SR, subtype='PCM_16')

def fetch(url, path):
    if os.path.exists(path): return True
    try:
        r = requests.get(url, timeout=(30, 600))
        if r.status_code == 200 and len(r.content) > 1000: open(path, 'wb').write(r.content); return True
    except Exception: pass
    return False

def cover(facts, thumbs, path, week):
    """1280x720: the week's covers fanned out on the right, how many facts on the left"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, LW, LH); c = cairo.Context(surf); lbg(c)
    imgs = [p for p in thumbs if p and os.path.exists(p)][:3]
    for k, p in enumerate(imgs):
        try:
            im = cairo.ImageSurface.create_from_png(p)
            sx = 340 / im.get_width(); c.save(); c.translate(1380 + (k - (len(imgs) - 1) / 2) * 250, 560); c.rotate((k - (len(imgs) - 1) / 2) * 0.12)
            c.scale(sx, sx); c.translate(-im.get_width() / 2, -im.get_height() / 2)
            rrect(c, -20, -20, im.get_width() + 40, im.get_height() + 40, 50); c.set_source_rgba(*hexc(INK)); c.fill()
            c.set_source_surface(im, 0, 0); c.paint(); c.restore()
        except Exception: pass
    c.save(); c.translate(470, 330); c.rotate(-0.05)
    text(c, f'{len(facts)} BRAIN', 0, 0, 190, RED, font='Anton', stroke=INK, sw=22); text(c, 'FACTS', 0, 200, 190, RED, font='Anton', stroke=INK, sw=22); c.restore()
    pill(c, 'THIS WEEK', 470, 690, 70, PURPLE)
    brain(c, 300, 930, 0.6, 0.3, 'happy', 'wave', look=(1, 0))
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720); o = cairo.Context(out); o.scale(1280 / LW, 720 / LH); o.set_source_surface(surf); o.paint()
    out.write_to_png(path)

def make(work_dir, shorts, week):
    """shorts: [{'title', 'series_n', 'video_url', 'thumb_url'}] -> {'video', 'thumb', 'title', 'description', 'tags', 'seconds'}"""
    os.makedirs(work_dir, exist_ok=True); segs = []; ok = []
    for i, s in enumerate(shorts):
        p = os.path.join(work_dir, f's{i}.mp4')
        if s.get('video_url') and fetch(s['video_url'], p): ok.append(dict(s, path=p))
    if len(ok) < 3: raise RuntimeError(f'only {len(ok)} Shorts could be fetched')
    facts = [(s['title'], s.get('series_n') or '') for s in ok]
    mus = os.path.join(work_dir, 'pad.wav'); music(mus, 8)
    card(os.path.join(work_dir, 'intro.png'), f'{len(ok)} BRAIN FACTS', 'THIS WEEK', 'WATCH TILL THE END')
    enc_still(os.path.join(work_dir, 'intro.png'), mus, 4.0, os.path.join(work_dir, 'seg_00.mp4')); segs.append('seg_00.mp4')
    for i, s in enumerate(ok):
        png = os.path.join(work_dir, f'panel{i}.png'); panel(facts, i, png)
        enc_short(png, s['path'], os.path.join(work_dir, f'seg_{i + 1:02d}.mp4')); segs.append(f'seg_{i + 1:02d}.mp4')
    card(os.path.join(work_dir, 'outro.png'), 'NEW BRAIN FACT', 'EVERY DAY', 'SUBSCRIBE')
    enc_still(os.path.join(work_dir, 'outro.png'), mus, 5.0, os.path.join(work_dir, f'seg_{len(ok) + 1:02d}.mp4')); segs.append(f'seg_{len(ok) + 1:02d}.mp4')
    lst = os.path.join(work_dir, 'segs.txt'); open(lst, 'w').write(''.join(f"file '{os.path.join(work_dir, s)}'\n" for s in segs))
    out = os.path.join(work_dir, 'video.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out], check=True)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout or 0)
    thumbs = []
    for i, s in enumerate(ok[:3]):
        p = os.path.join(work_dir, f'th{i}.png')
        if s.get('thumb_url') and fetch(s['thumb_url'], p): thumbs.append(p)
    th = os.path.join(work_dir, 'thumb.png'); cover(facts, thumbs, th, week)
    title = f'{len(ok)} Psychology Facts About You and the People You Love | Brain Talk Show Week {week}'
    lines = '\n'.join(f'{i + 1}. ' + (f'Brain Fact #{n}: ' if n else '') + t for i, (t, n) in enumerate(facts))
    desc = (f"This week's Brain Facts in one video. Watch them all and tell us which one surprised you most!\n\n{lines}\n\n"
            "A new Brain Fact every day: subscribe so you don't miss one.\n\n#psychology #brain #relationships #parenting")
    for f in segs + ['segs.txt', 'pad.wav']:
        try: os.remove(os.path.join(work_dir, f))
        except OSError: pass
    return {'video': out, 'thumb': th, 'title': title[:100], 'description': desc, 'tags': ['psychology', 'brain facts', 'relationships', 'parenting', 'self improvement',
            'psychology facts', 'brain talk show', 'compilation'], 'seconds': dur}
