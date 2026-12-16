"""
talk.py — the loop between the network and the home when it can TALK (owner 2026-12-11: "when the robot gets carried it gets
movements not from itself, while it knows it can't move it can talk to express itself"; "words can make things happen").

Every moment:
  1. its ears get the home's sound PLUS its own voice of the moment before (it hears itself)
  2. the network gets what it told its body and voice to do the moment before (efference copy, 'own'), and feels what its
     body really did (body) -> it can learn whether a movement was its own (out_agency)
  3. it decides from its state: a command for its body (act) and whether to speak (out_say)
  4. if it speaks, its mouth makes the sound from its state (nothing looked up); the person LISTENS to that sound (listener.py)
     and understands a word only if it sounds like people saying it. The home reacts to what was understood.
When it is carried its commands go out but the wheels are in the air: the body does what the person does.
"""
import numpy as np, torch
from livingnet.mouth import picture_any
from school.run_life import feed
from school.homelife import WID, ALL_WORDS

ORGAN_SAY, ORGAN_WORD, ORGAN_COOL = 0.6, 0.08, 4                          # (life 12 W3) the organ speaks when it is sure it should and has a word; then it waits 4 moments

def own_vec(cmd, said, hand=(1.0, 0.0, False)):
    fwd, turn, press = cmd; return [fwd * 2, 0.0, turn / 30, 1.0 if press else 0.0, 1.0 if said else 0.0, float(hand[0]), float(hand[1]), 1.0 if hand[2] else 0.0]   # the body's units (body_of); (life 9 step 1) the hand

