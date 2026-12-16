"""life 10 step D4: the hand's training (run once from /app/workspace/living-net10)"""
import ast
ROOT = '/app/workspace/living-net10/'

def patch(path, pairs):
    p = ROOT + path; s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    ast.parse(s); open(p, 'w').write(s); print('patched', path, len(pairs))

patch('livingnet/net5.py', [
    # a consistent threshold: the reach the world gets is the probability the head was trained on (BCE), not a clipped logit
    ("'posture': max(0.0, min(1.0, a[6])), 'reach': max(0.0, min(1.0, a[7])), 'grasp': float(a[8])}   # (life 9 step 1) the hand",
     "'posture': max(0.0, min(1.0, a[6])), 'reach': 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, a[7])))), 'grasp': float(a[8])}   # (life 9 step 1) the hand; (life 10 D4) reach = sigmoid(logit), the same 0.5 the BCE was trained on"),
    ("self._press_stats = None; self.press_guard = (0.3, 0.2, 8)",
     "self._press_stats = None; self._hand_stats = None; self.press_guard = (0.3, 0.2, 8)"),
    ("before, pb, parts0 = self._judge2(held); snap = {k: v.clone() for k, v in self.state_dict().items()}; osnap = copy.deepcopy(self.opt.state_dict())",
     "before, pb, parts0 = self._judge2(held); snap = {k: v.clone() for k, v in self.state_dict().items()}; osnap = copy.deepcopy(self.opt.state_dict()); self._hand_stats = {}   # (life 10 D4) what the hand learns from tonight, counted"),
    ("        after, pa_, parts1 = self._judge2(held); bh1 = self._behave()",
     "        hs_ = self._hand_stats; self._hand_stats = None\n        after, pa_, parts1 = self._judge2(held); bh1 = self._behave()"),
    ("for k in sorted(set(parts0) | set(parts1))}   # (7B.5) each skill before / after",
     "for k in sorted(set(parts0) | set(parts1))}   # (7B.5) each skill before / after\n        st['night']['hand'] = hs_                                            # (life 10 D4) hand rows trained tonight by kind: hit, miss, use, lift, hold, release, imit, masked, n"),
    ("                    good = ((th[:, 3] > 0.5) & (th[:, 4] > 0.5)) | ~ownh; w = good.float()\n"
     "                    lp_ = F.mse_loss(ph[:, 6], th[:, 0])\n"
     "                    if w.sum() > 0:\n"
     "                        bre = F.binary_cross_entropy_with_logits(ph[:, 7], (th[:, 1] > 0.5).float(), reduction='none'); bgr = F.binary_cross_entropy_with_logits(ph[:, 8], th[:, 2], reduction='none')\n"
     "                        lp_ = lp_ + ((bre + bgr) * w).sum() / w.sum()\n"
     "                    total = total + 0.5 * lp_; self._part('hand', 0.5 * lp_)\n"
     "                    wasted = ownh & (th[:, 1] > 0.5) & (th[:, 3] < 0.5)       # its own reach that touched nothing\n"
     "                    if self.press_cost > 0 and wasted.any(): total = total + self.press_cost * F.binary_cross_entropy_with_logits(ph[wasted, 7], torch.zeros(int(wasted.sum())))\n",
     "                    # (life 10 D4) reach / grasp are learned from what the hand DID, each kind apart; the passive carried moments (a held thing in a carried hand, no act) are masked\n"
     "                    rr = [(nxt[b].get('reach') or {}) for b in range(B) if mv[b]]; rr = [r for r, v in zip(rr, hb) if len(v) >= BODY]\n"
     "                    tb = lambda f: torch.tensor([bool(f(r)) for r in rr])\n"
     "                    by_self, by_other = tb(lambda r: r.get('by') == 'self'), tb(lambda r: r.get('by') not in (None, 'self'))\n"
     "                    lifted, dropped, used = tb(lambda r: r.get('lifted')), tb(lambda r: r.get('dropped')), tb(lambda r: r.get('used'))\n"
     "                    placed = tb(lambda r: r.get('dropped') and (r.get('change') or {}).get('kind') not in (None, 'drop', 'fall'))   # let go INTO or ONTO something: a release that was meant\n"
     "                    contact, reached, load = th[:, 3] > 0.5, th[:, 1] > 0.5, th[:, 4] > 0.5\n"
     "                    hit = ownh & contact & by_self; miss = ownh & reached & ~contact & ~load; use_ = ownh & used & by_self   # its own reach that touched / that touched nothing / that used the held thing\n"
     "                    lift = ownh & lifted & by_self; hold = ownh & load & ~lifted & ~dropped; rel = ownh & placed & by_self   # its own grasp that lifted / kept holding / let go on purpose\n"
     "                    imit = ~ownh & contact & by_other & (lifted | used)           # a person's hand did it: imitation; every other carried moment is masked\n"
     "                    nh, nm = int(hit.sum()), int(miss.sum()); wm = (max(0.1, min(1.0, nh / nm)) if nm else 0.0)   # balanced misses: together as much as the hits (floor 0.1 when there are none)\n"
     "                    wr = hit.float() + use_.float() + imit.float() + wm * miss.float(); tr = (hit | use_ | imit).float()\n"
     "                    wg = lift.float() + 0.3 * hold.float() + rel.float() + imit.float(); tg_ = (lift | hold | (imit & (lifted | used))).float()\n"
     "                    lp_ = F.mse_loss(ph[:, 6], th[:, 0])\n"
     "                    if wr.sum() > 0: lp_ = lp_ + (F.binary_cross_entropy_with_logits(ph[:, 7], tr, reduction='none') * wr).sum() / wr.sum()\n"
     "                    if wg.sum() > 0: lp_ = lp_ + (F.binary_cross_entropy_with_logits(ph[:, 8], tg_, reduction='none') * wg).sum() / wg.sum()\n"
     "                    total = total + 0.5 * lp_; self._part('hand', 0.5 * lp_)\n"
     "                    if getattr(self, '_hand_stats', None) is not None:\n"
     "                        hs = self._hand_stats\n"
     "                        for k_, v_ in (('hit', hit), ('miss', miss), ('use', use_), ('lift', lift), ('hold', hold), ('release', rel), ('imit', imit), ('masked', ~ownh & ~imit), ('n', hh)): hs[k_] = hs.get(k_, 0) + int(v_.sum())\n"),
])

