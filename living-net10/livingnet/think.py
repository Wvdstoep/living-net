"""
think.py — thinking in ALL its senses (owner 2026-12-11: "an LLM thinks in one sense, text; our network needs thinking in all senses").

The brain way, in one core (no separate planner, no text):
  imagination   the same core runs a step on IMAGINED input: no senses come in, only its own command (efference copy) and a flag
                'imagined' (reality monitoring). From the imagined state its own heads read out what it would see (look, infrared),
                hear (ear), feel (body) and how near things would be (depth): a simulation in every sense. Trained at night:
                imagined next moment vs the real next moment it lived (forward model, like the cerebellum / predictive coding).
  inner speech  when it imagines speaking, its own voice (its mouth's sound through its own decoder) goes into its own ears
                inside, without sounding: it hears what it would say before it says it.
  worth         out_value: will something good happen within the next moments (the light came on - its own pixels got much
                brighter - or a person said 'yes' to its sound). Learned at night on lived AND imagined moments.
  pondering     thinking steps without new input; out_halt says 'thought enough?' (PonderNet, Banino et al. 2021): trained so that
                extra steps are used where they make its picture of the hidden senses better, with a cost per step (time).
  planning      after thinking, candidate commands (its own wish + turns, forward, press, wait; and speak / stay quiet) are tried in its
                head two steps ahead; the one with the highest imagined worth is done (model-based planning, as in Dreamer/MuZero, but
                in the network's own senses).
Not carried on: thoughts decide this moment's act and voice; the next moment starts again from what it perceived.
"""
import math, numpy as np, torch, torch.nn.functional as F
GOOD9 = ('lift', 'in', 'put', 'stack', 'open', 'close', 'fill', 'play', 'fall', 'topple', 'out')   # (life 9 step 2) effects of its own hand that count as good

K_PONDER, COST, PRIOR = 3, 0.02, 0.5
NOWN = 8                                                                # (life 9 step 1) the width of the efference copy (net5.OWN)
MIND_MARGIN = 0.05                                                      # how much better another imagined move must be than its first wish
INTENT_W, INTENT_DECAY, INTENT_LEN, INTENT_FRESH = 0.08, 0.95, 40, 6     # (life 10 D2) the wish before a carry survives it: a bonus on that wish that fades by 0.95 a free moment, gone after 40; the wish counts if it was at most 6 free moments old at the lift

def intent_note(net, free, choice=None, h1c=None):
    """(life 10 D2) every lived moment, after plan(): keeps the last free wish that went somewhere (a move, a press or a reach); on the first carried moment
    that wish becomes the intention (with the state it imagined after the move); once put down, plan() tries it as one more candidate with a fading bonus.
    A carry while nothing was wished (it stood still) leaves no intention."""
    n = len(net.diary['day']); it = getattr(net, 'intent', None)
    if free:
        if it is not None:
            if it.get('carried'): it['carried'] = False; it['age'] = 1; it['down'] = n       # put down now (plan() already tried the wish at age 0 this moment): the kept wish lives from here
            else:
                it['age'] += 1
                if it['age'] >= INTENT_LEN: net.intent = None
        if choice is not None and (abs(float(choice[0])) > 0.1 or bool(choice[2]) or (len(choice) > 4 and float(choice[4]) > 0.5)):
            net.last_free = {'cmd': tuple(choice), 'h1': None if h1c is None else h1c.detach().clone(), 'n': n}
    else:
        if it is None or not it.get('carried'):                                              # lifted now
            lf = getattr(net, 'last_free', None)
            net.intent = {'cmd': lf['cmd'], 'h1': lf['h1'], 'carried': True, 'age': 0, 'lift': n, 'wishAt': lf['n']} if lf is not None and n - lf['n'] <= INTENT_FRESH else None
            net.last_free = None

def own_of(fwd, turn, press, posture=1.0, reach=0.0, grasp=False, said=False):
    """(life 9 step 1) the efference copy of a command: move, press, said, and the hand (posture, reach, grasp)"""
    return [fwd * 2, 0.0, turn / 30, 1.0 if press else 0.0, 1.0 if said else 0.0, float(posture if posture is not None else 1.0), float(reach), 1.0 if grasp else 0.0]

