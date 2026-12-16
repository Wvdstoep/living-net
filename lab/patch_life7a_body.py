"""life 7A build 1 (12 Dec 2026): the felt body from birth, wired into living-net7 (never living-net6: life 6 runs there).
Runs once; refuses if already applied. Pre-patch copies go to /app/local/checks/life7/.
  net5:     BODY 11 -> 15 (D,S,A,g appended to the body sense); TAIL carries feel/guess/wclose; out_feel head predicts
            tomorrow-next D,S,A from the core (core DETACHED at first: feel_detach); night report 'feel' (mae vs persistence);
            voice-loop fix: an answered sound is a mouth target only with a guessed word AND word-specific closeness >= lenient_w;
            body state saved/restored with the self; new_day settles the body
  talk.py:  Body steps every moment from events_of(); feel fed with the body sense; noted in the diary; in the frame
  run_life: feed() appends feel; the day summary carries mean/max D,S,A and the night's feel report is in the day record
  liveview: frames carry 'feel' and 'feelEv'
"""
import os, re, sys, shutil
R = '/app/workspace/living-net7'; CK = '/app/local/checks/life7'; os.makedirs(CK, exist_ok=True)

def patch(path, pairs, must_once=True):
    p = os.path.join(R, path); s = open(p).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1: sys.exit(f'{path}: anchor found {n}x: {old[:70]!r}')
        s = s.replace(old, new)
    open(p, 'w').write(s)

net5 = open(os.path.join(R, 'livingnet/net5.py')).read()
if 'out_feel' in net5: sys.exit('already applied')
for f in ('livingnet/net5.py', 'school/talk.py', 'school/run_life.py', 'school/liveview.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_body'))

