"""Brain Talk Show studio: topic -> script -> voice -> cartoon video -> (owner approves in Telegram) -> posted at the next slot on YouTube/Facebook.
Runs on GitHub Actions; every run reads new Telegram messages/buttons, moves the work one or more steps forward, saves progress in state/ and exits."""
import datetime as dt, json, os, random, re, shutil, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini, writer, voice, engine, telegram as tg, publish

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STATE = os.path.join(ROOT, 'state', 'state.json')
WORK = os.path.join(ROOT, 'work')
CFG = json.load(open(os.path.join(ROOT, 'config.json')))
TOPICS = json.load(open(os.path.join(ROOT, 'topics.json')))

def publish_hold_days(): return int(os.environ.get('FB_HOLD_DAYS', '10'))

def fb_resched_drafts(st):
    """one time: Facebook drafts made before the 10-day rule become scheduled posts, 3 hours apart"""
    if not DRAFT or st.get('fb_resched_done'): return
    old = [p for p in st.get('posted', []) if p.get('facebook') and p.get('at', '') >= '2026-12-19T11:05']
    base = int(now().timestamp()) + publish_hold_days() * 86400; ok, bad = [], []
    for k, p in enumerate(old):
        err = publish.fb_schedule(p['facebook'], base + k * 3 * 3600)
        (bad if err else ok).append(p.get('title', '')[:45] + (f' -> {err[:120]}' if err else ''))
    st['fb_resched_done'] = True
    if old: say(st, f"📅 Facebook drafts -> scheduled ({len(ok)}/{len(old)}), from " + dt.datetime.utcfromtimestamp(base).strftime('%d %b') + ", 3h apart. App: Content → Reels → Scheduled → Publish now" + ('\n⚠️ failed:\n' + '\n'.join(bad) if bad else ''))

def now(): return dt.datetime.now(dt.timezone.utc)
DRAFT = CFG.get('post_mode', 'draft') == 'draft'   # draft: every finished video goes straight to YouTube (private) and Facebook (draft); the owner publishes by hand
def bd_day(iso): return (dt.datetime.fromisoformat(iso) + dt.timedelta(hours=6)).date()
def made_today(st): return sum(1 for v in st['items'].values() if v.get('created') and v['stage'] != 'dropped' and not v.get('weekly') and bd_day(v['created']) == (now() + dt.timedelta(hours=6)).date())
def log(*a): print(now().strftime('%H:%M:%S'), *a, flush=True)

def load():
    if os.path.exists(STATE): return json.load(open(STATE))
    return {'tg_chat': None, 'tg_offset': 0, 'items': {}, 'used_topics': [], 'posted': [], 'paused': False, 'turn': 0}

def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, 'w'), indent=1, ensure_ascii=False)

def say(st, text, rows=None):
    if st.get('tg_chat'):
        try: return tg.send_long(st['tg_chat'], text, rows)
        except Exception as e: log('telegram send failed:', str(e)[:200])

# ------------------------------------------------------------------ schedule
ACTIVE = ('need_script', 'make')
WAITING = ('preview', 'approved')
OPEN = ACTIVE + WAITING

def current_slot():
    n = now(); span = CFG.get('slot_hours', 4)
    for h in sorted(CFG['slots_utc'], reverse=True):
        start = n.replace(hour=h, minute=0, second=0, microsecond=0)
        if start > n: start -= dt.timedelta(days=1)
        if n - start < dt.timedelta(hours=span): return start.strftime('%Y-%m-%dT%H')
    return None

def next_slot_text():
    n = now(); best = None
    for h in CFG['slots_utc']:
        t = n.replace(hour=h, minute=0, second=0, microsecond=0)
        if t <= n: t += dt.timedelta(days=1)
        best = t if best is None or t < best else best
    return (best + dt.timedelta(hours=6)).strftime('%-I:%M %p') + ' Bangladesh time'

def open_items(st, stages=OPEN):
    return sorted([k for k, v in st['items'].items() if v['stage'] in stages])

