#!/usr/bin/env python3
"""(audit 2026-12-12) the 'before birth' fixes from the read-only audit, on the life 6 code copy (living-net6) only:
  1. a failed own move no longer earns the light the carrier brought right after it (net5._lit_ahead stops at the hand-over)
  2. the press guard scores its OWN presses, and also undoes a night that learned to press everywhere (false-press rate)
  3. a restart keeps the house: switches, calendar day, moved things, the dice (home.json beside self.pt)
  4. the test cadence counts life days, not days since the restart; the 7-day memory probe runs on the evening the quiet week ends
  5. the thinking evening test gets its last command like the direct test does
  6. talk notes the wish/choice at every moment (also the first command after being carried)
Run once; refuses to run twice."""
import re, sys
R = '/app/workspace/living-net6/'

def patch(path, pairs):
    s = open(R + path).read()
    for old, new, cnt in pairs:
        n = s.count(old)
        if n != cnt: sys.exit(f'{path}: expected {cnt} of {old[:70]!r}, found {n}')
        s = s.replace(old, new)
    open(R + path, 'w').write(s); print('patched', path, len(pairs))

N = 'livingnet/net5.py'
if 'audit 2026-12-12' in open(R + N).read(): sys.exit('already patched')
patch(N, [
 ("        base = float(np.asarray(im[i], np.float32).mean())\n        for j in range(i + 1, min(N, i + k + 1)):\n            if d['day'][j] != d['day'][i]: break\n",
  "        base = float(np.asarray(im[i], np.float32).mean()); sd = d.get('selfdrive'); own = sd is not None and i + 1 < len(sd) and sd[i + 1] is True\n        for j in range(i + 1, min(N, i + k + 1)):\n            if d['day'][j] != d['day'][i]: break\n            if own and j > i + 1 and j < len(sd) and sd[j] is False: break   # (audit 2026-12-12) its own move earns the light only while it still drives: the carrier's press right after a failed try is not its doing\n", 1),
 ("                    good = torch.tensor([bool(x) for x in br]) & (tg[:, 3] > 0.5)\n                    if good.any(): self._press_stats[0] += int((pa[good, 3] > 0).sum()); self._press_stats[1] += int(good.sum())\n",
  "                    lit = torch.tensor([bool(x) for x in br]); own = torch.tensor(me); good = lit & (tg[:, 3] > 0.5); ps = self._press_stats   # (audit 2026-12-12) its own presses apart; and how often it says press where no light came\n                    if (good & own).any(): ps[0] += int((pa[good & own, 3] > 0).sum()); ps[1] += int((good & own).sum())\n                    if good.any(): ps[4] += int((pa[good, 3] > 0).sum()); ps[5] += int(good.sum())\n                    if (~lit).any(): ps[2] += int((pa[~lit, 3] > 0).sum()); ps[3] += int((~lit).sum())\n", 1),
 ("        self._press_stats = [0, 0]\n        try: loss = self._judge(held)\n        finally: hit, n = self._press_stats; self._press_stats = None\n        return loss, ((hit / n) if n else None, n)\n",
  "        self._press_stats = [0, 0, 0, 0, 0, 0]\n        try: loss = self._judge(held)\n        finally: ho, no, fh, nf, ha, na = self._press_stats; self._press_stats = None\n        hit, n, who = (ho, no, 'own') if no >= self.press_guard[2] else (ha, na, 'any')   # (audit 2026-12-12) its own presses when there are enough of them, else any executed press\n        return loss, ((hit / n) if n else None, n, (fh / nf) if nf else None, nf, who)\n", 1),
 ("        press = {'before': None if pb[0] is None else round(pb[0], 2), 'after': None if pa_[0] is None else round(pa_[0], 2), 'n': pb[1]}\n",
  "        over_press = pb[2] is not None and pa_[2] is not None and pb[3] >= 2 * nmin and pa_[2] > pb[2] + 0.25 and pa_[2] > 0.5   # (audit 2026-12-12) the night taught it to press where no light comes\n        press = {'before': None if pb[0] is None else round(pb[0], 2), 'after': None if pa_[0] is None else round(pa_[0], 2), 'n': pb[1], 'who': pb[4],\n                 'false': [None if pb[2] is None else round(pb[2], 2), None if pa_[2] is None else round(pa_[2], 2), pb[3]]}\n", 1),
 ("        if self.trained and (after > before * (1 + self.keep_tol) or lost_press):",
  "        if self.trained and (after > before * (1 + self.keep_tol) or lost_press or over_press):", 1),
 ("'why': 'press' if lost_press and not after > before * (1 + self.keep_tol) else 'loss'}",
  "'why': 'loss' if after > before * (1 + self.keep_tol) else 'press' if lost_press else 'overpress'}", 1),
])

