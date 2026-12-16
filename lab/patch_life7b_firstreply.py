"""patch_life7b_firstreply.py (7B, 2026-12-13): the audio-classification experiment in the permanent battery.
A person says one of its first words ONCE; nothing is asked of it (no echo turn, no prompt kept). Does its FIRST sound in the next 6
moments carry that word? Scored by the strict family listener, the unseen-speaker listener and its own word head; the confusion
(prompt -> what the family heard) is kept. firstReplyRate: how often it said anything at all. Chance = 1 / words.
  school/tests7b.py: first_reply_tests; school/run_life.py: runs it in every battery after the hold tests; viewer: two METRICS lines.
Idempotent; backups in /app/local/checks/life7b/pre_firstreply/. Run: python3 lab/patch_life7b_firstreply.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_firstreply'; os.makedirs(BK, exist_ok=True)

def patch(rel, edits, mark):
    p = os.path.join(NET, rel); s = open(p).read()
    if mark in s: print(rel, 'already patched'); return
    shutil.copy2(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in edits:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print(rel, 'patched', len(edits), 'edits')

FN = '''

def first_reply_tests(net, gemini, profile, trials=4, seed=7300, words=None, wait=6):
    """(7B, the audio-classification experiment) a person says one of its first words ONCE; nothing is asked of it. Does its FIRST sound
    within `wait` moments carry the word? Scored by the strict family listener, the unseen-speaker listener and its own word head at the
    moment it speaks; the confusion prompt -> heard is kept ('-' = no sound at all). Chance = 1 / number of words."""
    from school.homelife import Home7, WID, WORDS
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    body0 = getattr(net, 'body', None); R = {}
    try:
        Lt = listener('train', 'baby7', True); Lu = listener('test', 'baby7', True)
        probe = Home7(seed, profile, real='test', ir_width=IRW, talk=True, family=True); words = [w for w in (words or probe.ECHO_WORDS) if w in probe.spoken and w in WID]
        if not words: return R
        s_, u_, h_, any_, conf = [], [], [], [], {w: {} for w in words}
        for w in words:
            for t in range(trials):
                sd = seed + 10 * t + words.index(w)
                L = Home7(sd, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
                L.hour = 12.0; L.lights = [True] * len(L.w.rooms); L.curtains = {}; L.driver = 'carrier'
                net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, Lt, explore=0.0, seed=sd); tk.voice_explore = 0.0
                m = L.moment((0.0, 0.0, 0.0, 0.0), [(w, 0)]); tk.moment(m)                     # the word, once; then nothing
                got = None
                for i in range(wait):
                    m = L.moment((0.0, 0.0, 0.0, 0.0), []); m['speech'] = None; r = tk.moment(m)
                    if r['said'] and r.get('wav') is not None: got = r; break
                any_.append(got is not None)
                if got is None: s_.append(False); u_.append(False); h_.append(False); conf[w]['-'] = conf[w].get('-', 0) + 1; continue
                heard = got['word']; s_.append(heard == w); conf[w][heard or '?'] = conf[w].get(heard or '?', 0) + 1
                u_.append(Lu.hear(got['wav'])[0] == w)
                hv = got['tick'].hear; h_.append(WORDS[int(hv.argmax())] == w if int(hv.argmax()) < len(WORDS) else False)
        R['firstReplyRate'] = round(float(np.mean(any_)), 3); R['firstReplyStrict'] = round(float(np.mean(s_)), 3); R['firstReplyUnseen'] = round(float(np.mean(u_)), 3)
        R['firstReplyHead'] = round(float(np.mean(h_)), 3); R['firstReplyConf'] = conf; R['firstReplyChance'] = round(1.0 / len(words), 3); R['firstReplyWait'] = wait
    finally:
        net.body = body0
    return R
'''
p = os.path.join(NET, 'school/tests7b.py'); s = open(p).read()
if 'first_reply_tests' not in s: shutil.copy2(p, os.path.join(BK, 'tests7b.py')); open(p, 'w').write(s.rstrip('\n') + '\n' + FN); print('tests7b.py: first_reply_tests added')
else: print('tests7b.py already patched')
patch('school/run_life.py', [
    ("r.update(hold_word_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7B) can it hold a word 0/1/2/4 moments?",
     "r.update(hold_word_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7B) can it hold a word 0/1/2/4 moments?\n"
     "                    from school.tests7b import first_reply_tests; r.update(first_reply_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7B) a word said once, nothing asked: does its first sound carry it?"),
], 'first_reply_tests')
V = '/app/workspace/living-net-eval/viewer/index.html'; s = open(V).read()
if 'firstReplyStrict' not in s:
    old = "['hold0Head', 'Life 7B: holds a word it just heard (its word head, no help given; dashed: chance)', 'holdChance'],"
    assert s.count(old) == 1
    s = s.replace(old, old + " ['firstReplyStrict', 'Life 7B: a word said once, nothing asked: its first sound within 6 moments IS that word, as the family hears it (dashed: chance)', 'firstReplyChance'], ['firstReplyRate', 'Life 7B: how often it answers at all within 6 moments of a word said once (dashed: its first sound carries the word, by its own word head)', 'firstReplyHead'],")
    open(V, 'w').write(s); print('viewer METRICS patched')
else: print('viewer already patched')
print('done')