def due_new_item(st):
    if st['paused'] or open_items(st, ACTIVE): return False
    if DRAFT:   # extra_day (a BD date in config.json): one test video more that day
        extra = 1 if CFG.get('extra_day') == str((now() + dt.timedelta(hours=6)).date()) else 0
        return not open_items(st) and made_today(st) < CFG.get('per_day', len(CFG['slots_utc'])) + extra
    return len(open_items(st)) < CFG.get('queue', 2)

def week_shorts(st):
    """this week's posted Shorts that can go into the weekly video (their files are still on the release)"""
    out = []
    for p in st['posted']:
        it = st['items'].get(p.get('id'), {})
        if it.get('weekly') or not it.get('video_url') or hours_since(p.get('at')) > 7 * 24 + 6: continue
        out.append({'title': p.get('title') or it.get('topic', ''), 'series_n': it.get('series_n'), 'video_url': it['video_url'], 'thumb_url': it.get('thumb_url')})
    return out

def hours_since(iso):
    return (now() - dt.datetime.fromisoformat(iso)).total_seconds() / 3600 if iso else 1e9

def want_weekly(st):
    """the weekly long video: once on the configured Bangladesh weekday (6 = Sunday), from at least 4 of the week's Shorts"""
    wd = CFG.get('long_weekday')
    if wd is None or st['paused']: return False
    if any(v.get('weekly') and v['stage'] in OPEN for v in st['items'].values()): return False
    bd = (now() + dt.timedelta(hours=6)).date()
    return bd.weekday() == wd and st.get('last_weekly_day') != bd.isoformat() and len(week_shorts(st)) >= 4

def pick_weekly(st):
    st['week_n'] = st.get('week_n', 0) + 1; st['last_weekly_day'] = (now() + dt.timedelta(hours=6)).date().isoformat()
    iid = now().strftime('%Y%m%d%H%M%S') + 'W'
    st['items'][iid] = {'stage': 'make', 'weekly': True, 'fmt': 'long', 'week': st['week_n'], 'topic': f"Week {st['week_n']}", 'pillar': 'weekly',
                        'created': now().isoformat(), 'shorts': week_shorts(st), 'script': {'title': f"Week {st['week_n']}"}}
    log('weekly video', st['week_n']); return iid

def make_weekly(st, iid):
    import weekly
    it = st['items'][iid]; d = os.path.join(WORK, iid)
    try: r = weekly.make(d, it['shorts'], it['week'])
    except Exception as e:
        log('weekly failed:', traceback.format_exc()[-600:]); it['render_fail'] = it.get('render_fail', 0) + 1
        if it['render_fail'] >= 2: it['stage'] = 'dropped'; say(st, f"⚠️ Weekly video {it['week']} could not be made: {str(e)[:200]}")
        return
    it.update(script={'title': r['title'], 'description': r['description'], 'tags': r['tags']}, video=r['video'], thumb=r['thumb'],
              duration=round(r['seconds'], 1), stage='approved' if DRAFT else 'preview')
    try: it['thumb_url'] = publish.public_url(r['thumb'], f'th_{iid}.png'); it['video_url'] = publish.public_url(r['video'], f'v_{iid}.mp4')
    except Exception as e: log('could not store weekly:', str(e)[:200])
    if not DRAFT: say(st, f"🎬 Weekly video ready: {r['title']} ({int(r['seconds'] // 60)} min)", [[('🚀 Post', f'post:{iid}'), ('🗑 Drop', f'drop:{iid}')]])

