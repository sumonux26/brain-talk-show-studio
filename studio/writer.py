"""Writes one episode with Gemini (free tier) and checks it against the format."""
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
 "tags": ["8-12 lowercase tags"]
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
    """-> (episode dict, model). Retries with the problems listed until the episode fits the format."""
    nt = ''
    if notes: nt = f"Owner's change request (follow it): {notes}\nPrevious version: {json.dumps(previous, ensure_ascii=False)[:3000] if previous else ''}\n"
    base = RULES.format(pillar=PILLARS.get(pillar, pillar), topic=topic, notes=nt) + '\n' + FORMAT
    last, fix = None, ''
    for attempt in range(3):
        prompt = base + (f"\n\nYour last answer had these problems, fix them all:\n- " + '\n- '.join(fix) if fix else '')
        try:
            txt, model = gemini.generate(prompt, json_out=True, temperature=0.8)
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
    if ep.get('beats'):
        return '\n'.join([ep['title'], ''] + [f"[{b.get('room')}] {b['say']}" for b in ep['beats']])
    from engine import lines_of
    out = [ep['title'], '']
    for l in lines_of(ep): out.append(f"[{l['scene']}] {l['t']}")
    if ep.get('sources'): out += ['', 'Sources:'] + ep['sources'][:3]
    return '\n'.join(out)

# ------------------------------------------------------------------ v2: beats that say what to show on which word
ROOMS2 = ('none', 'lab', 'home', 'party', 'school', 'office', 'park', 'bedroom', 'kitchen')
WHO2 = ('woman', 'man', 'boy', 'girl', 'teen', 'scientist', 'teacher', 'boss', 'grandma', 'grandpa')
ALIAS2 = {'mom': 'woman', 'mother': 'woman', 'dad': 'man', 'father': 'man', 'kid': 'boy', 'child': 'boy', 'son': 'boy', 'daughter': 'girl',
          'student': 'teen', 'worker': 'man', 'partner': 'woman', 'wife': 'woman', 'husband': 'man', 'friend': 'man', 'doctor': 'scientist', 'researcher': 'scientist'}
PROPS2 = list(PROPS) + ['cupcake', 'soda', 'water', 'balloon']
DO2 = {'enter': 'a person walks in: "who"', 'leave': 'a person walks out: "who"', 'mood': 'a person reacts: "who", "mood", "pose"',
       'say': 'a person says a short line in a speech bubble: "who", "text" (max 18 chars)', 'think': 'a thought bubble with a prop: "who", "prop"',
       'prop': 'an object pops up: "prop"', 'no': 'a red cross on the newest prop (or "what": a prop or who)', 'yes': 'a green tick (same targets as no)',
       'meter': 'a level bar rises or falls: "label" (max 12 chars), "from", "to" (0-100, only as a picture of more/less), "real": true ONLY if from/to are the study\'s real percentages',
       'number': 'a big number counts up: "value" (max 8 chars, a REAL figure from the study, e.g. 40%), "label" (max 26 chars)',
       'equal': 'a big = between the two people', 'jump': 'a person bounces with energy: "who"', 'party': 'balloons and confetti',
       'check': 'a to-do row with a tick: "text" (max 14 chars), "prop"', 'source': 'the study name on screen: "text" e.g. "Ward et al. 2017"',
       'look': 'a magnifier glides to "who"', 'sleep': 'a moon appears'}

FORMAT2 = """Return ONLY one JSON object (no markdown) exactly in this shape:
{
 "title": "YouTube title, max 70 characters, curiosity + clear benefit, no clickbait lies, no hashtags",
 "hook": {"top": "title line 1, max 16 chars", "big": "title line 2, max 20 chars"},
 "beats": [ 10 to 13 beats, one spoken sentence each:
   {"say": "max 14 words", "room": ROOM,
    "show": [ 1 to 3 things that happen on screen, each on a word of this beat's sentence:
       {"at": "one word copied exactly from say", "do": ACTION, ...that action's fields} ] }
 ],
 "description": "2-3 short sentences for YouTube + 'Study: <authors, year, journal>'",
 "tags": ["8-12 lowercase tags"]
}
ROOM: none (the host brain on its own stage), """ + ', '.join(ROOMS2[1:]) + """
WHO (people, cute cartoon): """ + ', '.join(WHO2) + """
MOOD: happy, shock, sad, think, proud, angry     POSE: idle, wave, point, cheer, think, hold, shrug, cross
PROP: """ + ', '.join(PROPS2) + """
ACTION:
""" + '\n'.join(f'  {k}: {v}' for k, v in DO2.items())

