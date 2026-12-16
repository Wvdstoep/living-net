"""life 12 W4: the speaking parent (lab/LIFE12-PLAN.md). Everything the self knows about the world and its words enters through what
its parents say to it, from birth (a naked birth: no text before it). The parent talks about what is here now: it names what the baby
looks at and holds, explains what happens, asks 'where is the X?' and answers it, answers the baby's own sounds (praise when its word
fits what it sees or holds), and reads aloud a few short sentences a day. Two modes:
  template: sentences built here from the scene (no network, no key);
  llm:      a language model outside the self (Anthropic API, model MODEL) writes the parent's next utterances from the same scene
            description and the vocabulary; its key is read from KEY_PATH (outside the workspace; never in code, never in chat).
            Every utterance is still spoken by the family's voices (piper) and heard by the self as sound; the model is the parent's
            mind, never the baby's. If the key or the network is missing the parent falls back to the templates and counts it.
The home calls tick() each moment (after its own talk); utterances go through the speech scheduler (speech9.request, prio 2;
answers prio 3). Stats in self.st (into the day's log by homelife.day_stats).
"""
import json, os, re, threading, time
import numpy as np

KEY_PATH = '/app/local/secrets/anthropic.key'
MODEL = 'claude-haiku-5-5'
API = 'https://api.anthropic.com/v1/messages'
ROOMS = ['kitchen', 'bedroom', 'living room', 'bathroom']
KINDS = ('name', 'explain', 'question', 'answer', 'read', 'praise')

READ = [   # read aloud: tiny stories over the vocabulary (a few a day, at quiet moments)
    'the dog sees the ball. the dog wants the ball. the ball is under the sofa.',
    'mummy makes tea. the kettle is hot. the cup is on the table.',
    'the duck says squeak. the baby laughs. the duck is in the bath.',
    'it is dark. daddy puts the light on. now the room is light.',
    'the cat sleeps on the bed. the cat is warm. shh, the cat sleeps.',
    'where are the keys? the keys are in the box. daddy has the keys.',
    'the ball goes up. the ball comes down. the ball bounces.',
    'the door is open. mummy comes in. hello, mummy!',
    'the baby has the cup. the cup has water. the baby drinks.',
    'the blocks go up, up, up. oh! the blocks fall down.',
]