def pick_topic(st, user_topic=None):
    """next topic: follows the pillar rotation (3 love, 2 family/people, 3 own brain, 2 money/myths/weird per 10)"""
    if user_topic:
        pillar, topic, tid = st.get('last_pillar', 'people'), user_topic, 'u-' + re.sub(r'\W+', '-', user_topic.lower())[:40]
        low = user_topic.lower()
        for p, words in (('love', ('partner', 'couple', 'boyfriend', 'girlfriend', 'husband', 'wife', 'love', 'date')),
                         ('family', ('kid', 'child', 'parent', 'mom', 'dad', 'sibling', 'family', 'teen')), ('money', ('money', 'spend', 'buy', 'price'))):
            if any(w in low for w in words): pillar = p; break
    else:
        rot = CFG['rotation']; group = rot[st.get('turn', 0) % len(rot)]; st['turn'] = st.get('turn', 0) + 1
        pillars = CFG['groups'][group][:]; random.shuffle(pillars)
        used = set(st['used_topics']); pick = None
        for p in pillars:
            pool = [t for t in TOPICS if t['pillar'] == p and t['id'] not in used]
            if pool: pick = random.choice(pool); break
        if pick: pillar, topic, tid = pick['pillar'], pick['topic'], pick['id']
        else:
            pillar = pillars[0]
            done = [t['topic'] for t in TOPICS] + [p['topic'] for p in st['posted']]
            try: ideas = writer.topic_ideas(pillar, done)
            except gemini.QuotaExhausted: log('gemini quota: topic later'); st['turn'] -= 1; return
            ideas = [i for i in ideas if i not in done]
            if not ideas: return
            topic = ideas[0]; tid = 'g-' + re.sub(r'\W+', '-', topic.lower())[:40]
    iid = now().strftime('%Y%m%d%H%M%S')
    st['items'][iid] = {'stage': 'need_script', 'topic': topic, 'pillar': pillar, 'created': now().isoformat()}
    st['used_topics'].append(tid); st['last_pillar'] = pillar
    log('new topic:', pillar, '|', topic)
    return iid

# ------------------------------------------------------------------ steps
def make_script(st, iid, notes=None):
    it = st['items'][iid]
    try:
        ep, model = (writer.write2 if CFG.get('style') == 'v2' else writer.write)(it['pillar'], it['topic'], notes=notes, previous=it.get('script'))
    except gemini.QuotaExhausted as e:
        log('gemini quota: script later |', str(e)[:400]); return
    except Exception as e:
        log('script failed:', str(e)[:300]); it['script_fail'] = it.get('script_fail', 0) + 1
        if it['script_fail'] >= 3:
            it['stage'] = 'dropped'; say(st, f"⚠️ Couldn't write a good script for \"{it['topic']}\". Skipped it, picking another topic.")
        return
    it.update(script=ep, stage='make', script_model=model)
    shutil.rmtree(os.path.join(WORK, iid), ignore_errors=True)

UPL = publish
# ------------------------------------------------------------------ YouTube thumbnails: set a while after upload (a Short takes it only once YouTube has processed it)
def queue_thumb(st, iid, vid, thumb, title=''):
    if not (vid and thumb and os.path.exists(thumb)): return
    jpg = os.path.splitext(thumb)[0] + '_yt.jpg'
    try:
        __import__('subprocess').run(['ffmpeg', '-v', 'error', '-y', '-i', thumb, '-q:v', '2', jpg], check=True)
        url = UPL.public_url(jpg, f'th_{iid}.jpg')
    except Exception as e: log('thumbnail store failed:', str(e)[:200]); return
    st.setdefault('thumb_todo', []).append({'vid': vid, 'url': url, 'at': now().isoformat(), 'tries': 0, 'title': title[:60]})

def redo_thumbs(st):
    """new covers for videos already on YouTube: assets/thumbs/redo.json {video id: look}, the picture is assets/thumbs/<id>.jpg.
    Each video is queued once (st['thumb_redo']); a queued one gets the new picture."""
    f = os.path.join(ROOT, 'assets', 'thumbs', 'redo.json')
    if not os.path.exists(f): return
    done = st.setdefault('thumb_redo', [])
    titles = {p.get('youtube'): p.get('title', '') for p in st.get('posted', [])}
    for vid, look in json.load(open(f)).items():
        if vid in done: continue
        done.append(vid); st.setdefault('cover_used', []).append(look)
        url = f'https://raw.githubusercontent.com/sumonux26/brain-talk-show-studio/main/assets/thumbs/{vid}.jpg'
        old = [t for t in st.setdefault('thumb_todo', []) if t['vid'] == vid]
        if old: old[0]['url'] = url; continue
        st['thumb_todo'].append({'vid': vid, 'url': url, 'at': (now() - dt.timedelta(minutes=16)).isoformat(), 'tries': 0, 'title': titles.get(vid, '')[:60]})

