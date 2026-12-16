"""
LivingNet N2a — it LOOKS for itself. The eye no longer gets a thing cut out for it: it gets the whole photo as a grid of
8 x 8 regions and decides where to look (a gaze = attention over the grid). Three looks per photo; a place just looked
at is less interesting (inhibition of return). It is born with one reflex: regions unlike the rest of the picture draw
the eye. Where it learns to look beyond that comes from the nights (which looks made the heard words expectable).
Everything else is N1: ticks, day = memory, night = weights, the name = the word expected here more than anywhere.
"""
import copy, torch, torch.nn as nn, torch.nn.functional as F
from .net1 import Memory1


class LivingNet2(nn.Module):
    def __init__(self, V, d_eye=384, d=128):
        super().__init__(); self.V, self.d = V, d
        self.eye = nn.Sequential(nn.Linear(d_eye, d), nn.GELU(), nn.Linear(d, d)); self.eye_silent = nn.Parameter(torch.zeros(d))
        self.ear = nn.Embedding(V + 1, d); self.core = nn.GRUCell(2 * d, d); self.head = nn.Linear(2 * d, V); self.trust = nn.Parameter(torch.tensor(0.0))
        self.gaze_q = nn.Linear(d + 8, 64); self.patch = nn.Linear(d_eye, 64); self.gaze_k = nn.Embedding(4, 8); self.sal_w = nn.Parameter(torch.tensor(1.0))
        self.register_buffer('heard', torch.ones(V)); self.memory = Memory1(V, d_eye); self.h = torch.zeros(d); self.age_days = 0

    def gaze(self, tokens, h, k, inhib):
        """tokens (64, d_eye), the state, which look of this photo, what was looked at already -> attention (64,), the look (d_eye,)"""
        sal = (tokens - tokens.mean(0)).norm(dim=1); sal = (sal - sal.mean()) / (sal.std() + 1e-6)          # born reflex: what stands out
        q = self.gaze_q(torch.cat([h, self.gaze_k(torch.tensor(k))]))
        att = torch.softmax(2.0 * (F.softplus(self.sal_w) * sal + (self.patch(tokens) @ q) / 8.0 - 3.0 * inhib), 0)
        return att, att @ tokens

    def tick(self, look, ear, h, recall=None):
        """one tick: a look (or None), a heard word index (or -1) -> log p(word heard now | before hearing it), the new state"""
        e = self.eye(look) if look is not None else self.eye_silent
        p = torch.softmax(self.head(torch.cat([h, e])), 0)
        if recall is not None: g = torch.sigmoid(self.trust); p = (1 - g) * p + g * recall
        h2 = self.core(torch.cat([e, self.ear(torch.tensor(ear if ear >= 0 else self.V))])[None], h[None])[0]
        return torch.log(p + 1e-9), h2

    def name_scores(self, logp): return logp - torch.log(self.heard / self.heard.sum())

    # ---- NIGHT: the day's ticks replayed (the gaze is made again, so the nights also teach it where to look) ----
    def _loss(self, ticks, grids, use_recall, only_seen=False):
        h = torch.zeros(self.d); total = torch.zeros(()); n = 0
        for photo, k, inhib, ear, rec in ticks:
            look = self.gaze(grids[photo], h, k, inhib)[1] if photo >= 0 else None
            logp, h = self.tick(look, ear, h, rec if (use_recall and rec is not None) else None)
            if ear >= 0 and (photo >= 0 or not only_seen): total = total - logp[ear]; n += 1
        return total / max(1, n)

    def sleep(self, today, grids, older=(), epochs=2, lr=2e-3):
        cut = int(len(today) * 0.8); train, held = today[:cut], today[cut:]
        judge = lambda: float(self._loss(held, grids, False, only_seen=True))      # the night is judged on words said about what it was looking at
        with torch.no_grad(): before = judge()
        backup = copy.deepcopy(self.state_dict()); opt = torch.optim.Adam(self.parameters(), lr=lr)
        for _ in range(epochs):
            for seq in [train, *older]:
                for a in range(0, len(seq), 200):
                    opt.zero_grad(); loss = self._loss(seq[a:a + 200], grids, bool(torch.rand(()) < 0.5))
                    if not loss.requires_grad: continue          # a stretch in which nothing was heard: nothing to learn from
                    loss.backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); opt.step()
        with torch.no_grad(): after = judge()
        kept = after <= before
        if not kept: self.load_state_dict(backup)
        self.age_days += 1; self.h = torch.zeros(self.d)
        return {'before': round(before, 3), 'after': round(after, 3), 'kept': kept}

    def save_self(self, path): torch.save({'weights': self.state_dict(), 'keys': self.memory.keys, 'words': self.memory.words, 'age_days': self.age_days, 'V': self.V, 'd': self.d}, path)
