"""patch_life7b_livesound.py (the user, 2026-12-13): on live days the viewer also gets its INNER SOUND (its mouth from its state, every
moment) and its THINKING (the inner voice it hears in its head while it weighs speaking, plus the thought line), as the snapshot
episodes already had. Before, live days kept only what its ears heard and its voice out loud.
  school/liveview.py: mind + thought tracks (base-mind.wav, base-thought.wav), per frame mindLoud, thoughtLoud, think {steps, cands, line, heard ...}
  school/run_life.py: Talk keeps what it imagined (explain) when the live view is on; the live view gets the family's listener for the thought line
Idempotent; backups in /app/local/checks/life7b/pre_livesound/. Run: python3 lab/patch_life7b_livesound.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_livesound'; os.makedirs(BK, exist_ok=True)

def patch(rel, edits, mark):
    p = os.path.join(NET, rel); s = open(p).read()
    if mark in s: print(rel, 'already patched'); return
    shutil.copy2(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in edits:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print(rel, 'patched', len(edits), 'edits')

patch('school/liveview.py', [
    ("        self.frames = []; self.day = None; self.t_write = 0; self.ears = []; self.voice = []; self.t_snd = 0   # its day's sound: what its ears got, what it said\n",
     "        self.frames = []; self.day = None; self.t_write = 0; self.ears = []; self.voice = []; self.t_snd = 0   # its day's sound: what its ears got, what it said\n"
     "        self.mind, self.thought, self.listener = [], [], None             # (2026-12-13) its inner sound every moment, its thinking's inner voice; the family's listener names what the inner voice sounds like\n"),
    ("        self.X, self.Y, self.frames, self.day = [], [], [], day; self.ears, self.voice = [], []; self.snd = None",
     "        self.X, self.Y, self.frames, self.day = [], [], [], day; self.ears, self.voice = [], []; self.snd = None; self.mind, self.thought = [], []"),
    ("        if act is not None: f['act'] = {'fwd': round(float(act['move'][0]), 3), 'turn': round(float(act['move'][2]), 1), 'press': round(float(act['press']), 2)}\n",
     "        if act is not None: f['act'] = {'fwd': round(float(act['move'][0]), 3), 'turn': round(float(act['move'][2]), 1), 'press': round(float(act['press']), 2)}\n"
     "        self.inner(f, talk)                                              # (2026-12-13) its inner sound and its thinking, on live days too\n"),
    ("    def sound(self, base):",
     "    def inner(self, f, talk):\n"
     "        \"\"\"(2026-12-13) its inner sound (its mouth from its state, every moment; mindLoud = real loudness x100) and its thinking: the\n"
     "        plan it kept (talk['think'], with explain) read out in words by school/thoughts.py, and the inner voice it heard while it thought\"\"\"\n"
     "        net = self.net\n"
     "        if net.mouth is None or getattr(net.mouth, 'version', 1) != 2: return\n"
     "        try:\n"
     "            with torch.no_grad(): w = np.asarray(net.mouth.waveform(net.h_last), np.float32)\n"
     "            self.mind.append(np.pad(w, (0, max(0, 4000 - len(w))))[:4000]); f['mindLoud'] = round(float(np.abs(w).mean()) * 100, 2)\n"
     "        except Exception: self.mind.append(np.zeros(4000, np.float32))\n"
     "        th = talk.get('think') if talk is not None else None; tw = None\n"
     "        if th is not None:\n"
     "            try:\n"
     "                from school.thoughts import thought\n"
     "                th = dict(th); _, tw = thought(net, th, self.W, [r['name'] for r in self.W_.rooms], self.W_.WORDS, self.listener, wish=th.pop('_wish', None), said=talk.get('said'))\n"
     "                if tw is not None: f['thoughtLoud'] = round(float(np.abs(tw).mean()) * 100, 2)\n"
     "                f['think'] = {k: v for k, v in th.items() if not k.startswith('_')}\n"
     "            except Exception as e: f['think'] = {'steps': th.get('steps'), 'err': repr(e)[:80]}\n"
     "        self.thought.append(np.asarray(tw, np.float32)[:4000] if tw is not None else np.zeros(4000, np.float32))\n\n"
     "    @staticmethod\n"
     "    def _loud(pieces, most=20.0):\n"
     "        \"\"\"its inner sound is very quiet: each 0.5 s piece is made loud enough to hear (up to `most` times; the true loudness is in the frames as mindLoud)\"\"\"\n"
     "        out = []\n"
     "        for p in pieces:\n"
     "            m = float(np.abs(p).max()); out.append(p * min(most, 0.8 / m) if m > 1e-6 else p)\n"
     "        return np.concatenate(out)\n\n"
     "    def sound(self, base):"),
    ("            if any(np.abs(v).max() > 0 for v in self.voice): _wav(os.path.join(self.dir, base + '-voice.wav'), np.concatenate(self.voice)); out['voice'] = f'data/live/{self.key}/{base}-voice.wav'\n",
     "            if any(np.abs(v).max() > 0 for v in self.voice): _wav(os.path.join(self.dir, base + '-voice.wav'), np.concatenate(self.voice)); out['voice'] = f'data/live/{self.key}/{base}-voice.wav'\n"
     "            if self.mind and any(np.abs(v).max() > 0 for v in self.mind): _wav(os.path.join(self.dir, base + '-mind.wav'), self._loud(self.mind), peak=1.0); out['mind'] = f'data/live/{self.key}/{base}-mind.wav'   # (2026-12-13)\n"
     "            if self.thought and any(np.abs(v).max() > 0 for v in self.thought): _wav(os.path.join(self.dir, base + '-thought.wav'), self._loud(self.thought), peak=1.0); out['thought'] = f'data/live/{self.key}/{base}-thought.wav'\n"),
], '(2026-12-13) its inner sound')

patch('school/run_life.py', [
    ("seed=a.seed * 1000 + day); ts = {'said': 0, 'understood': 0, 'answered': 0, 'free': 0, 'words': {}, 'own': {}}; sw_rows = []",
     "seed=a.seed * 1000 + day); tk.explain = lv is not None; (setattr(lv, 'listener', tk.listener) if lv is not None else None); ts = {'said': 0, 'understood': 0, 'answered': 0, 'free': 0, 'words': {}, 'own': {}}; sw_rows = []   # (2026-12-13) the live view keeps what it imagined: its thinking, out loud"),
], "tk.explain = lv is not None")

V = '/app/workspace/living-net-eval/viewer/index.html'; s = open(V).read()
if 'mind: ep.mind' not in s:
    old = "Object.assign(old, { night: ep.night, lessons: ep.lessons, echo: ep.echo, talkDay: ep.talkDay, audio: ep.audio, voice: ep.voice }); }"
    assert s.count(old) == 1; s = s.replace(old, "Object.assign(old, { night: ep.night, lessons: ep.lessons, echo: ep.echo, talkDay: ep.talkDay, audio: ep.audio, voice: ep.voice, mind: ep.mind, thought: ep.thought }); }")
    open(V, 'w').write(s); print('viewer liveRefresh patched')
else: print('viewer already patched')
print('done')
