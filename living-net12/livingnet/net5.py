"""
net5.py — LivingNet N5: ONE brain for every sense (living-net MAIN GOAL 1-3 and 6; N3b; N5 space, time, sound, focus).

Every tick, all senses go into ONE core (a recurrent state). A sense that is not there is switched off, never a different net:
    look    the born eye's vector (DINOv2 gaze)
    voices  every sound stream it hears now: who (a voice it can tell apart), how LOUD (falls with distance), from WHERE
            (left/right and front/back, as two ears give) and the words in it. FOCUS picks the stream it listens to: the
            focused words go fully into the state and the memory, the rest only faintly (as a person watching TV hears the
            room's talk without taking it in). Where to focus is learned: the stream whose words fit what it sees.
    body    what its body feels (devices.body_vector): its own movement since the last tick as legs/wheels feel it (forward,
            sideways, turn) + the inner ear (IMU: acceleration, turning, shake). From this and the landmarks it sees, the
            core keeps its OWN sense of where it is. No position is given (no GPS, no AR map).
    depth   its OWN nearness map from its two eyes (stereo.py), when it has two eyes. With one eye (the phone) a device's
            depth is only a TEACHER at night: the core learns to see depth in the look itself (depth_from_look).
Actions:   act() says where it wants its body to go (forward, sideways, turn) and where to look next (gaze); a body adapter
           (bodies.py: wheels, omni wheels, legs, a pan-tilt head) turns that into motors. It first learns them from what its
           body did next (the person carrying it), later from its own goals.
    place   (optional, for comparison only) a given position cell — the 'GPS' a human does not have
    clock   the hour of the day
    sound   its OWN ears on the raw waveform (livingnet/ear.py): what it hears (learned from nothing) + how loud and from
            which side (the inner-ear cues). Hidden at night like the other senses: hearing the kettle must fill in its look
            and its word, and seeing it must fill in what it will hear. The core's night losses flow into the ear too.
The day:   weights frozen; the day memory (N3 + N3b kinds, habituation alpha) binds the FOCUSED words to the look at once;
           every tick goes in the diary with every stream and how much it was focused on.
The night: replay windows of the diary; in each tick some senses are hidden and the core must fill them in from the rest
           (the word from the look, the look from where it walked and what it hears, the place from the word and hour).
           Where nobody named a look, the memory's own name for it stands in (self-labelling; never the truth).
           A night that does worse on held-back windows than the weights it started from is rolled back.
Recall:    what it focused on comes back by itself (gist); what it only half heard comes back when cued (recall(cue)).
A self:    one file: weights + memory + diary + state + age.
"""
import copy
import math, random, collections, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from .kinds import Kinds
from .model import Tick
from .ear import Ear, ear_loss
from .eye import Eye, to_input, views as eye_views, vicreg as eye_vicreg

def eye_ssl(eye, imgs, g):
    a, b = eye_views(imgs, eye.size, g), eye_views(imgs, eye.size, g)
    return eye_vicreg(eye.proj(eye(a).mean(1)), eye.proj(eye(b).mean(1)))[0]

CELL = 0.5

def pool_depth(dm, g=8):
    """a device's depth map (any size, metres, nan/0 = unknown) -> G x G grid (nan where nothing is known)"""
    a = np.asarray(dm, np.float32).copy(); a[~(a > 0)] = np.nan; H, W = a.shape
    ys, xs = np.linspace(0, H, g + 1).astype(int), np.linspace(0, W, g + 1).astype(int)
    out = np.full((g, g), np.nan, np.float32)
    for i in range(g):
        for j in range(g):
            c = a[ys[i]:max(ys[i] + 1, ys[i + 1]), xs[j]:max(xs[j] + 1, xs[j + 1])]
            if np.isfinite(c).any(): out[i, j] = np.nanmedian(c)
    return out
SENSES = ('look', 'words', 'place', 'clock', 'body', 'sound', 'depth', 'ir')
OWN = 8                                                                  # its own command last moment: forward, sideways, turn, press, said (efference copy); (life 9 step 1) + posture, reach, grasp
from .body_state import FEEL, FEEL8
HAND = 6                                                                 # (life 9 step 1) posture, reach, grasp (what the body did), hand contact, load, rear contact
TILT_I = 11 + HAND + FEEL                                                # (life 10 D6b) the eye's tilt (down > 0, radians) is felt too: the last body column
BODY, G = 11 + HAND + FEEL + 1, 8                           # body sense: move 4 (forward, sideways, turn, press) + balance 7 + hand 6 + (life 7A) felt body D,S,A,g + (life 10 D6b) tilt; depth G x G
NV = 16                                                     # voices it can tell apart (until its own ears hear timbre itself)


def body_pad(v):
    """(life 9 step 1) a body vector of an older self (11 + FEEL: no hand) gets the hand's zero columns in the middle, so the felt body keeps its place"""
    a = np.asarray(v, np.float32).flatten()
    if len(a) == 11 + FEEL8: a = np.concatenate([a[:11], np.zeros(HAND, np.float32), a[11:]])
    if 11 + HAND <= len(a) < BODY: a = np.concatenate([a, np.zeros(BODY - len(a), np.float32)])   # (life 9 step 6) a page without the later feelings (L): zero
    return a

CHANGE_K = ('none', 'lift', 'place', 'open', 'sound')                     # (life 10 D7) what its own hand changes next, in five classes
_CHMAP = {'lift': 1, 'put': 2, 'in': 2, 'stack': 2, 'on': 2, 'drop': 2, 'fall': 2, 'release': 2, 'give': 2, 'out': 2, 'topple': 2, 'transfer': 2, 'nudge': 2, 'spill': 2, 'open': 3, 'close': 3, 'play': 4, 'fill': 4, 'squeak': 4}
def change_class(recs):
    """(life 10 D7) the class of the first change its own hand made in a moment's change records (0: none)"""
    for r in (recs or []):
        if isinstance(r, dict) and r.get('by') == 'self' and r.get('kind') in _CHMAP: return _CHMAP[r['kind']]
    return 0
def hand_rule(own):
    """(life 10 D7) the yardstick without a brain: reach and grasp -> a lift, else nothing"""
    o = own_pad(own); return 1 if (len(o) >= 8 and o[6] > 0.5 and o[7] > 0.5) else 0

def own_pad(v):
    """(life 9 step 1) an efference copy of an older self (5 wide: no hand) gets standing, no reach, no grasp"""
    a = np.asarray(v, np.float32).flatten()
    if len(a) == 5: return np.concatenate([a, np.array([1.0, 0.0, 0.0], np.float32)])
    return a

