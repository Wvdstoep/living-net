"""
LivingNet v0 — one network that LIVES instead of taking turns (owner 2026-12-10).

Not turn-based: there is no prompt and no answer. The net is TICKED (a fixed rate, like a heartbeat). On every tick it
takes whatever its senses delivered since the last one (a sense may be silent: None), updates its running state, reads
its memory, and gives an output on EVERY tick: what it expects to hear and see next, and whether it speaks (mostly not).

Two phases, as in the Living Lab:
  DAY   live(): weights are FROZEN. Learning in the day is WRITING memory (a thing seen with a word heard is kept at
        once), so a name heard once works the same day.
  NIGHT sleep(): the day is REPLAYED and the weights are trained on it (consolidation); the new weights are kept only
        if they do better on held-back moments of the day (else rolled back). What was in memory moves into weights.

A "self" = weights + memory + age, in one file (save / load): what others would download and keep training on their own life.

v0 takes sense VECTORS (eye: a feature vector per look; ear: a sound-unit vector per tick; body: motion). Real streaming
encoders (image patches, a causal audio stack that replaces Whisper) plug in behind the same Sense interface.
"""
from dataclasses import dataclass
from typing import Optional
import copy
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class Tick:
    """what the net gives on every tick"""
    hear: torch.Tensor          # expected sound units now (logits): its "name" for what it sees, with nothing said
    see_next: torch.Tensor      # expected next look (its world model)
    speak: Optional[int]        # a sound unit it utters this tick, or None = silent (the usual case)
    surprise: float             # how wrong its last expectation of the look was
    recalled: bool              # memory answered this tick


class Sense(nn.Module):
    """one stream in: a vector, or None when that sense is silent this tick"""
    def __init__(self, dim_in: int, d: int):
        super().__init__(); self.net = nn.Sequential(nn.Linear(dim_in, d), nn.GELU(), nn.Linear(d, d)); self.silent = nn.Parameter(torch.zeros(d))
    def forward(self, x): return self.silent if x is None else self.net(x)


class Memory:
    """the fast store (written in the day, no gradient): a look -> what was heard with it. Read by likeness."""
    def __init__(self, d_key: int, d_val: int, cap: int = 4096, thr: float = 0.8):
        self.keys = torch.zeros(0, d_key); self.vals = torch.zeros(0, d_val); self.cap = cap; self.thr = thr
    def write(self, key, val):
        self.keys = torch.cat([self.keys, F.normalize(key.detach(), dim=-1)[None]])[-self.cap:]; self.vals = torch.cat([self.vals, val.detach()[None]])[-self.cap:]
    def read(self, key):
        if not len(self.keys): return None
        sim = self.keys @ F.normalize(key.detach(), dim=-1); top = sim.max()
        if top < self.thr: return None
        w = torch.softmax(sim / 0.05, 0); return (w[:, None] * self.vals).sum(0)
    def clear(self): self.keys = self.keys[:0]; self.vals = self.vals[:0]
    def __len__(self): return len(self.keys)