def do_thumbs(st):
    if not st.get('thumb_todo') or not UPL.yt_enabled(): return
    left = []
    for t in st['thumb_todo']:
        if (now() - dt.datetime.fromisoformat(t['at'])).total_seconds() < 15 * 60: left.append(t); continue
        err = ''
        try:
            r = UPL.requests.get(t['url'], timeout=60)
            if r.status_code != 200: err = f'thumbnail file {r.status_code}'
            else:
                os.makedirs(WORK, exist_ok=True); p = os.path.join(WORK, f"th_{t['vid']}.jpg"); open(p, 'wb').write(r.content)
                err = UPL.yt_set_thumb(t['vid'], p)
        except Exception as e: err = str(e)[:300]
        if not err: log('thumbnail set', t['vid']); continue
        if err.startswith('429'):   # YouTube: too many thumbnails lately. Not the picture's fault: wait 2 hours, try the rest later too
            rest = st['thumb_todo'][st['thumb_todo'].index(t):]; t['err'] = err; log('thumbnail rate limit, the rest wait 2 hours:', len(rest))
            for x in rest: x['at'] = (now() + dt.timedelta(minutes=105)).isoformat()
            left += rest; break
        t['tries'] += 1; t['err'] = err; t['at'] = now().isoformat(); log('thumbnail failed', t['vid'], err)
        if t['tries'] >= 12: say(st, f"⚠️ YouTube thumbnail not set: {t.get('title', '')}\n{err[:300]}"); continue
        left.append(t)
    st['thumb_todo'] = left

def cover_file(it):
    """the cover drawn when the video was made; this runner's disk is new each run, so draw it again (same look) if it is gone"""
    th = it.get('thumb')
    if th and not os.path.exists(th) and it.get('thumb_url'):
        try:
            r = publish.requests.get(it['thumb_url'], timeout=60)
            if r.status_code == 200: os.makedirs(os.path.dirname(th), exist_ok=True); open(th, 'wb').write(r.content)
        except Exception as e: log('cover download failed:', str(e)[:200])
    if th and not os.path.exists(th) and not it['script'].get('beats'):
        try:
            import thumbs
            os.makedirs(os.path.dirname(th), exist_ok=True); ep = dict(it['script']); ep.setdefault('pillar', it.get('pillar'))
            thumbs.make(ep, th, look=it.get('thumb_look'))
        except Exception as e: log('cover redraw failed:', str(e)[:200])
    return th

