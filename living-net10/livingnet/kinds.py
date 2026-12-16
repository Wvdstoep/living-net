"""
kinds.py — N3b: THE KINDS (living-net PLAN: "fewer, truer prototypes (words help decide what is one kind); forgetting and
merging at night so the memory does not grow for ever").

The day is N3's, unchanged (fastmem.Fast = ConceptMemory with the same numbers). Only the night changes:
  1. likeness first, as N3: looks that are alike become prototypes (theta);
  2. WORDS decide what is one kind: a prototype's name is a word said at >= `support` of its looks and >= 2x more there
     than anywhere; prototypes that share a name and are at least `merge_sim` alike become ONE kind; a prototype without a
     name of its own joins the nearest named kind if it is at least `join_sim` alike, else it stays (a thing not yet named);
  3. forgetting: a look that came with NO words, is older than `keep_days` and is at least `redundant` like its kind's
     prototype tells nothing new: it is dropped. Every named look stays (the words live there).
Nothing is trained by gradient.
"""
import math, torch
import torch.nn.functional as F
from .fastmem import Fast, _grow


class Kinds(Fast):
    def __init__(self, V, merge_sim=0.35, join_sim=0.5, support=3, keep_days=7, redundant=0.6, forget=True, name_share=0.0, **kw):
        super().__init__(V, **kw); self.merge_sim, self.join_sim, self.support, self.keep_days, self.redundant, self.forget = merge_sim, join_sim, support, keep_days, redundant, forget
        self.name_share = name_share; self.day = 0; self.born = []; self.lid = []; self._seen = 0; self.dropped = 0

    def see(self, look, words=None):
        super().see(look, words); self.born.append(self.day); self.lid.append(self._seen); self._seen += 1

    def _names(self, a, P):
        """per prototype: its name (word id) or -1, from the named looks assigned to it"""
        C = torch.zeros(P, self.V).index_add_(0, a[self.named], (self.said > 0).float()); n = torch.bincount(a[self.named], minlength=P).clamp_min(1)[:, None]
        share = torch.zeros(P, self.V).index_add_(0, a[self.named], self.said) / n
        lift = torch.log(share + 1e-9) - self.alpha * torch.log(self._prior() + 1e-9)
        lift = torch.where(C >= self.support, lift, torch.full_like(lift, -1e9)); best, w = lift.max(1)
        ok = (best > math.log(2)) & (C.gather(1, w[:, None])[:, 0] >= self.name_share * n[:, 0])   # said at a share of its looks, not only standing out
        return torch.where(ok, w, torch.full_like(w, -1))

    def sleep(self, theta=0.55, rounds=3):
        st = super().sleep(theta, rounds)                                    # N3's prototypes by likeness
        if not len(self.protos) or not len(self.named): return st
        P = len(self.protos); a = (self.looks @ self.protos.T).argmax(1); name = self._names(a, P)
        # union-find over prototypes: same name and alike enough -> one kind
        parent = list(range(P))
        def find(i):
            while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
            return i
        sim = self.protos @ self.protos.T
        named_ids = torch.nonzero(name >= 0).flatten().tolist()
        by_name = {}
        for i in named_ids: by_name.setdefault(int(name[i]), []).append(i)
        for ids in by_name.values():
            for x in range(len(ids)):
                for y in range(x + 1, len(ids)):
                    if float(sim[ids[x], ids[y]]) >= self.merge_sim: parent[find(ids[x])] = find(ids[y])
        if named_ids:                                                        # unnamed prototypes join the nearest named kind
            nid = torch.tensor(named_ids)
            for i in torch.nonzero(name < 0).flatten().tolist():
                s = sim[i, nid]; j = int(s.argmax())
                if float(s[j]) >= self.join_sim: parent[find(i)] = find(named_ids[j])
        root = torch.tensor([find(i) for i in range(P)]); _, grp = torch.unique(root, return_inverse=True); G = int(grp.max()) + 1
        ka = grp[a]                                                          # each look -> its kind
        protos = F.normalize(torch.zeros(G, self.d).index_add_(0, ka, self.looks), dim=-1)
        self.protos = protos; ka = (self.looks @ protos.T).argmax(1)
        pw = torch.zeros(G, self.V).index_add_(0, ka[self.named], self.said); n = torch.bincount(ka[self.named], minlength=G).clamp_min(1)[:, None]
        p0 = self._prior(); self.proto_words = torch.log((pw / n + 0.05 * p0) / 1.05 + 1e-9) - self.alpha * torch.log(p0 + 1e-9)
        st.update({'protos': P, 'kinds': G, 'namedKinds': int((self._names(ka, G) >= 0).sum())})
        if self.forget: st['dropped'] = self._forget(ka)
        st['looks'] = len(self.looks); return st

    def _forget(self, ka):
        N = len(self.looks); is_named = torch.zeros(N, dtype=torch.bool); is_named[self.named] = True
        old = torch.tensor(self.born) <= self.day - self.keep_days
        close = (self.looks * self.protos[ka]).sum(1) >= self.redundant
        drop = (~is_named) & old & close
        if not bool(drop.any()): return 0
        keep = ~drop; new_of = torch.cumsum(keep.long(), 0) - 1
        kept = self.looks[keep].clone(); self._lb = _grow(None, len(kept), self.d); self._lb[:len(kept)] = kept; self.looks = self._lb[:len(kept)]
        self._nidx = [int(new_of[i]) for i in self._nidx]; self.named = torch.tensor(self._nidx, dtype=torch.long)
        k = keep.tolist(); self.words = [w for w, kk in zip(self.words, k) if kk]; self.born = [b for b, kk in zip(self.born, k) if kk]; self.lid = [l for l, kk in zip(self.lid, k) if kk]
        n = int(drop.sum()); self.dropped += n; return n
