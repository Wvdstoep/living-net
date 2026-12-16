"""(life 9 step 6) learning progress as a feeling: per thing or place it attends to, the recent error of its own forecasts (the look it
expected before it looked; the words it expected before it listened) and the FALL of that error over the last minutes of attention.
Not surprise: a thing it cannot predict at all (noise) has a high error that does not fall, so it gives nothing; a thing it has mastered
has a low error that cannot fall, so it gives nothing; a thing it is getting better at gives the feeling. Its own actions count double:
a sample taken while its own hand or drive changed the thing weighs 2 (the error fall of 'what happens when I push this' beats 'what
happens when I watch this'). The ledger survives a restart (state / restore) and gives the day's numbers (day_stats)."""
import numpy as np

class Progress9:
    WIN, MIN_N, MASTERED = 24, 8, 0.12                                # samples of attention per key; the fewest for a verdict; an error below which a thing is known

    def __init__(self, win=WIN, min_n=MIN_N):
        self.win, self.min_n = win, min_n
        self.hist = {}                                                # key -> list of [moment, error, weight]
        self.seen = {}                                                # key -> {'n', 'err0', 'err', 'best', 'own', 'minutes'} today
        self.cur = None; self.learn = 0.0; self.m = 0; self.last_err = None
        self.hist_w = {}; self.learn_w = 0.0; self.pend_w = {}                             # (language brief 14 Dec) the word-forecast errors, apart
        self.firsts = {}                                              # key -> first day its error fell (the day it started learning the thing)
        self.day = None

    def new_day(self, day):
        self.day = day; self.seen = {}; self.learn = 0.0; self.cur = None; self.pend_w = {}

    @staticmethod
    def key_of(check):
        """what it attends to this moment: the thing it sees, else the room it is in"""
        s = check.get('sees')
        if s is not None: return str(s)
        r = check.get('room')
        return None if r is None else 'room:%s' % r

    WORD_FEEL = False                                                 # (language brief 14 Dec) the words' progress is measured and logged; it enters the feeling only once validated

    def observe(self, key, err, err_w=None, own=False):
        """one moment of attention to `key` with the look-forecast error of this moment (0..1) and, when a person spoke, the word-forecast error;
        own: its own action changed the thing this moment. Each modality is compared with itself only (a moment without words is no evidence)."""
        self.m += 1; self.cur = key; self.last_err = None if err is None else float(err)
        if err_w is not None: hw = self.hist_w.setdefault(key, []) if key is not None else None
        if key is not None and err_w is not None:
            hw.append([self.m, float(err_w), 2.0 if own else 1.0]); del hw[:-self.win]; self.learn_w = self.progress(key, words=True)
            sw = self.seen.get(key)                                             # (life 10 R5) the word progress is written to THIS context at the word's moment (also a moment without a look error)
            if sw is not None: sw['bestW'] = max(sw.get('bestW', 0.0), self.learn_w)
            else: self.pend_w[key] = max(self.pend_w.get(key, 0.0), self.learn_w)
        else: self.learn_w = round(self.learn_w * 0.9, 4) if self.learn_w > 0.01 else 0.0   # (life 10 H h4) no new word this moment: no evidence of word learning; the feeling fades instead of standing still
        if key is None or err is None: self.learn = 0.0; return 0.0
        h = self.hist.setdefault(key, []); h.append([self.m, float(err), 2.0 if own else 1.0]); del h[:-self.win]
        s = self.seen.setdefault(key, {'n': 0, 'err0': float(err), 'err': float(err), 'best': 0.0, 'own': 0, 'learn': 0.0})
        s['n'] += 1; s['err'] = round(0.8 * s['err'] + 0.2 * float(err), 4); s['own'] += int(bool(own))
        self.learn = self.progress(key); s['best'] = max(s['best'], self.learn); s['learn'] = round(s['learn'] + self.learn, 3)
        if self.WORD_FEEL: self.learn = max(self.learn, self.learn_w)
        if key in self.pend_w: s['bestW'] = max(s.get('bestW', 0.0), self.pend_w.pop(key))   # (life 10 R5) word progress heard here before the first look error; never the global feeling of another context
        s['nW'] = len(self.hist_w.get(key, []))
        if self.learn > 0.1 and key not in self.firsts: self.firsts[key] = self.day
        return self.learn

    def progress(self, key, words=False):
        """the fall of the (weighted) error from the first half of the recent attention to the second half, relative to the first: 0..1;
        nothing under min_n samples, nothing when the error is already below MASTERED, nothing when it did not fall"""
        h = (self.hist_w if words else self.hist).get(key)
        if not h or len(h) < self.min_n: return 0.0
        a = np.asarray(h, np.float32); k = len(a) // 2
        e0 = float((a[:k, 1] * a[:k, 2]).sum() / a[:k, 2].sum()); e1 = float((a[k:, 1] * a[k:, 2]).sum() / a[k:, 2].sum())
        if e0 < self.MASTERED: return 0.0
        return float(np.clip((e0 - e1) / (e0 + 1e-6), 0.0, 1.0))

    def error(self, key, words=False):
        h = (self.hist_w if words else self.hist).get(key)
        return None if not h else float(np.mean([x[1] for x in h[-6:]]))

    def now(self):
        return {'key': self.cur, 'err': None if self.last_err is None else round(self.last_err, 3), 'learn': round(self.learn, 3), 'learnW': round(self.learn_w, 3)}

    def day_stats(self):
        keys = sorted(self.seen, key=lambda k: -self.seen[k]['n'])
        return {'things': {k: dict(self.seen[k], err0=round(self.seen[k]['err0'], 3)) for k in keys[:12]},
                'learning': [k for k in keys if self.seen[k]['best'] > 0.1], 'mastered': [k for k in keys if self.seen[k]['err'] < self.MASTERED and self.seen[k]['n'] >= self.min_n],
                'firsts': dict(self.firsts), 'moments': sum(s['n'] for s in self.seen.values()), 'learningW': [k for k in keys if self.seen[k].get('bestW', 0.0) > 0.1], 'wordFeel': self.WORD_FEEL}

    def state(self):
        return {'hist': {k: [list(x) for x in v] for k, v in self.hist.items()}, 'histW': {k: [list(x) for x in v] for k, v in self.hist_w.items()}, 'seen': self.seen, 'firsts': self.firsts, 'm': self.m, 'day': self.day}

    def restore(self, s):
        self.hist = {k: [list(x) for x in v] for k, v in (s.get('hist') or {}).items()}; self.seen = dict(s.get('seen') or {}); self.firsts = dict(s.get('firsts') or {})
        self.m = int(s.get('m', 0)); self.day = s.get('day'); self.hist_w = {k: [list(x) for x in v] for k, v in (s.get('histW') or {}).items()}