def make_video_v2(st, iid):
    """v2: people act out every sentence on its words (studio/show.py); cover = a real frame + hook title + series number"""
    import show
    it = st['items'][iid]; ep = it['script']
    d = os.path.join(WORK, iid); os.makedirs(d, exist_ok=True)
    import art; ep['theme'] = art.TOPIC_THEME.get(it.get('pillar', ''), 'cream')   # one soft colour per topic, video and cover
    ep_path = os.path.join(d, 'ep.json'); json.dump(ep, open(ep_path, 'w'), indent=1, ensure_ascii=False)
    vo, out = os.path.join(d, 'vo'), os.path.join(d, 'video.mp4')
    sp = CFG.get('voice_speed', 0.88); log('voice v2'); show.synth(ep, vo, CFG.get('voice', 'af_heart'), speed=sp)
    T = show.Show(ep, vo).T; MAXS = CFG.get('max_seconds', 45)
    if T > MAXS:   # too long: the same words a little faster (never faster than normal speech)
        sp2 = min(1.0, sp * T / (MAXS - 1)); log(f'video {T:.1f}s > {MAXS}s, voice speed {sp} -> {sp2:.2f}')
        shutil.rmtree(vo, ignore_errors=True); show.synth(ep, vo, CFG.get('voice', 'af_heart'), speed=sp2); T = show.Show(ep, vo).T
        if T > MAXS + 1 and it.get('too_long', 0) < 2:   # still too long: write a shorter script
            it['too_long'] = it.get('too_long', 0) + 1; log(f'still {T:.1f}s: new, shorter script')
            it['stage'] = 'need_script'; it.pop('script', None); shutil.rmtree(d, ignore_errors=True); return
    log('render v2'); total = None
    for attempt in range(2):
        try: total = show.render(ep_path, vo, out); break
        except Exception as e: log('render failed:', traceback.format_exc()[-600:])
    if total is None:
        it['render_fail'] = it.get('render_fail', 0) + 1
        if it['render_fail'] >= 2: it['stage'] = 'need_script'; it.pop('script', None)
        return
    if not it.get('series_n'): st['series_n'] = st.get('series_n', 0) + 1; it['series_n'] = st['series_n']
    it.update(stage='preview', video=out, duration=round(total, 1))
    recent = [v.get('thumb_look') for _, v in sorted(st['items'].items()) if v.get('thumb_look') and v is not it]
    recent = [r for r in st.get('cover_used', []) if r not in recent] + recent   # every look ever used, oldest first
    try:
        th = os.path.join(d, 'thumb.png'); it['thumb_look'] = show.cover(ep_path, vo, th, it['series_n'], recent); it['thumb'] = th
        st.setdefault('cover_used', []).append(it['thumb_look'])
        it['thumb_url'] = publish.public_url(th, f'th_{iid}.png')       # this runner's disk is gone by the time it is posted
    except Exception as e: log('cover failed:', str(e)[:200])
    try: it['video_url'] = publish.public_url(out, f'v_{iid}.mp4')
    except Exception as e: log('could not store video:', str(e)[:200])
    cap = f"🎬 Brain Fact #{it['series_n']}: {ep['title']}  ({int(total)}s · {it['pillar']})\nPost it? It goes out at the next free slot."
    if DRAFT: it['stage'] = 'approved'; return
    say(st, '📝 Script (check it):\n\n' + writer.as_text(ep))
    rows = [[('🚀 Post', f'post:{iid}'), ('✏️ Change', f'fix:{iid}')], [('🗑 Drop', f'drop:{iid}')]]
    try: it['tg_msg'] = (tg.send_video(st['tg_chat'], out, cap, rows) or {}).get('message_id')
    except Exception as e:
        log('preview send failed:', str(e)[:200]); say(st, cap + (f"\n{it['video_url']}" if it.get('video_url') else ''), rows)

