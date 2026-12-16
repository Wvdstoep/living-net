"""
concepts.py — N3: THE CONCEPT MEMORY (owner 2026-12-10: "the point is how to make it learn what a thing is, and the rest
of the words makes the rest of the purpose … when I have my eyes closed and hear words I understand it too").

A thing is not its word. A concept is what stays alike across looks; everything met with it BINDS to it, in both
directions: a look calls up the words that belong to it, and a word — heard with the eyes closed — calls up the looks.
Nothing here is trained by gradient. The day writes; the night tidies.

  day    see(look, words)   an exemplar is kept (what it looked at, and what was said meanwhile, if anything)
         hear(words)        every word heard, seen or not, feeds its sense of how common a word is
  both   words_for(looks)   look -> how much MORE each word belongs here than anywhere (the name stands out; "that", "your" do not)
         looks_for(word)    word -> the picture it calls up (eyes closed): the looks it was heard with, weighed by how much it belongs to them
  night  sleep()            concepts: looks that are alike become one kind (a prototype); each kind gets its words
"""
import torch
import torch.nn.functional as F


class ConceptMemory:
    def __init__(self, V, d=384, k=32, tau=0.1, floor=0.3, min_times=3):
        self.V, self.d, self.k, self.tau, self.floor, self.min_times = V, d, k, tau, floor, min_times
        self.looks = torch.zeros(0, d)                 # every look kept (unit length); new looks wait in _new until needed
        self._new = []; self._rows = []; self._nidx = []
        self.words = []                                # per look: tensor of word ids said meanwhile, or None
        self.heard = torch.ones(V)                     # how often each word was heard at all
        self.said = None                               # (n_named, V) share of each word in what was said at that look (built lazily)
        self.named = torch.zeros(0, dtype=torch.long)  # indices of looks that came with words
        self.protos = torch.zeros(0, d); self.proto_words = torch.zeros(0, V)

    # ---- the day ----
    def see(self, look, words=None):
        self._new.append(F.normalize(look, dim=-1)); self.words.append(None if not words else torch.tensor(words))
        if words:                                      # its row of "what was said here" is made once, when it is kept
            r = torch.zeros(self.V); w = torch.tensor(words); r.index_add_(0, w, torch.full((len(w),), 1.0 / len(w))); self._rows.append(r); self._nidx.append(len(self.words) - 1)
    def hear(self, words):
        if words: self.heard.index_add_(0, torch.tensor(words), torch.ones(len(words)))

    def _build(self):
        """take in what was seen since the last read (only the new looks are added)"""
        if self._new: self.looks = torch.cat([self.looks, torch.stack(self._new)]); self._new = []
        have = 0 if self.said is None else len(self.said)
        if self.said is None or have < len(self._rows):
            add = torch.stack(self._rows[have:]) if have < len(self._rows) else torch.zeros(0, self.V)
            self.said = add if self.said is None else torch.cat([self.said, add]); self.named = torch.tensor(self._nidx, dtype=torch.long)

    def _prior(self): return self.heard / self.heard.sum()

    # ---- look -> words ----
    def words_for(self, looks, k=None, tau=None):
        """looks (T, d) -> (T, V): log of how much more each word is said at looks like this than anywhere (0 = no more than usual)"""
        self._build()
        T = len(looks); p0 = self._prior()
        if not len(self.named): return torch.zeros(T, self.V)
        sim = F.normalize(looks, dim=-1) @ self.looks[self.named].T; top, idx = sim.topk(min(k or self.k, sim.shape[1]), dim=1)
        w = torch.softmax(top / (tau or self.tau), 1) * (top >= self.floor); mass = w.sum(1, keepdim=True)
        local = torch.einsum('tk,tkv->tv', w, self.said[idx])                      # what was said at the looks most like this one
        p = (local + 0.05 * p0) / (mass + 0.05)
        score = torch.log(p + 1e-9) - torch.log(p0 + 1e-9)
        # a word said ONCE near such a look proves nothing ("bozo's" beat "bowl"): a word belongs here only when it was said
        # at several of the looks like this one (the lab's own rule: heard with it at least twice; here three)
        often = ((self.said[idx] > 0) & (w > 0)[:, :, None]).sum(1)
        return torch.where(often >= self.min_times, score, torch.full_like(score, -20.0))

    # ---- word -> looks (eyes closed) ----
    def looks_for(self, word):
        """the picture a word calls up: a look vector (unit length), or None when the word was never said at a look"""
        self._build()
        if not len(self.named): return None
        share = self.said[:, word]; has = share > 0
        if not bool(has.any()): return None
        lift = torch.log(share[has] / self._prior()[word])                         # where this word stood out most
        w = torch.softmax(lift, 0); return F.normalize((w[:, None] * self.looks[self.named][has]).sum(0), dim=-1)

    def understands(self, word, looks):
        """eyes closed, it hears a word; which of these looks does it mean? -> a score per look (the picture it calls up against each)"""
        img = self.looks_for(word)
        return None if img is None else F.normalize(looks, dim=-1) @ img

    # ---- the night: looks that are alike become kinds ----
    def sleep(self, theta=0.55, rounds=3):
        """prototypes by likeness (a look joins the kind it is most like if at least theta alike, else starts one); each kind gets its words"""
        self._build()
        if not len(self.looks): return {'kinds': 0}
        protos = self.protos if len(self.protos) else self.looks[:1].clone()
        for _ in range(rounds):
            sim = self.looks @ protos.T; best, a = sim.max(1); new = best < theta
            for i in torch.nonzero(new).flatten().tolist():                        # looks unlike every kind found so far
                s = self.looks[i] @ protos.T
                if float(s.max()) < theta: protos = torch.cat([protos, self.looks[i][None]])
            a = (self.looks @ protos.T).argmax(1)
            protos = F.normalize(torch.zeros_like(protos).index_add_(0, a, self.looks), dim=-1)
            keep = torch.bincount(a, minlength=len(protos)) > 0; protos = protos[keep]
        a = (self.looks @ protos.T).argmax(1); self.protos = protos
        pw = torch.zeros(len(protos), self.V).index_add_(0, a[self.named], self.said); n = torch.bincount(a[self.named], minlength=len(protos)).clamp_min(1)[:, None]
        p0 = self._prior(); self.proto_words = torch.log((pw / n + 0.05 * p0) / 1.05 + 1e-9) - torch.log(p0 + 1e-9)
        return {'kinds': len(protos), 'looks': len(self.looks), 'named': len(self.named)}

    def words_for_kind(self, looks):
        """look -> its kind (nearest prototype) -> the kind's words"""
        if not len(self.protos): return torch.zeros(len(looks), self.V)
        return self.proto_words[(F.normalize(looks, dim=-1) @ self.protos.T).argmax(1)]