class Talk:
    ORGAN_SAY, ORGAN_WORD, ORGAN_COOL = ORGAN_SAY, ORGAN_WORD, ORGAN_COOL
    def __init__(self, net, home, gemini, listener, explore=0.03, seed=0, say_rate=None, thinking=True):
        self.net, self.home, self.gemini, self.listener, self.explore = net, home, gemini, listener, explore
        self.rng = np.random.default_rng(seed); self.say_rate = say_rate; self.thinking = thinking; self.bumps = []; self.reflex = []; self.nap = 0; self.naps = 0; self.nap_steps = 0; self.nap_on = False   # (life 8; naps only in its life: run_life sets nap_on, never in a test) the nap: moments asleep now, naps today   # (life 8) the bump reflex: three bumps in ten moments and it turns well away                 # say_rate: a control that speaks at random, this often
        self.press_try = 0.2                                            # how often a free moment includes a random press (trying out)
        self.explain = False                                            # the viewer sets it: keep what it imagined (school/thoughts.py)
        if net.yes_word is None: net.yes_word = WID['yes']
        if getattr(net, 'no_word', None) is None: net.no_word = WID['no']
        from livingnet.body_state import Body
        if getattr(net, 'body', None) is None: net.body = Body()           # (life 7A) one felt body per self, through all its days
        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0
        if hasattr(home, 'feed_stats'): home.body = net.body                   # (life 8) the home sees its hunger: a cry is answered with milk, the bottle at the fridge works
        self.voice_explore = 0.15 if explore > 0 else 0.0                # (life 7A step 3) trying-out of its voice controls, only in its life
        self.open = []; self.HORIZON = 20; self.cons_id = 0                               # (life 7A step 2; step 4: a kept promise comes 2-6 moments after the 'yes') chains waiting for their consequence: (diary index, lit then, pressed, moments left)
        self.reset()
    def reset(self):
        self.prev_voice = None; self.own = own_vec((0.0, 0.0, False), False); self.home.cmd = (0.0, 0.0, False); self.home.robot_said = None; self.home.reply = None; self.hand = (1.0, 0.0, False)
        if hasattr(self.home, 'hand_cmd'): self.home.hand_cmd = self.hand   # (life 9 step 1)

    def ears(self, m):
        if self.prev_voice is None: return m['ears']
        v = np.repeat(np.asarray(self.prev_voice, np.float32), 2)[:m['ears'].shape[1]] * 12000   # its own voice, 8 -> 16 kHz, close to its ears
        v = np.pad(v, (0, m['ears'].shape[1] - len(v)))
        return np.clip(np.asarray(m['ears'], np.float32) + v[None], -32768, 32767).astype(np.int16)

    @torch.no_grad()
    def moment(self, m, closed=False):
        net = self.net; sound = self.ears(m)
        from livingnet.body_state import events_of, lit_of
        if not hasattr(self, 'mem'): self.mem = {}
        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise, self.mem); p9 = getattr(self.home, 'p9', None)
        if p9 is not None: ev['learn'] = float(p9.learn)                     # (life 9 step 6) the progress of the last moment's attention is what it feels this moment (like surprise)
        feel = self.body.step(**ev)   # (life 7A) what happened to it -> what it feels now
        self.cons_last = self._resolve(m, feel)                            # (life 7A step 2) what came of the last decisions, written back to their pages
        napping = False                                                     # (life 8) the nap: an empty rest store, or tired and quiet, and it falls asleep where it is (carried or not):
        if self.nap:                                                        # eyes closed, no commands, no crying, ears open; it wakes rested (80%), hurt, startled, or after 150 moments
            self.nap += 1; napping = True
            if self.body.R >= 0.8 or ev.get('pain', 0) > 0.3 or ev.get('surprise', 0) > 0.6 or self.nap > 150: self.nap = 0
        elif self.nap_on and (self.body.R < 0.05 or (self.body.Y > 0.6 and float(self.body.A) < 0.15 and self.rng.random() < 0.03)): self.nap = 1; self.naps += 1; napping = True
        if self.nap == 1 and hasattr(net, 'nap_learn') and getattr(self, 'nap_learns', True): self.nap_steps += net.nap_learn()   # (life 8) a nap is a small night: it learns from the day so far
        if napping: self.body.nap(); feel = self.body.feel()
        wk = max(float(getattr(self.body, 'W', 0.0)), 0.5 * float(getattr(self.body, 'Y', 0.0))); T8 = float(getattr(self.body, 'T', 0.0)); H8 = float(getattr(self.body, 'H', 0.0))   # (life 8) weakness (or half the tiredness), stress, hunger now
        sp = picture_any(net.mouth, sound=np.stack([m['speech']] * 2).astype(np.int16)) if (m.get('speech') is not None and net.mouth is not None) else None
        t = feed(net, m, self.gemini, eyes_closed=closed or napping, sound=sound, own=self.own, speech=sp, feel=feel)
        self.prev_surprise = float(getattr(t, 'surprise', 0.0) or 0.0); self.prev_lit = lit_of(m)
        if p9 is not None:                                                  # (life 9 step 6) the forecast error of this moment goes to the ledger of the thing it attends to
            ck = m['check']; key = p9.key_of(ck); sw = getattr(t, 'surprise_w', None); el = self.prev_surprise if m.get('colour') is not None and not (closed or napping) else None   # (language brief 14 Dec) vision against vision, words against words
            own = ck.get('driver') == 'self' and (ev.get('active', 0) > 0 or any(c.get('by') == 'self' and str(c.get('thing')) == key for c in (ck.get('change') or [])) or bool((ck.get('reach') or {}).get('contact')))
            p9.observe(key, el, sw, own=bool(own))
        a = net.act(); p = net.say_p(); free = m['check'].get('driver') == 'self'
        fwd, turn = float(a['move'][0]), float(a['move'][2])
        if free: fwd += self.rng.normal(0, 0.1); turn += self.rng.normal(0, 15)           # a little trying-out when it moves itself
        pt = max(self.press_try, getattr(self.home, 'press_boost', 0.0)) if getattr(self.home, 'in_try', False) else self.press_try   # (6A day) more try-out presses in a try while young
        try_press = free and self.explore > 0 and self.rng.random() < pt       # and now and then it just presses, like a child (only in its life, not in tests)
        cmd = (float(np.clip(fwd, -0.5, 0.5)), float(np.clip(turn, -45, 45)), a['press'] > 0 or try_press); cmd_own = cmd[:2] + (a['press'] > 0,)   # cmd_own: what it chose without the try-out; (life 9) backwards allowed
        hand = (float(a.get('posture', 1.0)), float(a.get('reach', 0.0)), float(a.get('grasp', -1.0)) > 0)   # (life 9 step 1) the hand it wants: posture, reach, grasp
        hand_raw = hand; try_hand = free and self.explore > 0 and self.rng.random() < 0.1
        if try_hand: hand = (hand[0], 1.0, bool(self.rng.random() < 0.5))
        if hasattr(self.home, 'hand_explore'): self.home.hand_explore = bool(try_hand)      # (life 10 D4) the world marks a try-out reach apart
        tilt = float(np.clip((a.get('gaze') or [0.0, 0.0])[1], -0.5, 1.0))                   # (life 10 D6) where it looks: the gaze head's vertical output, radians (down > 0)
        if try_hand: tilt = max(tilt, 0.8)                                                       # a child reaching out looks at its hand
        if hasattr(self.home, 'tilt_cmd'): self.home.tilt_cmd = tilt                   # now and then it reaches out and closes its hand, like a child (only in its life)
        u = self.rng.random(); said = (u < self.say_rate) if self.say_rate is not None else (u < max(p, self.explore)); why = ('rate' if self.say_rate is not None else 'urge' if u < p else 'explore') if said else None   # (scene words 2) why it speaks
        reflex = 0.7 * T8 * max(0.0, 1.0 - float(getattr(net.mem, 'day', 0) or 0) / 30.0)             # (life 8) the newborn's cry reflex: stress from an emptying store makes it cry; it fades over the first 30 days, then crying is its own choice
        if not said and self.say_rate is None and H8 > 0.2 and u < reflex: said = True; why = 'cry'
        cry = why == 'cry'                                                 # (audit 13 Dec) the reflex is kept: the planner's vote below does not overwrite it
        th = None
        if getattr(net, 'think', False) and self.thinking and not napping:   # it thinks first (livingnet/think.py): ponder, then try moves and its voice inside
            from livingnet.think import ponder, plan
            hT, k, halts = ponder(net, net.h_last, self.rng); th = {'steps': k, 'halts': halts}
            if True:                                                    # it always tries its moves and voice in its head; pondering (k) is extra
                wish = (float(np.clip(a['move'][0], -0.5, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0, hand[0], hand[1], hand[2])   # (audit 14 Dec) the wish carries its hand
                choice, say_i, out = plan(net, hT, wish, move=free, speak=net.mouth is not None and self.say_rate is None, explain=self.explain); th.update(out); th['_wish'] = wish
                if free: cmd = (choice[0], choice[1], choice[2] or try_press); cmd_own = (choice[0], choice[1], bool(choice[2]))
                if free and len(choice) > 3: hand = (float(choice[3]), float(choice[4]), hand[2] if choice[5] is None else bool(choice[5]))   # (life 9 step 1) a hand candidate won
                th['say'] = say_i   # (life 7A step 2) the planner's say vote, for the record
                from livingnet.think import intent_note; intent_note(net, free, choice if free else None, out.get('_hc')); out.pop('_hc', None)   # (life 10 D2) the wish before a carry survives it
                if say_i is not None: u2 = self.rng.random(); said = say_i or (u2 < max(0.5 * p, self.explore)); why = 'think' if say_i else ('urge' if u2 < 0.5 * p else 'explore') if said else None   # thinking can add a word; it does not silence the urge it already learned
        if cry and not napping: said = True; why = 'cry'
        if napping: cmd = (0.0, 0.0, False); cmd_own = cmd; said = False; why = None; try_press = False; self.reflex = []; hand = (0.0, 0.0, hand[2])   # (life 8) asleep: nothing moves, nothing is said; (life 9) it sits, holding what it holds
        wav = vpic = word = None; close = 0.0; vctl = None
        echo = getattr(self.home, 'echo_target', None)
        if echo is not None and not napping: said = True; why = 'echo'      # the echo game: the person waits for its try (audit 13 Dec: not while it sleeps)
        organ = None; organ_word = None                                      # (life 12 W3) its language organ chooses when to speak and which word
        if getattr(net, 'organ', None) is not None and not napping and getattr(net.mouth, 'wemb', None) is not None:
            from livingnet.language12 import propose
            try: organ = propose(net)
            except Exception as e: organ = {'error': str(e)[:80]}
            self.organ_cool = max(0, getattr(self, 'organ_cool', 0) - 1)
            if organ and 'word' in organ and echo is None and not cry and self.organ_cool == 0 and organ['pSay'] >= self.ORGAN_SAY and organ['pWord'] >= self.ORGAN_WORD:
                said = True; why = 'organ'; organ_word = int(organ['word']); self.organ_cool = self.ORGAN_COOL; organ['spoke'] = True
        if said and net.mouth is not None:
            wav = net.mouth.waveform(net.h_last, word=organ_word)
            vctl = None
            if getattr(net, 'out_voice', None) is not None:                   # (life 7A step 3) its voice controls: chosen from its state, tried out a little
                from livingnet.voice_shape import shape
                with torch.no_grad(): vctl = torch.sigmoid(net.out_voice(net.h_last)).numpy()
                vctl = [round(float(v), 3) for v in np.clip(vctl + self.rng.normal(0, self.voice_explore, 4), 0, 1)]; wav = shape(wav, vctl, self.rng)
            if wk > 0 and wav is not None: wav = wav * (1.0 - 0.6 * wk)                                 # (life 8) weak: a weaker voice
            vpic = picture_any(net.mouth, wave8k=wav)
            word, close = self.listener.hear(wav) if self.listener is not None else (None, 0.0)
        blocked = bool(free and self.home.cmd[0] > 0.1 and m['move'][0] < 0.02)   # (6A) it wanted forward and did not move (a wall, or held)
        lp = getattr(self.home, 'last_press', None); failpress = bool(lp is not None and not lp[2]); self.home.last_press = None
        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free), praised=bool(m.get('praised')), warned=bool(m.get('warned')),
                 blocked=blocked, asked=bool(word == 'on'), failpress=failpress)   # whose movement this moment was; praise heard
        if th is not None and '_wish' in th: net.note(wishPress=bool(th['_wish'][2]), chosePress=bool(cmd_own[2]), planned=bool(th['_wish'][2]) != bool(cmd_own[2]))   # (audit 2026-12-12) at every moment, also the first command after being carried   # (life 7 plan, step 1) what it wished, what it chose after thinking
        self.bumps = (self.bumps + [bool(m['check'].get('bump'))])[-10:]
        if free and not self.reflex and sum(self.bumps) >= 3: sgn = 1.0 if self.rng.random() < 0.5 else -1.0; self.reflex = [(0.0, 45.0 * sgn, False)] * 3 + [(0.4, 0.0, False)]; self.bumps = []
        reflexed = False
        if self.reflex and free: cmd = self.reflex.pop(0); reflexed = True                                      # (life 8) the reflex has the body for four moments: turn 135 degrees, then a step
        elif self.reflex: self.reflex = []
        if wk > 0: cmd = (cmd[0] * (1.0 - 0.7 * wk), cmd[1], cmd[2])                                  # (life 8) weak: it moves slower; at empty it hardly moves
        self.home.cmd = cmd; self.home.cmd_explore = bool(try_press) and not bool(cmd_own[2])   # (2026-12-12) a try-out press that CHANGED its choice: a press it chose itself stays its own win
        if hasattr(self.home, 'hand_cmd'): self.home.hand_cmd = hand                              # (life 9 step 1)
        self.hand = hand
        guess = getattr(self.listener, 'guess', None) if wav is not None else None
        if word is None and guess is not None and self.listener is not None: close = self.listener.closeness(wav, guess)   # the kind person: how much MORE like that word (not just similar)
        net.note(press=m['check'].get('press'), lamp=m['check'].get('lamp'), need=m['check'].get('need'), change=(m['check'].get('change') or None), who9=(m['check'].get('speech9') or {}).get('who'), turn9=(m['check'].get('speech9') or {}).get('turn'), ans9=(m['check'].get('speech9') or {}).get('ansLag'), reach=m['check'].get('reach'), held=(m['check'].get('hand') or {}).get('held'), posture=(m['check'].get('hand') or {}).get('posture'))   # (8B step 1, 5; life 9 step 1) the settled press record, the lamp change and the need closed this moment
        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0, bump=bool(m['check'].get('bump')), disc=float(ev.get('change', 0.0)), surp=float(self.prev_surprise), fed=bool(m['check'].get('fed')))   # (life 8) fed   # (7C) disc: a change it caused; surp: its surprise this moment   # (life 7A) bump: this moment it hit something it drove into   # (life 7A) the body of the moment; the nearest word and the word-specific closeness (the voice fix reads these)
        loud = bool(wav is not None and self.listener is not None and float(picture_any(net.mouth, wave8k=wav).mean()) >= self.listener.min_loud) if vpic is None else bool(float(vpic.float().mean()) >= getattr(self.listener, 'min_loud', 0.15))   # (6A call) loud enough to be a word
        level = float(vpic.float().mean()) / max(getattr(self.listener, 'min_loud', 0.15), 1e-6) if vpic is not None else 0.0   # (life 7A step 3) how loud against the listener's floor
        if hasattr(self.home, 'hear_robot'): self.home.hear_robot(word, guess, close, loud=loud, level=level)
        else: self.home.robot_said = word
        dec = {'free': bool(free), 'p': round(float(p), 3), 'u': round(float(u), 3), 'why': why, 'plan': (None if th is None else {'say': bool(th.get('say')) if 'say' in th else None, 'wish': [round(v, 2) if not isinstance(v, bool) else v for v in th['_wish']] if '_wish' in th else None, 'steps': th.get('steps')}),
               'try': bool(try_press), **({'intent': th['intent']} if th and th.get('intent') else {})}                                           # (life 7A step 2) the decision: its draw against its urge, what the planner wished, why it speaks
        self.home.last_guess = guess if (said and word is None and guess is not None) else None   # (life 12 W4) the parent answers the word its sound came closest to
        exe = {'cmd': [round(cmd[0], 2), round(cmd[1], 1), bool(cmd[2])], 'said': bool(said), 'word': word, 'guess': guess, 'wclose': round(float(close), 3) if guess is not None else None, 'loud': bool(loud), 'reflex': 'bump' if reflexed else None, 'nap': bool(napping)}   # the execution: what left its body and mouth
        if organ is not None: dec['organ'] = organ                                     # (life 12 W2/W3) what its organ said now, and whether it spoke it
        dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand); exe['tilt'] = round(tilt, 2); net.note(tilt=(m['check'].get('hand') or {}).get('tilt')); exe['vctl'] = vctl; exe['hand'] = [round(hand[0], 2), round(hand[1], 2), bool(hand[2])]; net.note(dec=dec, exe=exe, vctl=vctl, cried=bool(loud)); idx = len(net.diary['day']) - 1
        self.cons_id += 1; self.open.append([idx, lit_of(m), bool(cmd[2]) and free, bool(said), self.HORIZON, self.cons_id, 'self' if free else 'carrier']); net.note(cons={'id': self.cons_id, 'actor': 'self' if free else 'carrier', 'expires': idx + self.HORIZON, 'ctx': (self.home.situation() if hasattr(self.home, 'situation') else None)})   # (7B) a numbered chain with its actor and expiry   # the consequence comes later: light within HORIZON moments, a reply next moment
        if echo is not None and wav is not None and self.listener is not None: self.home.hear_echo(self.listener.closeness(wav, echo))   # each step closer: 'yes!'
        self.own = own_vec(cmd, said, hand); self.prev_voice = wav; self.home.babbling = bool(said)   # (life 9 step 3) the family answers in a pause after it stopped
        own = word or (self.listener.guess if (wav is not None and self.listener is not None) else None)   # (2026-12-12) the word its sound comes closest to (the listener's guess), understood or not; the hearing head is not its mouth
        self.prev_r = {'tick': t, 'act': a, 'sayP': round(p, 3), 'said': bool(said), 'word': word, 'own': own, 'why': why, 'close': close, 'wav': wav, 'cmd': cmd,
                'agency': net.agency(), 'free': free, 'think': th, 'feel': feel, 'feelEv': dict(self.body.last), 'dec': dec, 'exe': exe, 'cons': self.cons_last, 'energy': round(float(getattr(self.body, 'E', 1.0)), 3), 'rest': round(float(getattr(self.body, 'R', 1.0)), 3), 'nap': bool(napping)}
        return self.prev_r

    def _resolve(self, m, feel):
        from livingnet.body_state import lit_of
        """(life 7A step 2) the consequence of earlier moments, from what this moment brought: the family's reply to the LAST moment's sound
        (kind: yes / no / word / None), a bump, praise, the body now; and for each open chain whether the light came within 5 moments"""
        net = self.net; lit = lit_of(m); words = [w for w, who in (m.get('words') or []) if who == 0]
        kind = 'yes' if 'yes' in words else 'no' if 'no' in words else ('word' if words else None)
        last = None; keep = []
        for ch in self.open:
            idx, lit0, pressed, said, left, cid, actor = ch; came = lit > lit0 + 0.3
            d = net.diary.get('cons', []); c = dict(d[idx]) if idx < len(d) and d[idx] else {'id': cid, 'actor': actor, 'expires': idx + self.HORIZON}   # (7B) the record of that decision
            if left == self.HORIZON:                                        # the moment right after: reply, bump, praise, feel
                c.update({'reply': kind if said else None, 'bump': bool(m['check'].get('bump')), 'praise': bool(m.get('praised')), 'warn': bool(m.get('warned')), 'feel': [round(v, 2) for v in feel[:3]], 'lit': came}); last = c
                net.note_at(idx, cons=c)
            if came or left == 1:                                           # settled: the light came, or the chain expired
                c = dict(c); c['lit5'] = bool(came); c['after'] = self.HORIZON + 1 - left
                lp = m['check'].get('lamp'); c['by'] = (('self' if (lp and lp.get('by') == 'self') else 'other') if came else None)   # (8B step 1) who brought the light: the lamp record decides 'self'; a person, the world, or brightness without a lamp are 'other' (the 7C vocabulary) change here
                net.note_at(idx, cons=c)
            else: ch[4] -= 1; keep.append(ch)
        self.open = keep; return last