def make_video(st, iid):
    it = st['items'][iid]; ep = it['script']
    if it.get('weekly'): return make_weekly(st, iid)
    if ep.get('beats'): return make_video_v2(st, iid)
    d = os.path.join(WORK, iid); os.makedirs(d, exist_ok=True)
    ep_path = os.path.join(d, 'ep.json'); json.dump(ep, open(ep_path, 'w'), indent=1, ensure_ascii=False)
    vo, out = os.path.join(d, 'vo'), os.path.join(d, 'video.mp4')
    texts = [l['t'] for l in engine.lines_of(ep)]
    log('voice'); speech = voice.synth(texts, vo, CFG.get('voice'))
    est = speech + engine.GAP * (len(texts) - 1) + engine.LEAD + engine.TAIL
    target = CFG.get('target_seconds', 40)
    if est > target + 4:   # a bit too long: read a little faster instead of cutting words
        sp = min(1.15, est / (target + 2)); log(f'{est:.1f}s is long, speed {sp:.2f}'); voice.synth(texts, vo, CFG.get('voice'), speed=sp)
    log('render'); total = None
    for attempt in range(2):
        try: total = engine.render(ep_path, vo, out); break
        except Exception as e: log('render failed:', str(e)[:300])
    if total is None:
        it['render_fail'] = it.get('render_fail', 0) + 1
        if it['render_fail'] >= 2: it['stage'] = 'need_script'; it.pop('script', None)
        return
    it.update(stage='preview', video=out, duration=round(total, 1))
    recent = [v.get('thumb_look') for _, v in sorted(st['items'].items()) if v.get('thumb_look') and v is not it][-2:]
    try: it['thumb_look'] = engine.thumbnail(ep_path, vo, os.path.join(d, 'thumb.png'), recent); it['thumb'] = os.path.join(d, 'thumb.png')
    except Exception as e: log('thumbnail failed:', str(e)[:200])
    try: it['video_url'] = publish.public_url(out, f'v_{iid}.mp4')
    except Exception as e: log('could not store video:', str(e)[:200])
    cap = f"🎬 {ep['title']}  ({int(total)}s · {it['pillar']})\nPost it? It goes out at the next free slot."
    if DRAFT: it['stage'] = 'approved'; return
    say(st, '📝 Script (check it):\n\n' + writer.as_text(ep))
    rows = [[('🚀 Post', f'post:{iid}'), ('✏️ Change', f'fix:{iid}')], [('🗑 Drop', f'drop:{iid}')]]
    try: it['tg_msg'] = (tg.send_video(st['tg_chat'], out, cap, rows) or {}).get('message_id')
    except Exception as e:
        log('preview send failed:', str(e)[:200]); say(st, cap + (f"\n{it['video_url']}" if it.get('video_url') else ''), rows)

def pin_comment(ep):
    """One short comment for the user to pin by hand. Never blocks posting."""
    try:
        txt, _ = gemini.generate(
            "Write ONE short YouTube comment (max 25 words) that the channel will pin under its video. "
            "It must ask viewers a simple, personal question about the video's topic so they reply. "
            "Friendly, plain English, one emoji at most, no hashtags, no links.\n"
            f"Video title: {ep.get('title','')}\nHook: {ep.get('hook','') or ep.get('description','')[:200]}\n"
            "Return only the comment text.", temperature=0.8)
        t = (txt or '').strip().strip('"').strip()
        if 5 < len(t) < 300: return t
    except Exception as e: log('pin comment failed:', str(e)[:200])
    return "Has this ever happened to you? Tell me in the comments 👇"