RULES2 = """You write one episode of BRAIN TALK SHOW: a 40-45 second cartoon short. A pink brain host narrates; the people the
story is about (moms, kids, students, couples, scientists...) appear as cute cartoon people and ACT OUT each sentence the
moment it is spoken: when the voice says "the mom thinks he had sugar", the mom walks in and a thought bubble with a cupcake pops up.
Audience: international, English, adults 18-45, phone viewers. Voice: warm, calm, clear, simple words (a 12-year-old understands).

Topic area: {pillar}
Topic idea: {topic}
{notes}
Hard rules:
- Built on a real, well-replicated finding. Name the real study on screen with a "source" action. Never invent numbers or studies.
  A "number" action shows only a real figure from that study. Meters are pictures of more/less, never fake percentages.
- Honest wording ("in studies", "tend to", "most people"). No medical or diagnostic claims, no manipulation, no stereotypes, no shaming.
- Story, in order: 1) hook question or surprising claim (room none) 2) the short answer (room none) 3) the study: who, what they did,
  2-4 beats, people act it out in a fitting room 4) the result, 1-2 beats (meter, number, equal, yes/no) 5) why it happens, 1-2 beats
  6) what to do today, 2 beats with "check" rows (room none) 7) last beat (room none): a question to the viewer ending with "Comment below!"
- Everything is explained step by step so nobody gets lost. Short sentences. 85-95 spoken words in total (the video must stay under 45 seconds).
- Every sentence gets 1-3 actions, and each action's "at" word is a word in that sentence (the moment it appears).
- A person must "enter" before anything else happens to them in that room; at most 3 people in a room.
- On-screen texts are SHORT and fit the limits. No emojis.
"""

def problems2(ep):
    p = []
    try:
        for k in ('title', 'hook', 'beats'):
            if not ep.get(k): p.append(f'missing {k}')
        if p: return p
        B = ep['beats']
        if not (isinstance(B, list) and 9 <= len(B) <= 14): p.append('beats must be 10-13')
        for i, b in enumerate(B):
            if not b.get('say'): p.append(f'beat {i + 1} has no say'); continue
            if b.get('room') not in ROOMS2: b['room'] = 'none'
            words = {re.sub(r"[^a-z0-9%'-]", '', w.lower()) for w in b['say'].split()}
            keep = []
            for a in (b.get('show') or [])[:3]:
                if not isinstance(a, dict) or a.get('do') not in DO2: continue
                if a.get('who'): a['who'] = ALIAS2.get(str(a['who']).lower(), str(a['who']).lower())
                if a.get('who') and a['who'] not in WHO2: a['who'] = 'man'
                if 'prop' in a and a['prop'] not in PROPS2: a['prop'] = 'bulb'
                if a['do'] in ('enter', 'leave', 'mood', 'say', 'think', 'jump', 'look') and not a.get('who'): continue
                if re.sub(r"[^a-z0-9%'-]", '', str(a.get('at', '')).lower()) not in words: a['at'] = ''
                keep.append(a)
            b['show'] = keep
        if B and B[0].get('room') != 'none': B[0]['room'] = 'none'
        if B and B[-1].get('room') != 'none': B[-1]['room'] = 'none'
        n = sum(_words(b.get('say')) for b in B)
        if n > 100: p.append(f'too long: {n} spoken words, max 95')
        if n < 75: p.append(f'too short: {n} spoken words, min 85')
        if sum(len(b['show']) for b in B) < len(B): p.append('give (almost) every sentence at least one action')
        if not any(a['do'] == 'source' for b in B for a in b['show']): p.append('show the study with a "source" action')
        if len(ep['title']) > 95: ep['title'] = ep['title'][:95]
        bad = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')
        if bad.search(json.dumps(ep, ensure_ascii=False)): p.append('no emojis')
    except Exception as e:
        p.append(f'bad shape: {e}')
    return p

def write2(pillar, topic, notes=None, previous=None):
    nt = ''
    if notes: nt = f"Owner's change request (follow it): {notes}\nPrevious version: {json.dumps(previous, ensure_ascii=False)[:3500] if previous else ''}\n"
    base = RULES2.format(pillar=PILLARS.get(pillar, pillar), topic=topic, notes=nt) + '\n' + FORMAT2
    fix = []
    for attempt in range(3):
        prompt = base + (f"\n\nYour last answer had these problems, fix them all:\n- " + '\n- '.join(fix) if fix else '')
        try:
            txt, model = gemini.generate(prompt, json_out=True, temperature=0.8)
            ep = gemini.parse_json(txt)
        except gemini.QuotaExhausted:
            raise
        except Exception as e:
            fix = [f'answer was not valid JSON ({str(e)[:80]})']; continue
        fix = problems2(ep)
        if not fix:
            ep['pillar'] = pillar; ep['topic'] = topic; ep['v'] = 2
            return ep, model
    raise ValueError('episode failed checks: ' + '; '.join(fix))
