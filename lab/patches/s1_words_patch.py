"""life 12 S1: the vocabulary grows by school/words12.py (run from living-net12). Ids after the old ones (homelife WID, run_life.world_words);
the family's ear and the mouth's bank get the recordings from /app/local/data/speech/words-12.npz (lab/build_words12.py)."""
import ast
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path)

patch('school/homelife.py', [
("""from school.speech9 import NEW_WORDS as _S9; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _S9 if w not in WID])})""",
"""from school.speech9 import NEW_WORDS as _S9; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _S9 if w not in WID])})
from school.words12 import words12 as _W12; WID.update({w: len(WID) + i for i, w in enumerate(_W12(list(WID)))})   # (life 12 S1) the first two years' words, after all the others"""),
("""                if os.path.exists(sp4): z = np.load(sp4); self.spoken.update({w: z[f'{w}_{real}'] for w in self.family_vocab if f'{w}_{real}' in z.files and w not in self.spoken})""",
"""                if os.path.exists(sp4): z = np.load(sp4); self.spoken.update({w: z[f'{w}_{real}'] for w in self.family_vocab if f'{w}_{real}' in z.files and w not in self.spoken})
                from school.words12 import words12, W12_PATH                   # (life 12 S1) the first two years' words: voices from /app/local (lab/build_words12.py)
                self.words12 = words12(self.family_vocab + list(self.w.WORDS)); self.family_vocab += self.words12
                if os.path.exists(W12_PATH): z = np.load(W12_PATH); self.spoken.update({w: z[f'{w}_{real}'] for w in self.words12 if f'{w}_{real}' in z.files and w not in self.spoken})"""),
])
patch('school/run_life.py', [
("""            from school.speech9 import NEW_WORDS as S9; base += [w for w in S9 if w not in base]   # (life 9 step 3)""",
"""            from school.speech9 import NEW_WORDS as S9; base += [w for w in S9 if w not in base]   # (life 9 step 3)
            from school.words12 import words12; base += words12(base)                              # (life 12 S1) the first two years' words"""),
])
patch('school/words12.py', [
("""WORDS12_RAW = [""", """W12_PATH = '/app/local/data/speech/words-12.npz'\n\nWORDS12_RAW = ["""),
])
print('S1 OK')
