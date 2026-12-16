"""Life 7B step 2: the signal fixes from the 13 Dec audit, applied to living-net7b (never to living-net7, which is running).
1 brightness: one validated field (lit_of) read by the body, the relief check and the light consequence
2 say-weight chain: the 0.1 fallback back on the reply chain; relief on top
3 disposable saves and restores the body
4 'answered' no longer counts 'misunderstood'
5 tests7: an interruption closes the curtains, so the room is really dark
"""
import os, sys, shutil
ROOT = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_signals'; os.makedirs(BK, exist_ok=True)

def patch(rel, pairs, count=None):
    p = os.path.join(ROOT, rel); s = open(p).read(); b = os.path.join(BK, rel.replace('/', '__'))
    if not os.path.exists(b): shutil.copy(p, b)
    for old, new in pairs:
        n = s.count(old); assert n >= 1, (rel, old[:60], n)
        if count is None: assert n == 1, (rel, old[:60], n)
        s = s.replace(old, new)
    open(p, 'w').write(s); print('patched', rel)

# 1 brightness ---------------------------------------------------------------------------------------
patch('livingnet/body_state.py', [
    ("def events_of(m, r, home, prev_lit, tick_surprise):",
     "def lit_of(m):\n    \"\"\"(7B) the one brightness of a moment: what the house measured in the room it is in. A moment without it is an error, not darkness.\"\"\"\n    c = m.get('check') or {}\n    if 'lit' in c: return float(c['lit'])\n    if 'lit' in m: return float(m['lit'])\n    raise KeyError('moment without brightness (check.lit)')\n\n\ndef events_of(m, r, home, prev_lit, tick_surprise):"),
    ("free = m['check'].get('driver') == 'self'; lit = float(m.get('lit', 0.0)); dark = lit < 0.3",
     "free = m['check'].get('driver') == 'self'; lit = lit_of(m); dark = lit < 0.3                    # (7B) was m.get('lit', 0.0): always dark"),
])
patch('school/talk.py', [
    ("self.prev_lit = float(m.get('lit', 0.0))", "self.prev_lit = lit_of(m)"),
    ("self.open.append([idx, float(m.get('lit', 0.0)), bool(cmd[2]) and free, bool(said), self.HORIZON])",
     "self.open.append([idx, lit_of(m), bool(cmd[2]) and free, bool(said), self.HORIZON])"),
    ("net = self.net; lit = float(m.get('lit', 0.0)); words = [w for w, who in (m.get('words') or []) if who == 0]",
     "net = self.net; lit = lit_of(m); words = [w for w, who in (m.get('words') or []) if who == 0]"),
    ("        from livingnet.body_state import events_of\n", "        from livingnet.body_state import events_of, lit_of\n"),
])
s = open(os.path.join(ROOT, 'school/talk.py')).read()
if 'from livingnet.body_state import events_of, lit_of' not in s: raise SystemExit('talk.py import anchor missing')
# _resolve is another method: it needs the import too
patch('school/talk.py', [("    def _resolve(self, m, feel):\n", "    def _resolve(self, m, feel):\n        from livingnet.body_state import lit_of\n")])
patch('school/homelife.py', [("m['speech'] = self.speech_now; m['praised'] = self.praised;", "m['lit'] = m['check']['lit']; m['speech'] = self.speech_now; m['praised'] = self.praised;")])

# 2 say-weight chain ---------------------------------------------------------------------------------
patch('livingnet/net5.py', [(
    "                if self._relief(r, nxt[b]): st[b], sw_[b] = 1.0, rw             # (life 7A step 9) it spoke and felt better the next moment: that is what talking is for\n"
    "                elif r.get('speech') is None: sw_[b] = 0.1\n",
    "                elif r.get('speech') is None: sw_[b] = 0.1                       # not answered, no teacher: only a little less wish to speak\n"
    "                if self._relief(r, nxt[b]): st[b], sw_[b] = 1.0, rw             # (7B) relief ON TOP of the reply chain (7A's if/elif overwrote yes/no/word with 0.1)\n")])

# 3 disposable keeps the body ------------------------------------------------------------------------
patch('school/run_life.py', [
    ("self.mem = copy.deepcopy(n.mem); self.last = getattr(n, '_last', None); self.praise = getattr(n, '_praise', None); return self",
     "self.mem = copy.deepcopy(n.mem); self.last = getattr(n, '_last', None); self.praise = getattr(n, '_praise', None); self.body = copy.deepcopy(getattr(n, 'body', None)); return self   # (7B) the felt body too"),
    ("        if self.praise is not None: n._praise = self.praise\n",
     "        if self.praise is not None: n._praise = self.praise\n        if self.body is not None: n.body = self.body                                # (7B) tests do not change what it feels tomorrow\n"),
    # 4 answered
    ("sum('understood' in e for e in m['check']['events'])", "sum('understood' in e and 'misunderstood' not in e for e in m['check']['events'])"),
], count='many')

# 5 tests7: real darkness --------------------------------------------------------------------------
patch('school/tests7.py', [
    ("L.lights = [False] * len(L.w.rooms)", "_dark(L)"),
    ("def _run(L, tk, n,", "def _dark(L):\n    \"\"\"(7B) the light goes out for real: lamp off AND curtains closed (at 15:00 with open curtains the room stayed at 0.88)\"\"\"\n    L.lights = [False] * len(L.w.rooms); L.curtains = {i: 0.0 for i in range(len(L.w.rooms))}\n\n\ndef _run(L, tk, n,"),
], count='many')
print('ok')