def imag_P(net, B, own=None, sound=None):
    """the input of an imagined step: nothing perceived; its own command; its inner voice in its ears (inner speech)"""
    P = net._pack([{'look': None, 'voices': [], 'cell': -1, 'hour': None, 'body': None} for _ in range(B)])
    P['imag'] = torch.ones(B, 1)
    if getattr(net, 'hold', None) is not None and getattr(net, 'word_in', True): P['hold_id'][:] = int(net.hold[0]); P['hold_age'][:] = float(net.hold[1])   # (7B) it imagines with the word still in mind; (13 Dec leak fix) never under SOUND ONLY: _pack cleared it, this put it back
    if own is not None: from .net5 import own_pad; P['own'] = torch.as_tensor(np.stack([own_pad(o) for o in own])).view(B, -1); P['own_on'] = torch.ones(B)   # (life 9 step 1) older 5-wide copies padded
    if sound is not None:
        k = [b for b in range(B) if sound[b] is not None]
        if k: P['sound'] = P['sound'].index_copy(0, torch.tensor(k), torch.stack([sound[b] for b in k])); P['sound_on'][k] = 1
    return P

def imagine(net, h, own=None, sound=None):
    return net._step(h, imag_P(net, h.shape[0], own, sound))[0]

@torch.no_grad()
def inner_wave(net, h):
    """the sound of its inner voice for state(s) h (8 kHz, -1..1), made by its own mouth and learned decoder, no polishing (fast)"""
    if net.mouth is None or getattr(net.mouth, 'version', 1) != 2: return None
    return net.mouth.voc(net.mouth(h))

@torch.no_grad()
def inner_voice(net, h, w=None):
    """its own voice for state(s) h, heard by its own ears inside (no sound goes out) -> ear vectors (B, d_sound)"""
    if net.mouth is None or net.ears is None or getattr(net.mouth, 'version', 1) != 2: return None
    w = inner_wave(net, h) if w is None else w
    w16 = (w.clamp(-1, 1) * 12000).repeat_interleave(2, 1)                           # 8 -> 16 kHz, close to its ears
    return net.ears([torch.stack([x, x]).numpy().astype(np.int16) for x in w16])

# ------------------------------------------------------------------ night
UNDO = {'close': 'open', 'open': 'close', 'out': 'in', 'in': 'out'}                   # (audit 14 Dec) a change that only undoes its own change of a moment ago is no new effect

def _first_today(net, i, c, loop=10):
    """(audit 14 Dec) a sustained useful effect counts once per opportunity: the first own change of this kind on this thing today; not the undoing of its own
    change on the same thing within `loop` moments (open-close, in-out). A memo per day on the net (rebuilt when the day changes)."""
    d = net.diary; day = d['day'][i]; memo = getattr(net, '_good9', None)
    if memo is None or memo[0] != day or memo[2] != len(d['day']):
        lo = i
        while lo > 0 and d['day'][lo - 1] == day: lo -= 1
        hi = i
        while hi + 1 < len(d['day']) and d['day'][hi + 1] == day: hi += 1
        first, recs = {}, []
        ch = d.get('change', [])
        for j in range(lo, hi + 1):
            for x in (ch[j] if j < len(ch) and ch[j] else []):
                if x.get('by') != 'self': continue
                key = (x.get('thing'), x.get('kind')); first.setdefault(key, j); recs.append((j, x.get('thing'), x.get('kind')))
        memo = (day, first, len(d['day']), recs); net._good9 = memo
    first, recs = memo[1], memo[3]; key = (c.get('thing'), c.get('kind'))
    if first.get(key) != i: return False
    undo = UNDO.get(c.get('kind'))
    if undo and any(i - loop <= j < i and t == c.get('thing') and k == undo for j, t, k in recs): return False
    return True

def _self_dark(net, i, back=12):
    """(life 10 R5) did its own hand put the lamp out within `back` moments of the same day before i: then the 'dark' need that closes now was self-made, no relief to reward"""
    d = net.diary; lamps = d.get('lamp'); day = d['day'][i]
    if not lamps: return False
    for j in range(max(0, i - back), i):
        if d['day'][j] != day: continue
        lp = lamps[j] if j < len(lamps) else None
        if isinstance(lp, dict) and lp.get('by') == 'self' and not lp.get('on'): return True
    return False


