"""
listener.py — the person's ears. The person understands a sound as a word only when it is close to how people really say
that word (real recordings of Speech Commands speakers: their sound pictures). Nothing the network makes is read as text
directly: it must make a sound that a person would hear as 'on', 'stop', 'go', ... Otherwise it is just a noise.
"""
import numpy as np, torch
from livingnet.mouth import picture, picture_wave

def loudest(c, n=8000, hop=800):
    c = np.asarray(c, np.float32); j = max(range(0, max(1, len(c) - n + 1), hop), key=lambda a: np.abs(c[a:a + n]).mean()); x = c[j:j + n]
    return np.pad(x, (0, max(0, n - len(x))))

def _norm(P):
    v = P.flatten().float(); v = v - v.mean(); return v / v.norm().clamp(min=1e-6)

class Listener:
    """k nearest real spoken words (sound pictures of 150 speakers per word): a word counts when most of the 7 closest agree.
    Blends of words (mumble) are their own class: the person hears no word in them. Random noise is never taken for a word."""
    def __init__(self, spoken, k=7, agree=4, thr=0.5, min_loud=0.15, per_word=150, mumble=600):
        self.words = [w for w in spoken]; self.k, self.agree, self.thr, self.min_loud = k, agree, thr, min_loud
        X, Y = [], []
        for i, w in enumerate(self.words):
            for c in spoken[w][:per_word]: X.append(_norm(picture(np.stack([loudest(c)] * 2).astype(np.int16)))); Y.append(i)
        # mumble: blends of different words (what an unformed mouth makes first) - a person hears no word in them
        rng = np.random.default_rng(0); raw = torch.stack(X); M = len(self.words)
        for _ in range(mumble):
            ix = rng.choice(len(raw), int(rng.integers(2, 10)), replace=False); X.append(_norm(raw[ix].mean(0).view(-1))); Y.append(M)
        self.X, self.Y = torch.stack(X), torch.tensor(Y)

    def judge(self, P):
        s = self.X @ _norm(P); v, ix = torch.topk(s, self.k); votes = torch.bincount(self.Y[ix], minlength=len(self.words) + 1); b = int(votes.argmax())
        ok = b < len(self.words) and float(v.mean()) >= self.thr and int(votes[b]) >= self.agree
        self.guess = self.words[int(votes[:len(self.words)].argmax())] if int(votes[:len(self.words)].max()) >= 2 else None   # the word it most sounds like
        return (self.words[b] if ok else None), round(float(v.mean()), 3)

    def similarity(self, wave8k, word):
        """(the old echo score) mean of the 7 closest real sayings of this word. Not a fair score: a mumble (a blend of words)
        is about as similar to every word (0.83 for 'on', the same as a real 'on'), so it praised mumbling. Kept for comparing."""
        if word not in self.words: return 0.0
        P = picture_wave(wave8k)
        if float(P.mean()) < self.min_loud: return 0.0
        s = self.X[self.Y == self.words.index(word)] @ _norm(P); return round(float(torch.topk(s, min(self.k, len(s))).values.mean()), 3)

    def closeness(self, wave8k, word, tau=0.01):
        """how much MORE its sound sounds like this word than like any other word or a mumble (2026-12-12): each class
        (every word, and mumble) gets the mean of its 7 closest sayings; closeness = the word's share in a softmax over the
        classes. Measured (lab/echo_eval.py): a real 'on' by a new speaker 0.41 ('yes' 0.59, 'no' 0.25), other words 0.05,
        mumble 0.01, noise 0.04. 0 when too quiet or unknown."""
        if word not in self.words: return 0.0
        P = picture_wave(wave8k)
        if float(P.mean()) < self.min_loud: return 0.0
        P = _norm(P); s = torch.stack([torch.topk(self.X[self.Y == c] @ P, min(self.k, int((self.Y == c).sum()))).values.mean() for c in range(len(self.words) + 1)])
        return round(float(torch.softmax(s / tau, 0)[self.words.index(word)]), 3)

    def hear(self, wave8k):
        """what the person hears in the robot's sound: (word or None, closeness)"""
        P = picture_wave(wave8k)
        self.guess = None
        if float(P.mean()) < self.min_loud: return None, 0.0                    # too quiet to be a word
        return self.judge(P)
