"""(life 9 step 3) speech and sound: from a wall of noise to a language it can follow.
One speaker at a time, with turns: an utterance (whole words with their natural length, or a sentence with word times from the TTS
alignment) plays over the moments it lasts, then a pause of 0.5-2 s; two people never start together; a far voice speaks only in
pauses and softer; the TV is off while someone talks to the baby; the baby's babble is answered only in a pause after it stopped.
Two steady voices (mummy, daddy) for the whole life; visitors rare and announced. Sentences come from the records as they happen
(school/sentences9.py), as long as the baby's age allows. Prosody per kind of sentence (praise up and warm, warning down and sharp,
questions rising, the baby's name before a sentence meant for it). The truth of who speaks and whether someone is speaking goes
with every moment for the net's 'who' and 'turn' heads, and a day's shares of speech, silence and background go to the log."""
import math, re
import numpy as np
import school.soundworld as sw
from school.sentences9 import narrate, lamp, need, where, about, max_words, nwords

NEW_WORDS = ['you', 'have', 'under', 'where', 'here', 'push', 'drop', 'gone', 'all', 'auntie']   # after the things' words
WHO = {'mummy': 0, 'daddy': 1, 'other': 2}; NOBODY = 3
PRAISE = ('praise', 'yes', 'good'); WARN = ('hot', 'no', 'warn')
SR = 16000