class LivingNet(nn.Module):
    def __init__(self, d_eye=16, d_ear=12, d_body=3, d=64, speak_at=0.9):
        super().__init__()
        self.d_eye, self.d_ear, self.d_body, self.speak_at = d_eye, d_ear, d_body, speak_at
        self.eye, self.ear, self.body = Sense(d_eye, d), Sense(d_ear, d), Sense(d_body, d)
        self.core = nn.GRUCell(3 * d + d_ear, d)                  # the running state: one step per tick, constant cost for ever
        self.hear_head = nn.Linear(2 * d, d_ear)                  # what it expects to hear with this look
        self.trust = nn.Parameter(torch.tensor(0.0))              # how much it lets memory speak (learned at night)
        self.see_head = nn.Linear(d, d_eye)                       # its world model: the next look
        self.memory = Memory(d_eye, d_ear); self.day = []         # the day's raw moments (for the night's replay)
        self.h = torch.zeros(d); self.expect_eye = None; self.age_days = 0

    # ---- one tick (shared by day and night) ----
    def _tick(self, eye, ear, body, h, recall):
        e = self.eye(eye); z = torch.cat([e, self.ear(ear), self.body(body), recall if recall is not None else torch.zeros(self.d_ear)])
        h = self.core(z[None], h[None])[0]
        hear = self.hear_head(torch.cat([h, e]))                  # the look itself reaches the head, not only the state
        if recall is not None:                                    # memory answers: a GATE between what the weights say and what was
            g = torch.sigmoid(self.trust + 4.0)                   # written today (born trusting memory; the night tunes it). Adding
            hear = (1 - g) * hear + g * 12.0 * recall             # the two let confident old weights shout over a name heard once.
        return h, hear, self.see_head(h)

    # ---- DAY: live, weights frozen, an output on every tick ----
    @torch.no_grad()
    def live(self, stream):
        """stream: an iterable of (eye | None, ear | None, body | None) per tick -> yields a Tick per tick"""
        for eye, ear, body in stream:
            recall = self.memory.read(eye) if eye is not None else None
            surprise = float(F.mse_loss(self.expect_eye, eye)) if (self.expect_eye is not None and eye is not None) else 0.0
            self.h, hear, see_next = self._tick(eye, ear, body, self.h, recall)
            self.expect_eye = see_next
            if eye is not None and ear is not None: self.memory.write(eye, ear)       # a look with a sound: kept at once
            self.day.append((eye, ear, body))
            p = torch.softmax(hear, 0); top = int(p.argmax())
            speak = top if (ear is None and eye is not None and float(p[top]) >= self.speak_at) else None   # it speaks only when sure, and never over someone
            yield Tick(hear=hear, see_next=see_next, speak=speak, surprise=surprise, recalled=recall is not None)

    # ---- NIGHT: replay the day, train, keep only if better on held-back moments ----
    def _replay_loss(self, moments, use_memory_p):
        h = torch.zeros_like(self.h); loss = torch.zeros(()); n = 0; prev_see = None
        for eye, ear, body in moments:
            recall = self.memory.read(eye) if (eye is not None and torch.rand(()) < use_memory_p) else None
            ear_in = None if (ear is not None and eye is not None) else ear            # at a naming moment it must EXPECT the sound, not be handed it
            h, hear, see_next = self._tick(eye, ear_in, body, h, recall)
            if eye is not None and ear is not None: loss = loss + F.cross_entropy(hear[None], ear.argmax()[None]); n += 1
            if prev_see is not None and eye is not None: loss = loss + 0.1 * F.mse_loss(prev_see, eye)
            prev_see = see_next
        return loss / max(1, n)

    def sleep(self, epochs=60, lr=3e-3, chunk=32):
        if not self.day: return {'trained': False}
        moments = self.day; held = moments[::5]; train = [m for i, m in enumerate(moments) if i % 5]
        with torch.no_grad(): before = float(self._replay_loss(held, 0.0))
        backup = copy.deepcopy(self.state_dict()); opt = torch.optim.Adam(self.parameters(), lr=lr)
        for _ in range(epochs):
            for a in range(0, len(train), chunk):
                opt.zero_grad(); self._replay_loss(train[a:a + chunk], 0.5).backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); opt.step()
        with torch.no_grad(): after = float(self._replay_loss(held, 0.0))
        kept = after <= before
        if not kept: self.load_state_dict(backup)
        self.day = []; self.age_days += 1; self.h = torch.zeros_like(self.h); self.expect_eye = None
        return {'trained': True, 'before': before, 'after': after, 'kept': kept, 'age_days': self.age_days}

    # ---- a self: weights + memory + age ----
    def save_self(self, path): torch.save({'weights': self.state_dict(), 'keys': self.memory.keys, 'vals': self.memory.vals, 'age_days': self.age_days, 'shape': (self.d_eye, self.d_ear, self.d_body)}, path)
    @staticmethod
    def load_self(path):
        s = torch.load(path, weights_only=False); n = LivingNet(*s['shape'], d=s['weights']['see_head.weight'].shape[1]); n.load_state_dict(s['weights']); n.memory.keys, n.memory.vals, n.age_days = s['keys'], s['vals'], s['age_days']; return n