class Parent12:
    def __init__(self, home, mode='template', seed=0, key_path=KEY_PATH, model=MODEL, every=(8, 18), reads_per_day=6, pool=6):
        self.h = home; self.mode = mode; self.rng = np.random.default_rng(seed + 12); self.every = every; self.cool = int(self.rng.integers(*every))
        self.key_path, self.model, self.pool_n = key_path, model, pool; self.reads_per_day = reads_per_day
        self.pool = []; self.inflight = False; self.lock = threading.Lock(); self.day = -1; self.pending_q = None; self.last_scene = None
        self.st = {'said': 0, 'kinds': {k: 0 for k in KINDS}, 'llm': 0, 'llmErr': 0, 'fallback': 0, 'reads': 0, 'answered': 0, 'praised': 0, 'lastErr': None}
        self.vocab = sorted(set(getattr(home, 'family_vocab', ())) | set(home.w.WORDS))
        if mode == 'llm' and not os.path.exists(key_path): self.st['lastErr'] = f'no key at {key_path}: templates'; self.mode = 'template-nokey'

    # ---------------------------------------------------------------- the scene, in words
    def scene(self):
        h = self.h; room = ROOMS[h.w.room_of(h.x, h.y)] if hasattr(h.w, 'room_of') else 'room'
        sees = h.sees() if hasattr(h, 'sees') else None; held = getattr(h, 'held', None)
        near = [t[0] for t in (h.t9.things_now() if getattr(h, 't9', None) is not None else []) if t[1] == h.w.room_of(h.x, h.y) and np.hypot(t[2] - h.x, t[3] - h.y) < 2.5][:6]
        lit = bool(h.lights[h.w.room_of(h.x, h.y)]) if getattr(h, 'lights', None) else True
        said = getattr(h, 'robot_said', None); guess = getattr(h, 'last_guess', None)
        ev = [e for e in getattr(h, 'events', [])[-3:] if isinstance(e, str)]
        return {'day': int(h.day), 'hour': round(float(h.hour), 1), 'room': room, 'lit': lit, 'sees': sees, 'held': held, 'near': near, 'said': said, 'guess': guess,
                'carrier': getattr(getattr(h, 'sp9', None), 'carrier', 'mummy'), 'driver': getattr(h, 'driver', None), 'events': ev}

    # ---------------------------------------------------------------- templates
    def _name(self, t):
        from school.sentences9 import name; t = name(t)
        return str(self.rng.choice(['that is the {t}.', 'look, the {t}.', 'see the {t}? the {t}.', 'this is a {t}. {t}.', 'the {t}. that is the {t}.'])).format(t=t)
    def _explain(self, s):
        from school.sentences9 import name
        if s['held']: t = name(s['held']); return str(self.rng.choice(['you have the {t}. you hold the {t}.', 'the {t} is in your hand.', 'you hold the {t}. the {t} is yours now.'])).format(t=t)
        if not s['lit']: return str(self.rng.choice(['it is dark here. the light is off.', 'dark. we need the light.', 'the light is off. it is dark.']))
        if s['hour'] < 9: return str(self.rng.choice(['good morning. it is morning.', 'morning, baby. a new day.']))
        if s['hour'] > 20: return str(self.rng.choice(['it is night. soon we sleep.', 'night time. sleepy.']))
        return str(self.rng.choice(['we are in the {r}.', 'this is the {r}. we are in the {r}.', '{c} is here with you in the {r}.'])).format(r=s['room'], c=s['carrier'])
    def _question(self, s):
        from school.sentences9 import name
        cand = [t for t in s['near'] if t != s['held']] or ([s['sees']] if s['sees'] else [])
        if not cand: return None
        t = str(self.rng.choice(cand)); self.pending_q = (t, self.h.nm); return str(self.rng.choice(['where is the {t}?', '{t}? where is the {t}?', 'can you see the {t}? where is it?'])).format(t=name(t))
    def _answer_q(self):
        from school.sentences9 import name
        t, _ = self.pending_q; self.pending_q = None; s = self.last_scene or self.scene(); nm = name(t)
        if s['held'] == t: return f'yes! you have the {nm}. there is the {nm}.'
        if t in s['near']: return str(self.rng.choice(['there is the {t}. there.', 'there, the {t}. look.', 'here. the {t} is here.'])).format(t=nm)
        return str(self.rng.choice(['the {t} is not here. it is in another room.', 'hmm, where is the {t}? not here.'])).format(t=nm)
    def _answer_baby(self, s):
        """the baby made a word: praise when it fits what it sees or holds; else an answer in words"""
        from school.sentences9 import name
        w = s['said'] or s['guess']
        if w is None: return None, None
        if w in (s['held'], s['sees']) or (w == 'light' and s['lit']) or (w == 'dark' and not s['lit']):
            self.h.praised = True; self.st['praised'] += 1; return f'yes! {name(w)}! {name(w)}, yes!', 'praise'
        if w in s['near']: return f'{name(w)}? yes, the {name(w)} is here.', 'answer'
        if w in ROOMS or w in ('kitchen', 'bedroom', 'living', 'bathroom'): return f'{w}? we are in the {s["room"]}.', 'answer'
        return str(self.rng.choice(['{w}? you say {w}.', '{w}. yes, {w}.', 'you said {w}. {w}.'])).format(w=name(w)), 'answer'
    def _template(self, s):
        if self.pending_q is not None and self.h.nm - self.pending_q[1] >= 6: return self._answer_q(), 'answer'
        u = self.rng.random()
        t = s['held'] or s['sees'] or (str(self.rng.choice(s['near'])) if s['near'] else None)   # what it holds, looks at, or a thing near (the parent points)
        if u < 0.35 and t: return self._name(t), 'name'
        if u < 0.55: return self._explain(s), 'explain'
        if u < 0.75:
            q = self._question(s)
            if q: return q, 'question'
        if self.st['reads'] < self.reads_per_day * (s['day'] + 1) and u < 0.9: self.st['reads'] += 1; return str(self.rng.choice(READ)), 'read'
        return self._explain(s), 'explain'

    # ---------------------------------------------------------------- the language model as the parent's mind
    def _ask_llm(self, s):
        """in a thread: a few utterances for the next moments, from the scene and the vocabulary (JSON list of {kind, text})"""
        try:
            import urllib.request
            key = open(self.key_path).read().strip()
            sysmsg = ('You are the mother or father of a baby in a small home with a kitchen, a bedroom, a living room and a bathroom. The baby is a '
                      'learning robot that hears only sound; it knows nothing but what you say to it and what its body feels. Speak as a loving parent '
                      'speaks to a baby of this age (day ' + str(s['day']) + '): short, warm, concrete sentences about what is here NOW, in natural parent '
                      'language: every word you say is heard and can be learned. The things and rooms of its home are called: ' + ', '.join(self.vocab) + '. Name what it looks at and holds, explain what happens, ask '
                      '"where is the X?" for things that are near and answer it yourself, and read aloud a tiny story now and then. Never invent things '
                      'that are not in the scene. Answer ONLY with a JSON list of ' + str(self.pool_n) + ' objects {"kind": one of name/explain/question/answer/read, "text": the sentence}.')
            body = {'model': self.model, 'max_tokens': 600, 'system': sysmsg, 'messages': [{'role': 'user', 'content': 'The scene now: ' + json.dumps(s)}]}
            req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            with urllib.request.urlopen(req, timeout=20) as r: out = json.loads(r.read())
            text = ''.join(b.get('text', '') for b in out.get('content', [])); m = re.search(r'\[.*\]', text, re.S); items = json.loads(m.group(0)) if m else []
            got = [(str(x.get('text', '')).strip().lower(), x.get('kind', 'explain') if x.get('kind') in KINDS else 'explain') for x in items if isinstance(x, dict) and x.get('text')]
            got = [(t, k) for t, k in got if 0 < len(t) < 160]
            with self.lock: self.pool = got[:self.pool_n]; self.st['llm'] += 1
        except Exception as e:
            with self.lock: self.st['llmErr'] += 1; self.st['lastErr'] = str(e)[:120]
        finally:
            with self.lock: self.inflight = False

    def _llm(self, s):
        with self.lock:
            if self.pool: return self.pool.pop(0)
            start = not self.inflight
            if start: self.inflight = True
        if start: threading.Thread(target=self._ask_llm, args=(s,), daemon=True).start()
        self.st['fallback'] += 1; return self._template(s)   # until the model answers: the templates

    # ---------------------------------------------------------------- each moment
    def tick(self):
        h = self.h; sp = getattr(h, 'sp9', None)
        if sp is None or not h.circ.get('family_here'): return None
        if h.day != self.day: self.day = h.day; self.pending_q = None
        s = self.scene(); self.last_scene = s
        self.acool = max(0, getattr(self, 'acool', 0) - 1)
        if (s['said'] is not None or s['guess'] is not None) and self.acool == 0:   # it made a sound the family took for a word (or nearly): answer it now, then listen a while
            self.acool = 6; text, kind = self._answer_baby(s)
            if text and sp.request('praise' if kind == 'praise' else 'thing', text=text, p=1.0, prio=3, answer=True):
                self.st['said'] += 1; self.st['kinds'][kind] += 1; self.st['answered'] += 1; self.cool = max(self.cool, 3); return text
        if self.cool > 0: self.cool -= 1; return None
        if sp.q or sp.speaking is not None: return None
        text, kind = self._llm(s) if self.mode == 'llm' else self._template(s)
        if text and sp.request('thing' if kind in ('name', 'answer') else 'change', text=text, p=1.0, prio=2):
            self.st['said'] += 1; self.st['kinds'][kind] += 1; self.cool = int(self.rng.integers(*self.every)); h.events.append(f'parent ({kind}): "{text}"'); return text
        return None
    def day_stats(self): return {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.st.items()}
