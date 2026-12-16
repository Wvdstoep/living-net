#!/usr/bin/env python3
"""(scene words 2, after the second audit note) stronger yardsticks and two more channels, living-net6 + viewer:
  1. scene_word_score: rows carry (expected word, heard now, dark, carried); yardsticks: matched shuffle among eligible moments only,
     the best single word, and the best word per (dark, carried) context (the family's routine, read off the simulator)
  2. per day: 'on' sounds in the dark vs lit, and with 'light' as the expected word (the link the audit found: 17/17)
  3. why it spoke, per frame: 'urge' (its learned probability), 'explore' (the random floor), 'think' (the planner added a word), 'echo' (the echo game asks)
"""
import sys
W = '/app/workspace/'
def patch(path, pairs):
    s = open(W + path).read()
    for old, new, cnt in pairs:
        n = s.count(old)
        if n != cnt: sys.exit(f'{path}: expected {cnt} of {old[:80]!r}, found {n}')
        s = s.replace(old, new)
    open(W + path, 'w').write(s); print('patched', path, len(pairs))
if 'scene words 2' in open(W + 'living-net6/school/run_life.py').read(): sys.exit('already patched')

NEW_SCORE = '''def scene_word_score(rows):
    """(scene words, 2026-12-12; scene words 2: stronger yardsticks) rows of (the word it expects to hear, the words heard now, dark, carried),
    moment by moment. On quiet moments (nothing heard now or the moment before) that the family speaks within 3 moments: how often the
    expected word is among what is then said. Yardsticks: the same expectations paired with another eligible moment's speech (shuffled),
    the best single word (const), and the best word per (dark, carried) context read off the simulator (routine: the family's habit).
    Only a score well above 'routine' means it knows more than the daily routine."""
    import random, collections
    rnd = random.Random(1); n = len(rows)
    def nxt(i): return set().union(*[set(r[1]) for r in rows[i + 1:i + 4]]) if i + 1 < n else set()
    E = [(r[0], nxt(i), (bool(r[2]) if len(r) > 2 else None, bool(r[3]) if len(r) > 3 else None)) for i, r in enumerate(rows) if r[0] is not None and not r[1] and not (i and rows[i - 1][1])]
    E = [e for e in E if e[1]]
    if not E: return {'n': 0, 'hit': None, 'shuffled': None, 'const': None, 'routine': None}
    hit = sum(t in a for t, a, _ in E) / len(E); sh = sum(t in E[rnd.randrange(len(E))][1] for t, _, _ in E) / len(E)
    words = collections.Counter(w for _, a, _ in E for w in a); const = max(sum(w in a for _, a, _ in E) for w in words) / len(E)
    byc = collections.defaultdict(list)
    for _, a, c in E: byc[c].append(a)
    routine = sum(max(sum(w in a for a in A) for w in {w for a in A for w in a}) for A in byc.values()) / len(E)
    return {'n': len(E), 'hit': round(hit, 3), 'shuffled': round(sh, 3), 'const': round(const, 3), 'routine': round(routine, 3)}

'''
s = open(W + 'living-net6/school/run_life.py').read()
i0 = s.index('def scene_word_score(rows):'); i1 = s.index('def scene_word_tests(', i0)
s = s[:i0] + NEW_SCORE + s[i1:]
open(W + 'living-net6/school/run_life.py', 'w').write(s)
patch('living-net6/school/run_life.py', [
 ("        r = tk.moment(m); h = getattr(r['tick'], 'hear', None); rows.append((ALL_WORDS[int(h.argmax())] if h is not None else None, [w for w, _ in m['words']]))\n",
  "        r = tk.moment(m); h = getattr(r['tick'], 'hear', None); rows.append((ALL_WORDS[int(h.argmax())] if h is not None else None, [w for w, _ in m['words']], not L.lights[room_of(L.x, L.y)], not r['free']))\n", 1),
 ("    s = scene_word_score(rows); return {'sceneWordNet': s['hit'], 'sceneWordShuffled': s['shuffled'], 'sceneWordN': s['n']}\n",
  "    s = scene_word_score(rows); return {'sceneWordNet': s['hit'], 'sceneWordShuffled': s['shuffled'], 'sceneWordConst': s['const'], 'sceneWordRoutine': s['routine'], 'sceneWordN': s['n']}\n", 1),
 ("                hw = getattr(r['tick'], 'hear', None); sw_rows.append((ALL_WORDS[int(hw.argmax())] if hw is not None and int(hw.argmax()) < len(ALL_WORDS) else None, [w for w, _ in m['words']]))   # (scene words)\n"
  "            ts['sceneWord'] = scene_word_score(sw_rows)                                           # (scene words) did it expect the family's word before it came?\n",
  "                dark_now = not home.lights[room_of(home.x, home.y)]; hw = getattr(r['tick'], 'hear', None); top = ALL_WORDS[int(hw.argmax())] if hw is not None and int(hw.argmax()) < len(ALL_WORDS) else None\n"
  "                sw_rows.append((top, [w for w, _ in m['words']], dark_now, not r['free']))   # (scene words)\n"
  "                if r['said'] and r.get('own') == 'on': ts['onDark'] = ts.get('onDark', 0) + int(dark_now); ts['onLit'] = ts.get('onLit', 0) + int(not dark_now); ts['onWhenLight'] = ts.get('onWhenLight', 0) + int(top == 'light')   # (scene words 2) the 'on' sound: in the dark, with 'light' in mind?\n"
  "                if r.get('why'): ts.setdefault('why', {}); ts['why'][r['why']] = ts['why'].get(r['why'], 0) + 1   # (scene words 2) why it spoke\n"
  "            ts['sceneWord'] = scene_word_score(sw_rows)                                           # (scene words) did it expect the family's word before it came?\n", 1),
])
patch('living-net6/school/talk.py', [
 ("        said = (self.rng.random() < self.say_rate) if self.say_rate is not None else (self.rng.random() < max(p, self.explore))\n",
  "        u = self.rng.random(); said = (u < self.say_rate) if self.say_rate is not None else (u < max(p, self.explore)); why = ('rate' if self.say_rate is not None else 'urge' if u < p else 'explore') if said else None   # (scene words 2) why it speaks\n", 1),
 ("                if say_i is not None: said = say_i or (self.rng.random() < max(0.5 * p, self.explore))   # thinking can add a word; it does not silence the urge it already learned\n",
  "                if say_i is not None: u2 = self.rng.random(); said = say_i or (u2 < max(0.5 * p, self.explore)); why = 'think' if say_i else ('urge' if u2 < 0.5 * p else 'explore') if said else None   # thinking can add a word; it does not silence the urge it already learned\n", 1),
 ("        if echo is not None: said = True                                    # the echo game: the person waits for its try\n",
  "        if echo is not None: said = True; why = 'echo'                      # the echo game: the person waits for its try\n", 1),
 ("'word': word, 'own': own, 'close': close,", "'word': word, 'own': own, 'why': why, 'close': close,", 1),
])
patch('living-net6/school/liveview.py', [
 ("f['own'] = talk.get('own');", "f['own'] = talk.get('own'); f['why'] = talk.get('why');", 1)])