patch('livingnet/think.py', [
    ("float(a[b, 3]) > 0, float(a[b, 6]), float(a[b, 7]), float(a[b, 8]) > 0) for b in range(B)]",
     "float(a[b, 3]) > 0, float(a[b, 6]), float(torch.sigmoid(a[b, 7])), float(a[b, 8]) > 0) for b in range(B)]   # (life 10 D4) reach as a probability, like act()"),
])

patch('school/homelife.py', [
    ("self.ladder_today, self.cmd_explore, self.praised = [], False, False",
     "self.ladder_today, self.cmd_explore, self.praised = [], False, False; self.hand_explore = False   # (life 10 D4) this moment's hand is a try-out"),
    ("'held': self.held, 'rear': bool(self.rear)}",
     "'held': self.held, 'rear': bool(self.rear), 'explore': bool(getattr(self, 'hand_explore', False)) and self.driver == 'self'}"),
])

patch('school/talk.py', [
    ("        try_hand = free and self.explore > 0 and self.rng.random() < 0.1\n        if try_hand: hand = (hand[0], 1.0, bool(self.rng.random() < 0.5))",
     "        hand_raw = hand; try_hand = free and self.explore > 0 and self.rng.random() < 0.1\n        if try_hand: hand = (hand[0], 1.0, bool(self.rng.random() < 0.5))\n"
     "        if hasattr(self.home, 'hand_explore'): self.home.hand_explore = bool(try_hand)      # (life 10 D4) the world marks a try-out reach apart"),
    ("exe['vctl'] = vctl; exe['hand'] = [round(hand[0], 2), round(hand[1], 2), bool(hand[2])];",
     "dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand); exe['vctl'] = vctl; exe['hand'] = [round(hand[0], 2), round(hand[1], 2), bool(hand[2])];"),
])
print('ok')
