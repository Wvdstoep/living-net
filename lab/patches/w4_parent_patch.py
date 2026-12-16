"""life 12 W4: the speaking parent into the home and the run (run from living-net12)"""
import ast
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path)

patch('school/homelife.py', [
("""            ch, ws, farv = self.sp9.tick(); self.chunk_now = ch; voices = list(voices) + farv""",
"""            if getattr(self, 'p12', None) is not None: self.p12.tick()    # (life 12 W4) the speaking parent: names, explains, asks, answers, reads
            ch, ws, farv = self.sp9.tick(); self.chunk_now = ch; voices = list(voices) + farv"""),
])
patch('school/run_life.py', [
("""    ap.add_argument('--seed', type=int, default=1);""",
"""    ap.add_argument('--parent', default='off', choices=['off', 'template', 'llm'], help='(life 12 W4) the speaking parent: sentences from the scene (template) or from a language model outside the self (llm; key at /app/local/secrets/anthropic.key)')
    ap.add_argument('--seed', type=int, default=1);"""),
("""    home = life_class(a.world)(a.seed + net.age_days, a.profile, real='train' if a.real else None, ir_width=a.ir_width, practice=a.practice, talk=net.talk, lessons=a.lessons, family=a.family)""",
"""    home = life_class(a.world)(a.seed + net.age_days, a.profile, real='train' if a.real else None, ir_width=a.ir_width, practice=a.practice, talk=net.talk, lessons=a.lessons, family=a.family)
    if a.parent != 'off' and getattr(home, 'sp9', None) is not None:          # (life 12 W4) the speaking parent
        from school.parent12 import Parent12; home.p12 = Parent12(home, mode=a.parent, seed=a.seed + net.age_days); print(f'PARENT: {home.p12.mode} ({home.p12.st["lastErr"] or "ok"}), {len(home.p12.vocab)} words', flush=True)"""),
("""**({'played': dict(home.played)} if """,
"""**({'parent12': home.p12.day_stats()} if getattr(home, 'p12', None) is not None else {}), **({'played': dict(home.played)} if """),
])
patch('school/talk.py', [
("""        exe = {'cmd': [round(cmd[0], 2), round(cmd[1], 1), bool(cmd[2])], 'said': bool(said), 'word': word,""",
"""        self.home.last_guess = guess if (said and word is None and guess is not None) else None   # (life 12 W4) the parent answers the word its sound came closest to
        exe = {'cmd': [round(cmd[0], 2), round(cmd[1], 1), bool(cmd[2])], 'said': bool(said), 'word': word,"""),
])
print('W4 OK')
