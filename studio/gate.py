"""Cheap check (no heavy installs): is there anything to do this run? prints work=yes/no for GitHub Actions."""
import datetime as dt, json, os, requests
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SP = os.path.join(ROOT, 'state', 'state.json')
st = json.load(open(SP)) if os.path.exists(SP) else {}
cfg = json.load(open(os.path.join(ROOT, 'config.json')))
now = dt.datetime.now(dt.timezone.utc)
work, why = False, ''

def current_slot():
    for h in sorted(cfg['slots_utc'], reverse=True):
        start = now.replace(hour=h, minute=0, second=0, microsecond=0)
        if start > now: start -= dt.timedelta(days=1)
        if now - start < dt.timedelta(hours=cfg.get('slot_hours', 4)): return start.strftime('%Y-%m-%dT%H')

tok = os.environ.get('TG_TOKEN')
if tok:
    try:
        r = requests.get('https://api.telegram.org/' + 'b' + 'ot' + tok + '/getUpdates', params={'offset': st.get('tg_offset', 0), 'limit': 1, 'timeout': 0}, timeout=30).json()
        if r.get('result'): work, why = True, 'telegram message'
    except Exception as e: work, why = True, 'telegram check failed'
stages = [v.get('stage') for v in (st.get('items') or {}).values()]
if not st.get('paused') and st.get('tg_chat'):
    if any(s in ('need_script', 'make') for s in stages): work, why = True, 'video in progress'
    if cfg.get('post_mode', 'draft') == 'draft':   # every finished video goes to the drafts at once, up to per_day new videos a day
        if any(s in ('preview', 'approved') for s in stages): work, why = True, 'send to drafts'
        bd = (now + dt.timedelta(hours=6)).date()
        made = sum(1 for v in (st.get('items') or {}).values() if v.get('created') and v.get('stage') != 'dropped' and not v.get('weekly')
                   and (dt.datetime.fromisoformat(v['created']) + dt.timedelta(hours=6)).date() == bd)
        if not any(s in ('need_script', 'make', 'preview', 'approved') for s in stages) and made < cfg.get('per_day', len(cfg['slots_utc'])): work, why = True, 'next video'
    else:
        slot = current_slot()
        if slot and slot not in st.get('slots_done', []) and 'approved' in stages: work, why = True, 'post time'
        if sum(s in ('need_script', 'make', 'preview', 'approved') for s in stages) < cfg.get('queue', 2): work, why = True, 'queue needs a new video'
if not st.get('paused') and any((now - dt.datetime.fromisoformat(t['at'])).total_seconds() > 15 * 60 for t in st.get('thumb_todo', [])): work, why = True, 'youtube thumbnail'
wd = cfg.get('long_weekday'); bd_ = (now + dt.timedelta(hours=6)).date()
if not st.get('paused') and wd is not None and bd_.weekday() == wd and st.get('last_weekly_day') != bd_.isoformat(): work, why = True, 'weekly video'
if os.environ.get('FORCE') == 'true': work, why = True, 'forced'
print('reason:', why or 'nothing to do')
with open(os.environ.get('GITHUB_OUTPUT', '/dev/null'), 'a') as f: f.write(f"work={'yes' if work else 'no'}\n")
