"""Writes one episode with Gemini (grounded in Google Search when the free quota allows) and checks it against the format."""
import json, re
import gemini
from draw import PROPS

PILLARS = {
    'love': 'Love & couples (boyfriend/girlfriend, husband/wife)', 'family': 'Family (parents, kids, siblings)',
    'people': 'People & social life (friends, coworkers, strangers)', 'memory': 'Memory & learning', 'focus': 'Focus & phone',
    'habits': 'Habits & discipline', 'stress': 'Stress & emotions', 'money': 'The money brain', 'myth': 'Brain myths (debunked)',
    'weird': 'Weird brain facts'}
LAYOUTS = ('prop', 'versus', 'stat', 'choice')

FORMAT = """Return ONLY one JSON object (no markdown) exactly in this shape:
{
 "title": "YouTube title, max 70 characters, curiosity + clear benefit, no clickbait lies, no hashtags",
 "cast": {"guest": "blue" or "yellow"},
 "hook": {"say": "max 16 words. First sentence = the surprising claim (max 10 words). Second = promise, e.g. 'Here's what to do instead.'",
          "top": "banner line 1, max 14 chars, e.g. STOP SAYING", "big": "banner line 2, max 20 chars", "bubble": "what a character says, max 20 chars", "stamp": "1-2 word verdict, max 12 chars, e.g. BACKFIRES"},
 "story": [  2 or 3 beats that set up the evidence. Each beat:
   {"say": "max 18 words", "layout": "prop" | "versus" | "stat" | "choice", "headline": "max 22 chars", ...layout fields}
   layout "prop":   "prop": one of PROPS, "prop_label": "max 10 chars", "source": "Author & Author, YEAR" (use on the beat that names the study), "mood": "think"|"happy"|"sad"|"shock"|"proud"
   layout "versus": "left": "max 20 chars", "right": "max 20 chars", "left_label": "max 12 chars", "right_label": "max 12 chars"
   layout "stat":   "big": "the number, max 8 chars, e.g. 2X or 23 MIN or 40%", "label": "max 26 chars", "source": "Author, YEAR"
   layout "choice": "left_prop": PROP, "left_label": "max 10 chars", "right_prop": PROP, "right_label": "max 10 chars"
 ],
 "not": {"say": "must start with 'Not this.' max 18 words", "quote": "the wrong habit/words, max 24 chars", "prop": PROP, "prop_label": "max 10 chars", "result": "what goes wrong, max 24 chars"},
 "do":  {"say": "must start with 'Do this.' max 18 words", "quote": "the better habit/words, max 24 chars", "prop": PROP, "prop_label": "max 10 chars", "result": "what goes right, max 24 chars"},
 "why": {"say": "must start with 'Why?' max 16 words, the mechanism in plain words",
         "rows": [{"key": "max 14 chars", "value": "max 24 chars", "good": true}, {"key": "max 14 chars", "value": "max 24 chars", "good": false}]},
 "recap": {"say": "must start with 'Quick recap.' max 14 words", "dont": "max 24 chars", "do": "max 24 chars", "quoted": true if dont/do are words someone says, else false},
 "question": {"say": "must start with 'So...' max 12 words, a personal question viewers will answer in the comments",
              "small": "first part of the question, max 30 chars", "big": "last part, max 20 chars"},
 "description": "2-3 short sentences for YouTube/Facebook + 'Study: <authors, year, journal>'",
 "tags": ["8-12 lowercase tags"],
 "sources": ["1-3 URLs of the study or a reliable article about it"]
}
PROPS = """ + ', '.join(PROPS)

RULES = """You write one episode of BRAIN TALK SHOW: a 35-40 second cartoon short where a pink brain host explains the psychology of YOU and the people around you.
Audience: international, English, adults 18-45, phone viewers. Voice: warm, clear, simple words (a 12-year-old understands), no jargon.

Topic area: {pillar}
Topic idea: {topic}
{notes}
Hard rules:
- Built on a real, well-replicated finding. Name the real study (authors + year) on screen. If the evidence is weak or failed to replicate, pick a nearby solid finding instead. Never invent numbers or studies.
- Say it honestly: "in studies", "tend to", "most people" - no absolute promises, no medical or diagnostic claims.
- No manipulation tricks, no "dark psychology", no stereotypes about gender, race, nations or ages, no shaming. Kind, useful, family-friendly.
- Structure is fixed: hook -> 2-3 story beats -> Not this -> Do this -> Why -> Quick recap -> question. ("Follow the Brain Talk Show for more." is added automatically - don't write it.)
- All spoken lines together: 100-120 words (about 38 seconds). Short sentences. Contractions are fine.
- On-screen texts are SHORT and must fit the character limits. No emojis anywhere.
- The viewer must leave with one clear action they can do today.
"""

