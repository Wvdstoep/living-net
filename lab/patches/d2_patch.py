import ast, sys
root = '/app/workspace/living-net10/'
p = root + 'livingnet/think.py'; s = open(p).read()
old = """MIND_MARGIN = 0.05                                                      # how much better another imagined move must be than its first wish"""
new = """MIND_MARGIN = 0.05                                                      # how much better another imagined move must be than its first wish
INTENT_W, INTENT_DECAY, INTENT_LEN, INTENT_FRESH = 0.08, 0.95, 40, 6     # (life 10 D2) the wish before a carry survives it: a bonus on that wish that fades by 0.95 a free moment, gone after 40; the wish counts if it was at most 6 free moments old at the lift

def intent_note(net, free, choice=None, h1c=None):
    \"\"\"(life 10 D2) every lived moment, after plan(): keeps the last free wish that went somewhere (a move, a press or a reach); on the first carried moment
    that wish becomes the intention (with the state it imagined after the move); once put down, plan() tries it as one more candidate with a fading bonus.
    A carry while nothing was wished (it stood still) leaves no intention.\"\"\"
    n = len(net.diary['day']); it = getattr(net, 'intent', None)
    if free:
        if it is not None:
            if it.get('carried'): it['carried'] = False; it['age'] = 0; it['down'] = n       # put down now: the kept wish lives from here
            else:
                it['age'] += 1
                if it['age'] >= INTENT_LEN: net.intent = None
        if choice is not None and (abs(float(choice[0])) > 0.1 or bool(choice[2]) or (len(choice) > 4 and float(choice[4]) > 0.5)):
            net.last_free = {'cmd': tuple(choice), 'h1': None if h1c is None else h1c.detach().clone(), 'n': n}
    else:
        if it is None or not it.get('carried'):                                              # lifted now
            lf = getattr(net, 'last_free', None)
            net.intent = {'cmd': lf['cmd'], 'h1': lf['h1'], 'carried': True, 'age': 0, 'lift': n, 'wishAt': lf['n']} if lf is not None and n - lf['n'] <= INTENT_FRESH else None
            net.last_free = None"""
assert s.count(old) == 1; s = s.replace(old, new)
old = """        cs = [wish if c[0] is None else full_cmd(c, wish[3]) for c in CANDS]; v, h1 = worth([own_of(*c) for c in cs]); j = int(v.argmax())
        if float(v[j]) < float(v[0]) + MIND_MARGIN: j = 0                # it changes its mind only when another move is clearly better (else noise steers it, e.g. in circles)
        choice = cs[j]; out['cands'] = [{'fwd': round(c[0], 2), 'turn': round(c[1], 1), 'press': bool(c[2]), 'v': round(float(x), 3)} for c, x in zip(cs, v)]"""
new = """        cs = [wish if c[0] is None else full_cmd(c, wish[3]) for c in CANDS]
        it = getattr(net, 'intent', None); use_it = it is not None and not it.get('carried') and it.get('cmd') is not None
        if use_it: cs.append(full_cmd(tuple(it['cmd']), wish[3]))        # (life 10 D2) the wish it had before the carry, tried once more
        v, h1 = worth([own_of(*c) for c in cs])
        if use_it:
            wi = INTENT_W * INTENT_DECAY ** int(it.get('age', 0)); v = v.clone(); v[-1] = v[-1] + wi
            sim = round(float(F.cosine_similarity(h1[-1], it['h1'], dim=0)), 3) if it.get('h1') is not None else None   # how much the state after it resembles the one it imagined before the lift
            out['intent'] = {'age': int(it.get('age', 0)), 'w': round(wi, 3), 'v': round(float(v[-1] - wi), 3), 'sim': sim, 'won': False}
        j = int(v.argmax())
        if float(v[j]) < float(v[0]) + MIND_MARGIN: j = 0                # it changes its mind only when another move is clearly better (else noise steers it, e.g. in circles)
        if use_it and j == len(cs) - 1: out['intent']['won'] = True
        choice = cs[j]; out['cands'] = [{'fwd': round(c[0], 2), 'turn': round(c[1], 1), 'press': bool(c[2]), 'v': round(float(x), 3), **({'intent': True} if (use_it and k == len(cs) - 1) else {})} for k, (c, x) in enumerate(zip(cs, v))]
        out['_hc'] = h1[j].detach()                                      # (life 10 D2) the state it imagines after the chosen move (intent_note keeps it at a lift)"""
assert s.count(old) == 1; s = s.replace(old, new)
ast.parse(s); open(p, 'w').write(s)
p = root + 'school/talk.py'; s = open(p).read()
old = """                th['say'] = say_i   # (life 7A step 2) the planner's say vote, for the record"""
new = """                th['say'] = say_i   # (life 7A step 2) the planner's say vote, for the record
                from livingnet.think import intent_note; intent_note(net, free, choice if free else None, out.get('_hc')); out.pop('_hc', None)   # (life 10 D2) the wish before a carry survives it"""
assert s.count(old) == 1; s = s.replace(old, new)
old = """               'try': bool(try_press)}"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, """               'try': bool(try_press), **({'intent': th['intent']} if th and th.get('intent') else {})}""")
ast.parse(s); open(p, 'w').write(s)
print('D2 patched')