patch('livingnet/net5.py', [
    ("BODY, G = 11, 8                                             # body sense: move 4 (forward, sideways, turn, press) + balance 7; depth G x G",
     "from .body_state import FEEL\nBODY, G = 11 + FEEL, 8                                      # body sense: move 4 (forward, sideways, turn, press) + balance 7 + (life 7A) felt body D,S,A,g; depth G x G"),
    ("TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive')",
     "TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose')   # (life 7A) feel: D,S,A,g of the moment; guess/wclose: the listener's nearest word and how much more like it"),
    ("        self.out_body = nn.Linear(H, BODY)                                    # how it moved, from what it saw change (when the body sense is hidden)",
     "        self.out_body = nn.Linear(H, BODY)                                    # how it moved, from what it saw change (when the body sense is hidden)\n"
     "        self.out_feel = nn.Linear(H, 3); self.feel_on, self.feel_detach, self.feel_w = True, True, 0.5   # (life 7A) what it will feel next (D,S,A): a readout; detached from the core until it beats persistence\n"
     "        self.lenient_w = 0.15                                                 # (life 7A voice fix) an answered sound becomes its own mouth target only when it was near a word"),
    ("            if self.talk: total = total + self._talk_loss(h, recs, nxt)",
     "            if self.talk: total = total + self._talk_loss(h, recs, nxt)\n"
     "            if self.feel_on:                                                 # (life 7A) predict the next moment's D,S,A from this state\n"
     "                fb = [b for b in range(B) if nxt[b] is not None and nxt[b].get('feel') is not None and recs[b].get('feel') is not None]\n"
     "                if fb:\n"
     "                    ftg = torch.tensor([list(nxt[b]['feel'])[:3] for b in fb], dtype=torch.float32); hf = h[fb].detach() if self.feel_detach else h[fb]\n"
     "                    total = total + self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg)"),
    ("                if ans[b] and fits(r.get('vpic')): tg.append(r['vpic'].float()); wt.append(rw)",
     "                if ans[b] and fits(r.get('vpic')) and r.get('guess') is not None and float(r.get('wclose') or 0.0) >= self.lenient_w: tg.append(r['vpic'].float()); wt.append(rw)   # (life 7A voice fix) answered AND near a word: repeat it. An answered babble is not copied (the say head still learns that speaking worked)"),
    ("        else:\n            self.trained = True; self.nights['kept'] += 1; st['night'] = {'kept': True, 'before': round(before, 3), 'after': round(after, 3), 'press': press}",
     "        else:\n            self.trained = True; self.nights['kept'] += 1; st['night'] = {'kept': True, 'before': round(before, 3), 'after': round(after, 3), 'press': press}\n"
     "        if self.feel_on: st['night']['feel'] = self.feel_report(m.day)       # (life 7A) how well it foresees its own body now"),
    ("    def _judge2(self, held):",
     "    @torch.no_grad()\n"
     "    def feel_report(self, day, n=400):\n"
     "        \"\"\"(life 7A) on today's last n moments: |predicted next D,S,A - lived| vs the persistence yardstick (today's = tomorrow's); only held moments (i%10==0) count\"\"\"\n"
     "        d = self.diary; N = len(d['day']); fl = d.get('feel', []); idx = [i for i in range(max(0, N - n), N - 1) if d['day'][i] == day and i < len(fl) - 1 and fl[i] is not None and fl[i + 1] is not None]\n"
     "        if len(idx) < 20: return None\n"
     "        h = torch.zeros(1, self.H); err = per = 0.0; k = 0\n"
     "        for i in range(idx[0], idx[-1] + 1):\n"
     "            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None\n"
     "            h, _ = self._step(h, self._pack([r]))\n"
     "            if i % 10 == 0 and fl[i] is not None and i + 1 < len(fl) and fl[i + 1] is not None:\n"
     "                p = torch.sigmoid(self.out_feel(h))[0]; nx = torch.tensor(list(fl[i + 1])[:3]); now = torch.tensor(list(fl[i])[:3])\n"
     "                err += float((p - nx).abs().mean()); per += float((now - nx).abs().mean()); k += 1\n"
     "        return {'mae': round(err / k, 4), 'persist': round(per / k, 4), 'n': k, 'detached': bool(self.feel_detach)} if k else None\n\n"
     "    def _judge2(self, held):"),
    ("    def new_day(self):\n        self.h = torch.zeros(self.H)",
     "    def new_day(self):\n        self.h = torch.zeros(self.H)\n        if getattr(self, 'body', None) is not None: self.body.new_day()         # (life 7A) sleep settles the felt body"),
    ("                    'think': self.think, 'mouth': self.mouth.version if self.mouth is not None else False, 'talk': {'yes': self.yes_word, 'no': self.no_word} if self.talk else None,",
     "                    'think': self.think, 'mouth': self.mouth.version if self.mouth is not None else False, 'talk': {'yes': self.yes_word, 'no': self.no_word} if self.talk else None,\n"
     "                    'feel': {'state': self.body.feel(), 'detach': self.feel_detach, 'w': self.feel_w, 'lenient_w': self.lenient_w} if getattr(self, 'body', None) is not None else None,   # (life 7A)"),
    ("        if s.get('talk'): net.yes_word, net.no_word = s['talk']['yes'], s['talk'].get('no')\n        net.mem._new = []",
     "        if s.get('talk'): net.yes_word, net.no_word = s['talk']['yes'], s['talk'].get('no')\n"
     "        if s.get('feel'):                                                    # (life 7A) the felt body goes on where it was\n"
     "            from .body_state import Body; net.body = Body(); net.body.D, net.body.S, net.body.A, net.body.g = s['feel']['state']; net.feel_detach = s['feel'].get('detach', True); net.feel_w = s['feel'].get('w', 0.5); net.lenient_w = s['feel'].get('lenient_w', 0.15)\n"
     "        net.mem._new = []"),
])

