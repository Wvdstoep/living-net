"""
fastmem.py — living-net's ConceptMemory with the same numbers, only faster: its tables grow in place instead of being copied
whole after every look (the original's torch.cat per look makes a 220-day run quadratic: fine on the laptop, hours on the
workspace's half CPU core). run_eval.py --slow uses the original; check_fast.py proves both give the same scores.
"""
import torch
import torch.nn.functional as F
from .concepts import ConceptMemory

def _grow(buf, need, cols):
    if buf is not None and need <= len(buf): return buf
    nb = torch.zeros(max(need, 1024, 0 if buf is None else 2 * len(buf)), cols)
    if buf is not None: nb[:len(buf)] = buf
    return nb

class Fast(ConceptMemory):
    _lb = _sb = _nb = None
    alpha = 1.0
    def _build(self):
        if self._new:
            n0, k = len(self.looks), len(self._new); self._lb = _grow(self._lb, n0 + k, self.d)
            self._lb[n0:n0 + k] = torch.stack(self._new); self.looks = self._lb[:n0 + k]; self._new = []
        have = 0 if self.said is None else len(self.said)
        if self.said is None or have < len(self._rows):
            k = len(self._rows) - have; self._sb = _grow(self._sb, have + k, self.V); self._nb = _grow(self._nb, have + k, self.d)
            if k:
                self._sb[have:have + k] = torch.stack(self._rows[have:]); self._nb[have:have + k] = self.looks[torch.tensor(self._nidx[have:])]
            self.said = self._sb[:have + k]; self.named = torch.tensor(self._nidx, dtype=torch.long)
    def words_for(self, looks, k=None, tau=None):
        # living-net/livingnet/concepts.py words_for, line for line, with self.looks[self.named] read from its kept table
        self._build()
        T = len(looks); p0 = self._prior()
        if not len(self.named): return torch.zeros(T, self.V)
        sim = F.normalize(looks, dim=-1) @ self._nb[:len(self.named)].T; top, idx = sim.topk(min(k or self.k, sim.shape[1]), dim=1)
        w = torch.softmax(top / (tau or self.tau), 1) * (top >= self.floor); mass = w.sum(1, keepdim=True)
        local = torch.einsum('tk,tkv->tv', w, self.said[idx])
        p = (local + 0.05 * p0) / (mass + 0.05)
        score = torch.log(p + 1e-9) - self.alpha * torch.log(p0 + 1e-9)   # alpha 1 = N3; 0 = no habituation
        often = ((self.said[idx] > 0) & (w > 0)[:, :, None]).sum(1)
        return torch.where(often >= self.min_times, score, torch.full_like(score, -20.0))
