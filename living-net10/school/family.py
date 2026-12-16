"""
family.py (2026-12-12) - the talking family: people at home talk to it in short sentences about what is happening, the way
parents talk to a baby ("look, the kettle! the kettle is hot"). The sound is a real-sounding voice (Piper TTS, model libritts_r:
904 voices trained on 904 real readers, CC BY 4.0); voices 0-799 talk in its life, 800-903 only in tests (voices it never heard).
Words that real people recorded for Speech Commands keep those real recordings when said alone.
Subtitles: the words of a sentence also come as word labels (what the net was given so far) - but only part of the time, and
less as it grows older (sub_p): it must come to understand the sound itself, as it will have to when the user talks to it.
"""
import os, sys, re, numpy as np

EV = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval'))
MODEL = os.path.join(EV, 'datasets', 'voices', 'en_US-libritts_r-medium.onnx')
TRAIN_VOICES, TEST_VOICES = range(0, 800), range(800, 904)

# new words (after the baby's 26 and the toddler's 33: every world keeps the numbers it had)
FAMILY_NEW = ['mummy', 'daddy', 'baby', 'hello', 'bye', 'please', 'thanks', 'good', 'morning', 'night', 'look', 'come', 'sit', 'eat',
              'drink', 'wash', 'open', 'want', 'watch', 'walk', 'wake', 'put', 'there', 'in', 'out', 'water', 'milk', 'food', 'hands',
              'door', 'hot', 'cold', 'wet', 'soft', 'big', 'little', 'loud', 'now']

# what the people say, by what is happening ({thing}: the thing it is at; {room}: the room)
SAY = {
 'kettle': ['look, the kettle!', 'the kettle is hot.', 'mummy makes tea.', 'do you want tea?', 'hot! the kettle is hot.', 'tea for mummy.', 'the kettle is loud.', 'more tea?', 'tea, please.', 'thanks!'],
 'fridge': ['open the fridge.', 'the fridge is cold.', 'milk is in the fridge.', 'time for dinner.', 'do you want food?', 'cold milk.', 'look, milk!', 'more milk?', 'eat your dinner, please.', 'thanks, daddy.', 'eat, eat.'],
 'tv':     ['look at the tv.', 'the tv is loud.', 'daddy wants to watch tv.', 'watch the tv.', 'the tv is on.', 'look, the tv!'],
 'sofa':   ['sit on the sofa.', 'the sofa is soft.', 'come, sit here.', 'sit with mummy.', 'a big soft sofa.', 'look, the sofa.'],
 'phone':  ['the phone!', 'hello? it is the phone.', 'say hello.', 'bye bye, daddy.', 'look, the phone.', 'hello, hello!'],
 'bed':    ['time to sleep.', 'good night, baby.', 'into bed now.', 'the bed is soft.', 'sleep now.', 'night night.'],
 'tap':    ['the tap. water!', 'wash your hands.', 'water is wet.', 'drink some water.', 'look, water.', 'wash, wash, wash.'],
 'dog':    ['look, a dog!', 'good dog.', 'the dog wants to play.', 'hello dog.', 'the dog is little.'],
 'walk':   ['come with me.', 'we walk to the {room}.', 'here we go.', 'come on, baby.', 'look, the door.', 'out we go.'],
 'up':     ['up you go!', 'up, up, up.', 'mummy has you.'],
 'down':   ['down you go.', 'i put you down.', 'there you go.'],
 'dark':   ['it is dark.', 'dark in here.', 'the light is off.'],
 'lit':    ['the light is on.', 'light! now we can look.'],
 'morning': ['good morning, baby!', 'wake up!', 'morning! hello!'],
 'room':   ['this is the {room}.', 'we are in the {room}.', 'look, the {room}.'],
 'praise': ['good!', 'yes, good!', 'good baby!'],
 'thing':  ['look, the {thing}.', 'the {thing}!', 'see the {thing}?', 'where is the {thing}? there.', 'that is the {thing}.', 'a {thing}.', 'look at the {thing}.'],   # (life 8) naming what it looks at
}

