"""body_state.py (life 7A, 12 Dec 2026): a felt body from birth, three bounded numbers and a trace of what it was doing.

No emotion labels. The world never tells it what it feels: the numbers move by fixed rules from what happened to IT
(what it tried, what changed, who answered), and the network gets them as one more sense, like balance.

  D  unmet need    rises while something it tried stays blocked (a press that brought no light, a forward command that did
                   not move it, a call nobody answered, dark while it was busy); falls with felt progress (the light came,
                   it was put down when it asked, praise, the thing it wanted happened)
  S  contact need  rises slowly while awake with nobody speaking to it; falls when a person answers it or talks to it
  A  activation    rises with surprise and effort; falls fast while things are quiet (settling)
  g  activity      a trace of its own doing: 1.0 while it moves by its own command, decays while it does nothing;
                   FROZEN while it is held or in the dark (an interrupted activity is remembered, not forgotten)

D_next = clip(rD*D + a*blocked - b*progress), S likewise with contact, A likewise with surprise+effort-settling.
Starting values (engineering, to be tuned on copies): decays 0.97 / 0.98 / 0.80, rise 0.10, recovery 0.20.
These numbers are inputs to the network and are detached from every gradient: it cannot learn to erase its own need.

The night learns to PREDICT tomorrow's D,S,A from today's state (net5.out_feel), first with the core detached (so we
see what the core already knows), later as a value the planner may read. The prediction never writes back into the body.
"""
import numpy as np

FEEL8 = 11                                           # (life 9 step 6) the felt body of lives 8 and 8B (no L): older pages and selves
FEEL = 12                                            # D, S, A, g, P, B, H, T, W, Z, Y: appended to the body sense (net5.BODY = 11 + FEEL)   # (7C) B: boredom; (life 8) H hunger, T stress, W weakness, Z satisfaction, Y tiredness
# (life 8, the owner, 13 Dec 2026: 'we live to eat') E  the energy store: full at birth, it drains with time, faster while it moves or cries; a feed fills half of it.
#   H hunger        rises as the store empties (0 above 0.6, 1 at empty); a feed clears it for a few moments (satisfaction)
#   T stress        near zero above half; climbs as the store gets low, faster after a cry nobody answered; it raises activation and the cry reflex
#   W weakness      below a quarter: it moves slower and its voice is weaker; 1 at empty (it cannot move)
#   Z satisfaction  1.0 the moment it is fed, gone in a few moments
#   R  the rest store (the owner: rest is not hunger): full after a night; moving, crying and arousal drain it, keeping quiet refills it slowly, sleep refills it fully
#   Y tiredness     rises as the rest store goes below half; a tired body moves slower, like a weak one, and its arousal settles faster
# The stores themselves are not feelings: the network gets only these five, like the body gets balance. An empty energy store ends the day: it sleeps, and is fed in the night.
# P  pain          (12 Dec, the owner: the world must push back) a bump into a wall or a thing: a sharp number that fades in a few
#                  moments; a bump also raises activation and need. The night learns the move that led into the wall as 'not here'.


