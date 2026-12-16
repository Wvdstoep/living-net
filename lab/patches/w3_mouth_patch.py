"""life 12 W3: a mouth that can say a CHOSEN word (lab/patches/w3_mouth_patch.py, 16 Dec)

Mouth2 gets a word embedding (V words + 1 for 'free'): forward(h, word) makes the picture of that word from its state. At night the
self hears real recordings of every word it may hear (net.say_bank: word id -> clips) and learns to make each one when the word is asked
(_word_loss). The organ (W2) chooses when to speak and which word; talk.py then speaks that word through the mouth (why 'organ').
Run from living-net12: python3 ../living-net-eval/lab/patches/w3_mouth_patch.py
"""
import ast, sys

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path)

# ---- mouth.py: the word embedding
patch('livingnet/mouth.py', [
("""    def __init__(self, H=256):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(H, 512), nn.GELU(), nn.Linear(512, 512), nn.GELU(), nn.Linear(512, F2 * T2)); self.voc = Vocoder()
    def forward(self, h): return F.softplus(self.net(h)).view(-1, F2, T2)
    def loss(self, h, pictures, w=None, hear=0.5):
        \"\"\"make the target picture; and hear itself: the decoded sound's picture must match too (sounds it can really make)\"\"\"
        P = self(h); per = ((P - pictures) ** 2).mean((1, 2))""",
"""    def __init__(self, H=256, V=0):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(H, 512), nn.GELU(), nn.Linear(512, 512), nn.GELU(), nn.Linear(512, F2 * T2)); self.voc = Vocoder()
        self.V = int(V); self.wemb = nn.Embedding(V + 1, H) if V > 0 else None      # (life 12 W3) a word it chooses to say (V = none: its free sound)
        if self.wemb is not None:
            with torch.no_grad(): self.wemb.weight[V].zero_()
    def _in(self, h, word=None):
        if word is None or self.wemb is None: return h
        w = torch.as_tensor(word, dtype=torch.long).view(-1); return h + self.wemb(w.expand(len(h)) if w.numel() == 1 else w)
    def forward(self, h, word=None): return F.softplus(self.net(self._in(h, word))).view(-1, F2, T2)
    def loss(self, h, pictures, w=None, hear=0.5, word=None):
        \"\"\"make the target picture; and hear itself: the decoded sound's picture must match too (sounds it can really make)\"\"\"
        P = self(h, word); per = ((P - pictures) ** 2).mean((1, 2))"""),
("""    def waveform(self, h, n=4000):
        return self.voc.wave(self(h[None])[0], polish=100).clamp(-1, 1).numpy()""",
"""    def waveform(self, h, n=4000, word=None):
        return self.voc.wave(self(h[None], word)[0], polish=100).clamp(-1, 1).numpy()"""),
])

# ---- net5.py: the mouth knows the words; the night lesson on every word with recordings
patch('livingnet/net5.py', [
("from .mouth import Mouth, Mouth2; self.mouth = Mouth2(H) if mouth == 2 else Mouth(H)",
 "from .mouth import Mouth, Mouth2; self.mouth = Mouth2(H, V=V) if mouth == 2 else Mouth(H)   # (life 12 W3) voice 2 can say a chosen word"),
("""            if self.echo_bank and self.mouth is not None: loss = loss + self.mouth_w * self._echo_loss(8)   # hearing many people say its first words, saying them back
            if self.echo_bank and self.ears is not None and self.hear_w > 0: loss = loss + self.hear_w * self._hear_loss(8)   # (7B) and naming them from the sound alone
            if self.word_bank and self.ears is not None and self.bank_w > 0: loss = loss + self.bank_w * self._bank_loss(8)   # (life 8) and every word anyone ever said to it, from the sound alone
            loss.backward()""",
"""            if self.echo_bank and self.mouth is not None: loss = loss + self.mouth_w * self._echo_loss(8)   # hearing many people say its first words, saying them back
            if self.echo_bank and self.ears is not None and self.hear_w > 0: loss = loss + self.hear_w * self._hear_loss(8)   # (7B) and naming them from the sound alone
            if self.word_bank and self.ears is not None and self.bank_w > 0: loss = loss + self.bank_w * self._bank_loss(8)   # (life 8) and every word anyone ever said to it, from the sound alone
            if getattr(self, 'say_bank', None) and self.mouth is not None and getattr(self.mouth, 'wemb', None) is not None: loss = loss + self.mouth_w * self._word_loss(8)   # (life 12 W3) saying a chosen word
            loss.backward()"""),
("""    def _echo_loss(self, n, delays=(0, 0, 1, 2, 4)):""",
"""    def _word_loss(self, n):
        \"\"\"(life 12 W3) a word is asked of its mouth (the word embedding) from a state of its own day (or rest): its mouth must make a real
        recording of that word (one of many speakers). say_bank: word id -> clips (every word of its world that has recordings).\"\"\"
        from .mouth import picture_any
        ids = list(self.say_bank); d = self.diary; N = len(d['day']) if d and 'day' in d else 0; recs, tg, wids = [], [], []
        for _ in range(n):
            wid = ids[self.rng.randrange(len(ids))]; clips = self.say_bank[wid]; c = np.asarray(clips[self.rng.randrange(len(clips))], np.float32)
            L = getattr(self, 'echo_len', 8000); j = max(range(0, max(1, len(c) - L + 1), 800), key=lambda a: np.abs(c[a:a + L]).mean()); x = np.pad(c[j:j + L], (0, max(0, L - len(c[j:j + L]))))
            tg.append(picture_any(self.mouth, sound=np.stack([x, x]).astype(np.int16)).float()); wids.append(wid)
            i = self.rng.randrange(N) if N > 0 and self.rng.random() < 0.7 else None   # from a moment of its own life, or from rest
            recs.append(self._rec(i) if i is not None else {'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': None, 'hold': (0, 0)})
        with torch.no_grad(): h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]   # the state only sets the scene: the word must carry the sound
        return self.mouth.loss(h, torch.stack(tg), torch.ones(n), word=torch.tensor(wids))

    def _echo_loss(self, n, delays=(0, 0, 1, 2, 4)):"""),
])

