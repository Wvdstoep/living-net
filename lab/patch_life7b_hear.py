"""patch_life7b_hear.py (7B, 2026-12-13): the nightly word-recognition replay.
Each day it hears a word a few times; each night it now also hears hundreds of people say its first words (the same real recordings the
mouth practises on) and must NAME the word from the sound alone (no word given beside the sound): _hear_loss on the word head, hear_w 0.3.
Idempotent; backup /app/local/checks/life7b/pre_hear/net5.py. Run: python3 lab/patch_life7b_hear.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_hear'; os.makedirs(BK, exist_ok=True)
p = os.path.join(NET, 'livingnet/net5.py'); s = open(p).read()
if '_hear_loss' in s: print('already patched'); raise SystemExit
shutil.copy2(p, os.path.join(BK, 'net5.py'))
edits = [
    ("        self.echo_bank = None                                                # (F, run_life --echo)",
     "        self.hear_w = 0.3                                                    # (7B) nightly word recognition on the real recordings of its first words (_hear_loss)\n"
     "        self.echo_bank = None                                                # (F, run_life --echo)"),
    ("            if self.echo_bank and self.mouth is not None: loss = loss + self.mouth_w * self._echo_loss(8)   # hearing many people say its first words, saying them back\n",
     "            if self.echo_bank and self.mouth is not None: loss = loss + self.mouth_w * self._echo_loss(8)   # hearing many people say its first words, saying them back\n"
     "            if self.echo_bank and self.ears is not None and self.hear_w > 0: loss = loss + self.hear_w * self._hear_loss(8)   # (7B) and naming them from the sound alone\n"),
    ("    def _praise_ahead(self, k=6):",
     "    def _hear_loss(self, n):\n"
     "        \"\"\"(7B) many people say one of its first words; from the SOUND alone (no word beside it) its word head must name the word\"\"\"\n"
     "        ids = list(self.echo_bank); recs, tg = [], []\n"
     "        for _ in range(n):\n"
     "            wid = ids[self.rng.randrange(len(ids))]; clips = self.echo_bank[wid]; c = np.asarray(clips[self.rng.randrange(len(clips))], np.float32)\n"
     "            L = getattr(self, 'echo_len', 8000); j = max(range(0, max(1, len(c) - L + 1), 800), key=lambda a: np.abs(c[a:a + L]).mean()); x = np.pad(c[j:j + L], (0, max(0, L - len(c[j:j + L]))))\n"
     "            st = np.clip(np.stack([x, x]) + 30 * np.random.default_rng(self.rng.randrange(1 << 30)).standard_normal((2, L)), -32768, 32767).astype(np.int16)\n"
     "            recs.append({'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st}); tg.append(int(wid))\n"
     "        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]\n"
     "        return F.cross_entropy(self.out_words(h), torch.tensor(tg))\n\n"
     "    def _praise_ahead(self, k=6):"),
]
for old, new in edits:
    assert s.count(old) == 1, (old[:80], s.count(old)); s = s.replace(old, new)
open(p, 'w').write(s); print('net5.py patched', len(edits), 'edits')