def _good(net, i):
    """did something good happen at diary moment i: the light came on (brighter than the moment before), or 'yes' to its sound"""
    d = net.diary; N = len(d['day'])
    if i <= 0 or i >= N or d['day'][i] != d['day'][i - 1]: return 0.0
    a, b = net._rec(i - 1), net._rec(i)
    lp = b.get('lamp') if isinstance(b, dict) else None
    rc = b.get('reach') if isinstance(b, dict) else None
    if rc and rc.get('lifted') and rc.get('by') == 'self' and _first_today(net, i, {'thing': rc.get('thing'), 'kind': 'lift'}): return 1.0   # (life 9 step 1) its own hand lifted the thing it reached for; (life 10 R5) once per thing and day, like every other change
    ch = b.get('change') if isinstance(b, dict) else None
    if ch and any(c.get('by') == 'self' and c.get('kind') in GOOD9 and _first_today(net, i, c) for c in ch): return 1.0   # (life 9 step 2) its own hand changed a thing; (audit 14 Dec) once per thing and kind a day, and no open-close loop
    if hasattr(net, '_settled') and net._settled(i):                           # (8B step 1) a settled day: a lamp that went on IS the good thing; brightness alone is only a sense
        if lp and lp.get('on'): return 1.0
    elif net._brighter(a, b): return 1.0
    nds = (b.get('needsClosed') or ([b.get('need')] if b.get('need') else [])) if isinstance(b, dict) else []
    if any(nd and nd.get('how') in ('self', 'helped') and not (nd.get('kind') == 'dark' and _self_dark(net, i)) for nd in nds): return 1.0   # (8B step 5) a need resolved, once, at the moment it closed (audit 14 Dec: any of those closed this moment); (life 10 R5) not a dark it made itself
    if hasattr(net, '_dv') and net._dv('fed', i) > 0: return 1.0                  # (audit 13 Dec) the milk came (a person's, or the bottle at the fridge)
    if hasattr(net, '_relief') and net._relief(a, b, dD=0.15): return 1.0      # (life 7A step 9) it felt better: less need, less pain
    if a.get('said') and net._reply(b)[0] == 'yes' and not (hasattr(net, '_settled') and net._settled(i)):   # (life 7A step 9) 'yes' is good when something came of it: the light within 5, or relief; (8B step 5) on settled days 'yes' alone leaves the need open
        return 1.0 if (net._lit_ahead(i - 1) or (hasattr(net, '_relief') and net._relief(a, b))) else 0.0
    return 0.0

K_CONS, G_HORIZON, G_GAMMA = 5, 8, 0.8                                 # (audit 13 Dec) consequences: the imagination is rolled 5 lived commands ahead; worth looks 8 moments ahead, discounted

def _G(net, i, k=G_HORIZON, gamma=G_GAMMA):
    """worth target: something good within moments i .. i+k (same day), nearer counting more (gamma per moment)"""
    d = net.diary; N = len(d['day']); g = 0.0
    for j in range(i, min(N, i + k + 1)):
        if d['day'][j] != d['day'][i]: break
        if _good(net, j): g = max(g, gamma ** (j - i))
    return float(g)

def _fill(net, hh, P, hide):
    """how well a state fills in what is hidden from it now (per moment): look, place, sound"""
    B = hh.shape[0]; L = torch.zeros(B); n = torch.zeros(B)
    ml = hide['look'] & (P['looks'].abs().sum(1) > 0)
    if ml.any(): L[ml] += 1 - F.cosine_similarity(net.out_look(hh[ml]), P['looks'][ml], dim=1); n[ml] += 1
    mp = hide['place'] & (P['cells'] >= 0)
    if mp.any(): L[mp] += F.cross_entropy(net.out_place(hh[mp]), P['cells'][mp], reduction='none') / 3; n[mp] += 1
    if 'sound' in hide:
        ms = hide['sound'] & (P.get('sound_seen', P['sound_on']) > 0)
        if ms.any(): L[ms] += 1 - F.cosine_similarity(net.out_sound(hh[ms]), P['sound'][ms].detach(), dim=1); n[ms] += 1
    return L, n > 0