class Speech9:
    def __init__(self, home, seed=0):
        self.h = home; self.rng = np.random.default_rng(seed + 7)
        from school.family import FamilyVoices
        self.fam = FamilyVoices(seed=seed, threads=2, align=True); home.fam = self.fam
        self.voices = {'mummy': int(home.family_voices[0]), 'daddy': int(home.family_voices[1])}
        self.stream = []; self.q = []; self.far_q = []; self.pause = 0; self.speaking = None; self.stopped = False; self.quiet = 99
        self.day0 = None; self.carrier = 'mummy'; self.last = None; self.out = None; self.uid = 0; self.played = []; self.stats0()   # (audit 14 Dec) every utterance has an id; what was played, with its first and last audible moments
        self.vocab = None if getattr(home, 'open_vocab', False) else set(getattr(home, 'family_vocab', ())) | set(home.w.WORDS) | set(NEW_WORDS)   # (life 12 S2) None: every word is a label

    def stats0(self):
        self.st = {'moments': 0, 'speech': 0, 'silence': 0, 'background': 0, 'utter': 0, 'by': {'mummy': 0, 'daddy': 0, 'other': 0}, 'far': 0, 'answers': 0,
                   'answerWait': 0, 'overlap': 0, 'words': 0, 'maxWords': 0, 'kinds': {}, 'visitors': 0, 'named': 0, 'dropped': 0, 'cancelled': {}}

    # ------------------------------------------------------------ age
    def rate(self): return 1.6 - 0.3 * min(1.0, float(self.h.day) / 60.0)          # slow for a newborn, a little faster by the third month
    def new_day(self):
        if self.h.day != self.day0: self.day0 = self.h.day; self.carrier = 'mummy' if self.rng.random() < 0.5 else 'daddy'

    # ------------------------------------------------------------ what to say
    def _text(self, kind, thing=None, room=None, rec=None, on=None, by_self=False, place=None):
        d = self.h.day; actor = self.carrier
        if kind == 'change' and rec is not None: return narrate(self.rng, rec, d, actor=actor)
        if kind == 'lamp': return lamp(self.rng, on, d, by_self, actor=actor)
        if kind == 'need': return need(self.rng, thing, d)
        if kind == 'where': return where(self.rng, thing, d, place or 'sofa')
        if kind == 'thing' and thing is not None: self.st['named'] += 1; return about(self.rng, thing, d)
        from school.family import SAY, sentence
        if kind in SAY:
            opts = [s for s in SAY[kind] if nwords(s) <= max_words(d)]
            if not opts: opts = [min(SAY[kind], key=nwords)]
            return str(self.rng.choice(opts)).replace('{room}', room or 'kitchen').replace('{thing}', thing or 'ball')
        return None

    def request(self, kind, thing=None, room=None, p=1.0, text=None, who=None, prio=1, answer=False, rec=None, to_baby=True, on=None, by_self=False, place=None, words=None):
        """someone wants to say something: it waits its turn (a queue of at most 3; the oldest low one is dropped)"""
        if not self.h.circ.get('family_here') or self.rng.random() > p: return False
        who = who or self.carrier
        if text is None and words is None:
            if kind not in ('praise',) and not answer and self.rng.random() < 0.02:          # a visitor, rare and announced
                who = 'other'; text = 'hello! auntie is here.'; self.st['visitors'] += 1
            else: text = self._text(kind, thing, room, rec, on, by_self, place)
            if text is None: return False
        if text is not None and to_baby and not answer and kind not in ('praise',) and self.rng.random() < 0.3 and nwords(text) < max_words(self.h.day): text = 'baby, ' + text
        elif text is not None and to_baby and kind in PRAISE and self.rng.random() < 0.4 and 'baby' not in text: text = text.rstrip('!.') + ', baby!'   # (life 10 E; item 1) the name with the praise, as parents say it
        self.uid += 1; u = {'ansM': self.h.nm if answer else None, 'id': self.uid, 'text': text, 'words': words, 'who': who, 'kind': kind, 'prio': prio, 'answer': bool(answer), 'm': self.h.nm}
        if len(self.q) >= 3:
            low = min((x for x in self.q if not x['answer']), key=lambda x: (x['prio'], x['m']), default=None)
            if low is None or low['prio'] > prio: self.st['dropped'] += 1; return False
            self.q.remove(low); self.st['dropped'] += 1
        self.q.append(u); return u['id']
    def request_words(self, words, who=None, answer=True, prio=3):
        """the person's own words to it ('yes', 'light', 'on'): whole real recordings, said in the next pause after it stopped"""
        return self.request('words', words=list(words), who=who, answer=answer, prio=prio, to_baby=False)
    def request_far(self, word):
        """someone far away (the other parent in another room) calls a word: only in a pause, softer"""
        if len(self.far_q) < 2: self.far_q.append(word)

    # ------------------------------------------------------------ the sound of an utterance
    def _trim(self, c, pad=0.05):
        """a real recording cut to its natural length: where its envelope is above a tenth of its peak"""
        x = np.asarray(c, np.float32); env = np.convolve(np.abs(x), np.ones(160, np.float32) / 160, mode='same'); thr = 0.1 * float(env.max() + 1e-6)
        idx = np.where(env > thr)[0]
        if len(idx) == 0: return x
        a, b = max(0, int(idx[0]) - int(pad * SR)), min(len(x), int(idx[-1]) + int(pad * SR)); return x[a:b]
    def _words_wave(self, words, who):
        parts, times, at = [], [], 0
        for w in words:
            if w in self.h.spoken: c = self._trim(self.h.spoken[w][self.rng.integers(len(self.h.spoken[w]))])
            else: c, _ = self.fam.wave_words(w + '.', self.voices.get(who, int(self.rng.integers(800))), self.rate()); c = self._trim(c)
            gap = int(self.rng.uniform(0.15, 0.3) * SR)
            parts.append(c); times.append((w, at / SR, (at + len(c)) / SR)); at += len(c); parts.append(np.zeros(gap, np.float32)); at += gap
        return np.concatenate(parts).astype(np.float32), times
    def _sentence_wave(self, text, who, kind):
        v = self.voices[who] if who in self.voices else int(self.rng.integers(800))
        w, times = self.fam.wave_words(text, v, self.rate()); w = w.astype(np.float32)
        return self.prosody(w, times, kind, text)
    def prosody(self, w, times, kind, text):
        """the tune that carries meaning before words: praise higher and quicker, a warning lower and sharper, a question rising at the end"""
        def resample(x, f): n = max(2, int(len(x) / f)); return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
        if kind in PRAISE or text.strip().endswith('!') and kind not in WARN and 'oh' not in text:
            f = 1.08; w = resample(w, f); times = [(t, a / f, b / f) for t, a, b in times]
        elif kind in WARN or text.startswith(('hot', 'no')):
            f = 0.94; w = resample(w, f) * 1.15; times = [(t, a / f, b / f) for t, a, b in times]
            k = int(0.08 * SR); w[:k] *= np.linspace(0.3, 1.3, k)                     # a sharp onset
        if text.strip().endswith('?'):                                               # rising: the last third glides up
            j = int(0.65 * len(w)); head, tail = w[:j], w[j:]; parts = []; m = 6
            for i in range(m):
                seg = tail[i * len(tail) // m:(i + 1) * len(tail) // m]; parts.append(resample(seg, 1.0 + 0.14 * (i + 1) / m))
            tail2 = np.concatenate(parts); w = np.concatenate([head, tail2]); sc = (j + len(tail2)) / max(1, j + len(tail))
            times = [(t, a if a * SR < j else j / SR + (a * SR - j) * (len(tail2) / max(1, len(tail))) / SR, b if b * SR < j else j / SR + (b * SR - j) * (len(tail2) / max(1, len(tail))) / SR) for t, a, b in times]
        return w, times
    def _chunks(self, w, times, who, kind):
        """the utterance cut into moments; a moment's labels are the words whose centre falls in it (vocabulary words only)"""
        n = int(self.h.sec * SR); k = max(1, -(-len(w) // n)); w = np.pad(w, (0, k * n - len(w)))
        labels = [[] for _ in range(k)]
        for t, a, b in times:
            if self.vocab is None or t in self.vocab: labels[min(k - 1, int((a + b) / 2 * SR) // n)].append(t)
        return [(w[i * n:(i + 1) * n], labels[i], who, kind) for i in range(k)]
    def _start(self, u):
        if u['words'] is not None: w, times = self._words_wave(u['words'], u['who'])
        else: w, times = self._sentence_wave(u['text'], u['who'], u['kind'])
        if getattr(self.h, 'clips', None) is not None:                          # (life 12 S2) how each word sounded, as said: into the bank (the family's ear and the mouth learn from it)
            from school.vocab12 import cut_word
            for t, a, b in times: self.h.clips.add(t, cut_word(w, a, b))
        self.stream = self._chunks(w, times, u['who'], u['kind']); self.speaking = u['who']; self.last = u; u['times'] = [(t, round(float(a), 3), round(float(b), 3)) for t, a, b in times]   # (language brief 14 Dec) the ordered transcript with times, for scoring and night targets only
        u['first'] = self.h.nm; u['last'] = self.h.nm + len(self.stream) - 1; self.played.append(u); del self.played[:-60]
        self.st['utter'] += 1; self.st['by'][u['who']] = self.st['by'].get(u['who'], 0) + 1; nw = len(times); self.st['words'] += nw; self.st['maxWords'] = max(self.st['maxWords'], nw)
        self.st['kinds'][u['kind']] = self.st['kinds'].get(u['kind'], 0) + 1
        if u['answer']: self.st['answers'] += 1; self.st['answerWait'] += self.h.nm - u['m']

    # ------------------------------------------------------------ every moment
    def tick(self):
        """-> (sound of this moment or None, its word labels, far words [(w, 1)]); the truth for the heads in self.truth()"""
        self.new_day(); self.st['moments'] += 1
        self.quiet = 0 if getattr(self.h, 'babbling', False) else self.quiet + 1
        self.stopped = False; out = None; far = []
        if not self.stream:
            free = self.speaking is None and self.pause == 0                 # the pause is over: this moment someone may start
            if self.speaking is not None: self.stopped = True; self.speaking = None; self.pause = int(self.rng.integers(0, 4))   # 0.5-2 s of silence before the next one
            elif self.pause > 0: self.pause -= 1
            if not free and self.speaking is None and self.far_q and self.rng.random() < 0.5: far = [(self.far_q.pop(0), 1)]; self.st['far'] += 1
            elif free and self.q:
                keep = []
                for u in self.q:                                                  # (audit 14 Dec) rechecked before playback: stale small talk, a stale answer, the family gone
                    why = 'stale' if ((not u['answer'] and self.h.nm - u['m'] > 12) or (u['answer'] and self.h.nm - u['m'] > 30)) else 'gone' if (not self.h.circ.get('family_here') or (u['who'] in ('mummy', 'daddy') and self.h.person_xy() is None)) else None
                    if why is None: keep.append(u)
                    else: self.st['cancelled'][why] = self.st['cancelled'].get(why, 0) + 1
                self.q = keep
                u = next((u for u in sorted(self.q, key=lambda x: (-x['prio'], x['m'])) if not u['answer'] or self.quiet >= 1), None)
                if u is not None: self.q.remove(u); self._start(u)
        if self.stream: out = self.stream.pop(0)
        if out is not None: self.st['speech'] += 1
        elif far: self.st['speech'] += 1
        elif getattr(self.h, 'heard_now', None): self.st['background'] += 1
        else: self.st['silence'] += 1
        self.out = out
        return (out[0] if out else None), (out[1] if out else []), far
    def done(self, uid):
        """(audit 14 Dec) has this utterance been played to its end (or was it dropped)? -> 'played' / 'playing' / 'queued' / 'dropped'"""
        if any(u['id'] == uid for u in self.q): return 'queued'
        u = next((u for u in self.played if u['id'] == uid), None)
        if u is None: return 'dropped'
        return 'playing' if (self.last is u and self.stream) else 'played'
    def state(self):
        """(audit 14 Dec) for a restart: the pending talk and the dice; a sounding utterance is cut (counted)"""
        return {'q': [dict(u) for u in self.q], 'far_q': list(self.far_q), 'pause': self.pause, 'quiet': self.quiet, 'carrier': self.carrier, 'day0': self.day0, 'uid': self.uid,
                'rng': self.rng.bit_generator.state, 'st': self.st, 'cut': bool(self.stream)}
    def restore(self, s):
        self.q = [dict(u) for u in s.get('q', [])]; self.far_q = list(s.get('far_q', [])); self.pause = int(s.get('pause', 0)); self.quiet = int(s.get('quiet', 99)); self.carrier = s.get('carrier', self.carrier)
        self.day0 = s.get('day0'); self.uid = int(s.get('uid', self.uid)); self.stream = []; self.speaking = None; self.out = None
        if s.get('rng'): self.rng.bit_generator.state = s['rng']
        if s.get('st'): self.st = s['st']
        if s.get('cut'): self.st['cancelled']['restart'] = self.st['cancelled'].get('restart', 0) + 1
    def truth(self):
        """who speaks near it this moment (0 mummy, 1 daddy, 2 other, 3 nobody) and the turn (0 silent, 1 speaking, 2 just stopped)"""
        return {'who': WHO.get(self.speaking, NOBODY) if self.out else NOBODY, 'turn': 1 if self.out else 2 if self.stopped else 0, 'kind': self.out[3] if self.out else None, 'ansLag': (self.h.nm - self.last['ansM']) if self.out and self.last and self.last.get('ansM') is not None else None, 'uid': (self.last or {}).get('id') if self.out else None}
    def day_stats(self):
        s = dict(self.st); m = max(1, s['moments']); s['shares'] = {k: round(s[k] / m, 3) for k in ('speech', 'silence', 'background')}
        s['answerWait'] = round(s['answerWait'] / max(1, s['answers']), 2); self.stats0(); return s

    # ------------------------------------------------------------ checks
    @staticmethod
    def who_probe(net, home, words=('look', 'ball', 'baby', 'cup', 'light', 'milk'), n=3):
        """can it tell mummy from daddy by sound alone: TTS words by each, through its ears, the 'who' head's answer (chance 0.5)"""
        import torch
        sp = home.sp9; ok = []
        for w in words:
            for who in ('mummy', 'daddy'):
                for k in range(n):
                    c, _ = sp.fam.wave_words(w + '.', sp.voices[who], 1.3 + 0.1 * k); c = sp._trim(c); m = int(home.sec * SR)
                    j = max(range(0, max(1, len(c) - m + 1), 400), key=lambda a: np.abs(c[a:a + m]).mean()); x = np.pad(c[j:j + m], (0, max(0, m - len(c[j:j + m]))))
                    with torch.no_grad(): h = net._ask(sounds=[sw.at(x.astype(np.int16), 0.7, 0.0)]); g = int(net.out_who(h)[0, :2].argmax())
                    ok.append(g == WHO[who])
        return {'whoAcc': round(float(np.mean(ok)), 3), 'whoChance': 0.5, 'n': len(ok)}

def demo_wav(home, path, moments=160, seed=0):
    """(for the ear check) a stretch of the family's talk in the home, written as a stereo wav: every kind of sentence, a babble answered,
    a far call, a visitor, things falling; the carrier stands still by the table"""
    import wave
    rng = np.random.default_rng(seed); sp = home.sp9; home.driver = 'carrier'; home.x, home.y, home.h = 1.8, 1.85, math.pi; home.hour = 10.0
    plan = {2: ('morning', {}), 10: ('thing', {'thing': 'cup'}), 18: ('change', {'rec': {'thing': 'cup', 'kind': 'lift', 'by': 'carrier'}}), 26: ('change', {'rec': {'thing': 'cup', 'kind': 'fall', 'by': 'self'}}),
            34: ('kettle', {}), 44: ('praise', {}), 52: ('words', {'words': ['yes', 'light', 'on'], 'answer': True}), 60: ('where', {'thing': 'ball', 'place': 'sofa'}),
            70: ('lamp', {'on': True, 'by_self': True}), 80: ('change', {'rec': {'thing': 'block3', 'kind': 'stack', 'by': 'self', 'on': 'block2'}}), 90: ('fridge', {}),
            100: ('tap', {}), 110: ('change', {'rec': {'thing': 'bucket', 'kind': 'spill', 'by': 'carrier'}}), 120: ('bed', {}), 130: ('thing', {'thing': 'duck'}), 140: ('dog', {})}
    frames = []
    for i in range(moments):
        if i in plan:
            k, kw = plan[i]
            if k == 'words': sp.request_words(kw['words'])
            else: sp.request(k, p=1.0, prio=2, **kw)
        if i in (50, 51): home.babbling = True
        else: home.babbling = False
        if i == 64: sp.request_far('daddy')
        if i == 105: home.sounding.add('tap')
        if i == 108: home.sounding.discard('tap')
        m = home.moment((0.0, 0.0, 0.0, 0.0)); frames.append(np.asarray(m['ears'], np.int16).T)
    x = np.concatenate(frames)
    with wave.open(path, 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(x.tobytes())
    return path, sp.st
