"""life 12, step W2 (16 Dec): the language organ goes into the self (living-net12).
  net5: the diary column 'tok' (its own ears' sure word while a person spoke, else None); the organ saved apart from the weights and restored;
        trained at night after the readout (organ_night).
  run_life: organ_on(net, WID) for the baby9 world (the word->id map for the listener's string guesses).
  talk: the organ's proposal for this moment goes into the decision record (dec['organ']); it does not speak yet (step W3)."""
import ast, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net12'
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

N5 = ROOT + '/livingnet/net5.py'
patch(N5, [
 ("'memo', 'tilt', 'cellLabel', 'memoCell', 'memoP')", "'memo', 'tilt', 'cellLabel', 'memoCell', 'memoP', 'tok')"),
 ("            allw = [cand] if cand is not None else []; attended = self._bind(cand, rec['look'])",
  "            allw = [cand] if cand is not None else []; attended = self._bind(cand, rec['look']); rec['tok'] = cand   # (life 12 W2) the organ's token: its own ears' word"),
 ("            try: st['night']['lang'] = language_night(self)\n",
  "            try: st['night']['lang'] = language_night(self)\n"
  "            except Exception as e: st['night']['lang'] = {'error': str(e)[:120]}\n"
  "        if getattr(self, 'organ', None) is not None:                                  # (life 12 W2) the language organ learns from tonight's diary, apart from the self\n"
  "            from .language12 import organ_night\n"
  "            try: st['night']['organ'] = organ_night(self)\n"),
 ("torch.save({'weights': {k: v for k, v in self.state_dict().items() if not k.startswith('lang.')}, 'lang': lang_state(self),",
  "from .language12 import organ_state                                 # (life 12 W2) the organ too, apart from the weights\n"
  "        torch.save({'weights': {k: v for k, v in self.state_dict().items() if not k.startswith(('lang.', 'organ.'))}, 'lang': lang_state(self), 'organ': organ_state(self),"),
 ("        from .language9 import lang_restore; lang_restore(net, s.get('lang')); net.lang_on = bool(s.get('lang_on', False))",
  "        from .language9 import lang_restore; lang_restore(net, s.get('lang')); net.lang_on = bool(s.get('lang_on', False))\n"
  "        from .language12 import organ_restore; organ_restore(net, s.get('organ'))   # (life 12 W2) the language organ goes on"),
])

RL = ROOT + '/school/run_life.py'
patch(RL, [
 ("    if a.world == 'baby9' and not getattr(net, 'lang_on', False): net.lang_on = True;",
  "    if a.world == 'baby9':\n"
  "        from livingnet.language12 import organ_on; from school.homelife import WID; org = organ_on(net, WID); print(f'LANGUAGE ORGAN: {org.n_params():,} parameters on its own ears (life 12 W2)', flush=True)\n"
  "    if a.world == 'baby9' and not getattr(net, 'lang_on', False): net.lang_on = True;"),
])

TK = ROOT + '/school/talk.py'
patch(TK, [
 ("        dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand);",
  "        if getattr(net, 'organ', None) is not None and not napping:                      # (life 12 W2) what its organ would say now (recorded; it speaks from W3)\n"
  "            from livingnet.language12 import propose\n"
  "            try: dec['organ'] = propose(net)\n"
  "            except Exception as e: dec['organ'] = {'error': str(e)[:80]}\n"
  "        dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand);"),
])
print('W2 OK')