def think_loss(net, h, P, hide, recs, nxt, idx=None):
    """worth of lived moments; pondering (PonderNet) on the hidden senses; and the imagined next moment (checked next tick)"""
    B = h.shape[0]; total = torch.zeros(())
    G = torch.tensor([_G(net, i) for i in idx]) if idx is not None else None
    if G is not None: total = total + F.binary_cross_entropy_with_logits(net.out_value(h)[:, 0], G, pos_weight=torch.tensor(5.0))
    # pondering: K thinking steps with nothing coming in; halt says when it has thought enough
    hs = [h]; hk = h
    for _ in range(K_PONDER): hk = imagine(net, hk); hs.append(hk)
    Ls, okm = zip(*[_fill(net, x, P, hide) for x in hs]); ok = okm[0]
    if ok.any():
        lam = [torch.sigmoid(net.out_halt(x[ok]))[:, 0] for x in hs[:-1]]; p, rest = [], torch.ones(int(ok.sum()))
        for l in lam: p.append(rest * l); rest = rest * (1 - l)
        p.append(rest); p = torch.stack(p, 1)                                          # (b, K+1): where it stops
        Lk = torch.stack([L[ok] for L in Ls], 1)
        prior = torch.tensor([PRIOR * (1 - PRIOR) ** k for k in range(K_PONDER)] + [(1 - PRIOR) ** K_PONDER])
        kl = (p * (torch.log(p + 1e-8) - torch.log(prior))).sum(1)
        total = total + ((p * Lk).sum(1) + 0.01 * kl + COST * (p * torch.arange(K_PONDER + 1).float()).sum(1)).mean()
    # imagination: from this state and the command it really gave (efference copy, seen at the next moment), imagine the next moment
    own = [nxt[b].get('own') if nxt[b] is not None else None for b in range(B)]; has = torch.tensor([o is not None for o in own])
    if not has.any(): return total, None
    snd = [None] * B
    sb = [b for b in range(B) if has[b] and recs[b].get('said')]
    if sb:
        iv = inner_voice(net, h[sb].detach())
        if iv is not None:
            for j, b in enumerate(sb): snd[b] = iv[j]
    hi = imagine(net, h, [o if o is not None else [0.0] * NOWN for o in own], snd)
    Gn = torch.tensor([_G(net, i + 1) for i in idx]) if idx is not None else None
    cw = getattr(net, 'cons_w', 0.5)
    if idx is not None and cw > 0:                                        # (audit 13 Dec) CONSEQUENCES: from the imagined next moment, keep imagining along the commands it then really gave;
        d = net.diary; ol = d.get('own', []); dd = d['day']; N = len(dd); fl = d.get('feel', []); hk = hi; Lc = torch.zeros(()); nc = 0   # at each step its worth and feelings must match what it then lived
        for k in range(2, K_CONS + 1):
            ok = torch.tensor([bool(has[b]) and i + k < N and i + k < len(ol) and ol[i + k] is not None and dd[i + k] == dd[i] for b, i in enumerate(idx)])
            if not ok.any(): break
            own_k = [np.asarray(ol[i + k], np.float32).flatten()[:NOWN].tolist() if ok[b] else [0.0] * NOWN for b, i in enumerate(idx)]
            hk = imagine(net, hk, own_k)
            Gk = torch.tensor([_G(net, i + k) if ok[b] else 0.0 for b, i in enumerate(idx)])
            Lc = Lc + F.binary_cross_entropy_with_logits(net.out_value(hk[ok])[:, 0], Gk[ok], pos_weight=torch.tensor(5.0))
            fk = [(b, i + k) for b, i in enumerate(idx) if ok[b] and i + k < len(fl) and fl[i + k] is not None]
            if fk and getattr(net, 'out_feel', None) is not None: Lc = Lc + F.smooth_l1_loss(torch.sigmoid(net.out_feel(hk[[b for b, _ in fk]])), torch.tensor([list(fl[j])[:3] for _, j in fk], dtype=torch.float32))
            nc += 1
        if nc:
            Lc = cw * Lc / nc; total = total + Lc
            if hasattr(net, '_part'): net._part('cons', Lc)
    return total, (hi, has, Gn)