patch('school/talk.py', [
    ("        self.reset()\n    def reset(self):",
     "        from livingnet.body_state import Body\n"
     "        if getattr(net, 'body', None) is None: net.body = Body()           # (life 7A) one felt body per self, through all its days\n"
     "        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0\n"
     "        self.reset()\n    def reset(self):"),
    ("        net = self.net; sound = self.ears(m)\n",
     "        net = self.net; sound = self.ears(m)\n"
     "        from livingnet.body_state import events_of\n"
     "        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise); feel = self.body.step(**ev)   # (life 7A) what happened to it -> what it feels now\n"),
    ("        t = feed(net, m, self.gemini, eyes_closed=closed, sound=sound, own=self.own, speech=sp)\n",
     "        t = feed(net, m, self.gemini, eyes_closed=closed, sound=sound, own=self.own, speech=sp, feel=feel)\n"
     "        self.prev_surprise = float(getattr(t, 'surprise', 0.0) or 0.0); self.prev_lit = float(m.get('lit', 0.0))\n"),
    ("        if word is None and guess is not None and self.listener is not None: close = self.listener.closeness(wav, guess)   # the kind person: how much MORE like that word (not just similar)\n",
     "        if word is None and guess is not None and self.listener is not None: close = self.listener.closeness(wav, guess)   # the kind person: how much MORE like that word (not just similar)\n"
     "        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0)   # (life 7A) the body of the moment; the nearest word and the word-specific closeness (the voice fix reads these)\n"),
    ("        return {'tick': t, 'act': a, 'sayP': round(p, 3), 'said': bool(said), 'word': word, 'own': own, 'why': why, 'close': close, 'wav': wav, 'cmd': cmd,\n                'agency': net.agency(), 'free': free, 'think': th}",
     "        self.prev_r = {'tick': t, 'act': a, 'sayP': round(p, 3), 'said': bool(said), 'word': word, 'own': own, 'why': why, 'close': close, 'wav': wav, 'cmd': cmd,\n"
     "                'agency': net.agency(), 'free': free, 'think': th, 'feel': feel, 'feelEv': dict(self.body.last)}\n"
     "        return self.prev_r"),
])

patch('school/run_life.py', [
    ("    vs = [voice([WID[w]], who=who, loud=1.0 if who == 0 else 0.3) for w, who in m['words']]\n    sound = m['ears'] if sound is None else sound\n",
     "    vs = [voice([WID[w]], who=who, loud=1.0 if who == 0 else 0.3) for w, who in m['words']]\n    sound = m['ears'] if sound is None else sound\n"
     "    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel                       # (life 7A) the felt body rides with the body sense\n"),
    ("        return net.tick(image=np.zeros_like(m['colour']), voices=vs, hour=m['hour'], body=body_of(m), sound=sound, **kw)\n    return net.tick(image=m['colour'], voices=vs, hour=m['hour'], body=body_of(m), sound=sound, teacher=m['teacher']['depth'],",
     "        return net.tick(image=np.zeros_like(m['colour']), voices=vs, hour=m['hour'], body=bd, sound=sound, **kw)\n    return net.tick(image=m['colour'], voices=vs, hour=m['hour'], body=bd, sound=sound, teacher=m['teacher']['depth'],"),
    ("                if r.get('why'): ts.setdefault('why', {}); ts['why'][r['why']] = ts['why'].get(r['why'], 0) + 1   # (scene words 2) why it spoke",
     "                if r.get('why'): ts.setdefault('why', {}); ts['why'][r['why']] = ts['why'].get(r['why'], 0) + 1   # (scene words 2) why it spoke\n"
     "                if r.get('feel'):                                                                    # (life 7A) the felt body over the day: mean and peak of D,S,A; cries = said while D high\n"
     "                    fe = ts.setdefault('feel', {'sumD': 0.0, 'sumS': 0.0, 'sumA': 0.0, 'maxD': 0.0, 'maxA': 0.0, 'n': 0, 'saidHighD': 0, 'highD': 0}); fe['n'] += 1\n"
     "                    fe['sumD'] += r['feel'][0]; fe['sumS'] += r['feel'][1]; fe['sumA'] += r['feel'][2]; fe['maxD'] = max(fe['maxD'], r['feel'][0]); fe['maxA'] = max(fe['maxA'], r['feel'][2])\n"
     "                    if r['feel'][0] > 0.5: fe['highD'] += 1; fe['saidHighD'] += int(bool(r['said']))"),
])

patch('school/liveview.py', [
    ("             'sounding': list(getattr(L, 'heard_now', []) or []), 'place': [pk, round(float(pl[pk]), 3)]}",
     "             'sounding': list(getattr(L, 'heard_now', []) or []), 'place': [pk, round(float(pl[pk]), 3)],\n"
     "             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {})}   # (life 7A) D,S,A,g and what moved them"),
])
print('applied')