class Body:
    def __init__(self, rD=0.97, rS=0.98, rA=0.80, rise=0.10, recover=0.20, lonely=0.02, gdecay=0.95, rB=0.99, bore=0.03):
        self.rD, self.rS, self.rA, self.rise, self.recover, self.lonely, self.gdecay = rD, rS, rA, rise, recover, lonely, gdecay
        self.rB, self.bore = rB, bore                                       # (7C) boredom: rises 0.03 a moment while nothing happens; a change it caused takes 0.2 away
        self.D = self.S = self.A = 0.0; self.g = 0.0; self.P = 0.0; self.rP = 0.5; self.t = 0; self.B = 0.0
        self.last = {}                                                      # the events of the last step (for the viewer and the records)
        self.E, self.H, self.T, self.W, self.Z = 1.0, 0.0, 0.0, 0.0, 0.0     # (life 8) the energy store and what it feels of it
        self.drain, self.drain_move, self.drain_cry, self.meal, self.rT, self.rZ = 0.0008, 0.0008, 0.002, 0.5, 0.9, 0.8   # a day is ~900 moments: still it drains 0.7, moving all day 1.4 (two feeds); crying costs extra; a feed fills half
        self.empty = False                                                  # (life 8) the store reached zero this moment (the day ends there)
        self.L, self.rL, self.gainL = 0.0, 0.9, 0.3                           # (life 9 step 6) the learning feeling: good while its forecasts of the attended thing get better, dull within ~20 moments when they stop
        self.R, self.Y = 1.0, 0.0; self.rest_drain, self.rest_move, self.rest_cry, self.rest_gain = 0.0003, 0.002, 0.0015, 0.003   # (life 8) the rest store and tiredness: ~300 moving moments tire it, quiet moments refill it

    def new_day(self):
        """sleep settles it: a night takes most of the need and all of the activation away; the activity trace is gone"""
        self.D, self.S, self.A, self.g, self.P, self.B = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0, 0.0; self.L = 0.0
        self.E = max(self.E, 0.9); self.T = self.Z = 0.0; self.empty = False; self.R = 1.0; self._energy_feel()   # (life 8) it is fed in the night, and a night's sleep fills the rest store: it wakes with an energy store of at least 0.9 and rested

    def nap(self):
        """(life 8) one napping moment: the rest store refills four times faster than a quiet waking moment (empty to 80% in about 65 moments), arousal and boredom settle"""
        self.R = float(np.clip(self.R + 4 * self.rest_gain, 0, 1)); self.A *= 0.6; self.B *= 0.9; self.L *= 0.9; self._energy_feel()

    def _energy_feel(self):
        """(life 8) hunger and weakness follow the store; satisfaction hides hunger while it lasts"""
        self.H = float(np.clip((0.6 - self.E) / 0.6, 0, 1)) * (1.0 - self.Z); self.W = float(np.clip((0.25 - self.E) / 0.25, 0, 1)); self.Y = float(np.clip((0.5 - self.R) / 0.5, 0, 1))

    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0, change=0.0, cried=0.0, fed=0.0, sitting=0.0, near=0.0, loud=0.0, novel=0.0, learn=0.0):
        """one moment; every input 0..1 (bools are fine). frozen: held or in the dark -> the activity trace keeps its value.
        change (7C): something it could perceive changed because of its own doing (a toy moved, a new thing in view, a new room)"""
        b, p, c, s, e, q, pn, ch = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain, change))
        cr, fd = float(np.clip(cried, 0, 1)), float(np.clip(fed, 0, 1))                                   # (life 8) it cried out loud; it was fed (by a person or at the bottle)
        self.E = float(np.clip(self.E - self.drain - self.drain_move * max(float(active), e) - self.drain_cry * cr + self.meal * fd, 0, 1))
        low = max(0.0, 0.5 - self.E) / 0.5                                                                # how far below half the store is
        self.T = float(np.clip(self.rT * self.T + 0.1 * low + (0.1 * low if (cr > 0 and c == 0) else 0.0) + (0.05 if self.E < 0.25 else 0.0) - 0.5 * fd, 0, 1))
        self.Z = float(np.clip(self.rZ * self.Z + fd, 0, 1)); self._energy_feel(); self.empty = self.E <= 0.0
        quiet = 1.0 if (float(active) == 0 and e < 0.1 and cr == 0 and s < 0.1 and float(loud) < 0.5) else 0.0   # (life 8) a quiet moment rests it; (life 9 step 4) not while something is loud
        nr, nv = float(np.clip(near, 0, 1)), float(np.clip(novel, 0, 1))                                  # (life 9 step 4) a family member in sight or hearing; the senses changed (a new room, a moved thing, a new sound)
        self.R = float(np.clip(self.R - self.rest_drain - self.rest_move * max(float(active), e) - self.rest_cry * cr - 0.001 * self.A + self.rest_gain * quiet * (1.0 + 2.0 * float(sitting)), 0, 1)); self._energy_feel()   # (life 9 step 1) rest refills three times faster sitting still
        e = min(1.0, e + 0.5 * self.T) * (1.0 - 0.5 * self.Y)                                            # stress keeps it aroused; a tired body settles
        if fd > 0: p, c = 1.0, 1.0                                                                        # a feed is progress and contact
        still = 1.0 if (c == 0 and float(active) == 0 and ch == 0 and s < 0.1) else 0.0                 # (7C) nothing happens to it and it does nothing
        self.B = float(np.clip(self.rB * self.B + self.bore * still - self.recover * ch - 0.5 * self.rise * s - 0.5 * self.recover * nv, 0, 1))   # (life 9 step 4) novelty relieves it too
        self.L = float(np.clip(self.rL * self.L + self.gainL * float(np.clip(learn, 0, 1)), 0, 1))   # (life 9 step 6) learning progress on what it attends to (progress9), not surprise
        self.P = float(np.clip(self.rP * self.P + pn, 0, 1)); s = min(1.0, s + pn); b = min(1.0, b + 0.5 * pn)   # it hurts: sharp, then fades; and it startles and frustrates
        self.D = float(np.clip(self.rD * self.D + self.rise * b - self.recover * p, 0, 1))
        self.S = float(np.clip(self.rS * self.S + self.lonely * (1.0 - max(c, nr)) - self.recover * c - 0.3 * self.recover * nr, 0, 1))   # (life 9 step 4) closeness: worse while nobody is near, better near, best touched or spoken to
        self.A = float(np.clip(self.rA * self.A + self.rise * (s + e) - self.recover * q, 0, 1))
        if active > 0: self.g = 1.0
        elif not frozen: self.g = self.g * self.gdecay
        self.t += 1; self.last = {'blocked': b, 'progress': p, 'contact': c, 'surprise': s, 'effort': e, 'settling': q, 'active': float(active), 'frozen': bool(frozen), 'pain': pn, 'change': ch, 'still': still, 'cried': cr, 'fed': fd, 'E': round(self.E, 3), 'R': round(self.R, 3)}
        return self.feel()

    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4), round(self.B, 4), round(self.H, 4), round(self.T, 4), round(self.W, 4), round(self.Z, 4), round(self.Y, 4), round(self.L, 4)]


