"""life 7A step 9b: the babble alarm in the viewer day table (vocal share, top-word share, planner share) and 'no press yet' for lit5.
Run from living-net-eval: python3 lab/patch_life7a_alarm.py"""
import shutil
def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:90]); return s.replace(old, new)
p = '/app/workspace/living-net7/school/live_logs.py'; shutil.copy(p, '/app/local/checks/life7/live_logs.py.pre_alarm'); s = open(p).read()
s = sub1(s, "'nightFeel': (x.get('night') or {}).get('feel') if isinstance(x.get('night'), dict) else None}",
  "'nightFeel': (x.get('night') or {}).get('feel') if isinstance(x.get('night'), dict) else None,\n"
  "                                'babble': babble(x)}")
s = sub1(s, "def talking(d, day):", '''def babble(x):
    """(life 7A step 9b) the babble alarm: said / moments, the top word's share of what was understood, the planner's share of its says"""
    t = x.get('talk') or {}; said = t.get('said') or 0; und = t.get('understood') or 0; ws = t.get('words') or {}; why = t.get('why') or {}
    if not x.get('moments'): return None
    return {'vocal': round(said / x['moments'], 3), 'top': round(max(ws.values()) / und, 3) if ws and und else None, 'topWord': max(ws, key=ws.get) if ws else None,
            'planner': round(why.get('think', 0) / said, 3) if said else None, 'distinct': len(ws), 'sayback': (x.get('home') or {}).get('sayback')}

def talking(d, day):''')
open(p, 'w').write(s); print('live_logs patched')
p = 'viewer/index.html'; shutil.copy(p, '/app/local/checks/index.pre_alarm.html'); s = open(p).read()
s = sub1(s, "<th>chains free / spoke / answered / lit5</th>", "<th>chains free / spoke / answered / lit5</th><th>babble: vocal / top word / planner</th>")
s = sub1(s, "+ cell(C.n != null ? `${C.free} / ${C.spoke} / ${C.answered} / ${C.lit5}` : '')",
  "+ cell(C.n != null ? `${C.free} / ${C.spoke} / ${C.answered} / ${C.pressed ? C.lit5 : 'no press yet'}` : '')\n"
  "         + cell(d.babble ? `${Math.round(d.babble.vocal * 100)}% / ${d.babble.top != null ? Math.round(d.babble.top * 100) + '% ' + d.babble.topWord : '–'} / ${d.babble.planner != null ? Math.round(d.babble.planner * 100) + '%' : '–'}`, d.babble && d.babble.vocal > 0.6 && d.babble.top > 0.8 ? '#e0604a' : null)")
s = sub1(s, "Pushes: the ball and teddy it pushed itself.</p>", "Pushes: the ball and teddy it pushed itself. Babble alarm (red): it spoke in more than 60% of its moments and one word is more than 80% of what was understood (life 6A day 13: 93% / 97% tomorrow / 97%).</p>")
open(p, 'w').write(s); print('viewer patched')
""""""