class FamilyVoices:
    """speaks a sentence in one voice: the sound (16 kHz, int16) cut into the moments it lasts, with the words heard in each moment"""
    def __init__(self, seed=0, threads=2, align=False):
        sys.path.insert(0, os.path.join(EV, 'pylib-tts'))
        import onnxruntime as ort
        from piper import PiperVoice, SynthesisConfig
        self.SynthesisConfig = SynthesisConfig; self.align = bool(align)
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
        self.v = PiperVoice.load(MODEL, include_alignments=self.align)     # (life 9 step 3) with alignments: the model is patched in memory to give per-phoneme durations
        if not self.align:
            try: self.v.session = ort.InferenceSession(MODEL, sess_options=so, providers=['CPUExecutionProvider'])
            except Exception: pass
        self.rng = np.random.default_rng(seed); self.cache = {}

    SEP = (' ', ',', '.', '!', '?', ';', ':', '^', '$', '_', '"')
    def wave_words(self, text, voice, speed=1.0):
        """(life 9 step 3) the sentence as sound (16 kHz int16) and where each word is in it: [(word, start s, end s)] from Piper's
        phoneme alignments (a word = the phonemes between separators); by letter count when the model gives no alignment"""
        k = ('ww', text, voice, round(speed, 2))
        if k in self.cache: return self.cache[k]
        toks = [t for t in re.findall(r"[a-z']+", text.lower())]
        cfg = self.SynthesisConfig(speaker_id=int(voice), length_scale=float(speed))
        chunks = list(self.v.synthesize(text, syn_config=cfg, include_alignments=self.align))
        a = np.concatenate([c.audio_float_array for c in chunks]).astype(np.float32); sr = chunks[0].sample_rate
        spans = []; at = 0; run = None
        for c in chunks:
            if c.phoneme_alignments is None: spans = None; break
            for al in c.phoneme_alignments:
                n = int(al.num_samples)
                if al.phoneme in self.SEP:
                    if run is not None: spans.append(run); run = None
                else: run = [at, at + n] if run is None else [run[0], at + n]
                at += n
        if run is not None and spans is not None: spans.append(run)
        n16 = int(round(len(a) * 16000 / sr)); w = np.interp(np.linspace(0, len(a) - 1, n16), np.arange(len(a)), a)
        w = (w / max(1e-6, np.abs(w).max()) * 0.6 * 32767).astype(np.int16)
        if spans is None or len(spans) != len(toks):                           # no alignment: by letters, as before
            tot = sum(len(t) + 1 for t in toks); at = 0.0; times = []
            for t in toks: times.append((t, at / tot * len(w) / 16000, (at + len(t) + 1) / tot * len(w) / 16000)); at += len(t) + 1
        else: times = [(t, s0 / sr, s1 / sr) for t, (s0, s1) in zip(toks, spans)]
        if len(self.cache) > 400: self.cache.pop(next(iter(self.cache)))
        self.cache[k] = (w, times); return w, times

    def wave(self, text, voice, speed=1.0):
        """the sentence as sound: 16 kHz int16, peak about 0.6 of full scale"""
        k = (text, voice, round(speed, 2))
        if k in self.cache: return self.cache[k]
        cfg = self.SynthesisConfig(speaker_id=int(voice), length_scale=float(speed))
        a = np.concatenate([c.audio_float_array for c in self.v.synthesize(text, syn_config=cfg)]).astype(np.float32)
        n = int(round(len(a) * 16000 / 22050)); a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)   # 22.05 -> 16 kHz
        a = (a / max(1e-6, np.abs(a).max()) * 0.6 * 32767).astype(np.int16)
        if len(self.cache) > 400: self.cache.pop(next(iter(self.cache)))
        self.cache[k] = a; return a

    def say(self, text, voice, vocab, sec=0.5, speed=None):
        """-> [(sound of one moment, [vocabulary words heard in it]), ...]. Word times: by their length in letters (about right)"""
        speed = speed or float(self.rng.uniform(1.0, 1.3))           # people talk slowly to a baby
        a = self.wave(text, voice, speed); n = int(sec * 16000); k = max(1, -(-len(a) // n))
        toks = re.findall(r"[a-z]+|[.,!?]", text.lower()); w8 = [len(t) + 1 if t.isalpha() else 4 for t in toks]; tot = sum(w8)
        out = [[np.pad(a[i * n:(i + 1) * n], (0, max(0, (i + 1) * n - len(a)))), []] for i in range(k)]
        at = 0.0
        for t, w in zip(toks, w8):
            mid = (at + w / 2) / tot; at += w
            if t.isalpha() and t in vocab: out[min(k - 1, int(mid * k))][1].append(t)
        return [(c, ws) for c, ws in out]

def sentence(rng, kind, room=None, thing=None):
    s = str(rng.choice(SAY[kind])); return s.replace('{room}', room or 'kitchen').replace('{thing}', thing or 'ball')