# ---- run_life.py: the bank of every word with recordings
patch('school/run_life.py', [
("""            net.echo_bank = {WID[w]: home.spoken[w] for w in home.ECHO_WORDS if w in home.spoken}; net.echo_len = int(home.sec * 16000)""",
"""            net.echo_bank = {WID[w]: home.spoken[w] for w in home.ECHO_WORDS if w in home.spoken}; net.echo_len = int(home.sec * 16000)
        if net.mouth is not None and getattr(net.mouth, 'wemb', None) is not None and not getattr(net, 'say_bank', None):   # (life 12 W3) every word it may say: recordings of many speakers
            ww = world_words(a.world, a.family); net.say_bank = {i: home.spoken[w] for i, w in enumerate(ww) if w in home.spoken and i < net.mouth.V}
            print(f'SAY BANK: {len(net.say_bank)} of {len(ww)} words have recordings for its mouth (life 12 W3)', flush=True)"""),
])

# ---- talk.py: the organ decides to speak a word; the mouth says it
patch('school/talk.py', [
("""        echo = getattr(self.home, 'echo_target', None)
        if echo is not None and not napping: said = True; why = 'echo'      # the echo game: the person waits for its try (audit 13 Dec: not while it sleeps)
        if said and net.mouth is not None:
            wav = net.mouth.waveform(net.h_last)""",
"""        echo = getattr(self.home, 'echo_target', None)
        if echo is not None and not napping: said = True; why = 'echo'      # the echo game: the person waits for its try (audit 13 Dec: not while it sleeps)
        organ = None; organ_word = None                                      # (life 12 W3) its language organ chooses when to speak and which word
        if getattr(net, 'organ', None) is not None and not napping and getattr(net.mouth, 'wemb', None) is not None:
            from livingnet.language12 import propose
            try: organ = propose(net)
            except Exception as e: organ = {'error': str(e)[:80]}
            self.organ_cool = max(0, getattr(self, 'organ_cool', 0) - 1)
            if organ and 'word' in organ and echo is None and not cry and self.organ_cool == 0 and organ['pSay'] >= self.ORGAN_SAY and organ['pWord'] >= self.ORGAN_WORD:
                said = True; why = 'organ'; organ_word = int(organ['word']); self.organ_cool = self.ORGAN_COOL; organ['spoke'] = True
        if said and net.mouth is not None:
            wav = net.mouth.waveform(net.h_last, word=organ_word)"""),
("""        if getattr(net, 'organ', None) is not None and not napping:                      # (life 12 W2) what its organ would say now (recorded; it speaks from W3)
            from livingnet.language12 import propose
            try: dec['organ'] = propose(net)
            except Exception as e: dec['organ'] = {'error': str(e)[:80]}""",
"""        if organ is not None: dec['organ'] = organ                                     # (life 12 W2/W3) what its organ said now, and whether it spoke it"""),
("""def own_vec(cmd, said, hand=(1.0, 0.0, False)):""",
"""ORGAN_SAY, ORGAN_WORD, ORGAN_COOL = 0.6, 0.08, 4                          # (life 12 W3) the organ speaks when it is sure it should and has a word; then it waits 4 moments

def own_vec(cmd, said, hand=(1.0, 0.0, False)):"""),
])
s = open('school/talk.py').read()
if 'self.ORGAN_SAY' in s and 'ORGAN_SAY = ORGAN_SAY' not in s:
    # the class reads the module constants
    i = s.index('class '); j = s.index('\n', s.index(':', i)) + 1
    s = s[:j] + '    ORGAN_SAY, ORGAN_WORD, ORGAN_COOL = ORGAN_SAY, ORGAN_WORD, ORGAN_COOL\n' + s[j:]
    ast.parse(s); open('school/talk.py', 'w').write(s); print('talk.py class constants')
print('W3 OK')
