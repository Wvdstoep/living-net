"""life 12 S2: the open vocabulary (school/vocab12.py) wired into the home, the speech scheduler, the run and the self; the fixed
287-word list (S1) taken out. Run from living-net12: python3 ../living-net-eval/lab/patches/s2_openvocab_patch.py"""
import ast, os
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path)

patch('school/homelife.py', [
("""from school.words12 import words12 as _W12; WID.update({w: len(WID) + i for i, w in enumerate(_W12(list(WID)))})   # (life 12 S1) the first two years' words, after all the others""", """from school.vocab12 import GrowingWID; WID = GrowingWID(WID); OPEN_VOCAB = False   # (life 12 S2) the table grows by every new word a parent says (run_life --open_vocab opens it)"""),
("""ALL_WORDS = [w for w, _ in sorted(WID.items(), key=lambda kv: kv[1])]""", """ALL_WORDS = WID.words   # (life 12 S2) the same growing list"""),
("""                from school.words12 import words12, W12_PATH                   # (life 12 S1) the first two years' words: voices from /app/local (lab/build_words12.py)
                self.words12 = words12(self.family_vocab + list(self.w.WORDS)); self.family_vocab += self.words12
                if os.path.exists(W12_PATH): z = np.load(W12_PATH); self.spoken.update({w: z[f'{w}_{real}'] for w in self.words12 if f'{w}_{real}' in z.files and w not in self.spoken})
""", """"""),
("""                if getattr(self.w, 'speech9', False): from school.speech9 import Speech9; self.sp9 = Speech9(self, seed)""",
"""                self.open_vocab = OPEN_VOCAB; self.clips = None                  # (life 12 S2) every word said is labelled; its clip goes to the bank the run gives (home.clips)
                if getattr(self.w, 'speech9', False): from school.speech9 import Speech9; self.sp9 = Speech9(self, seed)"""),
])
patch('school/speech9.py', [
("""        self.vocab = set(getattr(home, 'family_vocab', ())) | set(home.w.WORDS) | set(NEW_WORDS)""",
"""        self.vocab = None if getattr(home, 'open_vocab', False) else set(getattr(home, 'family_vocab', ())) | set(home.w.WORDS) | set(NEW_WORDS)   # (life 12 S2) None: every word is a label"""),
("""            if t in self.vocab: labels[min(k - 1, int((a + b) / 2 * SR) // n)].append(t)""",
"""            if self.vocab is None or t in self.vocab: labels[min(k - 1, int((a + b) / 2 * SR) // n)].append(t)"""),
("""        else: w, times = self._sentence_wave(u['text'], u['who'], u['kind'])
        self.stream = self._chunks(w, times, u['who'], u['kind']);""",
"""        else: w, times = self._sentence_wave(u['text'], u['who'], u['kind'])
        if getattr(self.h, 'clips', None) is not None:                          # (life 12 S2) how each word sounded, as said: into the bank (the family's ear and the mouth learn from it)
            from school.vocab12 import cut_word
            for t, a, b in times: self.h.clips.add(t, cut_word(w, a, b))
        self.stream = self._chunks(w, times, u['who'], u['kind']);"""),
])
patch('school/run_life.py', [
("""            from school.words12 import words12; base += words12(base)                              # (life 12 S1) the first two years' words
""", """"""),
("""    vs = [voice([WID[w]], who=who, loud=1.0 if who == 0 else 0.3) for w, who in m['words']]""",
"""    vs = [voice([i], who=who, loud=1.0 if who == 0 else 0.3) for w, who in m['words'] for i in [WID.id(w) if hasattr(WID, 'id') else WID[w]] if i is not None]   # (life 12 S2) a new word gets its id here, the first time"""),
("""        L = life_class(world)(0, 'phone', real=real, family=family); LISTENER[(real, world, family)] = Listener(L.spoken)""",
"""        import school.homelife as HL
        if getattr(HL, 'OPEN_VOCAB', False): from school.vocab12 import Listener12 as Listener   # (life 12 S2) the ear that grows with the parents' clips
        L = life_class(world)(0, 'phone', real=real, family=family); LISTENER[(real, world, family)] = Listener(L.spoken)"""),
("""    ap.add_argument('--parent', default='off',""",
"""    ap.add_argument('--open_vocab', action='store_true', help='(life 12 S2) no fixed word list: every word a parent says gets an id the first time, up to 4096 slots the self is born with; clips of the parents\\' words teach the family ear and its mouth')
    ap.add_argument('--parent', default='off',"""),
("""    os.makedirs(a.out, exist_ok=True); IRW = a.ir_width;""",
"""    if a.open_vocab: import school.homelife as HL; HL.OPEN_VOCAB = True; WID.open = True   # (life 12 S2) before any home or ear is built
    os.makedirs(a.out, exist_ok=True); IRW = a.ir_width;"""),
("""        net = LivingNet5.load_self(a.init_self, steps=a.steps, batch=16, seed=a.seed, lr=a.lr, V=len(world_words(a.world, a.family)),""",
"""        net = LivingNet5.load_self(a.init_self, steps=a.steps, batch=16, seed=a.seed, lr=a.lr, V=(WID.V_MAX if a.open_vocab else len(world_words(a.world, a.family))),"""),
("""        assert net.V == len(world_words(a.world, a.family)), f'self knows {net.V} words, the {a.world} home has {len(world_words(a.world, a.family))}'""",
"""        if a.open_vocab and getattr(net, 'words', None): WID.restore(net.words)   # (life 12 S2) the words it had heard, their ids
        assert net.V >= len(WID) and (a.open_vocab or net.V == len(world_words(a.world, a.family))), f'self knows {net.V} words, the {a.world} home has {len(world_words(a.world, a.family))}'"""),
("""        net = LivingNet5(len(world_words(a.world, a.family)), eyes=eye, ears=ear,""",
"""        net = LivingNet5(WID.V_MAX if a.open_vocab else len(world_words(a.world, a.family)), eyes=eye, ears=ear,"""),
("""    if a.sound_only: net.word_in = False; print('SOUND ONLY:""",
"""    if a.open_vocab:
        from school.vocab12 import Clips; net.clips = Clips.load(os.path.join(a.out, 'clips.npz')); net.words = WID.words
        print(f'OPEN VOCABULARY: {len(WID)} words known ({WID.added} heard in its life), {net.V} slots; clips {net.clips.stats()} (life 12 S2)', flush=True)
    if a.sound_only: net.word_in = False; print('SOUND ONLY:"""),
("""        from livingnet.language12 import organ_on; org = organ_on(net, {w: i for i, w in enumerate(world_words(a.world, a.family))});""",
"""        from livingnet.language12 import organ_on; org = organ_on(net, WID);"""),
("""    if a.parent != 'off' and getattr(home, 'sp9', None) is not None:          # (life 12 W4) the speaking parent""",
"""    if a.open_vocab: home.clips = net.clips                                   # (life 12 S2) the day's words go into the self's own bank
    if a.parent != 'off' and getattr(home, 'sp9', None) is not None:          # (life 12 W4) the speaking parent"""),
("""torch.save(net.word_bank, os.path.join(a.out, 'wordbank.pt')); st = net.sleep(); st['bankNew'] = nb""",
"""torch.save(net.word_bank, os.path.join(a.out, 'wordbank.pt')); (setattr(net, 'say_bank', net.clips.by_id(WID)) if a.open_vocab else None); st = net.sleep(); st['bankNew'] = nb
        if a.open_vocab:                                                                           # (life 12 S2) the clips to disk, the family's ear grows with them
            net.clips.save(os.path.join(a.out, 'clips.npz')); vs = {'words': len(WID), 'added': WID.added, **net.clips.stats(), 'ear': listener('train', a.world, a.family).extend(net.clips)}
            if isinstance(st.get('night'), dict): st['night']['vocab'] = vs
            print(f'VOCAB: {vs}', flush=True)"""),
])
patch('livingnet/net5.py', [
("""'organ': organ_state(self), 'V': self.V,""", """'organ': organ_state(self), 'V': self.V, 'words': list(getattr(self, 'words', None) or []),"""),
("""        from .language9 import lang_restore; lang_restore(net, s.get('lang')); net.lang_on = bool(s.get('lang_on', False))""",
"""        from .language9 import lang_restore; lang_restore(net, s.get('lang')); net.lang_on = bool(s.get('lang_on', False))
        net.words = s.get('words') or None                                   # (life 12 S2) the words it had heard, by id"""),
])
patch('livingnet/language12.py', [
("""    if wid is not None: net.organ_wid = dict(wid)""", """    if wid is not None: net.organ_wid = wid   # (S2) the growing table itself, not a copy"""),
("""'wid': getattr(net, 'organ_wid', None)}""", """'wid': (dict(net.organ_wid) if getattr(net, 'organ_wid', None) is not None else None)}"""),
])
patch('school/parent12.py', [
("""'speaks to a baby of this age (day ' + str(s['day']) + '): short, warm, concrete sentences about what is here NOW. Use mostly these '
                      'words (others are allowed when needed): ' + ', '.join(self.vocab) + '. Name what it looks at and holds,""",
"""'speaks to a baby of this age (day ' + str(s['day']) + '): short, warm, concrete sentences about what is here NOW, in natural parent '
                      'language: every word you say is heard and can be learned. The things and rooms of its home are called: ' + ', '.join(self.vocab) + '. Name what it looks at and holds,"""),
])
patch('tests/test_tests12.py', [("assert net.V == 404, net.V", "assert net.V == 117, net.V")])
for f in ('school/words12.py', '../living-net-eval/lab/build_words12.py', '../living-net-eval/lab/patches/s1_words_patch.py'):
    if os.path.exists(f): os.remove(f); print('removed', f)
print('S2 OK')
