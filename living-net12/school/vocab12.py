"""life 12 S2: the open vocabulary. Nothing fixes the words in advance: a word enters the self's world the first time a parent says
it. Three pieces:
  GrowingWID   the word table (word -> id). It starts with the home's base words (their ids never change: things, rooms, yes/no...) and
               grows by one id per new word heard, up to V_MAX slots that the self's word-sized parts (embeddings, the readout, the
               organ's heads, the mouth's word embedding) are born with. Unknown words are never assigned while it is closed.
  Clips        what the parents' words sounded like: for every word said in a sentence, the one-second window around it, cut from
               the sentence as it was voiced (piper gives the start and end of each word). A bank per word, a few clips each, capped.
               The family's ear learns from them (Listener12) and the self's mouth (say_bank) copies them at night.
  Listener12   the family's ear that grows: the base words from recordings of many speakers (what adults know), every new word from
               the clips of the parents' own voices as they come; rebuilt at night.
Saved beside the self: <out>/clips.npz; the word list in self.pt ('words')."""
import os, numpy as np

V_MAX = 4096

class GrowingWID(dict):
    """word -> id; WID[w] on an unknown word assigns the next id while open (else KeyError); id(w) gives None instead of raising"""
    def __init__(self, base):
        super().__init__(base); self.words = [None] * len(base)
        for w, i in base.items(): self.words[i] = w
        assert all(w is not None for w in self.words), 'the base table must be dense'
        self.open = False; self.added = 0; self.V_MAX = V_MAX
    def __missing__(self, w):
        if not self.open or len(self.words) >= self.V_MAX or not isinstance(w, str) or not w: raise KeyError(w)
        i = len(self.words); dict.__setitem__(self, w, i); self.words.append(w); self.added += 1; return i
    def id(self, w):
        try: return self[w]
        except KeyError: return None
    def restore(self, words):
        """the saved word list of a self: every word after the base gets its old id back"""
        was = self.open; self.open = True
        try:
            for i, w in enumerate(words):
                if i < len(self.words): assert self.words[i] == w, (i, self.words[i], w)
                else: j = self[w]; assert j == i, (w, j, i)
        finally: self.open = was
        return len(self.words)


class Clips:
    """per word: up to per_word one-second clips (int16, 16 kHz) of how the parents said it; at most cap clips in all"""
    N = 16000
    def __init__(self, per_word=24, cap=30000, seed=0):
        self.c = {}; self.n = 0; self.per_word, self.cap = per_word, cap; self.rng = np.random.default_rng(seed); self.new = 0; self.seen = {}
    def add(self, w, x):
        x = np.asarray(x); assert x.dtype == np.int16 and x.shape == (self.N,), (x.dtype, x.shape)
        self.seen[w] = self.seen.get(w, 0) + 1; lst = self.c.get(w)
        if lst is None:
            if self.n >= self.cap: return False
            lst = self.c[w] = []
        if len(lst) < self.per_word: lst.append(x.copy()); self.n += 1
        else: lst[int(self.rng.integers(len(lst)))] = x.copy()       # a full bank keeps turning over: later sayings replace earlier ones
        self.new += 1; return True
    def words(self, at_least=1): return [w for w, l in self.c.items() if len(l) >= at_least]
    def by_id(self, wid, at_least=2):
        """id -> clips, for the mouth's night lesson (the words the table knows, with at least 2 sayings)"""
        return {wid[w]: l for w, l in self.c.items() if w in wid and len(l) >= at_least}
    def stats(self): return {'words': len(self.c), 'clips': self.n, 'new': self.new, 'heard': int(sum(self.seen.values()))}
    def save(self, path):
        tmp = path + '.tmp.npz'; np.savez_compressed(tmp, **{w: np.stack(l) for w, l in self.c.items() if l}); os.replace(tmp, path); self.new = 0
    @classmethod
    def load(cls, path, **kw):
        c = cls(**kw)
        if os.path.exists(path):
            z = np.load(path)
            for w in z.files: c.c[w] = [x for x in z[w]]; c.n += len(c.c[w])
        return c


def cut_word(w16k, a, b, n=16000, sr=16000):
    """the one-second window around a word said from a to b seconds in a sentence (float32 at 16 kHz, peak ~0.6) -> int16"""
    c = int((a + b) / 2 * sr); j = max(0, min(len(w16k) - 1, c - n // 2)); x = w16k[j:j + n]
    if len(x) < n: x = np.pad(x, (0, n - len(x)))
    return np.clip(x * 32767.0, -32768, 32767).astype(np.int16)


from school.listener import Listener, _norm, loudest
from livingnet.mouth import picture
import torch

class Listener12(Listener):
    """the family's ear that grows: base words from recordings (adults know them); new words from the parents' own clips"""
    def __init__(self, spoken, **kw):
        super().__init__(spoken, **kw); self.words0 = list(self.words); self.M0 = len(self.words0)
        base = self.Y != self.M0; self.X0, self.Y0 = self.X[base], self.Y[base]; self.Xm = self.X[~base]   # the mumble class apart
        self.grown = 0; self.clip_words = []
    def extend(self, clips, at_least=3):
        """rebuild with every clip word that has at least 3 sayings (the base words keep their recordings)"""
        new = [w for w in clips.words(at_least) if w not in self.words0]
        X, Y = [self.X0], [self.Y0]
        for j, w in enumerate(new):
            P = torch.stack([_norm(picture(np.stack([loudest(c)] * 2).astype(np.int16))) for c in clips.c[w]]); X.append(P); Y.append(torch.full((len(P),), self.M0 + j, dtype=torch.long))
        self.words = self.words0 + new; M = len(self.words)
        X.append(self.Xm); Y.append(torch.full((len(self.Xm),), M, dtype=torch.long))
        self.X, self.Y = torch.cat(X), torch.cat(Y); self.grown = len(new); self.clip_words = new
        return len(new)