class Home:
    """a box in metres cut into CELL x CELL cells (only for the optional given place, and for scoring)"""
    def __init__(self, x0=-2.0, y0=-2.0, x1=14.0, y1=10.0):
        self.x0, self.y0 = x0, y0; self.nx, self.ny = int(math.ceil((x1 - x0) / CELL)), int(math.ceil((y1 - y0) / CELL)); self.n = self.nx * self.ny
    def cell(self, x, y):
        i = min(self.nx - 1, max(0, int((x - self.x0) / CELL))); j = min(self.ny - 1, max(0, int((y - self.y0) / CELL))); return j * self.nx + i
    def centre(self, c): return self.x0 + (c % self.nx + 0.5) * CELL, self.y0 + (c // self.nx + 0.5) * CELL


def clock(h):
    """the clock sense: the hour as four rhythms of the day (24, 12, 8 and 6 hours)"""
    a = 2 * math.pi * h / 24; return [f(k * a) for k in (1, 2, 3, 4) for f in (math.sin, math.cos)]


def voice(words, who=0, loud=1.0, pan=0.0, front=1.0):
    """one sound stream as two ears get it: who, how loud, from where (pan -1 left .. 1 right; front 1 ahead .. -1 behind)"""
    return {'words': list(words or []), 'who': int(who), 'loud': float(loud), 'pan': float(pan), 'front': float(front)}


class Memory3(Kinds):
    def name_of(self, looks, chunk=256):
        """the memory's own name for each look: its best word if one is bound there, else -1"""
        out = []
        for i in range(0, len(looks), chunk):
            S = self.words_for(looks[i:i + chunk]); best, w = S.max(1); out.append(torch.where(best > 0.5, w, torch.full_like(w, -1)))
        return torch.cat(out) if out else torch.zeros(0, dtype=torch.long)


TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl', 'hold', 'odo', 'disc', 'surp', 'fed', 'cried', 'press', 'lamp', 'need', 'reach', 'held', 'posture', 'change', 'who9', 'turn9', 'ans9', 'memo', 'tilt', 'cellLabel', 'memoCell', 'memoP', 'tok')   # (life 10 R2) the true cell as a teacher, the memory's address = its own guess, and how sure   # (life 8) fed, cried   # (life 10 D1) memo: what it remembered of this place when it came   # (8B step 1) press record, lamp change
PLACE_SURE = 0.5                                                          # (life 10 R2) the memory is addressed only when the place guess is at least this sure
GAZE_COST, TILT_MAX = 0.05, 1.0                                          # (life 10 D6) the gaze: copy the tilt it had when its hand was at work; a small pull toward looking ahead elsewhere
MEMO_RAW, MEMO_DIM, MEMO_A, MEMO_DAYS = 6, 32, 0.15, 30.0                 # (life 10 D1) the memory per place of what the hand and the ears met there: 6 raw columns (contact, load, lift, sound heard, days since, how often) + the ear vector; read into the core through memb
ODO_DIM, ODO_SCALE = 16, (10.0, 10.0, 10.0, 12.0)                       # (7B.7) the odometer: summed forward, sideways, turn (body units) and moments since the eyes closed, scaled
HOLD_DIM, HOLD_DECAY, HOLD_MAX = 16, 0.85, 12                           # (7B) the word it holds in mind: fades by 0.85 a moment, gone after 12   # (life 7A step 2) the three records of a moment   # (life 7A) feel: D,S,A,g of the moment; guess/wclose: the listener's nearest word and how much more like it

NF = 8                                                       # (life 8) the feelings the change forecast covers: D, S, A, B, H, T, Y

def _f4(f):
    """(7C) D, S, A, B (life 8: and H hunger, T stress, Y tiredness) of a felt-body page (older pages without them: 0)"""
    f = list(f); return np.asarray([f[0], f[1], f[2], f[5] if len(f) > 5 else 0.0, f[6] if len(f) > 10 else 0.0, f[7] if len(f) > 10 else 0.0, f[10] if len(f) > 10 else 0.0, f[11] if len(f) > 11 else 0.0], np.float32)   # (life 9 step 6) + L learning


class LivingNet5(nn.Module):
    def __init__(self, V, d_eye=384, home=None, alpha=0.25, seed=1, kinds_every=10, d_sound=64, H=256, steps=60, window=4, burn=0, batch=64,
                 carry=None, lr=2e-3, ear_dim=64, ears=None, ear_w=0.05, eyes=None, eye_w=0.05, stereo=None, stereo_w=0.5, reward_w=5.0, acuity=None, blind=0.0, mouth=False, mouth_w=0.3, talk=False, think=False, think_w=0.5, word_in=True, **mem):
        if ears is not None: d_sound = ears.d_out
        if eyes is not None: d_eye = eyes.d                                   # its own eye on raw pixels (eye.py), inside the network
        super().__init__(); self.reward_w, self.acuity, self.blind = reward_w, acuity, blind; self.ears, self.ear_w, self.eyes, self.eye_w, self.stereo, self.stereo_w = ears, ear_w, eyes, eye_w, stereo, stereo_w; self.V, self.d_eye, self.d_sound, self.H, self.alpha, self.home = V, d_eye, d_sound, H, alpha, home or Home(); C = self.home.n
        self.steps, self.window, self.burn, self.batch, self.kinds_every = steps, window, burn, batch, kinds_every
        self.carry = (window + burn >= 8) if carry is None else carry           # does the state run on from tick to tick in the day?
        # the senses in
        self.eye = nn.Linear(d_eye, 128); self.wemb = nn.Embedding(V, 128)
        self.vemb = nn.Embedding(NV, 32); self.skey = nn.Linear(32 + 3, 64); self.focus_q = nn.Linear(H + 128, 64)
        self.pemb = nn.Embedding(C, 32); self.cemb = nn.Linear(8, 32); self.bemb = nn.Linear(BODY, 32); self.ear = nn.Linear(d_sound, ear_dim); self.ear_dim = ear_dim; self.demb = nn.Linear(G * G, 64); self.iremb = nn.Linear(d_eye, 64)
        self.talk = talk; self.yes_word = None; self.no_word = None                                # talk: it feels its own commands, knows when a movement is its own, decides to speak
        if talk:
            self.oemb = nn.Linear(OWN, 32); self.out_agency = nn.Linear(H, 1); self.out_say = nn.Linear(H, 1)
            with torch.no_grad(): self.out_say.bias.fill_(-3.0)                 # born mostly quiet; it speaks more where speaking works
            self.hemb = nn.Embedding(V, HOLD_DIM)                              # (7B) the held word
        self.odemb = nn.Linear(4, ODO_DIM); self.odo = None                  # (7B.7) the odometer while the eyes are closed
        self.d_memo = MEMO_RAW + d_sound; self.memb = nn.Linear(self.d_memo, MEMO_DIM)   # (life 10 D1) the place memory, read into the core
        self.memo, self.memo_n, self.memo_day = torch.zeros(C, self.d_memo), torch.zeros(C), torch.full((C,), -1.0)
        self.think, self.think_w = think, think_w                            # think: the same core runs on IMAGINED senses (livingnet/think.py)
        if think: self.out_value = nn.Linear(H, 1); self.out_halt = nn.Linear(H, 1)   # worth (something good is coming) and 'thought enough?'
        self.core = nn.GRUCell(128 + 128 + 64 + 32 + 32 + 32 + ear_dim + 64 + 64 + len(SENSES) + (33 if talk else 0) + (1 if think else 0) + (HOLD_DIM + 1 if talk else 0) + ODO_DIM + 1 + MEMO_DIM + 1, H)   # ONE state for all of them   # (7B) + the held word, last
        # the senses filled in, from that one state
        self.out_words = nn.Linear(H, V); self.out_who = nn.Linear(H, 4); self.out_turn = nn.Linear(H, 3); self.out_place = nn.Linear(H, C); self.out_look = nn.Linear(H, d_eye); self.out_clock = nn.Linear(H, 8); self.out_sound = nn.Linear(H, d_sound)
        self.mouth_w = mouth_w
        if mouth:                                                            # its own sound output (livingnet/mouth.py); mouth=2: voice 2
            from .mouth import Mouth, Mouth2; self.mouth = Mouth2(H, V=V) if mouth == 2 else Mouth(H)   # (life 12 W3) voice 2 can say a chosen word
        else: self.mouth = None
        self.out_near = nn.Linear(H, G * G); self.out_depth = nn.Linear(H, G * G); self.out_act = nn.Linear(H, 9)   # own depth, taught depth, act (life 9 step 1: 9 = move 3, press, gaze 2, posture, reach, grasp)
        with torch.no_grad(): self.out_act.bias[6] = 1.0                  # (life 9B, 14 Dec) born standing: the fresh act head's posture starts at 1 (a migrated self got this bias in load_self; the fresh one did not, so life 9 sat from birth and never drove)
        self.keep_tol = 0.05                                                 # a night is undone only when the held-out loss is > 5% worse ((8B step 2) the held windows are honest now: 1% was set against windows whose neighbours were trained on, where 'after' was always better)
        self.word_in = bool(word_in)                                      # (2026-12-13) False: SOUND ONLY. no word id, no speaker tag, no held word id at the input; ids are night targets only
        self.retain_tol, self.retain_abs, self.retain_parts, self._parts = 0.15, 0.02, ('place', 'words', 'act', 'talk'), None   # (7B.5) retention: a night that makes one skill clearly worse is undone, whatever the total says
        self.lr_back, self.lr_base = (0.5, 1.25, 0.25), lr                 # (7B.5) after an undone night the next takes smaller steps (x0.5, floor 0.25 x base); kept nights grow back x1.25
        self._press_stats = None; self._hand_stats = None; self.press_guard = (0.3, 0.2, 8)           # (6A guard, 2026-12-12) a night that loses the learned press is undone too: recall was >= 0.3, fell by > 0.2, on >= 8 such moments
        self.press_w = 2.0                                                   # how much a press counts in copying (was 10: it learned to press all the time)
        self.praise_w, self.praise_on, self._praise = 3.0, False, (0, None)
        self.warn_w, self.warn_on, self._warn = 3.0, False, (0, None)       # (life 10 T) a parent's sharp 'no' (diary 'warned'): the moves before it are not copied, the press that earned it is unlearned   # (2026-12-12) praise it got (the ladder's 'good', diary 'praised') rewards the moves before it
        self.disc_w, self.curio_w = 1.0, 0.5                                  # (7C) its own move copied too when it made something happen (disc) / when a surprise fell soon after (curio)
        self.stress_w, self.hunger_w, self.tired_w = 1.0, 0.5, 0.3                # (life 8) the planner: a command that will raise stress / hunger / tiredness is worth less; stress is the strongest feeling term
        self.press_cost = 0.0                                                # (C, run_life --press_cost) its own press that brought no light is learned as 'do not press here'
        self.bump_cost = 0.3                                                 # (7C.2: was 0.5; the escape reward carries the rest)  (life 7A) its own forward command that ran it into a wall is learned as 'not forward here' (the world pushes back)
        self.word_bank = []; self.bank_w = 0.5                               # (life 8) {every subtitled family word of its whole life: (its ears' sound, word ids)}: named from the sound alone every night
        self.hear_w = 0.3                                                    # (7B) nightly word recognition on the real recordings of its first words (_hear_loss)
        self.echo_bank = None                                                # (F, run_life --echo) {word id: real recordings}: each night it hears many people say its first words and copies them
        self.out_ir = nn.Linear(H, d_eye)                                     # what its infrared eyes will see
        self.out_body = nn.Linear(H, BODY)                                    # how it moved, from what it saw change (when the body sense is hidden)
        self.out_feel = nn.Linear(H, 3); self.echo_say_w = 0.3; self.feel_on, self.feel_detach, self.feel_w = True, True, 0.5   # (life 7A) what it will feel next (D,S,A): a readout; detached from the core until it beats persistence
        self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 2 * NF)); self.dfeel_w, self.feel_plan, self.feel_plan_w, self.dfeel_scale = 0.5, False, 0.5, 5.0; self.feel_gate = {'open': False, 'streak': 0}   # (7B.6) how D,S,A will CHANGE at +1 and +4 given a command; the planner uses it once it beats 'no change'
        self.out_change = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, len(CHANGE_K))); self.change_on, self.change_w, self.change_plan, self.change_gate = True, 0.3, False, {'open': False, 'streak': 0}   # (life 10 D7) what its hand will change next, given the command; detached from the core
        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3                 # (life 7A step 3) how it sounds: gain, pitch, duration, roughness (livingnet/voice_shape.py)
        self.lenient_w = 0.15                                                 # (life 7A voice fix) an answered sound becomes its own mouth target only when it was near a word
        self.mem = Memory3(V, d=d_eye, **mem); self.mem.alpha = alpha; self.mem.day = 0
        self.diary = {'look': [], 'voices': [], 'cell': [], 'hour': [], 'body': [], 'day': [], 'label': [], 'sound': [], 'depth': [], 'teacher': [], 'gaze': [], 'image': [], 'ir': [], 'ir2': []}
        self.h = torch.zeros(H); self.age_days = 0; self.rng = random.Random(seed); torch.manual_seed(seed); self.opt = torch.optim.Adam(self.parameters(), lr)
        self._beh = {'hits': [], 'rest': [], 'upto': 0}; self.beh_min = 4       # (8B step 2) the fixed behaviour set: moments whose press flipped a lamp, and moments of restraint
        self.nights = {'kept': 0, 'rolledBack': 0}; self.trained = False; self._last = (-1, 12.0); self.hold = None   # (7B) (word id, age) it holds in mind

    # ---------------- packing moments into tensors ----------------
    def _pack(self, recs, hide=None):
        """recs: moments {look, voices, cell, hour, body}; hide: masks (B,) of senses kept from the core -> tensors"""
        B = len(recs); S = max([1] + [len(r['voices']) for r in recs]); Wm = max([1] + [len(v['words']) for r in recs for v in r['voices']])
        P = {'looks': torch.zeros(B, self.d_eye), 'look_on': torch.zeros(B), 'who': torch.zeros(B, S, dtype=torch.long), 'feats': torch.zeros(B, S, 3),
             'words': torch.full((B, S, Wm), -1, dtype=torch.long), 'sp': torch.zeros(B, S, dtype=torch.bool), 'cells': torch.full((B,), -1, dtype=torch.long),
             'place_on': torch.zeros(B), 'clock': torch.zeros(B, 8), 'clock_on': torch.zeros(B), 'body': torch.zeros(B, BODY), 'body_on': torch.zeros(B),
             'sound': torch.zeros(B, self.d_sound), 'sound_on': torch.zeros(B), 'near': torch.zeros(B, G * G), 'near_on': torch.zeros(B),
             'tdepth': torch.full((B, G * G), float('nan')), 'gaze': torch.full((B, 2), float('nan')), 'irl': torch.zeros(B, self.d_eye), 'ir_on': torch.zeros(B),
             'own': torch.zeros(B, OWN), 'own_on': torch.zeros(B), 'hold_id': torch.full((B,), -1, dtype=torch.long), 'hold_age': torch.zeros(B), 'odo': torch.zeros(B, 4), 'odo_on': torch.zeros(B), 'memo': torch.zeros(B, self.d_memo), 'memo_on': torch.zeros(B)}   # (7B); (life 10 D1) memo
        if self.eyes is not None:                                            # its own eye on the raw pixels (with gradient at night)
            seen = [b for b, r in enumerate(recs) if r.get('image') is not None]
            if seen:
                v = F.normalize(self._see([recs[b]['image'] for b in seen]), dim=1); idx = torch.tensor(seen)
                P['looks'] = P['looks'].index_copy(0, idx, v); P['look_on'][idx] = 1
            irs = [b for b, r in enumerate(recs) if r.get('ir') is not None]
            if irs:                                                          # the infrared eye: the same eye, another light
                v = F.normalize(self._see([np.repeat(np.asarray(recs[b]['ir'])[..., None], 3, -1) for b in irs]), dim=1)
                idx = torch.tensor(irs); P['irl'] = P['irl'].index_copy(0, idx, v); P['ir_on'][idx] = 1
        heard = [b for b, r in enumerate(recs) if r.get('sound') is not None]
        if heard and self.ears is not None:                                  # its own ears, on the raw waveform
            v = self.ears([recs[b]['sound'] for b in heard]); idx = torch.tensor(heard)
            P['sound'] = P['sound'].index_copy(0, idx, v); P['sound_on'][idx] = 1
        for b, r in enumerate(recs):
            if r['look'] is not None and P['look_on'][b] == 0: P['looks'][b] = r['look'].float(); P['look_on'][b] = 1
            for s, v in enumerate(r['voices']):
                P['who'][b, s] = v['who'] % NV; P['feats'][b, s] = torch.tensor([v['loud'], v['pan'], v['front']]); P['sp'][b, s] = True
                if v['words']: P['words'][b, s, :len(v['words'])] = torch.tensor(v['words'])
            if r['cell'] is not None and r['cell'] >= 0: P['cells'][b] = r['cell']; P['place_on'][b] = 1
            elif r.get('cellLabel') is not None and r['cellLabel'] >= 0: P['cells'][b] = r['cellLabel']       # (life 10 R2) the true cell as a target only: the place input stays off
            if r['hour'] is not None: P['clock'][b] = torch.tensor(clock(r['hour'])); P['clock_on'][b] = 1
            if r.get('body') is not None:
                bv = torch.as_tensor(body_pad(r['body'])).flatten()[:BODY]; P['body'][b, :len(bv)] = bv; P['body_on'][b] = 1
            if r.get('depth') is not None: P['near'][b] = torch.as_tensor(np.asarray(r['depth'], np.float32)).flatten(); P['near_on'][b] = 1
            if r.get('teacher') is not None: P['tdepth'][b] = torch.as_tensor(np.asarray(r['teacher'], np.float32)).flatten()
            if r.get('gaze') is not None: P['gaze'][b] = torch.as_tensor(np.asarray(r['gaze'], np.float32))
            if r.get('own') is not None: P['own'][b] = torch.as_tensor(own_pad(r['own']))[:OWN]; P['own_on'][b] = 1
            if r.get('hold') is not None: P['hold_id'][b] = int(r['hold'][0]); P['hold_age'][b] = float(r['hold'][1])   # (7B)
            if r.get('odo') is not None: P['odo'][b] = torch.as_tensor(np.asarray(r['odo'], np.float32)[:4]) / torch.tensor(ODO_SCALE); P['odo_on'][b] = 1   # (7B.7)
            if r.get('memo') is not None:                                   # (life 10 D1) what it remembered of this place
                mv_ = torch.as_tensor(np.asarray(r['memo'], np.float32)).flatten()[:self.d_memo]; P['memo'][b, :len(mv_)] = mv_; P['memo_on'][b] = 1
        P['wvis'] = P['sp'] & (P['words'] >= 0).any(2)
        if not getattr(self, 'word_in', True):                               # (2026-12-13) SOUND ONLY: nothing about the words but their sound reaches the core
            P['sp'] = torch.zeros_like(P['sp']); P['wvis'] = torch.zeros_like(P['wvis']); P['hold_id'] = torch.full_like(P['hold_id'], -1); P['hold_age'] = torch.zeros_like(P['hold_age'])
        if hide:
            if 'look' in hide: P['look_on'] = P['look_on'] * (~hide['look']).float()
            if 'words' in hide: P['wvis'] = P['wvis'] & ~hide['words'][:, None]
            if 'place' in hide: P['place_on'] = P['place_on'] * (~hide['place']).float()
            if 'clock' in hide: P['clock_on'] = P['clock_on'] * (~hide['clock']).float()
            if 'depth' in hide: P['near_seen'] = P['near_on'].clone(); P['near_on'] = P['near_on'] * (~hide['depth']).float()
            if 'ir' in hide: P['ir_seen'] = P['ir_on'].clone(); P['ir_on'] = P['ir_on'] * (~hide['ir']).float()
            if 'body' in hide: P['body_seen'] = P['body_on'].clone(); P['body_on'] = P['body_on'] * (~hide['body']).float()
            if 'sound' in hide: P['sound_seen'] = P['sound_on'].clone(); P['sound_on'] = P['sound_on'] * (~hide['sound']).float()
            if 'memo' in hide: P['memo_on'] = P['memo_on'] * (~hide['memo']).float()   # (life 10 D1)
        return P

    def _step(self, h, P):
        """one tick of the core for a batch: focus over the voices, then everything into the one state -> (h, focus)"""
        lk = self.eye(P['looks']) * P['look_on'][:, None]
        m = (P['words'] >= 0).float(); wvec = (self.wemb(P['words'].clamp(min=0)) * m[..., None]).sum(2) / m.sum(2, keepdim=True).clamp(min=1)
        k = self.skey(torch.cat([self.vemb(P['who']), P['feats']], 2))
        q = self.focus_q(torch.cat([h, lk], 1))
        sc = ((k * q[:, None]).sum(2) / 8).masked_fill(~P['sp'], -1e9); a = torch.softmax(sc, 1) * P['sp'].float()
        heard = (a[..., None] * wvec * P['wvis'][..., None].float()).sum(1)
        scene = (k * P['sp'][..., None].float()).sum(1) / P['sp'].float().sum(1, keepdim=True).clamp(min=1)
        pv = self.pemb(P['cells'].clamp(min=0)) * P['place_on'][:, None]; cv = self.cemb(P['clock']) * P['clock_on'][:, None]; bv = self.bemb(P['body']) * P['body_on'][:, None]
        sv = self.ear(P['sound']) * P['sound_on'][:, None]                                  # its own ears
        dv = self.demb(P['near']) * P['near_on'][:, None]                                    # its own two eyes' depth
        iv = self.iremb(P['irl']) * P['ir_on'][:, None]                                      # its infrared eye (sees in the dark)
        on = torch.stack([P['look_on'], P['wvis'].any(1).float(), P['place_on'], P['clock_on'], P['body_on'], P['sound_on'], P['near_on'], P['ir_on']], 1)
        x = [lk, heard, scene, pv, cv, bv, sv, dv, iv, on]
        if self.talk: x += [self.oemb(P['own']) * P['own_on'][:, None], P['own_on'][:, None]]   # what it told its own body (and voice) to do
        if self.think: x += [P['imag'] if 'imag' in P else torch.zeros(lk.shape[0], 1)]       # 1 = this step is imagined, not perceived (reality monitoring)
        if self.talk:                                                                          # (7B) the word it holds in mind, fading
            hid = P['hold_id']; hon = (hid >= 0).float()[:, None]
            x += [self.hemb(hid.clamp(min=0)) * hon * (HOLD_DECAY ** P['hold_age'])[:, None], hon]
        x += [self.odemb(P['odo']) * P['odo_on'][:, None], P['odo_on'][:, None]]       # (7B.7) how far it has gone since its eyes closed (only then)
        x += [self.memb(P['memo']) * P['memo_on'][:, None], P['memo_on'][:, None]]   # (life 10 D1) what it remembers of this place: what the hand and the ears met here before
        return self.core(torch.cat(x, 1), h), a

    # ---------------- the day: weights frozen ----------------
    @torch.no_grad()
    def _see(self, ims):
        """images of any sizes (home, phone, other people's videos) -> what the eye sees in each (B, d), in order"""
        groups = {}
        for k, i in enumerate(ims): groups.setdefault(np.shape(i), []).append(k)
        if len(groups) == 1: return self.eyes(to_input(np.stack(ims), self.eyes.size)).mean(1)
        outs = {}
        for ks in groups.values():
            o = self.eyes(to_input(np.stack([ims[k] for k in ks]), self.eyes.size)).mean(1)
            for k, v in zip(ks, o): outs[k] = v
        return torch.stack([outs[k] for k in range(len(ims))])

    def tick(self, look=None, words=None, pos=None, hour=12.0, body=None, voices=None, cell=None, sound=None, depth=None, teacher=None, gaze=None, image=None, ir=None, ir2=None, own=None, speech=None, closed=False, pos_label=None):
        """one tick of the day. Gives a Tick every time: what it expects to hear, the look it expected before it looked,
        its surprise, and (in .focus) how much it listened to each voice"""
        voices = voices if voices is not None else ([voice(words)] if words else [])
        if image is not None and self.eyes is not None and look is None:   # its own eye sees the raw image
            look = F.normalize(self.eyes.see(np.asarray(image)[None]).mean(1), dim=1)[0]
        if ir2 is not None and self.stereo is not None and depth is None:  # its own two eyes make the depth
            from .stereo import eyes_to_tensors
            Lt, Rt = eyes_to_tensors(ir2); depth = self.stereo.nearness_grid(Lt, Rt)[0].numpy()
        if cell is None: cell = self.home.cell(*pos) if pos is not None else -1
        cell_label = self.home.cell(*pos_label) if pos_label is not None else -1      # (life 10 R2) the true place: a teacher for out_place at night, never an input
        memo_cell, memo_p = cell, 1.0
        if cell < 0:                                                                    # (R2) no given place: the memory's address is its own guess from the last state, when sure
            with torch.no_grad(): pl = torch.softmax(self.out_place(self.h[None] if self.carry else torch.zeros(1, self.H)), 1)[0]
            pk = int(pl.argmax()); memo_p = float(pl[pk]); memo_cell = pk if (memo_p >= PLACE_SURE and self.trained) else -1
        fam = [w for v in voices if v['who'] == 0 for w in v['words']]              # (7B) a person's word near it: held in mind, then fades
        fam = [w for w in fam if getattr(self, 'hold', None) is None or w not in (self.yes_word, self.no_word)]   # (7B) a reply ('yes', 'no') does not push out the word it holds
        if fam and getattr(self, 'word_in', True): self.hold = (int(fam[-1]), 0)   # (13 Dec leak fix) under SOUND ONLY no word id is held in mind at all
        elif getattr(self, 'hold', None) is not None: self.hold = (self.hold[0], self.hold[1] + 1) if self.hold[1] + 1 <= HOLD_MAX else None
        if closed:                                                           # (7B.7) eyes closed: the odometer adds up the body's movement
            bv = np.zeros(3, np.float32) if body is None else np.asarray(body, np.float32).flatten()[:3]
            self.odo = (np.zeros(4, np.float32) if self.odo is None else self.odo) + np.concatenate([bv, [1.0]]).astype(np.float32)
        else: self.odo = None
        rec = {'cellLabel': cell_label, 'memoCell': memo_cell, 'memoP': round(memo_p, 3), 'memo': self._memo_read(memo_cell), 'look': F.normalize(look.float(), dim=0) if look is not None else None, 'voices': voices, 'cell': cell, 'hour': hour, 'body': body, 'sound': sound, 'depth': depth,
               'teacher': pool_depth(teacher) if teacher is not None else None, 'gaze': gaze, 'image': image, 'ir': ir, 'ir2': ir2,
               'own': own, 'speech': speech.half() if speech is not None else None, 'hold': getattr(self, 'hold', None), 'odo': None if self.odo is None else [float(v) for v in self.odo]}
        h0 = self.h[None] if self.carry else torch.zeros(1, self.H)
        h_e, _ = self._step(h0, self._pack([rec], {'look': torch.tensor([True]), 'words': torch.tensor([True]), 'sound': torch.tensor([True])}))   # before it looks or listens (language brief 14 Dec: the waveform of this moment hidden too)
        expect = self.out_look(h_e)[0]; expect_w = torch.softmax(self.out_words(h_e)[0], 0) if self.trained else None   # (life 9 step 6) the words it expects before it listens
        surprise = float(1 - F.cosine_similarity(expect, rec['look'], dim=0)) if (look is not None and self.trained) else 0.0
        P1 = self._pack([rec]); h1, a = self._step(h0, P1); self._memo_write(memo_cell, body, P1['sound'][0] if float(P1['sound_on'][0]) > 0 else None)   # (life 10 D1) the place remembers what the hand and the ears met
        if self.carry: self.h = h1[0].detach()                              # the day only lives; learning is at night, from the diary
        self.h_last = h1[0].detach()                                                # the state of this moment (what act() decides from)
        focus = a[0, :len(voices)].tolist()
        for v, f in zip(voices, focus): v['focus'] = round(f, 3)
        attended = [w for v in voices if v['focus'] >= 0.5 for w in v['words']]
        allw = [w for v in voices for w in v['words']]
        surprise_w = float(np.mean([1.0 - float(expect_w[int(w)]) for w in allw if 0 <= int(w) < len(expect_w)])) if (expect_w is not None and allw) else None   # (life 9 step 6) how unexpected the words it heard were
        if not getattr(self, 'word_in', True):                                   # (audit 13 Dec, D) SOUND ONLY: no label names what it sees; its OWN ears do, when sure
            pw = torch.softmax(self.out_words(h1)[0], 0) if (sound is not None and self.trained) else None
            cand = int(pw.argmax()) if (pw is not None and float(pw.max()) > self.BIND_P and any(v.get('words') for v in voices)) else None   # (8B step 6) only when a person spoke
            allw = [cand] if cand is not None else []; attended = self._bind(cand, rec['look']); rec['tok'] = cand   # (life 12 W2) the organ's token: its own ears' word   # named to the memory only once a second, similar look confirms it
        if allw: self.mem.hear(allw)
        if look is not None: self.mem.see(look, attended or None)
        self._write(rec, voices); self._last = (cell, hour)
        t = Tick(hear=self.out_words(h1)[0], see_next=expect, speak=None, surprise=surprise, recalled=False); t.focus = focus; t.surprise_w = surprise_w
        return t
    BIND_P, BIND_COS, BIND_WIN = 0.6, 0.8, 12                                   # (8B step 6) sure ears, a similar look, within 12 moments

    def _bind(self, cand, look):
        """(8B step 6, sound only) a word its ears are sure of while a person speaks is a CANDIDATE name for what it sees; it names the look to the
        memory only when a second similar look (cos > 0.8) comes with the same word within 12 moments. Returns the words to attach to this look."""
        n = len(self.diary['day']); pend = [p for p in getattr(self, '_wpend', []) if n - p[2] <= self.BIND_WIN]
        out = []
        if cand is not None and look is not None:
            hit = next((p for p in pend if p[0] == cand and float(F.cosine_similarity(p[1], look, dim=0)) > self.BIND_COS), None)
            if hit is not None: out = [cand]; pend = [p for p in pend if p[0] != cand]; self.bound = getattr(self, 'bound', 0) + 1
            else: pend.append((cand, look, n))
        self._wpend = pend
        return out

    def hear(self, words, **kw):
        if words: self.tick(None, words, None, self._last[1], cell=self._last[0], **kw)
    def _write(self, rec, voices):
        d = self.diary; d['look'].append(rec['look'].half() if rec['look'] is not None else None); d['voices'].append(voices); d['cell'].append(rec['cell'])
        d['hour'].append(rec['hour']); d['body'].append(rec['body']); d['day'].append(self.mem.day); d['label'].append(-1)
        for k in TAIL: d.setdefault(k, [None] * (len(d['day']) - 1)).append(rec.get(k))
    def note_at(self, i, **kv):
        """(life 7A) write to an OLDER diary page i: a consequence is only known moments after the decision"""
        d = self.diary; n = len(d['day'])
        if i < 0 or i >= n: return
        for k, v in kv.items(): L = d.setdefault(k, []); L += [None] * (n - len(L)); L[i] = v
    def note(self, **kv):
        """add to this moment's diary page what it did after it decided (said, the sound picture of its voice)"""
        d = self.diary; n = len(d['day'])
        for k, v in kv.items(): L = d.setdefault(k, []); L += [None] * (n - len(L)); L[-1] = v
    def new_day(self):
        self.h = torch.zeros(self.H); self.hold = None; self.odo = None
        if getattr(self, 'body', None) is not None: self.body.new_day()         # (life 7A) sleep settles the felt body

    # ---------------- (life 10 D1) the memory per place ----------------
    def _memo_read(self, cell):
        """what it remembers of this cell when it arrives: the raw columns (contact, load, lift, sound, days since, how often) and the ear vector it met here; None when nothing yet"""
        if cell is None or cell < 0 or cell >= len(self.memo_n) or float(self.memo_n[cell]) <= 0: return None
        v = self.memo[cell].clone(); v[4] = min(1.0, max(0.0, (float(getattr(self.mem, 'day', 0) or 0) - float(self.memo_day[cell])) / MEMO_DAYS)); v[5] = min(1.0, math.log1p(float(self.memo_n[cell])) / 5.0)
        return v.numpy().astype(np.float16)                                  # small: 2 bytes a number; the diary spills it to disk like the raw senses
    def _memo_write(self, cell, body, ear):
        """after the moment: the hand's columns when the hand reached or touched (contact, load, lifted), the ear vector when there was sound; a slow average per cell"""
        if cell is None or cell < 0 or cell >= len(self.memo_n): return
        b = body_pad(body) if body is not None else None; touched = b is not None and len(b) >= 11 + HAND and (b[12] > 0.5 or b[14] > 0.5)
        if not touched and ear is None: return
        a = MEMO_A; m = self.memo[cell]
        if touched: m[0] = (1 - a) * m[0] + a * float(b[14] > 0.5); m[1] = (1 - a) * m[1] + a * float(b[15]); m[2] = (1 - a) * m[2] + a * float(b[14] > 0.5 and b[13] > 0.5 and b[15] > 0.1)
        m[3] = (1 - a) * m[3] + a * float(ear is not None)
        if ear is not None: m[MEMO_RAW:] = (1 - a) * m[MEMO_RAW:] + a * ear.detach().float()[:self.d_memo - MEMO_RAW]
        self.memo_n[cell] += 1; self.memo_day[cell] = float(getattr(self.mem, 'day', 0) or 0)

    @torch.no_grad()
    def place_report(self, day, n=400):
        """(life 10 R2) how good is its own place guess (out_place) against the true cell, on today's held segments (else the last n moments): n, acc, the share
        of moments it was sure (p >= PLACE_SURE) and the accuracy of those, cells with memory, and the share of today's moments whose memory was addressed"""
        d = self.diary; N = len(d['day']); dd = d['day']; cl = d.get('cellLabel', []); mc = d.get('memoCell', [])
        held = self._segmented(); lo = next((i for i in range(N) if dd[i] == day), N) if held else max(0, N - n)
        use = (lambda i: self._held_seg(i) and dd[i] == day) if held else (lambda i: i % 10 == 0 and dd[i] == day)
        idx = [i for i in range(lo, N) if use(i) and i < len(cl) and cl[i] is not None and cl[i] >= 0]
        today = [i for i in range(lo, N) if dd[i] == day]; addressed = sum(1 for i in today if i < len(mc) and mc[i] is not None and mc[i] >= 0)
        out = {'n': len(idx), 'cells': int((self.memo_n > 0).sum()), 'addressed': round(addressed / len(today), 3) if today else None}
        if len(idx) < 10: return out
        h = torch.zeros(1, self.H); hit = sure = hit_sure = 0
        for i in range(idx[0], idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r]))
            if use(i) and i < len(cl) and cl[i] is not None and cl[i] >= 0:
                pl = torch.softmax(self.out_place(h), 1)[0]; pk = int(pl.argmax()); ok = pk == int(cl[i]); hit += int(ok)
                if float(pl[pk]) >= PLACE_SURE: sure += 1; hit_sure += int(ok)
        out.update(acc=round(hit / len(idx), 3), sure=round(sure / len(idx), 3), accSure=round(hit_sure / sure, 3) if sure else None, chance=round(1 / max(1, self.home.n), 4))
        return out

    @torch.no_grad()
    def memo_report(self, day, n=400):
        """(life 10 D1) does the place memory help it fill in what the hand and the ears meet? On the held segments of today (else the last n moments):
        at each judged moment the body and the sound are hidden; the fill-in of the hand's contact and load (out_body) and of the ear vector (out_sound)
        with the memory read vs with the memory shut -> {n, handErr [with, without], soundCos [with, without], gainHand, gainSound, cells}"""
        d = self.diary; N = len(d['day']); dd = d['day']; mm = d.get('memo', [])
        held = self._segmented(); lo = next((i for i in range(N) if dd[i] == day), N) if held else max(0, N - n)
        use = (lambda i: self._held_seg(i) and dd[i] == day) if held else (lambda i: i % 10 == 0 and dd[i] == day)
        idx = [i for i in range(lo, N) if use(i) and i < len(mm) and mm[i] is not None and d['body'][i] is not None]
        cells = int((self.memo_n > 0).sum())
        if len(idx) < 10: return {'n': len(idx), 'cells': cells}
        h = torch.zeros(1, self.H); eh = [0.0, 0.0]; sc = [0.0, 0.0]; k = ks = 0
        for i in range(lo, idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            if use(i) and r.get('memo') is not None and r.get('body') is not None:
                P = self._pack([r], {'body': torch.tensor([True]), 'sound': torch.tensor([True])}); tb = P['body'][0]
                for q, on in enumerate((1.0, 0.0)):
                    P['memo_on'] = torch.tensor([on]); hq, _ = self._step(h, P); pb = self.out_body(hq)[0]
                    eh[q] += float((pb[14:16] - tb[14:16]).abs().mean())
                    if float(P.get('sound_seen', P['sound_on'])[0]) > 0: sc[q] += float(F.cosine_similarity(self.out_sound(hq)[0], P['sound'][0], dim=0)); ks += (q == 0)
                k += 1
            h, _ = self._step(h, self._pack([r]))
        out = {'n': k, 'cells': cells, 'handErr': [round(eh[0] / k, 4), round(eh[1] / k, 4)], 'gainHand': round((eh[1] - eh[0]) / k, 4)}
        if ks: out.update(soundCos=[round(sc[0] / ks, 4), round(sc[1] / ks, 4)], gainSound=round((sc[0] - sc[1]) / ks, 4), nSound=ks)
        return out

    # ---------------- questions, from a fresh state with only the senses given ----------------
    def _ask(self, looks=None, words=None, cell=None, hour=None, voices=None, n=None, sounds=None):
        n = n or (len(looks) if looks is not None else len(words) if words is not None else len(sounds) if sounds is not None else 1)
        recs = [{'look': looks[i] if looks is not None else None, 'voices': (voices or []) + ([voice(words[i])] if words is not None else []),
                 'cell': cell, 'hour': hour, 'body': None, 'sound': sounds[i] if sounds is not None else None} for i in range(n)]
        if looks is not None:
            for r in recs: r['look'] = F.normalize(r['look'].float(), dim=0)
        return self._step(torch.zeros(n, self.H), self._pack(recs))[0]

    def _p0(self): return self.mem._prior()
    @torch.no_grad()
    def from_sound(self, sounds):
        """only HEARS (raw clips), sees nothing, nobody speaks: which words does it fill in (B, V) and which look does it expect (B, d_eye)"""
        h = self._ask(sounds=sounds)
        return torch.log_softmax(self.out_words(h), 1) - self.alpha * torch.log(self._p0() + 1e-9), self.out_look(h)
    @torch.no_grad()
    def depth_from_look(self, looks):
        """one eye only: how far (metres) it believes each of the G x G cells of the look is -> (B, G, G)"""
        return torch.exp(self.out_depth(self._ask(looks=looks))).view(-1, G, G)
    @torch.no_grad()
    def act(self, h=None):
        """what it wants to do next, from its state now: move (forward m, sideways m, turn deg per moment) and gaze (x, y)"""
        a = self.out_act((getattr(self, 'h_last', self.h) if h is None else h)[None])[0].tolist()
        return {'move': [a[0] / 2, a[1] / 2, a[2] * 30], 'press': float(a[3]), 'gaze': [max(-1, min(1, a[4])), max(-1, min(1, a[5]))],
                'posture': max(0.0, min(1.0, a[6])), 'reach': 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, a[7])))), 'grasp': float(a[8])}   # (life 9 step 1) the hand; (life 10 D4) reach = sigmoid(logit), the same 0.5 the BCE was trained on
    @torch.no_grad()
    def say_p(self):
        """how much it wants to speak now (0..1), from its state"""
        return float(torch.sigmoid(self.out_say(self.h_last[None]))[0, 0]) if self.talk else 0.0
    @torch.no_grad()
    def agency(self):
        """does it feel the movement now as its own (1) or as done to it (0)"""
        return float(torch.sigmoid(self.out_agency(self.h_last[None]))[0, 0]) if self.talk else None
    @torch.no_grad()
    def expects_to_hear(self, looks):
        """only SEES: the ear vector it expects (B, d_sound)"""
        return self.out_sound(self._ask(looks=looks))
    @torch.no_grad()
    def name_scores(self, looks, use='both'):
        """looks (T, d) -> (T, V): how much each word belongs to what it sees (habituated by alpha)"""
        w = torch.log_softmax(self.out_words(self._ask(looks=looks)), 1) - self.alpha * torch.log(self._p0() + 1e-9)
        if use == 'weights': return w
        self.mem._build()
        if not len(self.mem.named): return w
        m = self.mem.words_for(looks)
        if use == 'memory': return m
        known = m.max(1).values > -20
        return torch.where(known[:, None], m + 0.5 * w, w)
    @torch.no_grad()
    def where_is(self, word, hour, use='weights'):
        """hears the word at this hour, sees nothing: which cell does it fill in? (needs the given place; see N5 notes)"""
        if use == 'weights':
            if not self.trained: return None
            return int(self.out_place(self._ask(words=[[word]], hour=hour)).argmax())
        c, h, lab = self._tables(); dh = (h - hour).abs(); dh = torch.minimum(dh, 24 - dh)
        said = torch.tensor([any(word in v['words'] for v in vs) for vs in self.diary['voices']], dtype=torch.bool)
        hit = (c >= 0) & ((lab == word) | said)
        if not hit.any(): return None
        votes = torch.zeros(self.home.n).index_add_(0, c[hit], torch.exp(-dh[hit] ** 2 / 2.0)); return int(votes.argmax())
    @torch.no_grad()
    def usual_here(self, cell, hour, use='weights'):
        """stands here at this hour, sees and hears nothing: which words does it fill in? (V,)"""
        if use == 'weights': return torch.softmax(self.out_words(self._ask(cell=cell, hour=hour)), 1)[0]
        c, h, lab = self._tables(); dh = (h - hour).abs(); dh = torch.minimum(dh, 24 - dh)
        hit = (c == cell) & (lab >= 0) & (dh <= 1.0)
        return torch.bincount(lab[hit], minlength=self.V).float() / max(1, int(hit.sum()))
    def _tables(self):
        key = (len(self.diary['day']), self.age_days)
        if getattr(self, '_tk', None) != key:
            d = self.diary; self._tc = (torch.tensor(d['cell']), torch.tensor(d['hour'], dtype=torch.float), torch.tensor(d['label'])); self._tk = key
        return self._tc
    @torch.no_grad()
    def focus_on(self, voices, look=None, h=None):
        """how much it would listen to each voice now (looking at look, in state h)"""
        rec = {'look': F.normalize(look.float(), dim=0) if look is not None else None, 'voices': voices, 'cell': None, 'hour': None, 'body': None}
        return self._step(torch.zeros(1, self.H) if h is None else h[None], self._pack([rec]))[1][0, :len(voices)]
    def gist(self, day=None, top=5, skip=()):
        """what comes back by itself: the words it focused on (that day, or all days)"""
        c = collections.Counter()
        for dd, vs in zip(self.diary['day'], self.diary['voices']):
            if day is not None and dd != day: continue
            for v in vs:
                if v.get('focus', 1.0) >= 0.5:
                    for w in v['words']:
                        if w not in skip: c[w] += 1
        return [w for w, _ in c.most_common(top)]
    def recall(self, cue, top=5, skip=()):
        """what comes back when cued: the words heard with the cue, also those only half heard (not focused on)"""
        c = collections.Counter()
        for vs in self.diary['voices']:
            for v in vs:
                if cue in v['words']:
                    for w in v['words']:
                        if w != cue and w not in skip: c[w] += 1
        return [w for w, _ in c.most_common(top)]

    # ---------------- the night ----------------
    def sleep(self):
        st = {}; self.age_days += 1; m = self.mem
        if self.age_days % self.kinds_every == 0: st['kinds'] = (m.sleep() or {}).get('kinds')
        m._build(); d = self.diary; N = len(d['day'])
        if not N: return st
        st['bank'] = len(self.word_bank); st['bound'] = getattr(self, 'bound', 0); self.bound = 0   # (8B step 6) looks named from its own ears today
        if getattr(self, 'lang_on', False):                                  # (life 10 R5) the new day's word score with LAST night's readout and core, before anything of tonight is trained
            from .language9 import language_newday
            try: self._lang_newday = language_newday(self)
            except Exception as e: self._lang_newday = {'error': str(e)[:120]}
        from .diskdiary import night_begin, night_end                     # box-backed diary: a few random old days come back for tonight
        avail = night_begin(d, self.rng); ok = [i for i in range(N) if d['day'][i] in avail] if avail is not None else None
        pick = (lambda: ok[self.rng.randrange(len(ok))]) if ok else (lambda: self.rng.randrange(N))
        fp, ak = d.get('failpress', []), d.get('asked', [])                  # (6A) failed presses and asks are replayed as often as wins: sampling only, no new loss
        hot = sorted({j for i in range(N) if (i < len(fp) and fp[i]) or (i < len(ak) and ak[i]) for j in range(max(0, i - 10), min(N, i + 11)) if ok is None or d['day'][j] in avail})
        if hot: base = pick; pick = (lambda: hot[self.rng.randrange(len(hot))] if self.rng.random() < 0.25 else base()); st['hot'] = len(hot)
        sd_ = d.get('said', []); sp_ = [i for i in range(N) if d['voices'][i] and (ok is None or d['day'][i] in avail)]; ow_ = [i for i in range(N) if i < len(sd_) and sd_[i] and (ok is None or d['day'][i] in avail)]   # (7B.5) balanced replay
        if sp_ or ow_:                                                       # moments with speech near it (15%) and moments it spoke (10%) get their share, whatever their number
            base2 = pick
            def pick(b2=base2, sp=sp_, ow=ow_):
                u = self.rng.random()
                if sp and u < 0.15: return sp[self.rng.randrange(len(sp))]
                if ow and u < 0.25: return ow[self.rng.randrange(len(ow))]
                return b2()
            st['replay'] = {'spoken': len(sp_), 'said': len(ow_)}
        try: return self._night(st, m, d, N, pick, avail)
        finally: night_end(d)

    def _night(self, st, m, d, N, pick, avail=None):
        if len(m.named):                                                 # self-labelling: today's looks, and some old ones again
            with_look = [i for i in range(N) if d['look'][i] is not None]
            todo = sorted(set([i for i in with_look if d['day'][i] >= m.day] + self.rng.sample(with_look, min(len(with_look), 400))))
            if todo:
                for i, l in zip(todo, m.name_of(torch.stack([d['look'][i].float() for i in todo])).tolist()): d['label'][i] = l
        today = [i for i in range(N) if d['day'][i] >= m.day]
        held = self._judge_starts(avail)                                     # (8B step 2) whole held segments: never trained on, nor looked at as a target
        pick = self._train_pick(pick); today = [i for i in today if self._trainable(i)]; st['held'] = len(held)
        self._beh_update(); bh0 = self._behave()                              # (8B step 2) the fixed behaviour set, scored before and after
        before, pb, parts0 = self._judge2(held); snap = {k: v.clone() for k, v in self.state_dict().items()}; osnap = copy.deepcopy(self.opt.state_dict()); self._hand_stats = {}   # (life 10 D4) what the hand learns from tonight, counted   # a real copy (state_dict holds references)
        fresh = len(self.opt.state) == 0 and self.trained                  # it learned before, but its optimizer has no memory (an old self file without it): warm up
        if fresh:
            for g in self.opt.param_groups: g['lr0'] = g['lr']; g['lr'] = g['lr'] * 0.2   # warm-up night: small steps while the optimizer learns the scale
        for _ in range(self.steps):
            starts = [self.rng.choice(today) if today and self.rng.random() < 0.5 else pick() for _ in range(self.batch)]
            starts = [s for s in starts if s is not None]
            if not starts: continue
            self.opt.zero_grad(); loss = self._loss(starts, self.rng)
            if self.ears is not None and self.ear_w > 0:                 # the ears also learn to hear by themselves (no labels)
                snd = [x for x in (d['sound'][j] for j in (pick() for _ in range(4 * self.batch)) if j is not None) if x is not None][:self.batch] if 'sound' in d else []
                if len(snd) >= 4:
                    for ep in getattr(self.ears, 'parts', (self.ears,)): loss = loss + self.ear_w * ear_loss(ep, snd, torch.Generator().manual_seed(self.rng.randrange(1 << 30)))
            if self.mouth is not None and getattr(self.mouth, 'version', 1) == 2:   # its decoder learns from what it heard: rebuild real sounds from their pictures
                from .mouth import to8k
                snd = [x for x in (d['sound'][j] for j in (pick() for _ in range(3 * 8)) if j is not None) if x is not None][:8] if 'sound' in d else []
                ws = [w / w.abs().max() * 0.5 for w in (to8k(x) for x in snd) if w.abs().max() > 0.01]
                if len(ws) >= 2: loss = loss + 0.3 * self.mouth.voc.loss(torch.stack(ws))
            if self.eyes is not None and self.eye_w > 0:                 # the eye also learns to see by itself (no labels)
                ims = [x for x in (d['image'][j] for j in (pick() for _ in range(4 * self.batch)) if j is not None) if x is not None][:self.batch] if 'image' in d else []
                if len(ims) >= 4:
                    el = eye_ssl(self.eyes, ims, torch.Generator().manual_seed(self.rng.randrange(1 << 30))); loss = loss + self.eye_w * el
                    if self.acuity is not None and self.acuity.step(float(el)):  # its seeing stopped improving at this sharpness: sharper
                        self.eyes.sharpen(self.acuity.size); st.setdefault('sharper', []).append(self.acuity.size)
            if self.stereo is not None and self.stereo_w > 0:           # the two eyes teach each other (rebuild one from the other)
                prs = [x for x in (d['ir2'][j] for j in (pick() for _ in range(4 * self.batch)) if j is not None) if x is not None][:self.batch] if 'ir2' in d else []
                if len(prs) >= 2:
                    from .stereo import eyes_to_tensors, stereo_loss
                    LR = [eyes_to_tensors(p) for p in prs]; loss = loss + self.stereo_w * stereo_loss(self.stereo, torch.cat([a for a, _ in LR]), torch.cat([b for _, b in LR]))[0]
            if self.echo_bank and self.mouth is not None: loss = loss + self.mouth_w * self._echo_loss(8)   # hearing many people say its first words, saying them back
            if self.echo_bank and self.ears is not None and self.hear_w > 0: loss = loss + self.hear_w * self._hear_loss(8)   # (7B) and naming them from the sound alone
            if self.word_bank and self.ears is not None and self.bank_w > 0: loss = loss + self.bank_w * self._bank_loss(8)   # (life 8) and every word anyone ever said to it, from the sound alone
            if getattr(self, 'say_bank', None) and self.mouth is not None and getattr(self.mouth, 'wemb', None) is not None: loss = loss + self.mouth_w * self._word_loss(8)   # (life 12 W3) saying a chosen word
            loss.backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); self.opt.step()
        hs_ = self._hand_stats; self._hand_stats = None
        after, pa_, parts1 = self._judge2(held); bh1 = self._behave()
        lost = [k for k in self.retain_parts if parts0.get(k, 0) > 1e-6 and parts1.get(k, 0) > parts0[k] * (1 + self.retain_tol) + self.retain_abs]   # (7B.5) a skill clearly worse than before the night
        r0, dr, nmin = self.press_guard; hb, nh, fb, nf_ = bh0; ha, _, fa, _ = bh1
        if nh >= self.beh_min: lost_press = hb >= r0 and ha < hb - dr          # (8B step 2) the fixed behaviour set decides: its verified hits
        else: lost_press = pb[0] is not None and pa_[0] is not None and pb[1] >= nmin and pb[0] >= r0 and pa_[0] < pb[0] - dr   # (6A guard) else the held windows: the skill went, whatever the loss says
        if nf_ >= 2 * self.beh_min: over_press = fa > fb + 0.25 and fa > 0.5    # (8B step 2) and its restraint moments
        else: over_press = pb[2] is not None and pa_[2] is not None and pb[3] >= 2 * nmin and pa_[2] > pb[2] + 0.25 and pa_[2] > 0.5   # (audit 2026-12-12) the night taught it to press where no light comes
        press = {'before': None if pb[0] is None else round(pb[0], 2), 'after': None if pa_[0] is None else round(pa_[0], 2), 'n': pb[1], 'who': pb[4],
                 'false': [None if pb[2] is None else round(pb[2], 2), None if pa_[2] is None else round(pa_[2], 2), pb[3]],
                 'beh': {'hit': [None if hb is None else round(hb, 2), None if ha is None else round(ha, 2)], 'nHit': nh, 'rest': [None if fb is None else round(fb, 2), None if fa is None else round(fa, 2)], 'nRest': nf_}}   # (8B step 2)
        if self.trained and (after > before * (1 + self.keep_tol) or lost_press or over_press or lost):   # undo the night only when it is clearly worse (a harder day moves the yardstick a little), or the press was lost
            self.load_state_dict(snap); self.nights['rolledBack'] += 1
            if not fresh: self.opt.load_state_dict(osnap)                    # a fresh optimizer keeps what it learned of the scale: else every night would start from nothing again
            st['night'] = {'kept': False, 'before': round(before, 3), 'after': round(after, 3), 'press': press, 'why': 'loss' if after > before * (1 + self.keep_tol) else 'press' if lost_press else 'overpress' if over_press else 'retain:' + ','.join(lost)}
        else:
            self.trained = True; self.nights['kept'] += 1; st['night'] = {'kept': True, 'before': round(before, 3), 'after': round(after, 3), 'press': press}
        st['night']['parts'] = {k: [round(parts0.get(k, 0.0), 4), round(parts1.get(k, 0.0), 4)] for k in sorted(set(parts0) | set(parts1))}   # (7B.5) each skill before / after
        st['night']['hand'] = hs_                                            # (life 10 D4) hand rows trained tonight by kind: hit, miss, use, lift, hold, release, imit, masked, n
        if self.feel_on:
            st['night']['feel'] = fr_ = self.feel_report(m.day)
            fh_ = self.feel_report(m.day, held=True, days=2) if self._segmented() else None   # (life 10 D3) the same forecast judged on the held segments of the last two days: never trained on
            g = self.feel_gate
            if fh_ and fh_.get('dn', 0) >= 20:
                m1 = (fh_['dper1'] - fh_['dmae1']) / max(fh_['dper1'], 1e-6); m4 = (fh_['dper4'] - fh_['dmae4']) / max(fh_['dper4'], 1e-6); win1, win4 = m1 > 0, m4 > 0
                g['streak'] = g.get('streak', 0) + 1 if win1 else 0; g['streak4'] = g.get('streak4', 0) + 1 if win4 else 0
                g['open'] = win1 if g.get('open') else g['streak'] >= 2    # the +1 horizon opens the gate after two held nights that beat 'no change'; one losing night closes it
                g['open4'] = win4 if g.get('open4') else g['streak4'] >= 2  # the +4 half of the planner's gain has its own gate (think.py weighs it 0 while closed)
                g.update(heldN=fh_['dn'], margin1=round(m1, 3), margin4=round(m4, 3), dmae1=fh_['dmae1'], dper1=fh_['dper1'], dmae4=fh_['dmae4'], dper4=fh_['dper4'], moved=fh_.get('dmoved'), why='held')
                self.feel_plan = bool(g['open'])
            elif fr_ and fr_.get('dn', 0) >= 10:
                self.feel_plan = bool(fr_['dmae1'] < fr_['dper1']); g.update(open=self.feel_plan, open4=bool(fr_['dmae4'] < fr_['dper4']), streak=0, streak4=0, heldN=(fh_ or {}).get('dn', 0), why='inday')   # (7B.6) short or thin diaries (< 20 held moments in two days): the old in-day rule, per horizon
            else: g.update(heldN=(fh_ or {}).get('dn', 0), why='thin')   # nothing to judge tonight: the gate stays as it was
            st['night']['feelGate'] = dict(g)
            st['night']['feelPlan'] = bool(self.feel_plan)       # (life 7A) how well it foresees its own body now
            fl_ = fh_ if fh_ and fh_.get('dn', 0) >= 20 and 'lmae1' in fh_ else fr_   # (life 10 D3) the learning column too is judged on held segments when there are enough
            if fl_ and fl_.get('dn', 0) >= 10 and 'lmae1' in fl_: self.learn_plan = bool(fl_['lmae1'] < fl_['lper1'] and fl_['lmae4'] < fl_['lper4'])   # (life 9B, 14 Dec) the learning incentive has its own gate: the planner weighs learning ahead while the L column beats 'no change', whatever the need forecast does
            st['night']['learnPlan'] = bool(getattr(self, 'learn_plan', False))
        if getattr(self, 'change_on', False):                                 # (life 10 D7) the hand's consequence forecast, judged on held segments against the hand rule; a gate like the feeling's
            try:
                cr_ = self.change_report(m.day, held=True, days=2) if self._segmented() else None
                if cr_ is None or cr_.get('changes', 0) < 5: cr_ = self.change_report(m.day) or cr_   # the in-day report for the record only
                g = self.change_gate
                if cr_ and cr_.get('changes', 0) >= 5 and cr_.get('held'):                              # (life 10 R5) the gate moves on held segments only, never on the in-day fallback
                    win = cr_['f1'] > cr_['ruleF1']; g['streak'] = g.get('streak', 0) + 1 if win else 0
                    g['open'] = win if g.get('open') else g['streak'] >= 2
                    g.update(n=cr_['n'], changes=cr_['changes'], f1=cr_['f1'], ruleF1=cr_['ruleF1'], held=cr_['held'], why='held' if cr_['held'] else 'inday')
                    self.change_plan = bool(g['open'])
                else: g.update(why='thin' if not cr_ or cr_.get('changes', 0) < 5 else 'inday', changes=(cr_ or {}).get('changes', 0))
                st['night']['change'] = cr_; st['night']['changeGate'] = dict(g)
            except Exception as e: st['night']['change'] = {'error': str(e)[:120]}
        try: st['night']['place'] = self.place_report(m.day)                 # (life 10 R2) its own place guess against the truth; how much of the day the memory was addressed
        except Exception as e: st['night']['place'] = {'error': str(e)[:120]}
        try: st['night']['memo'] = self.memo_report(m.day)                 # (life 10 D1) does the place memory help the fill-in of hand and ears
        except Exception as e: st['night']['memo'] = {'error': str(e)[:120]}
        if fresh:
            for g in self.opt.param_groups: g['lr'] = g.pop('lr0')
        if self.trained:                                                     # (7B.5) smaller shared steps after an undone night; kept nights grow back to the base rate
            for g in self.opt.param_groups: g['lr'] = min(self.lr_base, g['lr'] * self.lr_back[1]) if st['night']['kept'] else max(self.lr_back[2] * self.lr_base, g['lr'] * self.lr_back[0])
            st['night']['lr'] = round(float(self.opt.param_groups[0]['lr']), 7)
        if getattr(self, 'lang_on', False):                                  # (life 9 step 8) the detached next-word readout learns from tonight's diary, after the self's night is settled
            from .language9 import language_night
            try: st['night']['lang'] = language_night(self)
            except Exception as e: st['night']['lang'] = {'error': str(e)[:120]}
        if getattr(self, 'organ', None) is not None:                                  # (life 12 W2) the language organ learns from tonight's diary, apart from the self
            from .language12 import organ_night
            try: st['night']['organ'] = organ_night(self)
            except Exception as e: st['night']['lang'] = {'error': str(e)[:120]}
        self.forget(); self.new_day()
        return st

    def forget(self, raw_days=8):
        """like a brain, it lets go of raw detail of older days: the two-eye (stereo) image pairs are kept for the last raw_days only
        (they only train the two eyes on each other); one infrared eye, sound, image and everything learned stay"""
        d = self.diary
        if 'ir2' not in d or not d['day']: return
        last = d['day'][-1]
        for i, dd in enumerate(d['day']):
            if dd > last - raw_days: break
            d['ir2'][i] = None

    def practice(self, steps):
        """extra nights on its own diary without new days (used once when a new part is added, e.g. thinking: a seed from its own life)"""
        N = len(self.diary['day'])
        for _ in range(steps):
            starts = [s for s in (self.rng.randrange(N) for _ in range(self.batch)) if self._trainable(s)]   # (8B step 2)
            if not starts: continue
            self.opt.zero_grad(); loss = self._loss(starts, self.rng); loss.backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); self.opt.step()
        return float(loss)

    def _part(self, k, v):
        """(7B.5) while judging, the loss is also read per skill"""
        if self._parts is not None: self._parts[k] = self._parts.get(k, 0.0) + float(v)

    def _rec(self, i):
        d = self.diary; return {'look': d['look'][i], 'voices': d['voices'][i], 'cell': d['cell'][i], 'hour': d['hour'][i], 'body': d['body'][i],
                                **{k: (d[k][i] if len(d.get(k, [])) > i else None) for k in TAIL}}

    def _loss(self, starts, rng):
        """windows of the diary, tick by tick; in every tick some senses are hidden and must be filled in from the rest"""
        N = len(self.diary['day']); L = self.window + self.burn; B = len(starts)
        g = torch.Generator().manual_seed(rng.randrange(1 << 30)); h = torch.zeros(B, self.H); total = torch.zeros(()); n = 0; hi_prev = None
        if self.think: from .think import think_loss, think_imag_loss
        odo_acc = None
        if self.blind > 0:                                                   # eyes-closed stretches: all seeing hidden for 3-8 ticks in a row,
            on = torch.rand(B, generator=g) < self.blind                    # so only its body, ears and memory can tell where it is and what it
            ln = torch.randint(3, 9, (B,), generator=g); st0 = (torch.rand(B, generator=g) * (L - 3)).long()   # would see (path integration)
        for t in range(L):
            recs = [self._rec(min(N - 1, s + t)) for s in starts]; labs = [self.diary['label'][min(N - 1, s + t)] for s in starts]
            hide = {k: torch.rand(B, generator=g) < p for k, p in (('words', 0.5), ('place', 0.5), ('look', 0.3), ('clock', 0.3))}
            for k, p in (('sound', 0.3), ('depth', 0.3), ('body', 0.3), ('ir', 0.3), ('memo', 0.3)):     # drawn only for senses that are there (old runs stay the same)
                if any(r.get(k) is not None for r in recs): hide[k] = torch.rand(B, generator=g) < p
            if self.blind > 0:
                bl = on & (t >= st0) & (t < st0 + ln)
                for k in ('look', 'ir', 'depth'):
                    if k in hide: hide[k] = hide[k] | bl
                hide['place'] = hide['place'] | bl                            # (7B.7) blind: the room must come from the body's path
                odo_acc = (odo_acc if t > 0 else torch.zeros(B, 4)) * bl[:, None].float()   # the odometer since the eyes closed (zero again when they open)
                bvs = torch.stack([torch.as_tensor(np.asarray(r['body'], np.float32).flatten()[:3]) if r.get('body') is not None else torch.zeros(3) for r in recs])
                odo_acc = odo_acc + torch.cat([bvs, torch.ones(B, 1)], 1) * bl[:, None].float()
                for b in range(B): recs[b] = dict(recs[b], odo=odo_acc[b].tolist() if bl[b] else recs[b].get('odo'))
            P = self._pack(recs, hide); h, _ = self._step(h, P)
            if self.think and t > 0 and hi_prev is not None and t > self.burn: total = total + self.think_w * think_imag_loss(self, hi_prev, P, recs)
            if self.think: hi_prev = None
            if t < self.burn: continue
            # the words: what was heard, louder voices counting more; at a look where nothing was said, the memory's own name
            tgt = torch.zeros(B, self.V); wt = torch.zeros(B)
            for b, (r, l) in enumerate(zip(recs, labs)):
                tot = sum(v['loud'] * len(v['words']) for v in r['voices'])
                if tot > 0:
                    for v in r['voices']:
                        for w in v['words']: tgt[b, w] += v['loud'] / tot
                    wt[b] = 1.0
                elif l >= 0 and r['look'] is not None: tgt[b, l] = 1.0; wt[b] = 0.5
            mw = hide['words'].float() * wt
            if mw.sum() > 0: lw_ = (-(tgt * torch.log_softmax(self.out_words(h), 1)).sum(1) * mw).sum() / mw.sum(); total = total + lw_; self._part('words', lw_)
            for key, head in (('who9', self.out_who), ('turn9', self.out_turn)):       # (life 9 step 3) who speaks near it, and whether someone speaks: from the scheduler's truth
                tg = torch.tensor([int(r[key]) if r.get(key) is not None else -1 for r in recs]); mk = tg >= 0
                if mk.any(): lq = F.cross_entropy(head(h[mk]), tg[mk]); total = total + 0.5 * lq; self._part(key[:-1], lq)
            mp = hide['place'] & (P['cells'] >= 0)
            if mp.any(): lp_ = F.cross_entropy(self.out_place(h[mp]), P['cells'][mp]); total = total + lp_; self._part('place', lp_)
            ml = hide['look'] & (P['looks'].abs().sum(1) > 0)
            if ml.any(): ll_ = (1 - F.cosine_similarity(self.out_look(h[ml]), P['looks'][ml], dim=1)).mean(); total = total + ll_; self._part('look', ll_)
            mc = hide['clock'] & (P['clock'].abs().sum(1) > 0)
            if mc.any(): total = total + 0.2 * F.mse_loss(self.out_clock(h[mc]), P['clock'][mc])
            if 'depth' in hide:
                mn = hide['depth'] & (P['near_seen'] > 0)
                if mn.any(): total = total + (self.out_near(h[mn]) - P['near'][mn]).abs().mean()
            ok = ~torch.isnan(P['tdepth'])                                    # a device's depth: only a teacher (log metres)
            if ok.any():
                pd = self.out_depth(h); total = total + 0.5 * (pd[ok] - torch.log(P['tdepth'][ok].clamp(min=0.1))).abs().mean()
            dd = self.diary['day']; nxt = [self._rec(s + t + 1) if s + t + 1 < N and dd[s + t + 1] == dd[s + t] else None for s in starts]   # the next moment, same day
            mv = torch.tensor([r is not None and r.get('body') is not None for r in nxt])
            if mv.any():                                                     # act: what its body did next (first from the person carrying it)
                tg = torch.stack([F.pad(torch.as_tensor(np.asarray(nxt[b]['body'], np.float32)).flatten()[:4], (0, max(0, 4 - len(np.asarray(nxt[b]['body']).flatten())))) for b in range(B) if mv[b]])
                # reward it perceives itself: the light came on (its own pixels got much brighter) -> learn what led there more strongly
                # its OWN moves are copied only when they led to the light (else it learns its own random habits back, e.g. pressing all the time)
                br = [self._lit_ahead(min(N - 1, s + t)) for b, s in enumerate(starts) if mv[b]]; me = [bool(nxt[b].get('selfdrive')) for b in range(B) if mv[b]]   # (2026-12-12) the light within 5 moments, as meant
                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]
                wa = self._warn_ahead(); wn = [float(wa[s + t + 1]) if wa is not None and s + t + 1 < len(wa) else 0.0 for b, s in enumerate(starts) if mv[b]]   # (life 10 T) a sharp 'no' heard soon after   # (2026-12-12) 'good!' heard soon after
                fd = [max(self._dv('fed', s + t + j) for j in (1, 2, 3)) for s in [s for b, s in enumerate(starts) if mv[b]]]; br = [float(x) for x in br]   # (life 8; audit 13 Dec) the milk within 3 moments is its OWN reward, apart from the light: the press guard and the wasted-press cost see only the light led there is learned more strongly
                dsc = [self._dv('disc', s + t + 1) for b, s in enumerate(starts) if mv[b]]                                  # (7C) a change it caused the next moment
                cur = [float(self._dv('surp', s + t + 1) > 0.15 and self._dv('surp', s + t + 3) < 0.5 * self._dv('surp', s + t + 1)) for b, s in enumerate(starts) if mv[b]]   # (7C) surprised, then understood
                rw = torch.tensor([(0.0 if m and not (x or f or q > 0 or dd > 0 or cc > 0) else 1.0) + self.reward_w * x + self.reward_w * f + self.praise_w * q + self.disc_w * dd + self.curio_w * cc for x, f, m, q, dd, cc in zip(br, fd, me, pr, dsc, cur)])
                wq = torch.tensor([float(w) if m else 0.0 for w, m in zip(wn, me)])   # (life 10 T) its own move that a sharp 'no' followed: not copied
                if (wq > 0).any(): rw = (rw - getattr(self, 'warn_w', 3.0) * wq).clamp(min=0.0)
                pa = self.out_act(h[mv]); mse = F.mse_loss(pa[:, :3], tg[:, :3], reduction='none').mean(1); bce = F.binary_cross_entropy_with_logits(pa[:, 3], tg[:, 3], pos_weight=torch.tensor(self.press_w), reduction='none')
                if self._press_stats is not None:                           # (6A guard) the presses that brought the light: does the press head still say press?
                    lit = torch.tensor([bool(x) for x in br]); own = torch.tensor(me); good = lit & (tg[:, 3] > 0.5); ps = self._press_stats   # (audit 2026-12-12) its own presses apart; and how often it says press where no light came
                    if (good & own).any(): ps[0] += int((pa[good & own, 3] > 0).sum()); ps[1] += int((good & own).sum())
                    if good.any(): ps[4] += int((pa[good, 3] > 0).sum()); ps[5] += int(good.sum())
                    if (~lit).any(): ps[2] += int((pa[~lit, 3] > 0).sum()); ps[3] += int((~lit).sum())
                rp = rw.clamp(max=1.5)                                     # (2026-12-12) a lucky press counted 12x (reward 6 x press 2): it pressed everywhere
                if rw.sum() > 0: la_ = 0.5 * (mse * rw).sum() / rw.sum() + 0.5 * (bce * rp).sum() / rp.sum(); total = total + la_; self._part('act', la_)
                if (wq > 0).any():                                           # (life 10 T) the press the parent said 'no!' to: pushed toward 'do not press', as strongly as the no was close
                    wp = wq * (tg[:, 3] > 0.5).float()
                    if (wp > 0).any(): total = total + getattr(self, 'warn_w', 3.0) * (F.binary_cross_entropy_with_logits(pa[:, 3], torch.zeros(len(wp)), reduction='none') * wp).sum() / wp.sum()
                if self.press_cost > 0:                                      # its own press that brought no light (nothing, or the light off again): not here
                    wasted = torch.tensor([bool(m and not x and float(tg[i, 3]) > 0.5) for i, (x, m) in enumerate(zip(br, me))])
                    if wasted.any(): total = total + self.press_cost * F.binary_cross_entropy_with_logits(pa[wasted, 3], torch.zeros(int(wasted.sum())))
                if self.bump_cost > 0:                                       # (life 7A) the move that hit the wall: forward -> 0 there (its own drive only)
                    bumped = torch.tensor([bool(nxt[b].get('bump')) and bool(nxt[b].get('selfdrive')) for b in range(B) if mv[b]])
                    if bumped.any(): total = total + self.bump_cost * (pa[bumped, 0].clamp(min=0) ** 2).mean()
                    reared = torch.tensor([bool(((nxt[b].get('body') is not None and len(np.asarray(nxt[b]['body']).flatten()) >= BODY) and float(np.asarray(nxt[b]['body']).flatten()[16]) > 0.5) and bool(nxt[b].get('selfdrive'))) for b in range(B) if mv[b]])
                    if reared.any(): total = total + self.bump_cost * (pa[reared, 0].clamp(max=0) ** 2).mean()   # (life 9 step 1) backed into something: backwards -> 0 there
                hb = [np.asarray(nxt[b]['body'], np.float32).flatten() for b in range(B) if mv[b]]; hh = torch.tensor([len(v) >= BODY for v in hb])
                if hh.any():                                                 # (life 9 step 1) the hand: posture copied; a reach / grasp copied only when its own hand made contact and lifted, or when a person's hand did it (imitation)
                    th = torch.stack([torch.as_tensor(v[11:11 + HAND]) for v in hb if len(v) >= BODY]); ph = pa[hh]; ownh = torch.tensor(me)[hh]
                    # (life 10 D4) reach / grasp are learned from what the hand DID, each kind apart; the passive carried moments (a held thing in a carried hand, no act) are masked
                    rr = [(nxt[b].get('reach') or {}) for b in range(B) if mv[b]]; rr = [r for r, v in zip(rr, hb) if len(v) >= BODY]
                    tb = lambda f: torch.tensor([bool(f(r)) for r in rr])
                    by_self, by_other = tb(lambda r: r.get('by') == 'self'), tb(lambda r: r.get('by') not in (None, 'self'))
                    lifted, dropped, used = tb(lambda r: r.get('lifted')), tb(lambda r: r.get('dropped')), tb(lambda r: r.get('used'))
                    placed = tb(lambda r: r.get('dropped') and (r.get('change') or {}).get('kind') not in (None, 'drop', 'fall'))   # let go INTO or ONTO something: a release that was meant
                    contact, reached, load = th[:, 3] > 0.5, th[:, 1] > 0.5, th[:, 4] > 0.5
                    hit = ownh & contact & by_self; miss = ownh & reached & ~contact & ~load; use_ = ownh & used & by_self   # its own reach that touched / that touched nothing / that used the held thing
                    lift = ownh & lifted & by_self; hold = ownh & load & ~lifted & ~dropped; rel = ownh & placed & by_self   # its own grasp that lifted / kept holding / let go on purpose
                    imit = ~ownh & contact & by_other & (lifted | used)           # a person's hand did it: imitation; every other carried moment is masked
                    nh, nm = int(hit.sum()), int(miss.sum()); wm = (max(0.1, min(1.0, nh / nm)) if nm else 0.0)   # balanced misses: together as much as the hits (floor 0.1 when there are none)
                    wr = hit.float() + use_.float() + imit.float() + wm * miss.float(); tr = (hit | use_ | imit).float()
                    wg = lift.float() + 0.3 * hold.float() + rel.float() + imit.float(); tg_ = (lift | hold | (imit & (lifted | used))).float()
                    lp_ = F.mse_loss(ph[:, 6], th[:, 0])
                    if wr.sum() > 0: lp_ = lp_ + (F.binary_cross_entropy_with_logits(ph[:, 7], tr, reduction='none') * wr).sum() / wr.sum()
                    if wg.sum() > 0: lp_ = lp_ + (F.binary_cross_entropy_with_logits(ph[:, 8], tg_, reduction='none') * wg).sum() / wg.sum()
                    total = total + 0.5 * lp_; self._part('hand', 0.5 * lp_)
                    if getattr(self, '_hand_stats', None) is not None:
                        hs = self._hand_stats
                        for k_, v_ in (('hit', hit), ('miss', miss), ('use', use_), ('lift', lift), ('hold', hold), ('release', rel), ('imit', imit), ('masked', ~ownh & ~imit), ('n', hh)): hs[k_] = hs.get(k_, 0) + int(v_.sum())
                    hungry = torch.tensor([len(v) >= BODY and float(v[11 + HAND + 6]) > 0.5 for v in hb if len(v) >= BODY])
                    sat = ownh & (th[:, 0] < 0.5) & hungry                     # sitting while hungry: a need is loud, it should be up
                    if self.press_cost > 0 and sat.any(): total = total + self.press_cost * ((1.0 - ph[sat, 6]).clamp(min=0) ** 2).mean()
            gz = torch.tensor([r is not None and r.get('gaze') is not None for r in nxt])
            if gz.any():
                tg = torch.stack([torch.as_tensor(np.asarray(nxt[b]['gaze'], np.float32)) for b in range(B) if gz[b]])
                total = total + 0.5 * F.mse_loss(self.out_act(h[gz])[:, 4:], tg)
            tl = [(nxt[b].get('tilt') if nxt[b] is not None else None) for b in range(B)]; tm = torch.tensor([t_ is not None and bool(nxt[b].get('selfdrive')) for b, t_ in enumerate(tl)])
            if tm.any():                                                 # (life 10 D6) looking down: where its own hand met something, the tilt it had is copied; elsewhere a small pull to level
                tt = torch.tensor([float(tl[b]) for b in range(B) if tm[b]]); gy = self.out_act(h[tm])[:, 5]
                hb_ = [(np.asarray(nxt[b]['body'], np.float32).flatten() if nxt[b].get('body') is not None else None) for b in range(B) if tm[b]]
                work = torch.tensor([v is not None and len(v) >= BODY and bool(v[14] > 0.5 or v[15] > 0.5) for v in hb_])
                w_ = work.float() + GAZE_COST * (~work).float(); tg_ = torch.where(work, tt / TILT_MAX, torch.zeros_like(tt))
                lg_ = (F.mse_loss(gy, tg_, reduction='none') * w_).sum() / w_.sum(); total = total + 0.5 * lg_; self._part('gaze', lg_)
            if self.talk: lt_ = self._talk_loss(h, recs, nxt, idx=[min(N - 1, s_ + t) for s_ in starts]); total = total + lt_; self._part('talk', lt_)
            if self.feel_on:                                                 # (life 7A) predict the next moment's D,S,A from this state
                fb = [b for b in range(B) if nxt[b] is not None and nxt[b].get('feel') is not None and recs[b].get('feel') is not None]
                if fb:
                    ftg = torch.tensor([list(nxt[b]['feel'])[:3] for b in fb], dtype=torch.float32); hf = h[fb].detach() if self.feel_detach else h[fb]
                    lf_ = self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg); total = total + lf_; self._part('feel', lf_)
                rows = [(b, r) for b, r in ((b, self._dfeel_target(min(N - 1, starts[b] + t))) for b in range(B)) if r is not None]   # (7B.6) the change of D,S,A at +1 and +4, given the command it gave
                if rows:
                    hb = h[[b for b, _ in rows]]; hb = hb.detach() if self.feel_detach else hb
                    ow = torch.tensor(np.stack([r[1] for _, r in rows])); tg = torch.tensor(np.stack([r[0] for _, r in rows]))
                    wd = 1.0 + 4.0 * (tg.abs() > 0.02).float()           # (life 10 D3) a moved feeling weighs 5x: the head must learn the changes, not the many zeros
                    ld_ = self.dfeel_w * (wd * F.smooth_l1_loss(torch.tanh(self.out_dfeel(torch.cat([hb, ow], 1))), (tg * self.dfeel_scale).clamp(-1, 1), reduction='none')).sum() / wd.sum(); total = total + ld_; self._part('dfeel', ld_)
            if getattr(self, 'change_on', False):                             # (life 10 D7) what its own hand changes next, given the command it gave: a change weighs 5x the many 'none'
                rows = [(b, r) for b, r in ((b, self._change_target(min(N - 1, starts[b] + t))) for b in range(B)) if r is not None]
                if rows:
                    hb = h[[b for b, _ in rows]].detach(); ow = torch.tensor(np.stack([r[1] for _, r in rows])); tg = torch.tensor([r[0] for _, r in rows], dtype=torch.long)
                    wc = 1.0 + 4.0 * (tg > 0).float()
                    lc_ = self.change_w * (wc * F.cross_entropy(self.out_change(torch.cat([hb, ow], 1)), tg, reduction='none')).sum() / wc.sum(); total = total + lc_; self._part('change', lc_)
            if self.think:                                                   # worth, pondering, and imagining the next moment from its own command
                tl, hi_prev = think_loss(self, h, P, hide, recs, nxt, [min(N - 1, s + t) for s in starts]); total = total + self.think_w * tl
            if 'body' in hide:                                               # the senses check each other: the look's change must tell how it moved
                mb = hide['body'] & (P['body_seen'] > 0)
                if mb.any(): total = total + 0.2 * F.mse_loss(self.out_body(h[mb]), P['body'][mb])
            if 'ir' in hide:
                mi = hide['ir'] & (P['ir_seen'] > 0)
                if mi.any(): total = total + (1 - F.cosine_similarity(self.out_ir(h[mi]), P['irl'][mi].detach(), dim=1)).mean()
            ms = (hide['sound'] & (P.get('sound_seen', P['sound_on']) > 0)) if 'sound' in hide else torch.zeros(B, dtype=torch.bool)
            if ms.any(): total = total + (1 - F.cosine_similarity(self.out_sound(h[ms]), P['sound'][ms].detach(), dim=1)).mean()
            if self.mouth is not None and not self.talk:                    # its mouth tries to make the sound of this moment from its own state
                from .mouth import picture_any
                hs = [b for b, r in enumerate(recs) if r.get('sound') is not None]
                if hs: total = total + self.mouth_w * self.mouth.loss(h[hs], torch.stack([picture_any(self.mouth, sound=recs[b]['sound']) for b in hs]))
            n += 1
        return total / max(1, n)

    def _reply(self, n):
        """what the person near it said the next moment: 'yes' (done), 'no' (understood, but their own will), a word said back
        (understood, or 'did you say ...?': its clean picture), or nothing"""
        if n is None: return None, None
        ws = [w for v in n['voices'] if v['who'] == 0 for w in v['words']]
        if self.yes_word in ws: return 'yes', None
        if self.no_word is not None and self.no_word in ws: return 'no', None
        if n.get('speech') is not None: return 'word', n['speech']
        return None, None

    def _reply_ahead(self, i, ahead=6):
        """(audit 14 Dec) the person's answer to what it said at diary moment i: in the next moment, or up to `ahead` moments later the same day
        (the family's scheduler waits for a pause), but not past its own next utterance"""
        dd = self.diary['day']; N = len(dd)
        an = self.diary.get('ans9', [])
        for j in range(i + 1, min(N, i + 1 + ahead)):
            if dd[j] != dd[i]: break
            r = self._rec(j); k, w = self._reply(r); am = an[j] if j < len(an) else None
            if k is not None and (am is None or i - 1 <= j - am <= i + 1): return k, w   # (language brief 14 Dec) an answer carries how many moments ago the utterance it answers was: only a reply to THIS one counts
            if r.get('said'): break
        return None, None

    @staticmethod
    def _relief(r, n, dD=0.1, dP=0.2):
        """(life 7A step 9) between diary page r and the next n: its unmet need fell by dD, or its pain by dP"""
        a, b = (r or {}).get('feel'), (n or {}).get('feel')
        if not a or not b: return False
        a, b = list(a), list(b)
        return (a[0] - b[0] > dD) or (len(a) > 4 and len(b) > 4 and a[4] - b[4] > dP)

    def _answered(self, n):
        """the next moment the person near it said 'yes' (it heard that its sound was understood)"""
        return n is not None and self.yes_word is not None and any(v['who'] == 0 and self.yes_word in v['words'] for v in n['voices'])

    def _talk_loss(self, h, recs, nxt, idx=None):
        """its own commands vs what it felt (whose movement was it), when to speak, and what its mouth makes"""
        B = len(recs); total = torch.zeros(()); rw = self.reward_w
        # whose movement: it compares what it told its body (efference copy, next moment's 'own') with what its body felt
        ai, at = [], []
        for b in range(B):
            n = recs[b]                                                      # this moment: what it commanded before, what its body felt now
            if n.get('own') is None or n.get('body') is None: continue
            cmd = np.asarray(n['own'], np.float32)[:3]; felt = np.asarray(n['body'], np.float32).flatten()[:3]
            if max(np.abs(cmd).max(), np.abs(felt).max()) < 0.1: continue           # nothing moved and nothing was asked: no question
            ai.append(b); at.append(float(np.abs(cmd - felt).max() < 0.15))
        if ai: total = total + 0.5 * F.binary_cross_entropy_with_logits(self.out_agency(h[ai])[:, 0], torch.tensor(at))
        # when to speak: like the people near it (they speak in these moments), more where its own sound was answered
        # being heard is winning; not being heard is NOT punished into silence (the person may just not have listened): only a
        # little less wish to speak there, so it keeps trying
        st, sw_ = torch.zeros(B), torch.ones(B); rep = [(self._reply_ahead(idx[b]) if idx is not None else self._reply(nxt[b])) if r.get('said') else (None, None) for b, r in enumerate(recs)]   # (audit 14 Dec) an answer may come a few moments late
        ans = [k == 'yes' for k, _ in rep]
        for b, r in enumerate(recs):
            if r.get('speech') is not None: st[b] = 1.0
            if r.get('said'):
                k = rep[b][0]
                if k == 'yes': st[b], sw_[b] = 1.0, rw                          # it asked and it happened
                elif k == 'no': st[b], sw_[b] = 1.0, 1.0                        # understood, refused: talking works
                elif k == 'word': st[b], sw_[b] = 1.0, self.echo_say_w          # (life 7A step 9) a word said back teaches the mouth (below), the wish to speak only lightly
                elif r.get('speech') is None: sw_[b] = 0.1                       # not answered, no teacher: only a little less wish to speak
                if self._relief(r, nxt[b]): st[b], sw_[b] = 1.0, rw             # (7B) relief ON TOP of the reply chain (7A's if/elif overwrote yes/no/word with 0.1)
        total = total + 0.3 * (F.binary_cross_entropy_with_logits(self.out_say(h)[:, 0], st, reduction='none') * sw_).sum() / sw_.sum()
        if getattr(self, 'out_voice', None) is not None:                     # (life 7A step 3) how it sounded where that was answered: keep those controls
            vb = [b for b, r in enumerate(recs) if r.get('said') and r.get('vctl') is not None]
            if vb:
                tv = torch.tensor([list(recs[b]['vctl'])[:4] for b in vb], dtype=torch.float32); wv = torch.tensor([rw if ans[b] else 0.0 for b in vb]) + 0.05
                pv = torch.sigmoid(self.out_voice(h[vb])); total = total + self.voice_w * (((pv - tv) ** 2).mean(1) * wv).sum() / wv.sum()
        # its mouth copies WORDS (the clean word a person near it said), repeats its own sound where that was understood, else stays quiet
        if self.mouth is not None:
            FB, FT = self.mouth.FB, self.mouth.FT; fits = lambda P: P is not None and tuple(P.shape) == (FB, FT)   # pictures of an older mouth are skipped
            tg, wt = [], []
            for b, r in enumerate(recs):
                if ans[b] and fits(r.get('vpic')) and r.get('guess') is not None and float(r.get('wclose') or 0.0) >= self.lenient_w: tg.append(r['vpic'].float()); wt.append(rw)   # (life 7A voice fix) answered AND near a word: repeat it. An answered babble is not copied (the say head still learns that speaking worked)
                elif rep[b][0] == 'word' and fits(rep[b][1]): tg.append(rep[b][1].float()); wt.append(2.0)   # the person said back the word it was trying: copy that
                elif fits(r.get('speech')): tg.append(r['speech'].float()); wt.append(1.0)
                else: tg.append(torch.zeros(FB, FT)); wt.append(0.1)
            wt = torch.tensor(wt)
            if self.mouth.version == 2: total = total + self.mouth_w * self.mouth.loss(h, torch.stack(tg), wt)   # also hearing itself through its decoder
            else: per = ((self.mouth(h) - torch.stack(tg)) ** 2).mean((1, 2)); total = total + self.mouth_w * (per * wt).sum() / wt.sum()
        return total

    def _word_loss(self, n):
        """(life 12 W3) a word is asked of its mouth (the word embedding) from a state of its own day (or rest): its mouth must make a real
        recording of that word (one of many speakers). say_bank: word id -> clips (every word of its world that has recordings)."""
        from .mouth import picture_any
        ids = list(self.say_bank); d = self.diary; N = len(d['day']) if d and 'day' in d else 0; recs, tg, wids = [], [], []
        for _ in range(n):
            wid = ids[self.rng.randrange(len(ids))]; clips = self.say_bank[wid]; c = np.asarray(clips[self.rng.randrange(len(clips))], np.float32)
            L = getattr(self, 'echo_len', 8000); j = max(range(0, max(1, len(c) - L + 1), 800), key=lambda a: np.abs(c[a:a + L]).mean()); x = np.pad(c[j:j + L], (0, max(0, L - len(c[j:j + L]))))
            tg.append(picture_any(self.mouth, sound=np.stack([x, x]).astype(np.int16)).float()); wids.append(wid)
            i = self.rng.randrange(N) if N > 0 and self.rng.random() < 0.7 else None   # from a moment of its own life, or from rest
            recs.append(self._rec(i) if i is not None else {'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': None, 'hold': (0, 0)})
        with torch.no_grad(): h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]   # the state only sets the scene: the word must carry the sound
        return self.mouth.loss(h, torch.stack(tg), torch.ones(n), word=torch.tensor(wids))

    def _echo_loss(self, n, delays=(0, 0, 1, 2, 4)):
        """F: a person (one of hundreds of real speakers) says one of its first words; its state right after hearing it must make
        that word with its mouth (hear it, then say it back). The words are real recordings (words.npz), not the ones it lived with only."""
        from .mouth import picture_any
        ids = list(self.echo_bank); recs, tg = [], []
        for _ in range(n):
            wid = ids[self.rng.randrange(len(ids))]; clips = self.echo_bank[wid]; c = np.asarray(clips[self.rng.randrange(len(clips))], np.float32)
            L = getattr(self, 'echo_len', 8000); j = max(range(0, max(1, len(c) - L + 1), 800), key=lambda a: np.abs(c[a:a + L]).mean()); x = np.pad(c[j:j + L], (0, max(0, L - len(c[j:j + L]))))
            st = np.clip(np.stack([x, x]) + 30 * np.random.default_rng(self.rng.randrange(1 << 30)).standard_normal((2, L)), -32768, 32767).astype(np.int16)
            recs.append({'look': None, 'voices': [voice([wid], who=0)], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st, 'hold': (wid, 0)})
            tg.append(picture_any(self.mouth, sound=np.stack([x, x]).astype(np.int16)).float())
        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]
        d = delays[self.rng.randrange(len(delays))]                        # (7B) then silence: it must hold the word and say it later
        for a in range(1, d + 1):
            h = self._step(h, self._pack([{'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': None, 'hold': (r['hold'][0], a)} for r in recs]))[0]
        return self.mouth.loss(h, torch.stack(tg), torch.ones(n))

    def _hear_loss(self, n):
        """(7B) many people say one of its first words; from the SOUND alone (no word beside it) its word head must name the word"""
        ids = list(self.echo_bank); recs, tg = [], []
        for _ in range(n):
            wid = ids[self.rng.randrange(len(ids))]; clips = self.echo_bank[wid]; c = np.asarray(clips[self.rng.randrange(len(clips))], np.float32)
            L = getattr(self, 'echo_len', 8000); j = max(range(0, max(1, len(c) - L + 1), 800), key=lambda a: np.abs(c[a:a + L]).mean()); x = np.pad(c[j:j + L], (0, max(0, L - len(c[j:j + L]))))
            st = np.clip(np.stack([x, x]) + 30 * np.random.default_rng(self.rng.randrange(1 << 30)).standard_normal((2, L)), -32768, 32767).astype(np.int16)
            recs.append({'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st}); tg.append(int(wid))
        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]
        return F.cross_entropy(self.out_words(h), torch.tensor(tg))

    def nap_learn(self, steps=6):
        """(life 8) a nap is a small night: a few steps over today's moments only (and the word bank), no rollback guard, nothing fetched
        from the box. The real night, with its guard and its old days, still comes at the end of the day."""
        d = self.diary; N = len(d['day']); today = [i for i in range(N) if d['day'][i] >= self.mem.day and self._trainable(i)]   # (8B step 2) held segments stay out
        if len(today) < 2 * (self.window + self.burn): return 0
        n = 0; guard = len(self._beh['hits']) >= self.beh_min                    # (8B step 2) a nap is rechecked on the behaviour set: a lost press undoes it
        if guard: bh0 = self._behave(); snap = {k: v.clone() for k, v in self.state_dict().items()}; osnap = copy.deepcopy(self.opt.state_dict())
        with torch.enable_grad():                                            # called from the day (talk.moment runs without grad)
          for _ in range(steps):
            starts = [self.rng.choice(today) for _ in range(min(self.batch, 32))]
            self.opt.zero_grad(); loss = self._loss(starts, self.rng)
            if self.word_bank and self.ears is not None and self.bank_w > 0: loss = loss + self.bank_w * self._bank_loss(8)
            loss.backward(); nn.utils.clip_grad_norm_(self.parameters(), 1.0); self.opt.step(); n += 1
        self.opt.zero_grad()
        if guard:
            bh1 = self._behave(); r0, dr, _ = self.press_guard
            if bh0[0] >= r0 and bh1[0] < bh0[0] - dr:
                self.load_state_dict(snap); self.opt.load_state_dict(osnap); self.nights['napUndone'] = self.nights.get('napUndone', 0) + 1; return 0
        return n

    def bank_today(self):
        """(life 8) today's moments where a person's subtitled words came with sound: into the word bank (int16 sound, word ids)"""
        d = self.diary; n0 = len(self.word_bank)
        for i in range(len(d['day'])):
            if d['day'][i] < self.mem.day or i >= len(d['sound']) or d['sound'][i] is None or self._held_seg(i): continue   # (8B step 2) a held moment's words are not practised either
            ws = sorted({int(w) for v in d['voices'][i] if v.get('who') == 0 for w in v['words'] if w is not None and int(w) >= 0})
            if ws: self.word_bank.append((np.asarray(d['sound'][i], np.int16).copy(), ws))
        return len(self.word_bank) - n0

    def _bank_loss(self, n):
        """(life 8) from the SOUND alone of a moment someone spoke to it, name one of the words they said"""
        recs, tg = [], []
        for snd, w in self._bank_pick(n):
            x = snd.astype(np.float32)
            st = np.clip(x + 30 * np.random.default_rng(self.rng.randrange(1 << 30)).standard_normal(x.shape), -32768, 32767).astype(np.int16)
            recs.append({'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st}); tg.append(w)
        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]
        return F.cross_entropy(self.out_words(h), torch.tensor(tg))

    def _bank_pick(self, n):
        """(8B step 6) balanced per word: pick the word uniformly among the words the bank holds, then one of its sounds; the target is that word
        (before: a bank entry uniformly, so the words said most were drilled most). Balance per speaker is not possible: the bank keeps no speaker."""
        if getattr(self, '_bank_idx', (None,))[0] != len(self.word_bank):
            idx = {}
            for i, (_, ws) in enumerate(self.word_bank):
                for w in ws: idx.setdefault(int(w), []).append(i)
            self._bank_idx = (len(self.word_bank), sorted(idx), idx)
        _, words, idx = self._bank_idx; out = []
        for _ in range(n):
            w = words[self.rng.randrange(len(words))]; i = idx[w][self.rng.randrange(len(idx[w]))]; out.append((self.word_bank[i][0], w))
        return out

    def _praise_ahead(self, k=6):
        """per diary moment: praise heard in the next k moments of the same day (1 next, 0.8 after that, ...); cached per diary length"""
        if not getattr(self, 'praise_on', False): return None
        d = self.diary; N = len(d['day'])
        if self._praise[0] == N: return self._praise[1]
        pr = d.get('praised', []); heard = np.array([bool(pr[i]) if i < len(pr) else False for i in range(N)], np.float32)   # only real praise, never 'good morning'
        day = np.asarray(d['day']); out = np.zeros(N, np.float32)
        for j in range(1, k + 1):
            same = np.zeros(N, bool); same[:N - j] = day[j:] == day[:N - j]; v = np.zeros(N, np.float32); v[:N - j] = heard[j:]
            out = np.maximum(out, np.where(same, v * 0.8 ** (j - 1), 0))
        self._praise = (N, out); return out

    def _warn_ahead(self, k=6):
        """(life 10 T) per diary moment: a parent's sharp 'no' heard in the next k moments of the same day (1 next, 0.8 after that, ...); cached per diary length"""
        if not getattr(self, 'warn_on', False): return None
        d = self.diary; N = len(d['day']); c = getattr(self, '_warn', (0, None))
        if c[0] == N: return c[1]
        pr = d.get('warned', []); heard = np.array([bool(pr[i]) if i < len(pr) else False for i in range(N)], np.float32)
        day = np.asarray(d['day']); out = np.zeros(N, np.float32)
        for j in range(1, k + 1):
            same = np.zeros(N, bool); same[:N - j] = day[j:] == day[:N - j]; v = np.zeros(N, np.float32); v[:N - j] = heard[j:]
            out = np.maximum(out, np.where(same, v * 0.8 ** (j - 1), 0))
        self._warn = (N, out); return out

    # ---------------- (8B step 2) evaluation hygiene ----------------
    SEG, HELD_MOD, HELD_R, AHEAD = 40, 8, 3, 9                              # the diary in segments of 40 moments; every 8th segment is held out; a window's targets look up to 9 moments on

    def _segmented(self):
        """a diary long enough for whole held segments (else, in short toy diaries, the old rule: windows starting at i % 10 == 0 are held)"""
        return len(self.diary['day']) >= (self.HELD_R + 1) * self.SEG + self.window + self.burn + self.AHEAD + 1

    def _held_seg(self, i):
        """is diary moment i in a held segment (never trained on, never a target)?"""
        return self._segmented() and (i // self.SEG) % self.HELD_MOD == self.HELD_R

    def _trainable(self, s):
        """may a training window start at s: none of its moments, nor the future moments its targets look at, lie in a held segment"""
        if not self._segmented(): return s % 10 != 0
        N = len(self.diary['day']); a, b = s // self.SEG, min(N - 1, s + self.window + self.burn + self.AHEAD) // self.SEG
        return all((k % self.HELD_MOD) != self.HELD_R for k in range(a, b + 1))

    def _train_pick(self, pick, tries=12):
        """a picker that only returns trainable starts (None when it found none in a few tries: that draw is skipped)"""
        def p():
            for _ in range(tries):
                s = pick()
                if self._trainable(s): return s
            return None
        return p

    def _judge_starts(self, avail=None, cap=256):
        """the held windows: starts whose window and targets lie inside one held segment (evenly spaced, at most cap, fixed order)"""
        d = self.diary; N = len(d['day']); L = self.window + self.burn + self.AHEAD; out = []
        if not self._segmented(): return [i for i in range(0, N, 10)][-cap:]
        for s in range(N - L):
            if self._held_seg(s) and s // self.SEG == (s + L) // self.SEG and (avail is None or (d['day'][s] in avail and d['day'][s + L] in avail)): out.append(s)
        step = max(1, -(-len(out) // cap))                                   # the stride that spreads at most cap starts over the whole diary
        return out[::step][:cap]

    def _beh_update(self):
        """the fixed behaviour set grows by the settled moments since last time: hits (its own press flipped a lamp on at i+1, anywhere) and
        restraint (it drove on, did not press, no light was coming; from held segments, a few a day). Once in, a moment stays."""
        d = self.diary; N = len(d['day']); b = self._beh; sd = d.get('selfdrive') or []; pr = d.get('press') or []; rest = []
        for i in range(min(b.get('upto', 0), N), N - 1):
            if d['day'][i + 1] != d['day'][i]: continue
            if (i < len(sd) and sd[i] is True) and self._lit_ahead(i): b['hits'].append(i)   # (life 9, 14 Dec) a hit is its own driving moment after which its eye saw the light come, not a switch record
            elif self._held_seg(i) and i + 1 < len(sd) and sd[i + 1] is True and not (i + 1 < len(pr) and pr[i + 1]) and not self._lit_ahead(i): rest.append(i)
        b['upto'] = N
        if rest: b['rest'] = (b['rest'] + rest[::max(1, len(rest) // 8)][:8])[-128:]

    @torch.no_grad()
    def _behave(self):
        """the press head on the fixed behaviour set -> (recall on hits, n hits, press rate on restraint moments, n restraint); None where the set is empty"""
        b = self._beh; N = len(self.diary['day']); L = self.window + self.burn
        b['hits'] = [i for i in b['hits'] if i + 1 < N]; b['rest'] = [i for i in b['rest'] if i + 1 < N]; out = []
        for idx in (b['hits'], b['rest']):
            if not idx: out += [None, 0]; continue
            says = 0
            for c in range(0, len(idx), 32):
                ch = idx[c:c + 32]; starts = [max(0, i - L + 1) for i in ch]; h = torch.zeros(len(ch), self.H); hit = torch.zeros(len(ch), dtype=torch.bool)
                for t in range(L):
                    h, _ = self._step(h, self._pack([self._rec(min(N - 1, s + t)) for s in starts]))
                    at = torch.tensor([s + t == i for s, i in zip(starts, ch)])
                    if at.any(): hit[at] = self.out_act(h[at])[:, 3] > 0
                says += int(hit.sum())
            out += [says / len(idx), len(idx)]
        return tuple(out)

    def _settled(self, i):
        """(8B step 1) does diary page i belong to a day with settled press records (the simulator's own account of contact and lamps)?"""
        p = self.diary.get('press'); d = self.diary['day']
        return p is not None and i < len(d) and getattr(self, '_settled_from', None) is not None and d[i] >= self._settled_from

    def _own_lit(self, i):
        """(8B step 1) 1 if at diary page i its OWN press made contact with a working switch and the lamp went from off to on"""
        p = self.diary.get('press'); r = p[i] if (p is not None and 0 <= i < len(p)) else None
        return float(bool(r and r.get('contact') and r.get('worked') and r.get('by') == 'self' and r.get('after') and not r.get('before')))

    def _lit_ahead(self, i, k=5):
        """1 if the command decided at moment i brought the light: (8B step 1) on settled days, its own press at i+1 that flipped the lamp on;
        on older days (no records) within the next k moments its own eye saw the world get much brighter than at moment i"""
        d = self.diary; N = len(d['day']); im = d.get('image')
        if self._settled(i): return self._own_lit(i + 1) if (i + 1 < N and d['day'][i + 1] == d['day'][i]) else 0.0
        if im is None or i >= len(im) or im[i] is None: return 0.0
        base = float(np.asarray(im[i], np.float32).mean()); sd = d.get('selfdrive'); own = sd is not None and i + 1 < len(sd) and sd[i + 1] is True
        for j in range(i + 1, min(N, i + k + 1)):
            if d['day'][j] != d['day'][i]: break
            if own and j > i + 1 and j < len(sd) and sd[j] is False: break   # (audit 2026-12-12) its own move earns the light only while it still drives: the carrier's press right after a failed try is not its doing
            x = im[j] if j < len(im) else None
            if x is not None and float(np.asarray(x, np.float32).mean()) > 1.8 * base + 10: return 1.0
        return 0.0

    @staticmethod
    def _brighter(r, n, k=5):
        """1 if within the next k moments its own eye saw the world get much brighter (a light came on), else 0 (from raw pixels)"""
        if r.get('image') is None or n is None or n.get('image') is None: return 0.0
        return float(np.asarray(n['image'], np.float32).mean() > 1.8 * np.asarray(r['image'], np.float32).mean() + 10)

    @torch.no_grad()
    def _judge(self, held):
        return float(self._loss(held, random.Random(777))) if held else 0.0

    def _dv(self, key, i):
        """(7C) a number noted on diary page i (disc, surp), 0.0 where the page has none (older pages)"""
        l = self.diary.get(key); v = l[i] if (l is not None and 0 <= i < len(l)) else None
        return float(v) if v is not None else 0.0

    def _dfeel_target(self, i):
        """(7B.6) for diary moment i: (the change of D,S,A at i+1 and i+4 as one vector of 6, the command decided at i = own of i+1), or None"""
        d = self.diary; fl = d.get('feel', []); ol = d.get('own', []); dd = d['day']; N = len(dd)
        if i + 4 >= N or i + 4 >= len(fl) or i + 1 >= len(ol) or ol[i + 1] is None or dd[i + 4] != dd[i] or any(fl[j] is None for j in (i, i + 1, i + 4)): return None
        f0, f1, f4 = (_f4(fl[j]) for j in (i, i + 1, i + 4))                 # (7C) D, S, A, B
        return np.concatenate([f1 - f0, f4 - f0]).astype(np.float32), own_pad(ol[i + 1])[:OWN]

    def _change_target(self, i):
        """(life 10 D7) for diary moment i: (the class of what its own hand changed at i+1, the command decided at i = own of i+1), or None when i+1 was not its own moment"""
        d = self.diary; ol = d.get('own', []); ch = d.get('change', []); sd = d.get('selfdrive', []); dd = d['day']; N = len(dd)
        if i + 1 >= N or i + 1 >= len(ol) or ol[i + 1] is None or dd[i + 1] != dd[i]: return None
        if i + 1 < len(sd) and sd[i + 1] is not None and not sd[i + 1]: return None
        return change_class(ch[i + 1] if i + 1 < len(ch) else None), own_pad(ol[i + 1])[:OWN]

    @torch.no_grad()
    def change_report(self, day, n=400, held=False, days=1):
        """(life 10 D7) the hand's consequence forecast against the hand rule (reach and grasp -> lift): accuracy, and recall / precision / F1 over the
        moments where something changed (a hit = the right class). held=True: on the held segments of the last `days` days (never trained on)"""
        d = self.diary; N = len(d['day']); dd = d['day']
        if held and self._segmented(): lo = next((i for i in range(N) if dd[i] > day - days), N); use = lambda i: self._held_seg(i) and day - days < dd[i] <= day
        else: lo = max(0, N - n); use = lambda i: dd[i] == day
        idx = [i for i in range(lo, N - 1) if use(i) and self._change_target(i) is not None]
        if len(idx) < 20: return None
        h = torch.zeros(1, self.H); K = len(CHANGE_K); conf = np.zeros((K, K), int); rconf = np.zeros((K, K), int)
        for i in range(idx[0], idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r]))
            if use(i):
                tg = self._change_target(i)
                if tg is None: continue
                p = int(self.out_change(torch.cat([h, torch.tensor(tg[1])[None]], 1))[0].argmax()); conf[tg[0], p] += 1; rconf[tg[0], hand_rule(tg[1])] += 1
        def score(c):
            n = int(c.sum()); acc = float(np.trace(c)) / max(n, 1); ch = int(c[1:].sum()); hit = int(np.trace(c[1:, 1:])); pred = int(c[:, 1:].sum())
            rec = hit / ch if ch else None; pre = hit / pred if pred else None; f1 = (2 * rec * pre / (rec + pre)) if (rec and pre) else 0.0
            return n, round(acc, 4), ch, rec, pre, round(f1, 4)
        n, acc, ch, rec, pre, f1 = score(conf); _, racc, _, rrec, rpre, rf1 = score(rconf)
        return {'n': n, 'acc': acc, 'majority': round(float(conf[0].sum()) / max(n, 1), 4), 'changes': ch, 'recall': None if rec is None else round(rec, 4), 'precision': None if pre is None else round(pre, 4), 'f1': f1,
                'ruleAcc': racc, 'ruleRecall': None if rrec is None else round(rrec, 4), 'rulePrecision': None if rpre is None else round(rpre, 4), 'ruleF1': rf1,
                'byClass': {CHANGE_K[k]: [int(conf[k].sum()), int(conf[k, k])] for k in range(K) if conf[k].sum()}, 'held': bool(held and self._segmented())}

    @torch.no_grad()
    def feel_report(self, day, n=400, held=False, days=1):
        """(life 7A) on today's last n moments: |predicted next D,S,A - lived| vs the persistence yardstick (today's = tomorrow's); only moments i%10==0 count.
        (life 10 D3) held=True: on the HELD segments (never trained on, see _held_seg) of the last `days` days instead -> a clean out-of-sample margin for the planner gate"""
        d = self.diary; N = len(d['day']); fl = d.get('feel', []); dd = d['day']
        if held and self._segmented():
            lo = next((i for i in range(N) if dd[i] > day - days), N); use = lambda i: self._held_seg(i) and day - days < dd[i] <= day
        else:
            lo = max(0, N - n); use = lambda i: i % 10 == 0 and dd[i] == day
        idx = [i for i in range(lo, N - 1) if use(i) and i < len(fl) - 1 and fl[i] is not None and fl[i + 1] is not None]
        if len(idx) < 20: return None
        h = torch.zeros(1, self.H); err = per = 0.0; k = 0; de = np.zeros((2, NF)); dp = np.zeros((2, NF)); kd = 0   # (7B.6) the change forecast vs 'no change', at +1 and +4; (life 8) per feeling
        for i in range(idx[0], idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r]))
            if use(i) and fl[i] is not None and i + 1 < len(fl) and fl[i + 1] is not None:
                p = torch.sigmoid(self.out_feel(h))[0]; nx = torch.tensor(list(fl[i + 1])[:3]); now = torch.tensor(list(fl[i])[:3])
                err += float((p - nx).abs().mean()); per += float((now - nx).abs().mean()); k += 1
                tgo = self._dfeel_target(i)
                if tgo is not None:
                    q = torch.tanh(self.out_dfeel(torch.cat([h, torch.tensor(tgo[1])[None]], 1)))[0].numpy() / self.dfeel_scale; de += [np.abs(q[:NF] - tgo[0][:NF]), np.abs(q[NF:] - tgo[0][NF:])]; dp += [np.abs(tgo[0][:NF]), np.abs(tgo[0][NF:])]; kd += 1
        return {'mae': round(err / k, 4), 'persist': round(per / k, 4), 'n': k, 'detached': bool(self.feel_detach), 'held': bool(held and self._segmented()),
                **(dict(dict(dmae1=round(float(de[0][mv_[0]].mean() / kd), 4), dper1=round(float(dp[0][mv_[0]].mean() / kd), 4), dmae4=round(float(de[1][mv_[1]].mean() / kd), 4), dper4=round(float(dp[1][mv_[1]].mean() / kd), 4), dn=kd), dmoved=[int(x) for x in mv_.sum(1)]) if kd and (mv_ := dp > 1e-9).any(1).all() else {}),
                **(dict(lmae1=round(float(de[0][7] / kd), 4), lper1=round(float(dp[0][7] / kd), 4), lmae4=round(float(de[1][7] / kd), 4), lper4=round(float(dp[1][7] / kd), 4)) if kd and NF >= 8 and dp[0][7] > 1e-9 and dp[1][7] > 1e-9 else {})}   # (life 9B) the learning column alone if k else None   # (life 8) judged on the feelings that moved today: a feeling that never changes is 'persistence' for free

    def _judge2(self, held):
        """(6A guard) the held-out loss and, beside it, the press recall on held moments whose press brought the light -> (loss, (recall or None, n))"""
        self._press_stats = [0, 0, 0, 0, 0, 0]; self._parts = {}
        try: loss = self._judge(held)
        finally: ho, no, fh, nf, ha, na = self._press_stats; self._press_stats = None; parts = self._parts; self._parts = None
        hit, n, who = (ho, no, 'own') if no >= self.press_guard[2] else (ha, na, 'any')   # (audit 2026-12-12) its own presses when there are enough of them, else any executed press
        return loss, ((hit / n) if n else None, n, (fh / nf) if nf else None, nf, who), parts

    @torch.no_grad()
    def states(self, recs):
        """the core's state through a stretch of moments (for probes: does its state know where it is?)"""
        h = torch.zeros(1, self.H); out = []
        for r in recs:
            r = dict(r); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r])); out.append(h[0])
        return torch.stack(out)

    # ---------------- a self is one file ----------------
    def save_self(self, path):
        m = self.mem; m._build()
        from .diskdiary import to_disk; to_disk(self.diary, path)          # raw senses onto disk first: the save itself is then small (no second copy in memory)
        from .language9 import lang_state                                  # (life 9 step 8) the next-word readout goes in apart from the self's weights
        from .language12 import organ_state                                 # (life 12 W2) the organ too, apart from the weights
        torch.save({'weights': {k: v for k, v in self.state_dict().items() if not k.startswith(('lang.', 'organ.'))}, 'lang': lang_state(self), 'organ': organ_state(self), 'V': self.V, 'words': list(getattr(self, 'words', None) or []), 'd_eye': self.d_eye, 'H': self.H, 'alpha': self.alpha, 'age_days': self.age_days, 'nights': self.nights,
                    'trained': self.trained, 'h': self.h, 'opt': self.opt.state_dict(), 'shape': {'window': self.window, 'burn': self.burn, 'carry': self.carry, 'blind': self.blind, 'ear_dim': self.ear_dim, 'word_in': getattr(self, 'word_in', True)},
                    'home': (self.home.x0, self.home.y0, self.home.x0 + self.home.nx * CELL, self.home.y0 + self.home.ny * CELL), 'diary': self.diary,
                    'memory': {k: v for k, v in vars(m).items() if not k.startswith('_new')},
                    'ears': (self.ears.config() if hasattr(self.ears, 'config') else {'d': self.ears.d}) if self.ears is not None else None, 'eyes': {'d': self.eyes.d, 'size': self.eyes.size} if self.eyes is not None else None,
                    'stereo': {'max_disp': self.stereo.max_disp, 'step': self.stereo.step} if self.stereo is not None else None,
                    'think': self.think, 'mouth': self.mouth.version if self.mouth is not None else False, 'talk': {'yes': self.yes_word, 'no': self.no_word} if self.talk else None,
                    'change': {'gate': dict(getattr(self, 'change_gate', {})), 'plan': bool(getattr(self, 'change_plan', False))}, 'feel': {'state': self.body.feel(), 'detach': self.feel_detach, 'w': self.feel_w, 'lenient_w': self.lenient_w, 'plan': bool(self.feel_plan), 'lplan': bool(getattr(self, 'learn_plan', False)), 'dw': self.dfeel_w, 'gate': dict(getattr(self, 'feel_gate', {}))} if getattr(self, 'body', None) is not None else None,   # (life 7A)
                    'rng': {'py': self.rng.getstate(), 'torch': torch.get_rng_state(), 'np': np.random.get_state()},   # (7B) the dice go on where they were
                    'memo': {'table': self.memo, 'n': self.memo_n, 'day': self.memo_day},   # (life 10 D1) the memory per place
                    'settled_from': getattr(self, '_settled_from', None), 'beh': self._beh, 'lang_on': bool(getattr(self, 'lang_on', False)),   # (8B step 1, 2)
                    'acuity': {'level': self.acuity.level, 'window': self.acuity.window, 'min_steps': self.acuity.min_steps, 'changes': self.acuity.changes, 'top': self.acuity.LEVELS[self.acuity.top]} if self.acuity is not None else None}, path)

    @staticmethod
    def _pad_cols(v, V0, V):
        """memory tensors with one column per word get zero columns for the new words"""
        if torch.is_tensor(v) and v.dim() == 2 and v.shape[1] == V0: return torch.cat([v, torch.zeros(v.shape[0], V - V0, dtype=v.dtype)], 1)
        if torch.is_tensor(v) and v.dim() == 1 and v.shape[0] == V0 and v.is_floating_point(): return torch.cat([v, torch.zeros(V - V0, dtype=v.dtype)])
        return v

    @staticmethod
    def _grow_words(sd, fresh, V0, V):
        """old weights for the old words; a new word starts unknown: its embedding small, its output never said yet (bias low)"""
        out = dict(sd)
        for k, w in sd.items():
            f = fresh.get(k)
            if f is None or f.shape == w.shape: continue
            if w.dim() >= 1 and w.shape[0] == V0 and f.shape[0] == V and w.shape[1:] == f.shape[1:]:
                if k == 'wemb.weight': add = torch.randn(V - V0, *w.shape[1:]) * w.std() * 0.5
                elif k == 'out_words.bias': add = torch.full((V - V0,), float(w.min()))
                else: add = torch.zeros(V - V0, *w.shape[1:], dtype=w.dtype)
                out[k] = torch.cat([w, add.to(w.dtype)], 0)
            elif w.dim() == 2 and w.shape[1] == V0 and f.shape[1] == V and w.shape[0] == f.shape[0]:
                out[k] = torch.cat([w, torch.zeros(w.shape[0], V - V0, dtype=w.dtype)], 1)
            elif V0 in tuple(w.shape): raise ValueError(f'{k}: cannot grow {tuple(w.shape)} to {tuple(f.shape)}')
            # (audit, 14 Dec) any other shape (the body matrices of an older self) is migrated by load_self, by field name
        return out

    @staticmethod
    def _migrate_body(sd, cur, new):
        """(audit 14 Dec, item 3) a self saved with the old body (11 physical + FEEL felt, no hand) keeps every weight it had:
        the hand's HAND columns (body input) and rows (body prediction) are inserted at index 11, zero, so the felt body keeps
        its columns; the old action head (6 outputs) keeps its rows, the hand's 3 rows (posture, reach, grasp) are appended
        (posture bias 1: it starts standing). Nothing is appended at the wrong end, nothing starts fresh."""
        sd = dict(sd); old_b = 11 + FEEL8
        def tail_cols(w, n): return torch.cat([w, torch.zeros(w.shape[0], n - w.shape[1], dtype=w.dtype)], 1) if w.shape[1] < n else w
        def tail_rows(w, n): return torch.cat([w, torch.zeros((n - w.shape[0],) + tuple(w.shape[1:]), dtype=w.dtype)], 0) if w.shape[0] < n else w
        def ins_cols(w): return tail_cols(torch.cat([w[:, :11], torch.zeros(w.shape[0], HAND, dtype=w.dtype), w[:, 11:]], 1) if w.shape[1] == old_b else w, BODY)
        def ins_rows(w): return tail_rows(torch.cat([w[:11], torch.zeros((HAND,) + tuple(w.shape[1:]), dtype=w.dtype), w[11:]], 0) if w.shape[0] == old_b else w, BODY)
        def ins_nf(w, nf0):                                              # (life 9 step 6) the change forecast [d+1 of nf0 feelings, d+4 of nf0]: later feelings get zero rows at the end of each half
            return torch.cat([tail_rows(w[:nf0], NF), tail_rows(w[nf0:], NF)], 0)
        for k, w in list(sd.items()):
            c = cur.get(k)
            if c is None or tuple(w.shape) == tuple(c.shape): continue
            if k == 'bemb.weight' and w.shape[1] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[1] == BODY: sd[k] = ins_cols(w)             # (life 10 D6b) a 9B self (no tilt column) gets a zero column at the end
            elif k == 'out_body.weight' and w.shape[0] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[0] == BODY: sd[k] = ins_rows(w)
            elif k == 'out_body.bias' and w.shape[0] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[0] == BODY: sd[k] = ins_rows(w)
            elif k in ('out_dfeel.2.weight', 'out_dfeel.2.bias') and w.shape[0] % 2 == 0 and w.shape[0] < 2 * NF and c.shape[0] == 2 * NF: sd[k] = ins_nf(w, w.shape[0] // 2)
            elif k == 'out_act.weight' and w.shape[0] == 6 and c.shape[0] == 9: sd[k] = torch.cat([w, torch.zeros(3, w.shape[1], dtype=w.dtype)], 0)
            elif k == 'out_act.bias' and w.shape[0] == 6 and c.shape[0] == 9: sd[k] = torch.cat([w, torch.tensor([1.0, 0.0, 0.0], dtype=w.dtype)], 0)
        return sd

    @staticmethod
    def load_self(path, **kw):
        s = torch.load(path, weights_only=False); x0, y0, x1, y1 = s['home']; kw = {**s.get('shape', {}), **kw}
        if s.get('ears'):
            if s['ears'].get('wide'):                                      # grown ears (WideEar): the old one and a bigger one beside it
                from .ear import WideEar; q = s['ears']['wide']; kw.setdefault('ears', WideEar(Ear(d=s['ears']['d']), Ear(d=q['d'], w=q['w'], ch=q['ch'])))
            else: kw.setdefault('ears', Ear(d=s['ears']['d']))
        if s.get('eyes'): kw.setdefault('eyes', Eye(d=s['eyes']['d'], size=s['eyes']['size']))
        if s.get('stereo'):
            from .stereo import StereoDepth; kw.setdefault('stereo', StereoDepth(max_disp=s['stereo']['max_disp'], step=s['stereo'].get('step', 2)))
        if s.get('mouth'): kw.setdefault('mouth', 2 if s['mouth'] == 2 else True)
        if s.get('talk'): kw.setdefault('talk', True)
        if s.get('think'): kw.setdefault('think', True)
        if s.get('acuity'):
            from .looks import Acuity; q = s['acuity']; acu = Acuity(level=q['level'], window=q['window'], min_steps=q['min_steps'], top=q.get('top')); acu.changes = q['changes']; kw.setdefault('acuity', acu)
        V0 = s['V']; V = kw.pop('V', None) or V0; assert V >= V0, f'a self never forgets words: {V} < {V0}'
        net = LivingNet5(V, d_eye=s['d_eye'], H=s.get('H', 256), home=Home(x0, y0, x1, y1), alpha=s['alpha'], **kw)
        sd = dict(s['weights'])
        if V > V0: sd = LivingNet5._grow_words(sd, net.state_dict(), V0, V)   # a bigger world: new words, the old ones keep their ids
        sd = dict(sd); was = 2 if s.get('mouth') == 2 else (1 if s.get('mouth') else 0); now = net.mouth.version if net.mouth is not None else 0
        new = []
        if was != now: sd = {k: v for k, v in sd.items() if not k.startswith('mouth.')}; new.append('mouth.')   # a new mouth (voice 2): the rest goes on
        if net.think and not s.get('think'):                                 # it starts to think: one more core input (imagined), new worth/halt heads
            w = sd['core.weight_ih']; sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], 1)], 1); new += ['out_value.', 'out_halt.']
        sd = LivingNet5._migrate_body(sd, net.state_dict(), new)             # (audit 14 Dec) an older body: 11 physical + FEEL -> 11 + HAND + FEEL, by field name
        cur = net.state_dict()                                               # (7C) a saved tensor with fewer input columns is padded; a head of another shape starts fresh
        for k in list(sd):
            if k in cur and tuple(sd[k].shape) != tuple(cur[k].shape) and k != 'core.weight_ih':
                if sd[k].dim() == 2 and sd[k].shape[0] == cur[k].shape[0] and sd[k].shape[1] < cur[k].shape[1]: sd[k] = torch.cat([sd[k], torch.zeros(sd[k].shape[0], cur[k].shape[1] - sd[k].shape[1])], 1)
                else:
                    del sd[k]; pfx = k.split('.')[0] + '.'
                    if pfx not in new: new.append(pfx)
        w = sd['core.weight_ih']; need = net.core.weight_ih.shape[1]
        if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new += ['hemb.', 'odemb.', 'memb.']   # (life 10 D1) memb: the newest input, last   # (7B) the hold input, appended last: an older self starts it from zero
        for head in ('out_voice.', 'out_feel.', 'out_dfeel.', 'odemb.', 'out_who.', 'out_turn.', 'out_change.'):                            # (life 7A) a self saved before the voice/feel heads existed: they start fresh
            if not any(k.startswith(head) for k in sd): new.append(head)
        if new:
            miss = net.load_state_dict(sd, strict=False).missing_keys; assert all(any(k.startswith(p) for p in new) for k in miss), miss
        else: net.load_state_dict(sd)
        net._think_new = net.think and not s.get('think')
        if s.get('change'): net.change_gate = dict(s['change'].get('gate') or {'open': False, 'streak': 0}); net.change_plan = bool(s['change'].get('plan'))   # (life 10 D7)
        net._mouth_new = was != now
        net.age_days, net.nights, net.trained, net.diary, net.h = s['age_days'], s['nights'], s['trained'], s['diary'], s.get('h', net.h)
        net._settled_from = s.get('settled_from')                           # (8B step 1) the first day lived with settled press records
        net._beh = s.get('beh') or {'hits': [], 'rest': [], 'upto': 0}      # (8B step 2) the fixed behaviour set
        from .language9 import lang_restore; lang_restore(net, s.get('lang')); net.lang_on = bool(s.get('lang_on', False))
        net.words = s.get('words') or None                                   # (life 12 S2) the words it had heard, by id
        from .language12 import organ_restore; organ_restore(net, s.get('organ'))   # (life 12 W2) the language organ goes on   # (life 9 step 8) the detached next-word readout goes on
        from .diskdiary import attach; attach(net.diary, path)
        if s.get('opt') is not None and not new and V == V0:              # its optimizer's memory goes on too (else the next nights start from nothing)
            try: net.opt.load_state_dict(s['opt'])
            except (ValueError, KeyError): pass                 # its older raw senses are on disk next to the self
        for k, v in s['memory'].items(): setattr(net.mem, k, LivingNet5._pad_cols(v, V0, V) if V > V0 else v)
        net.mem.V = V
        for c in ('_sb',):                                                   # caches with one column per word: rebuilt on use
            if V > V0 and torch.is_tensor(getattr(net.mem, c, None)): setattr(net.mem, c, LivingNet5._pad_cols(getattr(net.mem, c), V0, V))
        net.words_grown = (V0, V)
        if s.get('talk'): net.yes_word, net.no_word = s['talk']['yes'], s['talk'].get('no')
        if s.get('feel'):                                                    # (life 7A) the felt body goes on where it was
            from .body_state import Body; net.body = Body(); net.body.D, net.body.S, net.body.A, net.body.g, net.body.P = (list(s['feel']['state']) + [0.0])[:5]; net.feel_detach = s['feel'].get('detach', True); net.feel_w = s['feel'].get('w', 0.5); net.lenient_w = s['feel'].get('lenient_w', 0.15); net.feel_plan = bool(s['feel'].get('plan', False)); net.learn_plan = bool(s['feel'].get('lplan', False)); net.dfeel_w = s['feel'].get('dw', 0.5); net.feel_gate = dict(s['feel'].get('gate') or {'open': net.feel_plan, 'streak': 2 if net.feel_plan else 0})   # (7B.6); (life 10 D3) the held-out gate's memory
        q = s.get('memo')                                                    # (life 10 D1) the memory per place goes on (an older self, or another house: it starts empty)
        if q and tuple(q['table'].shape) == tuple(net.memo.shape): net.memo, net.memo_n, net.memo_day = q['table'].clone(), q['n'].clone(), q['day'].clone()
        if s.get('rng'):                                                     # (7B) continue with the same dice
            net.rng.setstate(s['rng']['py']); torch.set_rng_state(s['rng']['torch']); np.random.set_state(s['rng']['np'])
        net.mem._new = []
        return net