def publish_item(st, iid):
    it = st['items'][iid]; ep = it['script']; path = it['video']; res = it.setdefault('posted', {})
    if not os.path.exists(path) and it.get('video_url'):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r = publish.requests.get(it['video_url'], timeout=(30, 600))
        if r.status_code == 200: open(path, 'wb').write(r.content)
    if not os.path.exists(path): log('video file missing, re-render'); it['stage'] = 'make'; return
    dur, nf = engine.probe(path)
    if dur < 20: log('stored video looks cut off, re-render'); it['stage'] = 'make'; return
    long = it.get('fmt') == 'long'; title = ep['title'][:100] if long else ep['title'][:88] + ' #shorts'
    desc = ep.get('description', '') if long else (f"Brain Fact #{it['series_n']}\n\n" if it.get('series_n') else '') + ep.get('description', '') + ('\n\nSources:\n' + '\n'.join(ep['sources'][:3]) if ep.get('sources') else '') + '\n\n#psychology #brain #relationships'
    if publish.yt_enabled() and 'youtube' not in res:
        try: res['youtube'] = publish.yt_upload(path, title, desc, ep.get('tags', []), privacy='private' if DRAFT else 'public'); log('youtube', res['youtube']); queue_thumb(st, iid, res['youtube'], cover_file(it), ep.get('title', ''))
        except Exception as e: log('youtube failed:', str(e)[:300])
    if publish.fb_enabled() and 'facebook' not in res:
        try: res['facebook'] = (publish.fb_video(path, title, desc, it.get('video_url'), draft=DRAFT) if long else publish.fb_reel(path, ep['title'] + '\n\n' + desc, draft=DRAFT)); log('facebook', res['facebook'])
        except Exception as e: log('facebook failed:', str(e)[:300])
    wanted = [k for k, ok in (('youtube', publish.yt_enabled()), ('facebook', publish.fb_enabled())) if ok]
    if wanted and (all(k in res for k in wanted) or it.get('post_tries', 0) >= 2):
        it['stage'] = 'done'; st['last_post_at'] = now().isoformat()
        if it.get('tg_msg'): tg.mark(st['tg_chat'], it.get('tg_msg'), '📥 In drafts' if DRAFT else '✅ Posted')
        st['posted'].append({'id': iid, 'topic': it['topic'], 'pillar': it['pillar'], 'title': ep['title'], 'at': now().isoformat(), **res})
        if DRAFT:
            links = [f"YouTube (private): https://studio.youtube.com/video/{res['youtube']}/edit"] if 'youtube' in res else []
            if 'facebook' in res: links.append('Facebook: scheduled ' + (dt.datetime.utcnow() + dt.timedelta(days=publish_hold_days())).strftime('%d %b') + ' (app: Content → Reels → Scheduled → Publish now)')
        else:
            links = [f"YouTube: https://youtu.be/{res['youtube']}"] if 'youtube' in res else []
            if 'facebook' in res: links.append('Facebook ✅')
        miss = [k for k in wanted if k not in res]
        say(st, (f"📥 Draft ready: {ep['title']}\n" if DRAFT else f"✅ Posted: {ep['title']}\n") + '\n'.join(links) + (f"\n⚠️ Not posted on: {', '.join(miss)}" if miss else '') + ('\n\n📌 Pin comment:\n' + pin_comment(ep) if 'youtube' in res else ''))
        shutil.rmtree(os.path.join(WORK, iid), ignore_errors=True)
    else:
        it['post_tries'] = it.get('post_tries', 0) + 1

# ------------------------------------------------------------------ Telegram
HELP = ("Commands:\n/status - what is in the queue\n/next - make a new video now\n/topic <idea> - make a video about your own idea\n"
        "/postnow - post the next approved video right now\n/pause, /resume\nTo change a video: press ✏️ Change under it, then write what to change.")