def _words(s): return len(re.findall(r"[\w']+", s or ''))

def problems(ep):
    """format check -> list of problems (empty = good)"""
    p = []
    try:
        for k in ('title', 'hook', 'story', 'not', 'do', 'why', 'recap', 'question'):
            if not ep.get(k): p.append(f'missing {k}')
        if p: return p
        st = ep['story']
        if not (isinstance(st, list) and 2 <= len(st) <= 3): p.append('story must have 2-3 beats')
        for s in st:
            if s.get('layout') not in LAYOUTS: s['layout'] = 'prop'
            for f in ('prop', 'left_prop', 'right_prop'):
                if f in s and s[f] not in PROPS: s[f] = 'bulb'
            if not s.get('say'): p.append('story beat without say')
        for k in ('not', 'do'):
            if ep[k].get('prop') not in PROPS: ep[k]['prop'] = 'bulb'
        if not ep['not']['say'].lower().startswith('not this'): p.append("not.say must start with 'Not this.'")
        if not ep['do']['say'].lower().startswith('do this'): p.append("do.say must start with 'Do this.'")
        if not ep['why']['say'].lower().startswith('why'): p.append("why.say must start with 'Why?'")
        if len(ep['why'].get('rows') or []) < 2: p.append('why needs 2 rows')
        spoken = [ep['hook']['say']] + [s['say'] for s in st] + [ep[k]['say'] for k in ('not', 'do', 'why', 'recap', 'question')]
        n = sum(_words(s) for s in spoken)
        if n > 130: p.append(f'too long: {n} spoken words, max 120')
        if n < 80: p.append(f'too short: {n} spoken words, min 100')
        if _words(ep['hook']['say']) > 20: p.append('hook too long')
        if len(ep['title']) > 95: ep['title'] = ep['title'][:95]
        if (ep.get('cast') or {}).get('guest') not in ('blue', 'yellow'): ep['cast'] = {'guest': 'blue'}
        bad = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')
        if bad.search(json.dumps(ep, ensure_ascii=False)): p.append('no emojis')
    except Exception as e:
        p.append(f'bad shape: {e}')
    return p

def write(pillar, topic, notes=None, previous=None):
    """-> (episode dict, model). Tries a search-grounded draft first, then plain JSON mode; retries with the problems listed."""
    nt = ''
    if notes: nt = f"Owner's change request (follow it): {notes}\nPrevious version: {json.dumps(previous, ensure_ascii=False)[:3000] if previous else ''}\n"
    base = RULES.format(pillar=PILLARS.get(pillar, pillar), topic=topic, notes=nt) + '\n' + FORMAT
    last, fix = None, ''
    for attempt in range(3):
        prompt = base + (f"\n\nYour last answer had these problems, fix them all:\n- " + '\n- '.join(fix) if fix else '')
        try:
            txt, model = gemini.generate(prompt, search=(attempt == 0), json_out=(attempt > 0), temperature=0.8)
            ep = gemini.parse_json(txt)
        except gemini.QuotaExhausted:
            raise
        except Exception as e:
            fix = [f'answer was not valid JSON ({str(e)[:80]})']; continue
        fix = problems(ep)
        if not fix:
            ep['pillar'] = pillar; ep['topic'] = topic
            return ep, model
        last = ep
    raise ValueError('episode failed checks: ' + '; '.join(fix))

def topic_ideas(pillar, avoid, n=5):
    txt, _ = gemini.generate(
        f"Give {n} new episode ideas for BRAIN TALK SHOW (35-second psychology shorts) in the area: {PILLARS.get(pillar, pillar)}.\n"
        "Each must rest on a real, well-replicated study and end in one clear thing viewers can do. No manipulation, no stereotypes.\n"
        f"Avoid these (already done): {'; '.join(avoid[-80:])}\n"
        'Return JSON: [{"topic": "one line: the finding + the action"}]', json_out=True)
    return [i['topic'] for i in gemini.parse_json(txt) if i.get('topic')]

def as_text(ep):
    from engine import lines_of
    out = [ep['title'], '']
    for l in lines_of(ep): out.append(f"[{l['scene']}] {l['t']}")
    if ep.get('sources'): out += ['', 'Sources:'] + ep['sources'][:3]
    return '\n'.join(out)
