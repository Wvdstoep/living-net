"""(life 9 step 3) what the family says about what happens: sentences built from the settled records as they happen (the things' change
records, the lamps, the needs, the baby's own doings), not drawn from fixed lists. A small grammar with slots (actor, action, thing,
place, state) over the vocabulary; the length grows with the baby's age (one to three words in the first weeks, six by the third month),
and every sentence is about something in view or just heard."""
import re

def max_words(day):
    """how long a sentence may be at this age"""
    return 3 if day < 14 else 4 if day < 28 else 5 if day < 42 else 6

NAME = {'block1': 'blocks', 'block2': 'blocks', 'block3': 'blocks', 'music': 'music box', 'living': 'living room'}
def name(t): return NAME.get(t, t)

# per change kind: (sentences for the baby's own doing, sentences for someone else's doing); {t} the thing, {a} the actor, {p} the place
BY_KIND = {
 'lift':   (['{t}!', 'you have the {t}.', 'you have the {t}!', 'the {t}. you have it.', 'look, you have the {t}.'], ['{t}.', '{a} has the {t}.', 'look, the {t}.', '{a} has the {t} now.']),
 'put':    (['on the {p}.', 'you put it on the {p}.', 'the {t} on the {p}.', 'there, on the {p}.'], ['on the {p}.', '{a} puts the {t} there.', 'the {t} is on the {p}.', '{a} puts it on the {p}.']),
 'stack':  (['up!', 'blocks up!', 'you put it on top.', 'the blocks go up.', 'up, up. good!'], ['up.', 'one more block.', '{a} puts a block on top.', 'the blocks go up, up.']),
 'in':     (['in!', 'in the {p}.', 'you put it in.', 'the {t} is in the {p}.', 'in it goes. good!'], ['in.', 'in the {p}.', '{a} puts it in.', 'the {t} is in the {p}.', '{a} puts the {t} in the {p}.']),
 'out':    (['out!', 'out it comes.', 'you took it out.', 'the {t} is out.', 'out of the {p}. good!'], ['out.', 'out it comes.', '{a} takes the {t} out.', 'the {t} is out now.']),
 'open':   (['open!', 'you open it.', 'the {t} is open.', 'look, you open the {t}.'], ['open.', '{a} opens it.', '{a} opens the {t}.', 'the {t} is open now.']),
 'close':  (['close.', 'you close it.', 'the {t} is closed.', 'close the {t}. good.'], ['close.', '{a} closes it.', '{a} closes the {t}.', 'the {t} is closed now.']),
 'fall':   (['oh! down.', 'oh, it fell!', 'the {t} fell.', 'oh no, the {t} fell down.'], ['oh! down.', 'oh, it fell.', 'the {t} fell down.', 'oh no! the {t} fell down.']),
 'topple': (['oh! down.', 'down they go!', 'the blocks fell!', 'oh, all the blocks fell down.'], ['down.', 'oh! the blocks.', 'the blocks fell down.', 'oh no, all the blocks fell.']),
 'drop':   (['down.', 'you drop it.', 'the {t} is down.', 'you put the {t} down.'], ['down.', '{a} drops it.', '{a} puts the {t} down.', 'the {t} is down now.']),
 'spill':  (['oh! wet.', 'the water! wet.', 'oh no, the water.', 'the water is out. wet!'], ['oh! wet.', 'the water.', 'oh no, the water.', 'all the water is out.']),
 'fill':   (['water!', 'full. water!', 'the {t} is full.', 'you have water in the {t}.'], ['water.', 'full.', 'the {t} is full.', '{a} fills the {t} with water.']),
 'play':   (['music!', 'music. listen!', 'the music box plays.', 'listen, the music box!'], ['music.', 'listen.', 'the music box plays.', 'listen, music!']),
 'squeak': (['the duck!', 'squeak! the duck.', 'the duck says squeak.'], ['the duck.', 'squeak.', 'the duck says squeak.']),
 'shake':  (['the keys!', 'loud! the keys.', 'you shake the keys.'], ['the keys.', 'loud.', '{a} shakes the keys.']),
 'nudge':  (['push!', 'you push it.', 'you push the {t}.', 'look, you push the {t}.'], ['push.', '{a} pushes it.', '{a} pushes the {t}.']),
 'touch':  (['the {t}.', 'you touch it.', 'you touch the {t}.'], ['the {t}.', '{a} touches it.', '{a} touches the {t}.']),
 'try':    (['hard?', 'try again.', 'hmm. try again.'], ['hmm.', '{a} tries.', 'hard. {a} tries again.']),   # (life 9 step 5) a failed attempt
}
LAMP = {True: (['light!', 'light. on!', 'you put the light on.', 'look, the light is on.'], ['light.', 'the light is on.', '{a} puts the light on.', 'now the light is on.']),
        False: (['dark.', 'off. dark.', 'the light is off.', 'you put the light off.'], ['dark.', 'the light is off.', '{a} puts the light off.', 'now it is dark.'])}
NEED = {'hunger': ['milk.', 'milk? here.', 'here is milk.', 'here, drink your milk.'], 'dark': ['light.', 'light for you.', 'here, the light.', 'there, now you can see.'],
        'tired': ['sleepy.', 'sleepy? sit.', 'tired. sit down.', 'there, rest now.'], 'lonely': ['here.', 'here, baby.', 'mummy is here.', 'here, I am here.'],
        'bored': ['look.', 'look here.', 'come, play.', 'look, come and play.'], 'door': ['door.', 'the door. open.', 'there, the door is open.'], 'ball': ['ball.', 'the ball. here.', 'here is the ball.']}   # (language brief 14 Dec) every need its own words; an unknown need: nothing
WHERE = ['{t}?', 'where is the {t}?', 'where is the {t}? there.', 'where is the {t}? under the {p}.']
ABOUT = ['{t}.', 'the {t}.', 'look, the {t}.', 'see the {t}?', 'that is the {t}.', 'look at the {t}.', 'a {t}. look.']

def nwords(s): return len(re.findall(r"[a-z']+", s.lower()))

def _pick(rng, opts, day, **slots):
    cands = [o.format(**slots) for o in opts]; m = max_words(day); fit = [c for c in cands if nwords(c) <= m]
    fit = fit or [min(cands, key=nwords)]
    return str(rng.choice(fit))

def narrate(rng, rec, day, actor='mummy', by_self=None):
    """one sentence about a change record {thing, kind, by, on / into / of ...}; by_self: the baby did it ('you')"""
    kind = rec.get('kind'); t = name(rec.get('thing', 'it')); p = name(rec.get('on') or rec.get('into') or rec.get('of') or 'table')
    if kind not in BY_KIND: return None
    own, other = BY_KIND[kind]; mine = rec.get('by') == 'self' if by_self is None else by_self
    return _pick(rng, own if mine else other, day, t=t, a=actor, p=p)

def lamp(rng, on, day, by_self, actor='mummy'): return _pick(rng, LAMP[bool(on)][0 if by_self else 1], day, a=actor)
def need(rng, kind, day): return _pick(rng, NEED[kind], day) if kind in NEED else None   # (language brief 14 Dec) no milk template for another need; silence when there is nothing fitting
def where(rng, thing, day, place='sofa'): return _pick(rng, WHERE, day, t=name(thing), p=name(place))
def about(rng, thing, day): return _pick(rng, ABOUT, day, t=name(thing))
