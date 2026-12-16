#!/usr/bin/env python3
"""(scene words, 2026-12-12) three additions the owner asked for after watching life 5:
  1. its own word per moment in the viewer frames (the word its sound came closest to), shown as '🗣 ~word' when not understood
  2. a scene-word score: at quiet moments, does it expect the word the family then says? per day (day table) and as a battery test (sceneWordNet vs shuffled)
  3. the viewer header says 'expects to hear', not 'says'
living-net6 code + both live_logs copies + viewer/index.html. Refuses to run twice."""
import sys
W = '/app/workspace/'
def patch(path, pairs):
    s = open(W + path).read()
    for old, new, cnt in pairs:
        n = s.count(old)
        if n != cnt: sys.exit(f'{path}: expected {cnt} of {old[:80]!r}, found {n}')
        s = s.replace(old, new)
    open(W + path, 'w').write(s); print('patched', path, len(pairs))
if 'scene words' in open(W + 'living-net6/school/run_life.py').read(): sys.exit('already patched')

patch('living-net6/school/liveview.py', [
 ("f['said'] = talk['said']; f['understood'] = talk['word'];", "f['said'] = talk['said']; f['understood'] = talk['word']; f['own'] = talk.get('own');", 1)])

SW = '''
def scene_word_score(rows):
    """(scene words, 2026-12-12) rows of (the word it expects to hear, the words heard now), moment by moment. On quiet moments (nothing heard now
    or the moment before) that the family speaks within 3 moments: how often the expected word is among what is then said; the same expectation
    on a shuffled moment is the yardstick. What the owner saw in the viewer ('light' before the light, 'on' after), as a number."""
    import random
    rnd = random.Random(1); hit = tot = sh = 0; n = len(rows)
    def nxt(i): return set().union(*[set(r[1]) for r in rows[i + 1:i + 4]]) if i + 1 < n else set()
    for i in range(n):
        top, now = rows[i]
        if top is None or now or (i and rows[i - 1][1]): continue
        after = nxt(i)
        if not after: continue
        tot += 1; hit += top in after; j = rnd.randrange(n); sh += top in nxt(j)
    return {'n': tot, 'hit': round(hit / tot, 3) if tot else None, 'shuffled': round(sh / tot, 3) if tot else None}

def scene_word_tests(net, gemini, profile, seed=900):
    """(scene words) a test day with the talking family in a home it never lived in: at quiet moments, does it expect the word the family then says?"""
    from school.talk import Talk
    from school.homelife import ALL_WORDS
    L = HomeLife(seed + 6, profile, real='test', ir_width=IRW, talk=True, family=True); L.sub_p = 0.25; net.new_day(); tk = Talk(net, L, gemini, listener('train'), explore=0.0, seed=13)
    rows = []
    for m in L.live_day():
        r = tk.moment(m); h = getattr(r['tick'], 'hear', None); rows.append((ALL_WORDS[int(h.argmax())] if h is not None else None, [w for w, _ in m['words']]))
    s = scene_word_score(rows); return {'sceneWordNet': s['hit'], 'sceneWordShuffled': s['shuffled'], 'sceneWordN': s['n']}

'''
patch('living-net6/school/run_life.py', [
 ("\ndef talk_tests(net, gemini, profile, seed):\n", SW + "def talk_tests(net, gemini, profile, seed):\n", 1),
 ("ts = {'said': 0, 'understood': 0, 'answered': 0, 'free': 0, 'words': {}, 'own': {}}\n",
  "ts = {'said': 0, 'understood': 0, 'answered': 0, 'free': 0, 'words': {}, 'own': {}}; sw_rows = []; from school.homelife import ALL_WORDS\n", 1),
 ("                if r['said'] and r.get('own'): ts['own'][r['own']] = ts['own'].get(r['own'], 0) + 1          # (2026-12-12) its own words of the day, understood or not\n",
  "                if r['said'] and r.get('own'): ts['own'][r['own']] = ts['own'].get(r['own'], 0) + 1          # (2026-12-12) its own words of the day, understood or not\n"
  "                hw = getattr(r['tick'], 'hear', None); sw_rows.append((ALL_WORDS[int(hw.argmax())] if hw is not None and int(hw.argmax()) < len(ALL_WORDS) else None, [w for w, _ in m['words']]))   # (scene words)\n"
  "            ts['sceneWord'] = scene_word_score(sw_rows)                                           # (scene words) did it expect the family's word before it came?\n", 1),
 ("                if a.family: r.update(family_tests(net, a.world))\n",
  "                if a.family: r.update(family_tests(net, a.world)); r.update(scene_word_tests(net, gemini, a.profile))   # (scene words)\n", 1),
])
for p in ('living-net6/school/live_logs.py', 'living-net/school/live_logs.py'):
    patch(p, [("'own': (x.get('talk') or {}).get('own'),", "'own': (x.get('talk') or {}).get('own'), 'sceneWord': (x.get('talk') or {}).get('sceneWord'),", 1)])

patch('living-net-eval/viewer/index.html', [
 ("· says “${f.words[0][0]}”", "· expects to hear “${f.words[0][0]}”", 1),
 ("if (f.said) setBubble(f.understood ? `🗣 “${f.understood}”` : '🗣 ~~~', !!f.understood);", "if (f.said) setBubble(f.understood ? `🗣 “${f.understood}”` : (f.own ? `🗣 ~${f.own}` : '🗣 ~~~'), !!f.understood);", 1),
 ("<th>understood (words)</th><th>night</th>", "<th>understood (words)</th><th>expects the family's word (quiet moments: hit / shuffled / n)</th><th>night</th>", 1),
 ("<td>${f(x.understood)} ${words(x.words)}</td><td>${x.night ?", "<td>${f(x.understood)} ${words(x.words)}</td><td>${x.sceneWord && x.sceneWord.n ? `<b>${(x.sceneWord.hit * 100).toFixed(0)}%</b> / ${(x.sceneWord.shuffled * 100).toFixed(0)}% / ${x.sceneWord.n}` : '–'}</td><td>${x.night ?", 1),
 ("'<tr><td colspan=\"12\">no day finished yet</td></tr>'", "'<tr><td colspan=\"13\">no day finished yet</td></tr>'", 1),
 ("  ['understood', 'Of what it said, how much the person understood as a word', null],", "  ['sceneWordNet', 'Quiet moment: it expects the word the family then says (test day)', 'sceneWordShuffled'], ['understood', 'Of what it said, how much the person understood as a word', null],", 1),
 ("<b>Bubble</b>: the word it expects to hear (its", "<b>Bubble</b> (grey): the word it expects to hear next, not its mouth; 🗣 “word” = it spoke and was understood, 🗣 ~word = it spoke, its sound came closest to that word (not accepted) (its", 1),
])
print('done')