def think_imag_loss(net, hp, P, recs):
    """the imagined moment vs the moment it then really lived, in every sense; and the worth of the imagined moment"""
    hi, has, Gn = hp; total = torch.zeros(())
    def m(x): return has & x
    ml = m(P['looks'].abs().sum(1) > 0)
    if ml.any(): total = total + (1 - F.cosine_similarity(net.out_look(hi[ml]), P['looks'][ml].detach(), dim=1)).mean()
    ms = m(P.get('sound_seen', P['sound_on']) > 0)
    if ms.any(): total = total + (1 - F.cosine_similarity(net.out_sound(hi[ms]), P['sound'][ms].detach(), dim=1)).mean()
    mi = m(P.get('ir_seen', P['ir_on']) > 0)
    if mi.any(): total = total + (1 - F.cosine_similarity(net.out_ir(hi[mi]), P['irl'][mi].detach(), dim=1)).mean()
    mn = m(P.get('near_seen', P['near_on']) > 0)
    if mn.any(): total = total + (net.out_near(hi[mn]) - P['near'][mn]).abs().mean()
    mb = m(P.get('body_seen', P['body_on']) > 0)
    if mb.any(): total = total + 0.2 * F.mse_loss(net.out_body(hi[mb]), P['body'][mb])
    if Gn is not None and has.any(): total = total + F.binary_cross_entropy_with_logits(net.out_value(hi[has])[:, 0], Gn[has], pos_weight=torch.tensor(5.0))
    return total

# ------------------------------------------------------------------ day
@torch.no_grad()
def ponder(net, h, rng, most=K_PONDER, sample=True):
    """think without new input until it has thought enough -> (state, steps, halts)"""
    hk, halts = h[None], []
    for k in range(most):
        lam = float(torch.sigmoid(net.out_halt(hk))[0, 0]); halts.append(round(lam, 3))
        if (rng.random() < lam) if sample else lam >= 0.5: return hk[0], k, halts
        hk = imagine(net, hk)
    return hk[0], most, halts

CANDS = [(None, None, None), (0.4, -45.0, False), (0.4, -15.0, False), (0.4, 15.0, False), (0.4, 45.0, False), (0.0, 0.0, True), (0.0, 0.0, False),
         (-0.4, 0.0, False), (0.0, 0.0, False, 1.0, 1.0, True), (0.0, 0.0, False, 1.0, 0.0, False), (0.0, 0.0, False, 0.0, 0.0, None), (0.0, 0.0, False, 1.0, 0.0, None)]   # (life 9 step 1) back; reach and grasp; let go; sit; stand

@torch.no_grad()
def full_cmd(c, posture=1.0):
    """(audit 14 Dec) one complete command everywhere: (fwd, turn, press, posture, reach, grasp); a three-field move keeps the posture given, reaches nothing, keeps its grip (None)"""
    c = tuple(c)
    if len(c) >= 6: return (float(c[0]), float(c[1]), bool(c[2]), float(c[3]) if c[3] is not None else float(posture), float(c[4] or 0.0), (None if c[5] is None else bool(c[5])))
    return (float(c[0]), float(c[1]), bool(c[2]), float(posture), 0.0, None)

