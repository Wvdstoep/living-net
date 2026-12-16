"""life 7A step 3 (12 Dec 2026): the voice before words. living-net7 only.
  net5:  out_voice (H -> 4, sigmoid): gain, pitch, duration, roughness; TAIL carries vctl; at night the controls of an
         ANSWERED sound are kept (weight reward_w), the rest barely (0.05): no equation from need to loudness
  talk:  the mouth's sound is shaped by the controls plus a little trying-out (voice_explore 0.15 in life, 0 in tests);
         vctl is noted and in the execution record; the family hears a quiet sound less often (level), a loud one as before
  homelife.hear_robot: level (how loud against the listener's floor) scales the chance of being heard: physics, not a cry rule
  run_life: day summary 'voice': mean controls over its sounds, and over its sounds while in need (D > 0.3)
"""
import os, sys, shutil
R = '/app/workspace/living-net7'; CK = '/app/local/checks/life7'; os.makedirs(CK, exist_ok=True)

def patch(path, pairs):
    p = os.path.join(R, path); s = open(p).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1: sys.exit(f'{path}: anchor found {n}x: {old[:70]!r}')
        s = s.replace(old, new)
    open(p, 'w').write(s)

if 'out_voice' in open(os.path.join(R, 'livingnet/net5.py')).read(): sys.exit('already applied')
for f in ('livingnet/net5.py', 'school/talk.py', 'school/run_life.py', 'school/homelife.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_voice'))

patch('livingnet/net5.py', [
    ("'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons')",
     "'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl')"),
    ("        self.lenient_w = 0.15                                                 # (life 7A voice fix)",
     "        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3                 # (life 7A step 3) how it sounds: gain, pitch, duration, roughness (livingnet/voice_shape.py)\n"
     "        self.lenient_w = 0.15                                                 # (life 7A voice fix)"),
    ("        total = total + 0.3 * (F.binary_cross_entropy_with_logits(self.out_say(h)[:, 0], st, reduction='none') * sw_).sum() / sw_.sum()\n",
     "        total = total + 0.3 * (F.binary_cross_entropy_with_logits(self.out_say(h)[:, 0], st, reduction='none') * sw_).sum() / sw_.sum()\n"
     "        if getattr(self, 'out_voice', None) is not None:                     # (life 7A step 3) how it sounded where that was answered: keep those controls\n"
     "            vb = [b for b, r in enumerate(recs) if r.get('said') and r.get('vctl') is not None]\n"
     "            if vb:\n"
     "                tv = torch.tensor([list(recs[b]['vctl'])[:4] for b in vb], dtype=torch.float32); wv = torch.tensor([rw if ans[b] else 0.0 for b in vb]) + 0.05\n"
     "                pv = torch.sigmoid(self.out_voice(h[vb])); total = total + self.voice_w * (((pv - tv) ** 2).mean(1) * wv).sum() / wv.sum()\n"),
])

patch('school/talk.py', [
    ("        self.open = []                                                  # (life 7A step 2)",
     "        self.voice_explore = 0.15 if explore > 0 else 0.0                # (life 7A step 3) trying-out of its voice controls, only in its life\n"
     "        self.open = []                                                  # (life 7A step 2)"),
    ("            wav = net.mouth.waveform(net.h_last); vpic = picture_any(net.mouth, wave8k=wav)\n",
     "            wav = net.mouth.waveform(net.h_last)\n"
     "            vctl = None\n"
     "            if getattr(net, 'out_voice', None) is not None:                   # (life 7A step 3) its voice controls: chosen from its state, tried out a little\n"
     "                from livingnet.voice_shape import shape\n"
     "                with torch.no_grad(): vctl = torch.sigmoid(net.out_voice(net.h_last)).numpy()\n"
     "                vctl = [round(float(v), 3) for v in np.clip(vctl + self.rng.normal(0, self.voice_explore, 4), 0, 1)]; wav = shape(wav, vctl, self.rng)\n"
     "            vpic = picture_any(net.mouth, wave8k=wav)\n"),
    ("        wav = vpic = word = None; close = 0.0\n",
     "        wav = vpic = word = None; close = 0.0; vctl = None\n"),
    ("        if hasattr(self.home, 'hear_robot'): self.home.hear_robot(word, guess, close, loud=loud)\n",
     "        level = float(vpic.float().mean()) / max(getattr(self.listener, 'min_loud', 0.15), 1e-6) if vpic is not None else 0.0   # (life 7A step 3) how loud against the listener's floor\n"
     "        if hasattr(self.home, 'hear_robot'): self.home.hear_robot(word, guess, close, loud=loud, level=level)\n"),
    ("        net.note(dec=dec, exe=exe); idx = len(net.diary['day']) - 1\n",
     "        exe['vctl'] = vctl; net.note(dec=dec, exe=exe, vctl=vctl); idx = len(net.diary['day']) - 1\n"),
])

patch('school/homelife.py', [
    ("    def hear_robot(self, word, guess=None, close=0.0, loud=False):\n"
     "        \"\"\"the person hears its sound: maybe not listening; a request they may refuse; an almost-word they say back\"\"\"\n"
     "        self.robot_said = None\n",
     "    def hear_robot(self, word, guess=None, close=0.0, loud=False, level=1.0):\n"
     "        \"\"\"the person hears its sound: maybe not listening; a request they may refuse; an almost-word they say back.\n"
     "        level (life 7A step 3): how loud it was against the listener's floor; a quiet sound is heard less often (0.4 .. 1 x listening)\"\"\"\n"
     "        self.robot_said = None; lp = self.listening * min(1.0, 0.4 + 0.6 * max(0.0, float(level)))\n"),
    ("            if self.rng.random() < self.listening:\n                self.reply = ['yes', 'light', 'on']",
     "            if self.rng.random() < lp:\n                self.reply = ['yes', 'light', 'on']"),
    ("        if self.rng.random() > self.listening: self.events.append('the person was not listening'); return",
     "        if self.rng.random() > lp: self.events.append('the person was not listening'); return"),
])

patch('school/run_life.py', [
    ("                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day",
     "                if r.get('exe') and r['exe'].get('vctl'):                                            # (life 7A step 3) how it sounded today, and while in need\n"
     "                    vo = ts.setdefault('voice', {'n': 0, 'sum': [0.0] * 4, 'nNeed': 0, 'sumNeed': [0.0] * 4}); vo['n'] += 1; vo['sum'] = [a + b for a, b in zip(vo['sum'], r['exe']['vctl'])]\n"
     "                    if r.get('feel') and r['feel'][0] > 0.3: vo['nNeed'] += 1; vo['sumNeed'] = [a + b for a, b in zip(vo['sumNeed'], r['exe']['vctl'])]\n"
     "                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day"),
])
print('applied')
