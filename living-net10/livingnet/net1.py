"""
LivingNet N1 — the same mechanics as N0, on the twin's school days: real photos (through its born eyes), real parent
speech (as word units; its own ears on raw sound are N2). Still ticked, still day = memory / night = weights.

What it has to work out by itself: in "is that your airplane" only one word belongs to the thing it looks at. Nothing
tells it which. A word heard with everything ("that", "your") is habituated to (its running sense of how common a word
is); a word heard mostly with one kind of look stands out: name = what it expects to hear here MORE than anywhere.
"""
import copy, torch, torch.nn as nn, torch.nn.functional as F


class Memory1:
    """the day's fast store: a look -> the word heard with it. Read by likeness over the nearest looks (so a NEW mug finds old mugs)."""
    def __init__(self, V, d_key=384, cap=60000, k=24, thr=0.45, tau=0.07):
        self.V, self.cap, self.k, self.thr, self.tau = V, cap, k, thr, tau; self.keys = torch.zeros(0, d_key); self.words = torch.zeros(0, dtype=torch.long)
    def write(self, keys, words):
        self.keys = torch.cat([self.keys, F.normalize(keys, dim=-1)])[-self.cap:]; self.words = torch.cat([self.words, words])[-self.cap:]
    def read(self, q):
        """q: (T, d) -> recall (T, V) (a distribution, or zeros), has (T,)"""
        T = len(q); rec = torch.zeros(T, self.V); has = torch.zeros(T, dtype=torch.bool)
        if not len(self.keys) or not T: return rec, has
        sim = F.normalize(q, dim=-1) @ self.keys.T; top, idx = sim.topk(min(self.k, sim.shape[1]), dim=1)
        ok = top >= self.thr; has = ok.any(1); w = torch.softmax(top / self.tau, 1) * ok; w = w / w.sum(1, keepdim=True).clamp_min(1e-9)
        rec.scatter_add_(1, self.words[idx], w * has[:, None]); return rec, has
    def __len__(self): return len(self.keys)


class LivingNet1(nn.Module):
    def __init__(self, V, d_eye=384, d=128):
        super().__init__(); self.V, self.d = V, d
        self.eye = nn.Sequential(nn.Linear(d_eye, d), nn.GELU(), nn.Linear(d, d)); self.eye_silent = nn.Parameter(torch.zeros(d))
        self.ear = nn.Embedding(V + 1, d)                                  # index V = nothing heard this tick
        self.core = nn.GRU(2 * d, d, batch_first=True)                     # the running state: one step per tick
        self.head = nn.Linear(2 * d, V); self.trust = nn.Parameter(torch.tensor(0.0))
        self.register_buffer('heard', torch.ones(V))                       # how often each word was heard: what it habituates to
        self.memory = Memory1(V, d_eye); self.h = torch.zeros(1, 1, d); self.age_days = 0

    def run(self, eye, has_eye, ear, h0, recall=None, has_rec=None):
        """one stretch of ticks. eye (T, d_eye), has_eye (T,), ear (T,) word index or -1 -> log p(word at each tick | before hearing it), new state"""
        e = torch.where(has_eye[:, None], self.eye(eye), self.eye_silent.expand(len(eye), -1))
        a = self.ear(torch.where(ear >= 0, ear, torch.full_like(ear, self.V)))
        H, hT = self.core(torch.cat([e, a], 1)[None], h0); H = H[0]
        prev = torch.cat([h0[0], H[:-1]])                                  # what it knew BEFORE this tick's sound
        p = torch.softmax(self.head(torch.cat([prev, e], 1)), 1)
        if recall is not None:
            g = torch.sigmoid(self.trust) * has_rec[:, None].float(); p = (1 - g) * p + g * recall   # the gate between weights and today's memory
        return torch.log(p + 1e-9), hT

    def name_scores(self, logp):
        """how much MORE it expects each word here than anywhere (habituation to common words)"""
        return logp - torch.log(self.heard / self.heard.sum())

    # ---- DAY: weights frozen; the stretches come one after another; memory is read, then written ----
    @torch.no_grad()
    def live(self, stretches):
        """stretches: [(eye, has_eye, ear)] in order -> per stretch (logp, recall, has_rec); writes memory and the habituation counts"""
        out = []
        for eye, has_eye, ear in stretches:
            rec, has = self.memory.read(eye); has = has & has_eye; rec = rec * has[:, None]
            logp, self.h = self.run(eye, has_eye, ear, self.h, rec, has); out.append((logp, rec, has))
            said = ear >= 0; self.heard.index_add_(0, ear[said], torch.ones(int(said.sum())))
            both = said & has_eye
            if both.any(): self.memory.write(eye[both], ear[both])
        return out

    # ---- NIGHT: replay today (and some older days), train, keep only if today's held-back ticks are expected better ----
    def _loss(self, seq, use_recall):
        eye, has_eye, ear, rec, has = seq; total = torch.zeros(()); n = 0
        for a in range(0, len(eye), 128):
            s = slice(a, a + 128); h0 = torch.zeros(1, 1, self.d)
            logp, _ = self.run(eye[s], has_eye[s], ear[s], h0, rec[s] if (use_recall and rec is not None) else None, has[s] if (use_recall and rec is not None) else None)
            m = ear[s] >= 0
            if m.any(): total = total + F.nll_loss(logp[m], ear[s][m], reduction='sum'); n += int(m.sum())
        return total / max(1, n)

    def sleep(self, today, older=(), epochs=3, lr=2e-3):
        cut = int(len(today[0]) * 0.8); part = lambda q, a, b: tuple(None if x is None else x[a:b] for x in q)
        train, held = part(today, 0, cut), part(today, cut, None)
        with torch.no_grad(): before = float(self._loss(held, False))
        backup = copy.deepcopy(self.state_dict()); opt = torch.optim.Adam(self.parameters(), lr=lr)
        for _ in range(epochs):
            for seq in [train, *older]:
                opt.zero_grad(); self._loss(seq, bool(torch.rand(()) < 0.5)).backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); opt.step()
        with torch.no_grad(): after = float(self._loss(held, False))
        kept = after <= before
        if not kept: self.load_state_dict(backup)
        self.age_days += 1; self.h = torch.zeros(1, 1, self.d)
        return {'before': round(before, 3), 'after': round(after, 3), 'kept': kept}

    def save_self(self, path): torch.save({'weights': self.state_dict(), 'keys': self.memory.keys, 'words': self.memory.words, 'age_days': self.age_days, 'V': self.V, 'd': self.d}, path)