def plan(net, h, wish, move=True, speak=True, explain=False):
    """try commands in its head, two steps ahead (the second as it would then wish), and its voice: speak or stay quiet.
    wish: its own act() command (fwd, turn, press[, posture, reach, grasp]). -> chosen (fwd, turn, press, posture, reach, grasp), say (bool or None), what it imagined"""
    out = {}
    def worth(own, snd=None):
        B = len(own); hb = h[None].repeat(B, 1); h1 = imagine(net, hb, own, snd)
        a = net.out_act(h1); own2 = [own_of(float(a[b, 0]) / 2, float(a[b, 2]) * 30, float(a[b, 3]) > 0, float(a[b, 6]), float(torch.sigmoid(a[b, 7])), float(a[b, 8]) > 0) for b in range(B)]   # (life 10 D4) reach as a probability, like act()
        h2 = imagine(net, h1, own2); v1, v2 = torch.sigmoid(net.out_value(h1))[:, 0], torch.sigmoid(net.out_value(h2))[:, 0]; v = torch.maximum(v1, 0.9 * v2)
        fp, lp = bool(getattr(net, 'feel_plan', False)), bool(getattr(net, 'learn_plan', False))   # (life 9B, 14 Dec) two gates: the need forecast and the learning forecast, each used only while it beats 'no change'
        if (fp or lp) and getattr(net, 'out_dfeel', None) is not None:   # (7B.6) what each command would do to its need and contact, as it forecasts it
            df = torch.tanh(net.out_dfeel(torch.cat([hb, torch.as_tensor(np.asarray(own, np.float32)).view(B, -1)], 1))) / getattr(net, 'dfeel_scale', 5.0)
            nf = df.shape[1] // 2; gain = torch.zeros(B); w4 = 0.5 if getattr(net, 'feel_gate', {}).get('open4', True) else 0.0   # (life 10 D3) the +4 half counts only while it beats 'no change' on held segments
            if fp: gain = gain - (df[:, 0] + w4 * df[:, nf]) - 0.5 * (df[:, 1] + w4 * df[:, nf + 1]) - getattr(net, 'bored_w', 0.5) * (df[:, 3] + w4 * df[:, nf + 3])   # (life 8 audit) S is the CONTACT NEED: less of it is the gain; 7C added it with the wrong sign
            if lp and nf >= 8: gain = gain + getattr(net, 'learn_w', 0.4) * (df[:, 7] + 0.5 * df[:, nf + 7])   # (life 9 step 6) learning ahead: worth more; below the hunger weight, so it wins over mild hunger, never over strong
            if fp and nf >= 7: gain = gain - getattr(net, 'hunger_w', 0.5) * (df[:, 4] + w4 * df[:, nf + 4]) - getattr(net, 'stress_w', 1.0) * (df[:, 5] + w4 * df[:, nf + 5]) - getattr(net, 'tired_w', 0.3) * (df[:, 6] + w4 * df[:, nf + 6])   # (life 8) hunger, stress and tiredness ahead: worth less
            v = v + net.feel_plan_w * gain; out['feelGain'] = [round(float(x), 3) for x in gain]   # (7C) D,S,A,B at +1 then +4: less need, more contact, less boredom
        return v, h1
    wish = full_cmd(wish); choice = wish                                   # (audit 14 Dec) six fields in, six fields out, through every caller
    if move:
        cs = [wish if c[0] is None else full_cmd(c, wish[3]) for c in CANDS]
        it = getattr(net, 'intent', None); use_it = it is not None and it.get('cmd') is not None   # (move=True: it is free now, whatever intent_note last saw)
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
        out['_hc'] = h1[j].detach()                                      # (life 10 D2) the state it imagines after the chosen move (intent_note keeps it at a lift)
        out['near'] = [round(float(x), 3) for x in net.out_near(h1[j:j + 1])[0].view(8, 8)[3:5].mean(0)]   # how near things would be, after the chosen move
        if explain: out['_h1'], out['_j'] = h1, j                       # what it imagined after each move (school/thoughts.py reads it out for the viewer)
    say = None
    if speak:
        w = inner_wave(net, h[None]); iv = inner_voice(net, h[None], w) if w is not None else None
        if iv is not None:
            if explain: out['_wave'] = w[0].clamp(-1, 1).numpy()            # the inner speech it heard in its head
            v, _ = worth([own_of(*choice, said=True), own_of(*choice, said=False)], [iv[0], None])
            out['vSay'], out['vQuiet'] = round(float(v[0]), 3), round(float(v[1]), 3); say = bool(v[0] > v[1] + 0.02)
    if explain and '_wave' not in out:                                  # no speaking weighed: still keep the sound of its inner voice while it thinks
        w = inner_wave(net, h[None])
        if w is not None: out['_wave'] = w[0].clamp(-1, 1).numpy()
    return choice, say, out
