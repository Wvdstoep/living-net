#!/usr/bin/env python3
"""(2026-12-13) 'the house from outside': a sound track with everything that sounds in the home at one level,
   not through its ears (no distance, no wall, no head). things + family words + its own voice, 0.5 s per moment.
   homelife: self.house mono mix built next to the ears mix; liveview: base-house.wav -> ep['house']; viewer: 'Sound: the house from outside'.
   Takes effect in the life at its next (re)start: the running process keeps the code it imported."""
import io, os, re, shutil, sys
ROOT = '/app/workspace/living-net7b/school'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7b/pre_house'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if edits[0][1] in s and edits[0][1] != edits[0][0]: print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:60], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

# ---- homelife.py
H = os.path.join(ROOT, 'homelife.py')
patch(H, [
  ("    def _put(self, mix, x, d, a):\n        x = x / max(1.0, np.abs(x).max()) * 16000; mix += sw.at(",
   "    def _house(self, x, level=1.0):\n        \"\"\"(2026-12-13) the same sound as heard from outside the house: everything at one level, no distance, no wall\"\"\"\n        h = getattr(self, 'house', None)\n        if h is None: return\n        k = min(len(h), len(x)); h[:k] += np.asarray(x[:k], np.float32) * level\n\n    def _put(self, mix, x, d, a):\n        x = x / max(1.0, np.abs(x).max()) * 16000; self._house(x); mix += sw.at("),
  ("        n = int(self.sec * sw.SR); mix = np.zeros((2, n), np.float32); self.heard_now = []; self.speech_now = None\n        if self.real:",
   "        n = int(self.sec * sw.SR); mix = np.zeros((2, n), np.float32); self.heard_now = []; self.speech_now = None; self.house = np.zeros(n, np.float32)   # (2026-12-13) the house from outside\n        if self.real:"),
  ("            mix += sw.at((sw.make(kind, self.rng, self.sec).astype(np.float32) * vol).astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)",
   "            c = (sw.make(kind, self.rng, self.sec).astype(np.float32) * vol); self._house(c)\n            mix += sw.at(c.astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)"),
  ("        x = x / (np.abs(x).max() + 1e-6) * loud * np.hanning(n).astype(np.float32); mix[:, :n] += x[None]",
   "        x = x / (np.abs(x).max() + 1e-6) * loud * np.hanning(n).astype(np.float32); mix[:, :n] += x[None]; self._house(x)"),
  ("        x = x / (np.abs(x).max() + 1e-6) * loud * np.exp(-np.arange(n, dtype=np.float32) / (n / 4)); mix[:, :n] += x[None]",
   "        x = x / (np.abs(x).max() + 1e-6) * loud * np.exp(-np.arange(n, dtype=np.float32) / (n / 4)); mix[:, :n] += x[None]; self._house(x)"),
], 'homelife.py')

# ---- liveview.py
L = os.path.join(ROOT, 'liveview.py')
patch(L, [
  ("        self.mind, self.thought, self.listener = [], [], None ",
   "        self.house, self.home = [], None                                   # (2026-12-13) the house from outside: things + family + its own voice at one level\n        self.mind, self.thought, self.listener = [], [], None "),
  ("self.snd = None; self.mind, self.thought = [], []",
   "self.snd = None; self.mind, self.thought = [], []; self.house = []"),
  ("        except Exception: self.ears.append(np.zeros(4000, np.float32)); self.voice.append(np.zeros(4000, np.float32))\n",
   "        except Exception: self.ears.append(np.zeros(4000, np.float32)); self.voice.append(np.zeros(4000, np.float32))\n"
   "        try:                                                                # (2026-12-13) the house from outside: the home's flat mix + its own voice, 16 -> 8 kHz\n"
   "            hx = getattr(self.home, 'house', None)\n"
   "            hx = np.zeros(4000, np.float32) if hx is None else np.asarray(hx, np.float32)[:len(hx) // 2 * 2].reshape(-1, 2).mean(1)\n"
   "            hx = np.pad(hx, (0, max(0, 4000 - len(hx))))[:4000] + self.voice[-1] * 12000\n"
   "            self.house.append(hx)\n"
   "        except Exception: self.house.append(np.zeros(4000, np.float32))\n"),
  ("            if any(np.abs(v).max() > 0 for v in self.voice):",
   "            if self.house and any(np.abs(v).max() > 0 for v in self.house): _wav(os.path.join(self.dir, base + '-house.wav'), np.concatenate(self.house), peak=max(20000.0, float(np.abs(np.concatenate(self.house)).max()))); out['house'] = f'data/live/{self.key}/{base}-house.wav'   # (2026-12-13)\n"
   "            if any(np.abs(v).max() > 0 for v in self.voice):"),
], 'liveview.py')

# ---- run_life.py: the live view gets the home
R = os.path.join(ROOT, 'run_life.py')
patch(R, [
  ("(setattr(lv, 'listener', tk.listener) if lv is not None else None)",
   "(setattr(lv, 'listener', tk.listener) if lv is not None else None); (setattr(lv, 'home', home) if lv is not None else None)"),
], 'run_life.py')

# ---- viewer
V = os.path.join(EV, 'viewer', 'index.html')
patch(V, [
  ('<option value="ears">Sound: what its ears hear</option>',
   '<option value="ears">Sound: what its ears hear</option><option value="house">Sound: the HOUSE from outside (everything as it really sounds: things, the family, its voice)</option>'),
  ("  if (S.sound === 'ears') { buf = await buffer(S.ep.audio); start = i * MOMENT; }\n",
   "  if (S.sound === 'ears') { buf = await buffer(S.ep.audio); start = i * MOMENT; }\n  else if (S.sound === 'house') { if (!S.ep.house) return; buf = await buffer(S.ep.house); start = i * MOMENT; }   // (2026-12-13) the house from outside\n"),
  ("k === 'ears' ? !!ep.audio : k === 'voice'", "k === 'ears' ? !!ep.audio : k === 'house' ? !!ep.house : k === 'voice'"),
  ("audio: ep.audio, voice: ep.voice, mind: ep.mind,", "audio: ep.audio, house: ep.house, voice: ep.voice, mind: ep.mind,"),
  ("its inner sound and its thinking are kept from the 7B code on (the next life, or 7A continued in it).'",
   "its inner sound, its thinking and the house from outside are kept from the 7B code on (life 7B-cont from its next start).'"),
], 'index.html')
print('done')