def lit_of(m):
    """(7B) the one brightness of a moment: what the house measured in the room it is in. A moment without it is an error, not darkness."""
    c = m.get('check') or {}
    if 'lit' in c: return float(c['lit'])
    if 'lit' in m: return float(m['lit'])
    raise KeyError('moment without brightness (check.lit)')


def events_of(m, r, home, prev_lit, tick_surprise, mem=None):
    """what happened to it this moment, from what it can sense and what it did (no caregiver rules, no hidden truths):
    m: the home's moment; r: talk.moment's result of the PREVIOUS moment (its command, whether it spoke); home: for cmd/last_press"""
    free = m['check'].get('driver') == 'self'; lit = lit_of(m); dark = lit < 0.3                    # (7B) was m.get('lit', 0.0): always dark
    words = m.get('words') or []; spoken_to = bool(m['check'].get('voice', any(w[1] == 0 for w in words)))   # a person's VOICE reached it (check.voice: a declared simulator input, like bump; audit 13 Dec: not the word label)
    cmd = home.cmd if hasattr(home, 'cmd') else (0.0, 0.0, False)
    moved = float(np.asarray(m['move'], np.float32)[0]) if m.get('move') is not None else 0.0
    blocked = 0.0
    if free and cmd[0] > 0.1 and moved < 0.02: blocked = 1.0                              # it pushed forward and did not move
    # (life 9, 14 Dec, the user) the switch's own record is not a sense: a press that brought no light is felt only as the dark that stays
    if r is not None and r.get('said') and not spoken_to and dark: blocked = max(blocked, 0.5)   # it called in the dark, nobody answered
    progress = 0.0
    if prev_lit is not None and lit > prev_lit + 0.3: progress = 1.0                         # the light came
    if m.get('praised'): progress = 1.0
    lp = getattr(home, 'last_press', None)                                                 # set only when its press met a switch (contact), whatever the lamp did
    if lp is not None: progress = max(progress, 0.3)                                       # (life 9, 14 Dec, the user) the click under its hand: a small felt 'I pressed it', the same for on, off or a broken switch; a press at the wall feels nothing. The light itself is felt only by sight (above)
    contact = 1.0 if spoken_to else 0.0
    effort = float(np.clip(abs(cmd[0]) / 0.5 + (0.5 if cmd[2] else 0.0), 0, 1)) if free else 0.0
    loud = float(np.abs(np.asarray(m['ears'], np.float32)).mean()) / 3000.0
    settling = 1.0 if (not spoken_to and loud < 0.05 and moved < 0.02 and not (r or {}).get('said')) else 0.0
    active = 1.0 if (free and cmd[0] > 0.1 and moved >= 0.02) else 0.0
    frozen = (not free) or dark
    pain = 1.0 if (m['check'].get('bump') or (m['check'].get('hand') or {}).get('rear')) else 0.0   # (life 7A) it ran into something; (life 9) or backed into it
    push = m['check'].get('push')
    if push and push[1] == 'self': active = 1.0; progress = max(progress, 0.3)              # (life 7A step 5) it moved a toy itself: its own doing, and a small want met
    change = 1.0 if (push and push[1] == 'self') else 0.0                                     # (7C) a change it caused and can perceive
    if active and pain == 0.0: change = max(change, 0.3)                                      # (7C.2) it drove and really moved: a small effect of its own (moving is not boring)
    if mem is not None and mem.get('bump') and active and pain == 0.0: change = max(change, 0.7)   # (7C.2) it got itself free right after a bump: turning away worked
    if mem is not None: mem['bump'] = pain > 0.0
    if mem is not None:                                                                       # a short memory of what it saw and where it was (the caller keeps it)
        seen = m['check'].get('sees'); room = m['check'].get('room'); rs = mem.setdefault('seen', []); r0 = mem.get('room')
        if free and seen is not None and seen not in rs: change = max(change, 0.7)             # a thing it had not seen for a while came into view by its own moving
        if free and r0 is not None and room is not None and room != r0: change = max(change, 0.7)   # it drove into another room
        if seen is not None: rs.append(seen)
        del rs[:-12]; mem['room'] = room
    cried = 1.0 if (r is not None and (r.get('exe') or {}).get('loud')) else 0.0                        # (life 8) its loud sound of the moment before
    fed = 1.0 if m['check'].get('fed') else 0.0                                                        # (life 8) the milk came (a person fed it, or it drank at the bottle)
    if fed: progress = 1.0; contact = 1.0
    hd = m['check'].get('hand') or {}; lifted = bool((m['check'].get('reach') or {}).get('lifted')) and (m['check'].get('reach') or {}).get('by') == 'self'
    if lifted: progress = max(progress, 0.5); change = max(change, 0.7)                             # (life 9 step 1) its own hand lifted a thing: a want met, an effect of its own
    sitting = 1.0 - float(hd.get('posture', 1.0)) if free else 0.0                                 # (life 9 step 1) sitting by its own choice: rest refills faster
    near = 1.0 if m['check'].get('person') else 0.0                                                  # (life 9 step 4) a family member in sight or hearing
    novel = 0.0
    if mem is not None:                                                                               # (life 9 step 4) the senses changed, whoever caused it
        heard = list(m['check'].get('heard') or []); hs = mem.setdefault('heard', [])
        if any(k not in hs for k in heard): novel = 1.0
        hs[:] = (hs + heard)[-20:]
        if m['check'].get('room') is not None and mem.get('room9') is not None and m['check'].get('room') != mem.get('room9'): novel = 1.0
        mem['room9'] = m['check'].get('room')
        seen9 = m['check'].get('sees'); rs9 = mem.setdefault('seen9', [])
        if seen9 is not None and seen9 not in rs9: novel = 1.0
        if seen9 is not None: rs9.append(seen9)
        del rs9[:-12]
        if any(c.get('thing') == seen9 for c in (m['check'].get('change') or [])): novel = 1.0
    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain, change=change, cried=cried, fed=fed, sitting=sitting, near=near, loud=float(min(1.0, loud)), novel=novel)
