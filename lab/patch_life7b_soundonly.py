#!/usr/bin/env python3
"""(2026-12-13) SOUND ONLY, strictly controlled: the family's words reach the network as sound through its ears and nothing else.
   net.word_in = False cuts, at the core's input: the word ids (the 'words' sense), the speaker tags (who / loudness / pan, the 'scene' input)
   and the held word id (the hold register). Word ids stay only as night TARGETS of its word output (what the family meant), never as input.
   run_life --sound_only sets it (saved in the self's shape, so a continuation keeps it); the lab passes it for a run with 'sound_only': true."""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7b'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7b/pre_soundonly'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

N = os.path.join(ROOT, 'livingnet', 'net5.py')
patch(N, [
  ("mouth=False, mouth_w=0.3, talk=False, think=False, think_w=0.5, **mem):\n",
   "mouth=False, mouth_w=0.3, talk=False, think=False, think_w=0.5, word_in=True, **mem):\n"),
  ("        self.retain_tol, self.retain_abs, self.retain_parts, self._parts = ",
   "        self.word_in = bool(word_in)                                      # (2026-12-13) False: SOUND ONLY. no word id, no speaker tag, no held word id at the input; ids are night targets only\n"
   "        self.retain_tol, self.retain_abs, self.retain_parts, self._parts = "),
  ("        P['wvis'] = P['sp'] & (P['words'] >= 0).any(2)\n",
   "        P['wvis'] = P['sp'] & (P['words'] >= 0).any(2)\n"
   "        if not getattr(self, 'word_in', True):                               # (2026-12-13) SOUND ONLY: nothing about the words but their sound reaches the core\n"
   "            P['sp'] = torch.zeros_like(P['sp']); P['wvis'] = torch.zeros_like(P['wvis']); P['hold_id'] = torch.full_like(P['hold_id'], -1); P['hold_age'] = torch.zeros_like(P['hold_age'])\n"),
  ("'shape': {'window': self.window, 'burn': self.burn, 'carry': self.carry, 'blind': self.blind, 'ear_dim': self.ear_dim},",
   "'shape': {'window': self.window, 'burn': self.burn, 'carry': self.carry, 'blind': self.blind, 'ear_dim': self.ear_dim, 'word_in': getattr(self, 'word_in', True)},"),
], 'net5.py')

R = os.path.join(ROOT, 'school', 'run_life.py')
s = io.open(R, encoding='utf-8').read()
m = re.search(r"    ap\.add_argument\('--lr'", s); assert m
line_start = m.start()
patch(R, [
  (s[line_start:s.index('\n', line_start) + 1],
   "    ap.add_argument('--sound_only', action='store_true', help='(2026-12-13) the family words reach it as sound only: no word id, speaker tag or held word id at the input (ids stay night targets)')\n" + s[line_start:s.index('\n', line_start) + 1]),
  ("    d = net.diary                                                       # older diary pages: whose movement was it?",
   "    if a.sound_only: net.word_in = False; print('SOUND ONLY: the family words reach it as sound through its ears only (no word id, no speaker tag, no held word id at the input); word ids are night targets only', flush=True)\n"
   "    elif not getattr(net, 'word_in', True): print('SOUND ONLY (kept from the self it goes on from)', flush=True)\n"
   "    d = net.diary                                                       # older diary pages: whose movement was it?"),
  ("        if 'familyFrom' in old: log['familyFrom'] = old['familyFrom']",
   "        if 'familyFrom' in old: log['familyFrom'] = old['familyFrom']\n        log['soundOnly'] = not getattr(net, 'word_in', True)                 # (2026-12-13)"),
], 'run_life.py')

C = os.path.join(EV, 'lab', 'controller.py')
patch(C, [
  ("    if k['lesson_steps']: cmd.append('--lesson_steps')\n",
   "    if k['lesson_steps']: cmd.append('--lesson_steps')\n    if r.get('sound_only'): cmd.append('--sound_only')                    # (2026-12-13) runs.json 'sound_only': true -> the family words as sound only\n"),
], 'controller.py')
print('done')