patch('living-net-eval/viewer/index.html', [
 ("'— 🗣 it spoke, the person did not understand a word') : ''}<br>",
  "`— 🗣 it spoke${f.own ? `, closest to “${f.own}”` : ''}, the person did not understand a word`) + (f.why ? ` <span class=\"sub\">(why: ${{urge: 'its own urge', explore: 'a random try', think: 'the planner added it', echo: 'the echo game asked', rate: 'a fixed rate (test)'}[f.why] || f.why})</span>` : '') : ''}<br>", 1),
 ("<th>expects the family's word (quiet moments: hit / shuffled / n)</th>", "<th>expects the family's word (quiet moments: hit / shuffled / routine / n)</th><th>'on' sound: dark / lit / with 'light' in mind</th><th>why it spoke</th>", 1),
 ("<td>${x.sceneWord && x.sceneWord.n ? `<b>${(x.sceneWord.hit * 100).toFixed(0)}%</b> / ${(x.sceneWord.shuffled * 100).toFixed(0)}% / ${x.sceneWord.n}` : '–'}</td>",
  "<td>${x.sceneWord && x.sceneWord.n ? `<b>${(x.sceneWord.hit * 100).toFixed(0)}%</b> / ${(x.sceneWord.shuffled * 100).toFixed(0)}% / ${x.sceneWord.routine != null ? (x.sceneWord.routine * 100).toFixed(0) + '%' : '–'} / ${x.sceneWord.n}` : '–'}</td><td>${x.onDark != null ? `${x.onDark} / ${x.onLit} / ${x.onWhenLight}` : '–'}</td><td>${x.why ? Object.entries(x.why).map(([k, v]) => `${k} ${v}`).join(', ') : '–'}</td>", 1),
 ("'<tr><td colspan=\"13\">no day finished yet</td></tr>'", "'<tr><td colspan=\"15\">no day finished yet</td></tr>'", 1),
 ("['sceneWordNet', 'Quiet moment: it expects the word the family then says (test day)', 'sceneWordShuffled'],", "['sceneWordNet', 'Quiet moment: it expects the word the family then says (test day)', 'sceneWordShuffled'], ['sceneWordRoutine', 'Yardstick: the best word per dark/carried context (the family routine)', 'sceneWordConst'],", 1),
])
for p in ('living-net6/school/live_logs.py', 'living-net/school/live_logs.py'):
    patch(p, [("'sceneWord': (x.get('talk') or {}).get('sceneWord'),", "'sceneWord': (x.get('talk') or {}).get('sceneWord'), 'onDark': (x.get('talk') or {}).get('onDark'), 'onLit': (x.get('talk') or {}).get('onLit'), 'onWhenLight': (x.get('talk') or {}).get('onWhenLight'), 'why': (x.get('talk') or {}).get('why'),", 1)])
print('done')