def handle(st, ev):
    if st.get('tg_chat') is None:
        if ev['kind'] == 'text' and ev['text'].strip().startswith('/start'):
            st['tg_chat'] = ev['chat']; save(st)
            say(st, "👋 Brain Talk Show studio connected. Every finished video comes here for your OK.\n" + HELP)
        return
    if ev['chat'] != st['tg_chat']: return
    if ev['kind'] == 'button':
        try: tg.answer(ev['cb'])
        except Exception as e: log('answer failed (old tap, fine):', str(e)[:120])
        parts = ev['data'].split(':'); act, iid = parts[0], parts[1] if len(parts) > 1 else None
        it = st['items'].get(iid)
        if not it or it['stage'] in ('done', 'dropped'): return
        if act == 'post' and it['stage'] in ('approved', 'publish'):
            tg.mark(st['tg_chat'], ev.get('msg'), '✅ Approved'); return
        if act == 'post' and it['stage'] == 'preview':
            it['stage'] = 'approved'; it['approved_at'] = now().isoformat()
            it['tg_msg'] = ev.get('msg') or it.get('tg_msg'); tg.mark(st['tg_chat'], ev.get('msg'), '✅ Approved')
            ahead = len(open_items(st, ('approved',))) - 1
            say(st, f"👍 Approved: {it['script']['title']}\n⏰ Goes out at {next_slot_text()}" + (f" (after {ahead} other)" if ahead > 0 else '') + '.')
        elif act == 'fix':
            for v in st['items'].values(): v.pop('await_notes', None)
            tg.mark(st['tg_chat'], ev.get('msg'), '✏️ Waiting for your changes…')
            it['await_notes'] = True; say(st, f"✏️ What should change in \"{it.get('topic')}\"? Reply with a message.")
        elif act == 'drop':
            tg.mark(st['tg_chat'], ev.get('msg'), '🗑 Dropped')
            it['stage'] = 'dropped'; say(st, '🗑 Dropped. I will make another one.')
    else:
        txt = ev['text'].strip()
        if txt.startswith('/status'):
            rows = [f"• {v.get('topic', '?')[:60]} - {v['stage']}" for k, v in sorted(st['items'].items()) if v['stage'] in OPEN]
            say(st, f"Paused: {st['paused']}\nPosted so far: {len(st['posted'])}\nNext slot: {next_slot_text()}\nQueue:\n" + ('\n'.join(rows) or '(empty)'))
        elif txt.startswith('/postnow'): st['post_now'] = True; say(st, '🚀 Posting the next approved video now…')
        elif txt.startswith('/pause'): st['paused'] = True; say(st, '⏸ Paused. Nothing new will be made or posted.')
        elif txt.startswith('/resume'): st['paused'] = False; say(st, '▶️ Resumed.')
        elif txt.startswith('/next'):
            iid = pick_topic(st)
            if iid: say(st, f"✍️ Making a new video: {st['items'][iid]['topic']}")
        elif txt.startswith('/topic'):
            t = txt[len('/topic'):].strip()
            if t: pick_topic(st, t); say(st, f"✍️ Making your topic: {t}")
            else: say(st, 'Write it like: /topic Why couples fight more when they are tired')
        elif txt.startswith('/help') or txt.startswith('/start'): say(st, HELP)
        else:
            tgt = [k for k, v in st['items'].items() if v.get('await_notes') and v['stage'] in OPEN] or open_items(st, ('preview',))[-1:]
            if tgt:
                it = st['items'][tgt[0]]; it.update(stage='need_script', notes=txt); it.pop('await_notes', None)
                say(st, f"✍️ Remaking \"{it.get('topic')}\" with your notes …")
            else: say(st, HELP)

# ------------------------------------------------------------------ main
def main():
    st = load()
    if tg.enabled():
        try:
            evs, st['tg_offset'] = tg.updates(st.get('tg_offset', 0))
            for ev in evs:
                try: handle(st, ev)
                except Exception as e: log('could not handle', ev.get('kind'), str(e)[:200])
            save(st)
        except Exception as e: log('telegram read failed:', str(e)[:200])
    if not st.get('tg_chat'):
        log('waiting for the owner to send /start in Telegram'); save(st); return
    try:
        if not st['paused']: redo_thumbs(st); do_thumbs(st); save(st)
        if not st['paused'] and DRAFT:
            fb_resched_drafts(st); save(st)
            for iid in open_items(st, ('preview', 'approved'))[:1]: publish_item(st, iid); save(st)
        if not st['paused']:
            slot = current_slot(); ready = open_items(st, ('approved',))
            if not DRAFT and slot and ready and slot not in st.setdefault('slots_done', []):
                iid = ready[0]; publish_item(st, iid)
                if st['items'][iid]['stage'] == 'done': st['slots_done'] = (st['slots_done'] + [slot])[-20:]
                save(st)
            if st.pop('post_now', False):
                ready = open_items(st, ('approved',))
                if ready: publish_item(st, ready[0]); save(st)
                else: say(st, 'Nothing approved yet. Press 🚀 Post under a video first.')
            if due_new_item(st): pick_topic(st); save(st)
            if want_weekly(st): pick_weekly(st); save(st)
            for iid in open_items(st, ACTIVE)[:1]:
                it = st['items'][iid]
                if it['stage'] == 'need_script': make_script(st, iid, it.pop('notes', None)); save(st)
                if it['stage'] == 'make': make_video(st, iid); save(st)
    except Exception:
        log('error:\n' + traceback.format_exc()[-1500:])
        say(st, '⚠️ Studio error, will retry next run:\n' + traceback.format_exc()[-600:])
    save(st)

if __name__ == '__main__':
    main()