RL = 'school/run_life.py'
s = open(R + RL).read()
# the memory probe on its own: the same code as part 5 of world_tests, in a function
i0 = s.index("    def net_policy_c(closed):"); i1 = s.index("    net_policy = net_policy_c(False)\n", i0) + len("    net_policy = net_policy_c(False)\n")
m0 = s.index("    # 5. memory: the phone moved 7+ days ago"); m1 = s.index("    R['memory7Days'] = wv['day'] - wv['moved'][0]\n", m0) + len("    R['memory7Days'] = wv['day'] - wv['moved'][0]\n")
fn = ("def memory7_tests(net, gemini, profile, tr):\n    \"\"\"(audit 2026-12-12) the seven-day memory probe alone, run on the evening the quiet week ends (before the thing can be seen again); part 5 of world_tests\"\"\"\n"
      "    from school.talk import own_vec\n    R = {}; own_state = [None]\n" + s[i0:i1] + s[m0:m1] + "    return R\n\n")
s = s.replace("def world_tests(net, gemini, profile, tr, real):", fn + "def world_tests(net, gemini, profile, tr, real):", 1)
open(R + RL, 'w').write(s)
HS = '''
def home_state(home):
    """(audit 2026-12-12) what a restart must keep of the house: the switches, the calendar day, the things that moved, and the dice"""
    from school.homelife import MOVING
    return {'switch': {str(k): list(v) for k, v in home.SWITCH.items()}, 'stand': {str(k): list(v) for k, v in home.STAND.items()},
            'switch2': {str(k): list(v) for k, v in home.SWITCH2.items()}, 'stand2': {str(k): list(v) for k, v in home.STAND2.items()},
            'day': home.day, 'pos': {t: list(home.pos[t]) for t in MOVING if t in home.pos}, 'moved_on': {t: [d, list(p)] for t, (d, p) in home.moved_on.items()},
            'quiet': dict(home.quiet), 'rng': home.rng.bit_generator.state}

def home_restore(home, s):
    home.SWITCH = {int(k): tuple(v) for k, v in s['switch'].items()}; home.STAND = {int(k): tuple(v) for k, v in s['stand'].items()}
    home.SWITCH2 = {int(k): tuple(v) for k, v in s['switch2'].items()}; home.STAND2 = {int(k): tuple(v) for k, v in s['stand2'].items()}
    home.layout = {'switch': dict(home.SWITCH), 'stand': dict(home.STAND), 'switch2': dict(home.SWITCH2)}
    home.day = int(s['day']); home.moved_on = {t: (int(d), tuple(p)) for t, (d, p) in s['moved_on'].items()}; home.quiet = {t: int(v) for t, v in s['quiet'].items()}
    for t, p in s['pos'].items(): home.pos[t] = (p[0], p[1], int(p[2]))
    home.rng.bit_generator.state = s['rng']

def home_save(home, out):
    import json, os
    hp = os.path.join(out, 'home.json'); json.dump(home_state(home), open(hp + '.part', 'w')); os.replace(hp + '.part', hp)

'''
patch(RL, [
 ("\nIRW = 192\n", "\nIRW = 192\n" + HS, 1),
 ("    from school import homelife as _HL; _HL.LAYOUT.update(home.layout);",
  "    hp = os.path.join(a.out, 'home.json')\n    if a.init_self and os.path.exists(hp): home_restore(home, json.load(open(hp))); print('the same house goes on: day', home.day, 'phone', home.pos.get('phone'), 'moved', home.moved_on, flush=True)   # (audit 2026-12-12) a restart keeps the house, its calendar and what moved\n    from school import homelife as _HL; _HL.LAYOUT.update(home.layout);", 1),
 ("net.save_self(sp + '.part'); os.replace(sp + '.part', sp); print('LAB STOP after day', day,",
  "net.save_self(sp + '.part'); os.replace(sp + '.part', sp); home_save(home, a.out); print('LAB STOP after day', day,", 1),
 ("net.save_self(sp + '.part'); os.replace(sp + '.part', sp)   # never a half-written self\n",
  "net.save_self(sp + '.part'); os.replace(sp + '.part', sp); home_save(home, a.out)   # never a half-written self; the house beside it (audit 2026-12-12)\n", 1),
 ("(day - born) % a.test_every == 0", "day % a.test_every == 0", 2),
 ("        if a.ladder: log['days'][-1]['ladder'] = {'stage': home.ladder, 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}\n",
  "        if a.ladder: log['days'][-1]['ladder'] = {'stage': home.ladder, 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}\n"
  "        if 'phone' in home.pos and home.moved_on.get('phone') and day - home.moved_on['phone'][0] == 7:   # (audit 2026-12-12) the memory probe on the evening the quiet week ends, before the phone can be seen again\n"
  "            net._world = {'phone': tuple(home.pos['phone'][:2]), 'moved': home.moved_on.get('phone'), 'day': day}\n"
  "            with disposable(net): pr = memory7_tests(net, gemini, a.profile, 'test' if a.real else None)\n"
  "            pr['day'] = day; log.setdefault('probes', []).append(pr); print('PROBE', json.dumps(pr), flush=True)\n", 1),
 ("                m = L.moment(mv); feed(net, m, gemini); a = net.act()\n                wish = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)\n                hT, k, _ = ponder(net, net.h_last, prng); ks.append(k)\n                fwd, turn, press = plan(net, hT, wish, move=True, speak=False)[0]\n                moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)\n",
  "                m = L.moment(mv); feed(net, m, gemini, own=own_state[0]); a = net.act()   # (audit 2026-12-12) its last command, as the direct test gets it\n                wish = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)\n                hT, k, _ = ponder(net, net.h_last, prng); ks.append(k)\n                fwd, turn, press = plan(net, hT, wish, move=True, speak=False)[0]\n                moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0); own_state[0] = own_vec((fwd, turn, press), False)\n", 1),
 ("    def evenings(n=24):\n        rng = np.random.default_rng(5); prng = np.random.default_rng(16); wins, ks = 0, []\n        for e in range(n):\n",
  "    from school.talk import own_vec\n    def evenings(n=24):\n        rng = np.random.default_rng(5); prng = np.random.default_rng(16); wins, ks = 0, []; own_state = [None]\n        for e in range(n):\n", 1),
 ("            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0)\n            for t in range(30):\n                m = L.moment(mv); feed(net, m, gemini, own=own_state[0])",
  "            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None\n            for t in range(30):\n                m = L.moment(mv); feed(net, m, gemini, own=own_state[0])", 1),
])

T = 'school/talk.py'
patch(T, [
 ("        if th is not None and '_wish' in th and free: net.note(wishPress=bool(th['_wish'][2]), chosePress=bool(cmd_own[2]), planned=bool(th['_wish'][2]) != bool(cmd_own[2]))",
  "        if th is not None and '_wish' in th: net.note(wishPress=bool(th['_wish'][2]), chosePress=bool(cmd_own[2]), planned=bool(th['_wish'][2]) != bool(cmd_own[2]))   # (audit 2026-12-12) at every moment, also the first command after being carried", 1),
])
print('done')
