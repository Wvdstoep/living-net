"""
homelife.py — a whole-life SEED: one home where every sense arrives AT ONCE, as in a person's day (owner 2026-12-11: "create
a seed data set for everything at once like a human experience"; finding its way in the dark the human way: knowing what
light is, where the switch is, and putting it on; infrared eyes as a superpower).

From where the body stands and looks, every moment gives RAW signals, never labels:
    eye      a colour image (48 x 64) rendered from its position: walls, floor, things; dark when the room is dark
    ir       two infrared eyes 5 cm apart (as a Gemini 2): they see in the dark (their own light), grey, with a dot pattern
    ears     two ears, raw 16 kHz: the things that make sound now, quieter with distance, left/right by direction
    words    what the people say (still words, until the ears learn speech): the carrier names what it looks at,
             says 'light' when it presses the switch; another person talks elsewhere
    body     its own movement [forward m, sideways m, turn deg, press] + the inner ear (IMU)
    clock    the hour
    teacher  the true depth (as a device's depth chip would give: only a night teacher)
    check    where it really is, the room, the lights (only for the tests; never given to the network)
The body is first CARRIED by a person who lives a day: kettle in the morning, TV in the evening, and in the evening, when a
room is dark, they walk to its switch by the door and press it. Later the network drives the body itself (act()).

talk=True (owner 2026-12-11: "when the robot gets carried it gets movements not from itself, while it knows it can't move it
can talk to express itself"; "words can make things happen"): the person also puts it down now and then (then ITS commands
move the body: driver 'self'), and LISTENS to its sound (listener.py: only a sound close to how people say a word counts):
    'stop' while carried    -> the person says 'yes' and puts it down (it may move itself)
    'go'   while put down   -> the person says 'yes' and picks it up again
    'on'   in a dark room   -> the person says 'yes' and puts the light on (without it they wait a little, and only
                               sometimes put the light on by themselves)
The person is a person, not a machine: they do not always listen (listening=0.8), they may say 'no' to 'stop'/'go' and keep
their own way (own_will=0.25), and when a sound is ALMOST a word they say that word back ("did you say go?"): a clean example of the
word right after its try. Not being understood is never a dead end: it is told what it sounded like, or simply tries again.
run_life calls home.hear_robot(word, guess, closeness) after every moment (talk.py).
"""
import math, numpy as np
from school import soundworld as sw
from school.world import BABY as BABY_WORLD, TODDLER as TODDLER_WORLD, BABY_SPOKEN, BABY7 as BABY7_WORLD, BABY9 as BABY9_WORLD, PUSH

H, W, FOV, CAM_H, CEIL = 48, 64, math.radians(70), 1.4, 2.5
TILT_DOWN, TILT_UP = 1.0, 0.5                                            # (life 10 D6) how far the eye tilts (radians): down to its own hand, up to a face
PHOTOS, PANO_H = 'metre', 1.5                                        # (life 8) how real photos dress the walls: 'metre' (one per metre, 7C), 'wall' (one per wall), 'pano' (a 360 panorama per room, hung at 1.5 m)
RES = 0.1; N = 80                                                     # an 8 x 8 m home in 10 cm cells
ROOMS = ['kitchen', 'living', 'bedroom', 'bathroom']
ROOM_COL = {0: (0.85, 0.75, 0.45), 1: (0.45, 0.6, 0.85), 2: (0.75, 0.5, 0.7), 3: (0.5, 0.8, 0.7)}
FLOOR_COL = {0: (0.55, 0.45, 0.35), 1: (0.4, 0.35, 0.3), 2: (0.35, 0.3, 0.4), 3: (0.75, 0.75, 0.75)}
# things: name, room, x, y, colour, height m, width m, sound kind, when it sounds
THINGS = [('kettle', 0, 1.0, 0.6, (0.9, 0.1, 0.1), 0.9, 0.4, 'kettle', 'used'), ('fridge', 0, 0.5, 3.2, (0.95, 0.95, 0.95), 1.8, 0.7, 'fridge', 'always'),
          ('tv', 1, 7.6, 1.6, (0.1, 0.1, 0.1), 1.2, 1.0, 'tv', 'used'), ('sofa', 1, 5.8, 3.3, (0.2, 0.5, 0.2), 0.8, 1.6, None, None),
          ('phone', 1, 4.6, 0.6, (0.9, 0.8, 0.1), 0.9, 0.3, 'phone', 'used'), ('bed', 2, 1.2, 7.3, (0.3, 0.3, 0.8), 0.6, 1.6, None, None),
          ('tap', 3, 7.5, 7.4, (0.7, 0.7, 0.75), 1.0, 0.4, 'tap', 'used'), ('dog', 2, 2.8, 5.0, (0.55, 0.35, 0.15), 0.5, 0.6, 'dog', 'sometimes')]
# a light switch per room, on the wall by its door, and where a person stands to press it (facing it)
SWITCH = {0: (3.9, 1.0), 1: (4.1, 1.0), 2: (3.9, 7.0), 3: (4.1, 7.0)}
STAND = {0: (3.4, 1.0, 0.0), 1: (4.6, 1.0, math.pi), 2: (3.4, 7.0, 0.0), 3: (4.6, 7.0, math.pi)}
WORDS = [t[0] for t in THINGS] + ['light', 'dark', 'tea', 'sleep'] + ROOMS + ['tomorrow', 'school', 'dinner'] + ['on', 'off', 'go', 'stop', 'yes', 'no', 'house']
SPOKEN = ('dog', 'bed', 'on', 'off', 'go', 'stop', 'yes', 'no', 'house')   # said aloud with real recorded words (Speech Commands)
WID = {w: i for i, w in enumerate(WORDS)}
from school.world import TODDLER as _T; WID = dict(_T.WID)           # every world's words keep the baby's numbers (worlds only add words): one map for all
from school.family import FAMILY_NEW as _FN; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _FN if w not in WID])})
from school.things9 import NEW_WORDS as _W9; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _W9 if w not in WID])})   # (life 9 step 2) the words of the new things, after the family's
from school.speech9 import NEW_WORDS as _S9; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _S9 if w not in WID])})
from school.words12 import words12 as _W12; WID.update({w: len(WID) + i for i, w in enumerate(_W12(list(WID)))})   # (life 12 S1) the first two years' words, after all the others   # (life 9 step 3) the words of the talk about them   # the talking family's words come after all of them
ALL_WORDS = [w for w, _ in sorted(WID.items(), key=lambda kv: kv[1])]           # (2026-12-12) every word by its id: baby, toddler, family

def room_of(x, y): return (1 if x >= 4 else 0) + (2 if y >= 4 else 0)
MOVING = ('phone',)   # (6A memory) things that move house during a life: the viewer follows them frame by frame
LAYOUT = {}   # (6A) the life's switch layout {'switch': {room: (x, y)}, 'stand': {room: (x, y, face)}}; run_life fills it from its home so every test home is the same house

def _walls():
    g = np.zeros((N, N), bool); g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = True
    g[39:41, :] = True; g[:, 39:41] = True                               # inner walls at 4 m
    for a, b in ((15, 25), (55, 65)): g[39:41, a:b] = False; g[a:b, 39:41] = False   # doors 1 m wide
    return g                                                             # g[x_cell, y_cell]
WALL = _walls()
# a fixed infrared dot pattern on everything (the projector's dots, fixed to the world so both IR eyes see the same dots)
_DOTS = np.random.default_rng(7).random((N * 4, N * 4)) > 0.93

def free(x, y): return 0 <= x < 8 and 0 <= y < 8 and not WALL[int(x / RES), int(y / RES)]

class Home7:
    """(life 7A step 5) the baby home with two toys it can push itself (school/world.BABY7); everything else as HomeLife"""
    def __new__(cls, *a, **k): k.setdefault('world', BABY7_WORLD); return HomeLife(*a, **k)

class Home9:
    """(life 9 step 2) the baby home with the world of things (school/things9.py, school/world.BABY9); everything else as HomeLife"""
    def __new__(cls, *a, **k): k.setdefault('world', BABY9_WORLD); return HomeLife(*a, **k)

class HomeLife:
    DAY_TRIES = 16                                                           # (6A day) ladder tries by day, on top of the evening's

    def __init__(self, seed=0, profile='gemini', sec=0.5, real=None, assets=None, ir_width=64, practice=0, talk=False, lessons=0, world=None, family=False, vary=True, photos=None):
        self.rng = np.random.default_rng(seed); self.profile, self.sec = profile, sec; self.photos = photos or PHOTOS; self.pano, self.pano_names = {}, {}
        self.w = world or BABY_WORLD                                         # which world it lives in (school/world.py): rooms, walls, things, words
        self.pos = {t[0]: (t[2], t[3], t[1]) for t in self.w.THINGS}; self.hidden = set(); self.t9 = None; self.sp9 = None; self.n9 = None; self.r9 = None; self.babbling = False; self.col0 = {t[0]: tuple(t[4]) for t in self.w.THINGS}   # where each thing is now (movable things move)
        self.body = None; self.feed_q = None; self.fed_now = False; self.feed_stats = self._feed0(); self.trial = None   # (life 8) talk gives it the felt body; a hungry cry is answered with milk after a delay
        self.lessons, self.lesson_d, self.lesson_stats = lessons, 0.0, {'tries': 0, 'wins': 0}   # switch lessons per evening (switch_lesson)
        # (2026-12-11, all off unless run_life switches them on) lessons in steps, the echo game, a kind listener for the first words
        self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}; self.l2 = 0   # (7B) l2: the level of stage 2   # (2026-12-12) the ladder (ladder_lesson)
        self.ladder_today, self.cmd_explore, self.praised = [], False, False; self.hand_explore = False   # (life 10 D4) this moment's hand is a try-out
        self.light_fresh, self.call_stats = 0, {'calls': 0, 'answered': 0}   # (6A call) a light just went on where it is: a loud call of its gets 'yes, light on!' back
        self.rolling = {}; self.push_stats = {}; self.pushed = None       # (life 7A step 5) toys in motion; pushes per toy by 'self' / 'carrier'
        self.circ = {'broken': set(), 'family_here': True, 'refuse_p': 0.0, 'held_p': 0.0, 'lit_p': 0.0, 'keep_p': 0.8, 'guess_p': 0.5, 'delay': (2, 6)}; self.called = False; self.ack_log = []   # (life 7A step 4)   # (6A) today's circumstances (circumstances())
        self.last_press = None; self.asked_log = []
        self.press_n = 0; self.press_now = None; self.light_by = None; self._lights_prev = None; self.lesson = {'explained': 0, 'warned': 0}; self.warned = False; self.relight_q = None; self.wl = self._wl0()   # (life 11 U) the word lesson   # (life 10 T) the parents' word on the light game   # (8B step 1) every press gets an id and a settled record; every lamp change its actor
        self.person, self.alone_now, self.alone_len, self.alone_day, self.answer_q, self.lost_calls = None, False, 0, False, None, 0   # (7C) the person when it is not carried; alone stretches
        self.alone_stats = self._alone0()
        self.shut, self.stuck, self.help_stats = set(), None, {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}   # (7C) help places: shut doors (indices into w.doors), the ball under the sofa
        self.moved_on, self.quiet = {}, {}; self.pb = None                                       # (life 10 step B) the probes in the home (school/probes10), set by run_life                                     # (6A memory) thing -> (day it moved, old place); thing -> last quiet day                            # (6A) (room, which switch, worked); (day, outcome) of every 'on' it asked
        self.SWITCH, self.STAND = dict(self.w.SWITCH), dict(self.w.STAND)      # (6A day) this life's switches: drawn once per life, any wall, away from the doors
        if LAYOUT: self.SWITCH.update(LAYOUT['switch']); self.STAND.update(LAYOUT['stand'])
        elif vary: self._vary_switches()
        self.layout = {'switch': dict(self.SWITCH), 'stand': dict(self.STAND)}
        self.SWITCH2 = {i: self._switch2(i) for i in range(len(self.w.rooms))}; self.STAND2 = {i: self._stand_for(i, *self.SWITCH2[i]) for i in self.SWITCH2}; self.layout['switch2'] = dict(self.SWITCH2)   # (6A) a second switch per room
        self.curtains = {}; self.in_try = False; self.press_boost = 0.0; self.day_tries = 0   # (6A day) room -> daylight left (curtains closed); a ladder try is on; try-out press rate in a try       # today's tries (stage, won, clean win, at its stage); the last press was a try-out; praise this moment
        self.lesson_steps, self.lesson_step, self.lesson_streak = False, 1, 0   # 1: at the switch, only press; 2: turned away: turn, press; 3: further away
        self.needs, self.need_n, self.hungry_prev, self._self_fed_prev, self._door_prev, self._ball_by, self._no_now, self.reply_on = [], 0, False, 0, 0, None, False, True   # (8B step 5) the needs ledger
        self.posture, self.hand_cmd, self.held, self.rear, self.reach_now, self.reach_n = 1.0, (1.0, 0.0, False), None, False, None, 0; self.tilt = 0.0; self.tilt_cmd = 0.0   # (life 10 D6) the eye's tilt (down > 0) and the command for it   # (life 9 step 1) posture 0 sit .. 1 stand; the hand's command (posture, reach, grasp); what it holds; a rear contact; the reach record
        if getattr(self.w, 'things9', False): from school.things9 import Things9; self.t9 = Things9(self)   # (life 9 step 2) the world of things: states, falls, containers, stacks
        if getattr(self.w, 'things9', False): from school.needs9 import Needs9; self.n9 = Needs9(self)      # (life 9 step 4) drives that conflict, the ledger of needs and wants
        self.p9 = None
        if getattr(self.w, 'things9', False): from livingnet.progress9 import Progress9; self.p9 = Progress9()   # (life 9 step 6) learning progress per attended thing
        self.feed_sched, self.feed_i, self.feed_today, self.alone_feed, self.feed_max = [], 0, 0, 'before', 2   # (8B step 4) the balanced schedule of feeding opportunities, how many today, the alone day's feed (before / bottle)
        self.approach_pairs, self.approach_stage, self.approach_streak, self.approach_losses, self.approach_log = 0, 1, 0, 0, []   # (8B step 3) the approach lesson: pairs per evening, its stage, wins in a row, losses in a row, today's tries
        self.echo, self.echo_target, self.echo_best, self.echo_stats = 0, None, {}, {'games': 0, 'tries': 0, 'praised': 0}; self.echo_recent = {}
        self.lenient = None                                                    # the person kindly hears an almost-word as the word (first words only)
        self.family = bool(family and real); self.fam = None; self.talkq = []; self.chunk_now = None; self.sub_p = 0.8; self.name_p = 0.12   # the talking family (school/family.py); (life 8) name_p: per moment, the family names the thing it looks at
        self.family_stats = {'sentences': 0, 'subtitled': 0, 'words': 0}
        if self.family: r = np.random.default_rng(seed + 99); self.family_voices = [int(v) for v in r.choice(800, 2, replace=False)]   # its mummy and daddy (life voices)
        self.real = real                                                     # None: painted world; 'train' / 'test': real pieces
        self.practice = practice                                             # extra dark evenings per day
        self.ir_width = ir_width                                             # the infrared eyes' sharpness (pixels across)
        if real:
            from school.seed_assets import load
            A = assets or load(); self.A = {k[:-len(real) - 1]: v for k, v in A.items() if k.endswith('_' + real)}
            # each thing gets one real texture (a crop of a real photo of its room), tinted toward its own colour
            self.tex = {}
            import os; sp = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets', 'speech', 'words.npz')
            z1 = np.load(sp) if os.path.exists(sp) else None; self.spoken = {w: z1[f'{w}_{real}'] for w in self.w.SPOKEN if z1 is not None and f'{w}_{real}' in z1.files}
            sp2 = sp.replace('words.npz', 'words-toddler.npz')                 # the toddler world's extra real words (fetch_words.py)
            if os.path.exists(sp2): z = np.load(sp2); self.spoken.update({w: z[f'{w}_{real}'] for w in self.w.SPOKEN if f'{w}_{real}' in z.files})
            if family:                                                         # the talking family (school/family.py): every word it may hear has voices
                from school.family import FAMILY_NEW; from school.world import TODDLER
                self.family_vocab = [w for w in list(TODDLER.WORDS) + FAMILY_NEW] + ([w for w in self.w.WORDS if w not in TODDLER.WORDS and w not in FAMILY_NEW] if getattr(self.w, 'speech9', False) else [])   # (life 9 step 3) the things' words too
                for f in (sp, sp2):
                    if os.path.exists(f): z = np.load(f); self.spoken.update({w: z[f'{w}_{real}'] for w in self.family_vocab if f'{w}_{real}' in z.files and w not in self.spoken})
                sp3 = sp.replace('words.npz', 'words-family.npz')
                if os.path.exists(sp3): z = np.load(sp3); self.spoken.update({w: z[f'{w}_{real}'] for w in self.family_vocab if f'{w}_{real}' in z.files and w not in self.spoken})
                sp4 = sp.replace('words.npz', 'words-9.npz')                   # (life 9 step 3) the new words, said by the TTS voices (lab/build_words9.py)
                if os.path.exists(sp4): z = np.load(sp4); self.spoken.update({w: z[f'{w}_{real}'] for w in self.family_vocab if f'{w}_{real}' in z.files and w not in self.spoken})
                from school.words12 import words12, W12_PATH                   # (life 12 S1) the first two years' words: voices from /app/local (lab/build_words12.py)
                self.words12 = words12(self.family_vocab + list(self.w.WORDS)); self.family_vocab += self.words12
                if os.path.exists(W12_PATH): z = np.load(W12_PATH); self.spoken.update({w: z[f'{w}_{real}'] for w in self.words12 if f'{w}_{real}' in z.files and w not in self.spoken})
                if getattr(self.w, 'speech9', False): from school.speech9 import Speech9; self.sp9 = Speech9(self, seed)   # (life 9 step 3) one speaker at a time, with turns
                if self.t9 is not None and self.sp9 is not None: from school.routines9 import Routines9; self.r9 = Routines9(self, seed)   # (life 9 step 5) the family that wants things
            for t in self.w.THINGS:
                ims = self.A[f"room{self.w.rooms[t[1]]['photos']}"]; im = ims[hash(t[0]) % len(ims)].astype(np.float32) / 255
                self.tex[t[0]] = 0.5 * im[32:96, 32:96] + 0.5 * np.array(t[4], np.float32)
            if self.photos == 'pano':                                          # (life 8 level 2) one real 360 panorama per room, fixed for the whole life
                import json; pz = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets', 'panos.npz'); z = np.load(pz); names = json.load(open(pz[:-4] + '.json'))
                kinds = {0: 'kitchen', 1: 'living', 2: 'bedroom', 3: 'bathroom'}; cnt = {}
                for r, room in enumerate(self.w.rooms):
                    key = ('playroom' if room['name'] == 'playroom' else kinds[room['photos']]) + '_' + real; i = cnt.get(key, 0); cnt[key] = i + 1
                    self.pano[r] = z[key][i % len(z[key])].astype(np.float32) / 255; self.pano_names[r] = names[key][i % len(z[key])]
        self.x, self.y, self.h = 1.2, 6.5, -math.pi / 2; self.lights = [False] * len(self.w.rooms); self.hour = 7.0; self.day = 0
        self.sounding = set(); self.prev = None
        self.sayback = {'n': 0, 'said': 0, 'nod': 0, 'run': [None, 0, -1.0]}; self.recent_words = []; self.nm = 0   # (life 7A step 9) the echo habituates; nm counts moments
        self.talk = talk; self.cmd = (0.0, 0.0, False); self.bump = False; self.robot_said = None; self.reply = None; self.say_later = []; self.listening, self.own_will = 0.8, 0.25; self.driver = 'carrier'; self.speech_now = None; self.echo_cue = None; self.echo_prompt = None; self.events = []

    # ------------------------------------------------------------ the things, where they are now
    def thing_at(self, x, y, margin=0.15):
        """(life 8) a solid thing stands there: every thing that is not a toy (toys are pushed). Long things (wider than 0.8 m) lie along x against a wall: 0.8 m deep."""
        for t in self.things_now():
            if t[0] in self.w.movable: continue
            hw = t[6] / 2 + margin; hd = min(t[6], 0.8) / 2 + margin
            if abs(x - t[2]) < hw and abs(y - t[3]) < hd: return t[0]
        return None

    def free(self, x, y): return self.w.free(x, y) and self.thing_at(x, y) is None   # (life 8) floor with no wall and no solid thing
    def toy_free(self, x, y): return self.w.free(x, y) and self.thing_at(x, y) in (None, 'sofa')   # (life 8) a toy rolls under the sofa, not into other things

    def things_now(self):
        """the world's things at their current place (movable things move; a thing in the toybox is not seen or heard)"""
        if self.t9 is not None: return self.t9.things_now()                   # (life 9 step 2) with its state and height
        out = []
        for t in self.w.THINGS:
            if t[0] in self.hidden: continue
            x, y, r = self.pos[t[0]]; out.append((t[0], r, x, y) + tuple(t[4:]))
        return out

    def move_thing(self, name, x, y, hide=False):
        """someone puts a thing somewhere (or into the toybox: hidden until taken out)"""
        self.pos[name] = (x, y, self.w.room_of(x, y)); (self.hidden.add if hide else self.hidden.discard)(name)

    # ------------------------------------------------------------ light
    def light(self, room):
        h = self.hour; day = max(0.0, min(1.0, (h - 6) / 1.5, (19.5 - h) / 1.5))   # daylight through the windows, dusk ~18-19.5
        if room in self.curtains: day = min(day, self.curtains[room])       # (6A day) curtains closed: dark by day (or dusk-dim)
        return min(1.0, 0.03 + 0.85 * day + (0.9 if self.lights[room] else 0.0))

    # ------------------------------------------------------------ seeing
    def cam_h(self): return CAM_H * (0.75 + 0.25 * float(getattr(self, 'posture', 1.0)))   # (life 9 step 1) sitting: the eye 1.05 m, standing 1.4 m

    def holdable(self): return self.t9.holdable() if self.t9 is not None else {n for n in self.w.movable if n not in self.hidden}             # (life 9 step 1) what a hand can lift: the toys (the ball, the teddy)

    def hand_kw(self): return {'posture': self.hand_cmd[0], 'reach': self.hand_cmd[1], 'grasp': self.hand_cmd[2]}

    def hand_xy(self): return (self.x + 0.35 * math.cos(self.h), self.y + 0.35 * math.sin(self.h))

    def render(self, x, y, h, ir=False, width=None, tilt=None):
        """-> image (H, W, 3) uint8 (colour) or (H, W) uint8 (infrared), and the true depth (H, W) in metres; width: sharper eyes;
        (life 10 D6) tilt: the eye's pitch in radians (down > 0; None = the body's tilt for the colour eye, level for the infrared eyes)"""
        tilt = (0.0 if ir else float(getattr(self, 'tilt', 0.0))) if tilt is None else float(tilt)
        CAM_H = self.cam_h()                                                 # (life 9 step 1) the eye height of this posture (the module constant is the standing one)
        W = width or globals()['W']; H = globals()['H'] * W // globals()['W']
        u = (np.arange(W) + 0.5) / W * 2 - 1; ang = h - np.arctan(u * math.tan(FOV / 2)); cosr = np.cos(ang - h)   # (2026-12-12 audit) columns grow to the RIGHT, as in a camera
        ts = np.arange(0.05, 12, 0.02)[:, None]; px, py = x + ts * np.cos(ang), y + ts * np.sin(ang)
        cx, cy = np.clip((px / RES).astype(int), 0, self.w.NX - 1), np.clip((py / RES).astype(int), 0, self.w.NY - 1); hit = self.w.WALL[cx, cy]
        k = hit.argmax(0); t = ts[k, 0]; z = t * cosr                          # perpendicular distance to the wall per column
        hx, hy = px[k, np.arange(W)], py[k, np.arange(W)]; bx, by = px[np.maximum(k - 2, 0), np.arange(W)], py[np.maximum(k - 2, 0), np.arange(W)]
        wroom = np.array([self.w.room_of(a, b) for a, b in zip(bx, by)]); wu = np.where(np.abs(hx - np.round(hx / RES) * RES) < 1e-9, hy, hx + hy)
        v = np.tan(np.arctan(((np.arange(H) + 0.5) / H * 2 - 1) * math.tan(FOV / 2) * H / W) + tilt)[:, None]   # row slope (down > 0); (life 10 D6) the rows turn with the tilt
        plane = np.where(v > 0, CAM_H / np.maximum(v, 1e-6), (CEIL - CAM_H) / np.maximum(-v, 1e-6)) / 1.0
        depth = np.minimum(np.broadcast_to(z, (H, W)), plane).copy(); is_wall = (z[None, :] <= plane)
        img = np.zeros((H, W, 3), np.float32); bright = np.zeros((H, W), np.float32)
        wc = np.array([self.w.ROOM_COL[r] for r in wroom]) * (0.75 + 0.25 * np.sin(wu * 6 * (1 + wroom)))[:, None]
        img[:] = np.where(is_wall[..., None], wc[None], 0)
        pano = self.real and self.photos == 'pano'
        hgt_w = np.clip(CAM_H - v * z[None, :], 0, CEIL)                   # (H, W) the height on the wall of each pixel
        if self.real and not pano:                                           # real photos of that kind of room on its walls
            if self.photos == 'wall':                                        # (life 8 level 1) one photo per wall face, stretched over its 4 m
                ar = np.arange(W); vert = cx[k, ar] != cx[np.maximum(k - 1, 0), ar]   # the ray entered a new column of cells: a face with x constant
                wu_w = np.where(vert, hy, hx); seg = np.floor(wu_w / 4).astype(int) + 3 * vert.astype(int) + 31 * wroom; uu = (wu_w % 4.0) / 4
            else: seg = np.floor(wu).astype(int) + 31 * wroom; uu = wu % 1.0   # (7C) one photo per metre
            tex = np.zeros((H, W, 3), np.float32)
            for r in set(wroom.tolist()):
                ims = self.A[f"room{self.w.rooms[r]['photos']}"]; cs = np.where(wroom == r)[0]; sel = seg[cs] % len(ims)
                col = (uu[cs] * 127).astype(int); row = ((1 - hgt_w[:, cs] / CEIL) * 127).astype(int)
                tex[:, cs] = ims[sel[None, :], row, col[None, :]].astype(np.float32) / 255
            img = np.where(is_wall[..., None], tex, img)
        fx, fy = x + plane * np.cos(ang)[None] / np.maximum(cosr[None], 1e-3), y + plane * np.sin(ang)[None] / np.maximum(cosr[None], 1e-3)
        froom = self.w.rooms_at(fx, fy)
        if pano:                                                             # (life 8 level 2) the room's panorama on its walls, floor and ceiling, as seen from the room's centre
            rc = np.array([[(rm['rect'][0] + rm['rect'][2]) / 2, (rm['rect'][1] + rm['rect'][3]) / 2] for rm in self.w.rooms])
            def sample(r, px_, py_, hgt):
                P_ = self.pano[r]; PH, PW = P_.shape[:2]; cxr, cyr = rc[r]
                th = np.arctan2(py_ - cyr, px_ - cxr); dc = np.maximum(0.3, np.hypot(px_ - cxr, py_ - cyr))
                col = (((-th / (2 * np.pi)) % 1.0) * (PW - 1)).astype(int); row = ((0.5 - np.arctan((hgt - PANO_H) / dc) / np.pi) * (PH - 1)).astype(int)
                return P_[np.clip(row, 0, PH - 1), col]
            for r in set(wroom.tolist()):
                cs = np.where(wroom == r)[0]; img[:, cs] = sample(r, np.broadcast_to(hx[cs], (H, len(cs))), np.broadcast_to(hy[cs], (H, len(cs))), hgt_w[:, cs])
            hz = np.where(np.broadcast_to(v > 0, (H, W)), 0.0, CEIL)
            for r in set(np.unique(froom).tolist()):
                m = (froom == r) & ~is_wall
                if m.any(): img[m] = sample(r, fx[m], fy[m], hz[m])
        else:
            flc = np.array([self.w.FLOOR_COL[r] for r in range(len(self.w.rooms))])[froom] * (0.85 + 0.15 * ((np.floor(fx * 2) + np.floor(fy * 2)) % 2))[..., None]
            img = np.where(is_wall[..., None], img, np.where((v > 0)[..., None], flc, 0.3))
        rooms_px = np.where(is_wall, wroom[None, :], froom)
        # things (and the switches) as upright boards, nearest last
        items = [(t[2], t[3], t[4], ((t[9] if len(t) > 9 else 0.0), (t[9] if len(t) > 9 else 0.0) + t[5]), t[6], t[1], t[0]) for t in self.things_now()] + [(sx, sy, (1.0, 1.0, 1.0), (1.05, 1.35), 0.15, r, None) for r, (sx, sy) in self.SWITCH.items()] + [(sx, sy, (1.0, 1.0, 1.0), (1.05, 1.35), 0.15, r, None) for r, (sx, sy) in self.SWITCH2.items()]   # (6A) both switches
        if self.t9 is not None and self.driver == 'self' and self.person is not None and self.r9 is not None: items.append((self.person[0], self.person[1], (0.85, 0.55, 0.45), (0.0, 1.7), 0.45, self.w.room_of(*self.person), None))   # (life 9 step 5) the person stands in the picture
        if self.t9 is not None and self.driver == 'self' and not ir:          # (life 10 D6) its own hand: a small board 0.35 m ahead at the hand's height, in the picture only when it looks down
            hx_, hy_ = self.hand_xy(); hh_ = self.t9.hand_h(); items.append((hx_, hy_, (0.92, 0.72, 0.6), (hh_ - 0.06, hh_ + 0.06), 0.14, self.w.room_of(hx_, hy_), None))
        items = sorted(items, key=lambda it: -((it[0] - x) ** 2 + (it[1] - y) ** 2))
        for ox, oy, col, ht, wd, r, tn in items:
            dx, dy = ox - x, oy - y; a = math.atan2(dy, dx) - h; a = (a + math.pi) % (2 * math.pi) - math.pi
            zz = math.hypot(dx, dy) * math.cos(a)
            if zz < 0.2 or abs(a) > FOV / 2 + 0.3: continue
            c = (-math.tan(a) / math.tan(FOV / 2) + 1) / 2 * W; half = wd / 2 / zz / math.tan(FOV / 2) * W / 2   # (2026-12-12) right-handed like the walls
            c0, c1 = max(0, int(c - half)), min(W, int(c + half) + 1)
            if c0 >= c1: continue
            hgt = CAM_H - v[:, 0] * zz; rows = (hgt >= ht[0]) & (hgt <= ht[1])          # ht: (from, to) metres above the floor
            cols = np.arange(c0, c1); m = rows[:, None] & (depth[:, cols] > zz)
            if not m.any(): continue
            sub = img[:, cols]
            if self.real and tn is not None:                                # the thing's real texture
                tx = self.tex[tn]
                if tuple(col) != self.col0.get(tn, tuple(col)): tx = np.clip(tx + (np.array(col, np.float32) - np.array(self.col0[tn], np.float32)), 0, 1)   # (life 9 step 2) its state shows
                cc = ((cols - (c - half)) / max(1e-6, 2 * half) * 63).clip(0, 63).astype(int); rr = ((1 - (hgt - ht[0]) / (ht[1] - ht[0])) * 63).clip(0, 63).astype(int)
                sub[m] = tx[rr[:, None].repeat(len(cols), 1), cc[None, :].repeat(H, 0)][m]
            else: sub[m] = col
            img[:, cols] = sub
            dsub = depth[:, cols]; dsub[m] = zz; depth[:, cols] = dsub; rsub = rooms_px[:, cols]; rsub[m] = r; rooms_px[:, cols] = rsub
        if ir:                                                           # its own light: falls with distance, dots on everything
            g = img.mean(2) * 0.5 + 0.5 * np.clip(1.5 / (depth ** 2 + 0.5), 0, 1)
            px_ = np.clip(((x + depth * np.cos(ang)[None] / np.maximum(cosr[None], 1e-3)) * 40).astype(int), 0, self.w.NX * 4 - 1)
            py_ = np.clip(((y + depth * np.sin(ang)[None] / np.maximum(cosr[None], 1e-3)) * 40).astype(int), 0, self.w.NY * 4 - 1)
            g = np.where(self.w.DOTS[px_, py_], np.minimum(1, g + 0.35 * np.clip(2 / (depth + 0.5), 0, 1)), g)
            g = g + 0.02 * self.rng.standard_normal(g.shape)
            return (np.clip(g, 0, 1) * 255).astype(np.uint8), depth
        lit = np.vectorize(self.light)(rooms_px).astype(np.float32) if True else 1
        img = img * lit[..., None] + 0.015 * self.rng.standard_normal(img.shape)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8), depth

    # ------------------------------------------------------------ hearing
    def _clip(self, kind):
        """a real recording of this kind: the loudest half second of one of its clips"""
        c = self.A[f'snd_{kind}'][self.rng.integers(len(self.A[f'snd_{kind}']))].astype(np.float32); n = int(self.sec * sw.SR)
        st = [int(self.rng.integers(0, len(c) - n)) for _ in range(6)]; j = max(st, key=lambda a: np.abs(c[a:a + n]).mean()); return c[j:j + n]

    def _voice(self, who):
        u = self.A[f'voice{who}'][self.rng.integers(len(self.A[f'voice{who}']))].astype(np.float32); n = int(self.sec * sw.SR)
        nz = np.where(np.abs(u) > 500)[0]; j = int(self.rng.integers(nz[0], max(nz[0] + 1, nz[-1] - n))) if len(nz) else 0
        return np.pad(u[j:j + n], (0, max(0, n - len(u[j:j + n]))))

    def _house(self, x, level=1.0):
        """(2026-12-13) the same sound as heard from outside the house: everything at one level, no distance, no wall"""
        h = getattr(self, 'house', None)
        if h is None: return
        k = min(len(h), len(x)); h[:k] += np.asarray(x[:k], np.float32) * level

    def _put(self, mix, x, d, a):
        x = x / max(1.0, np.abs(x).max()) * 16000; self._house(x); mix += sw.at(x.astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)

    def hear(self, voices=(), moving=False):
        n = int(self.sec * sw.SR); mix = np.zeros((2, n), np.float32); self.heard_now = []; self.speech_now = None; self.house = np.zeros(n, np.float32)   # (2026-12-13) the house from outside
        if self.real: return self._hear_real(mix, voices, moving)
        for t in self.things_now():
            name, kind, when = t[0], t[7], t[8]
            if kind is None: continue
            on = when == 'always' or name in self.sounding or (when == 'sometimes' and self.rng.random() < 0.15)
            if not on: continue
            self.heard_now.append(name)
            dx, dy = t[2] - self.x, t[3] - self.y; d = max(0.5, math.hypot(dx, dy)); a = math.atan2(dy, dx) - self.h
            through = 1.0 if self.w.room_of(t[2], t[3]) == self.w.room_of(self.x, self.y) else 0.3            # a wall between: muffled
            vol = (0.15 if name == 'fridge' else 1.0) * through
            c = (sw.make(kind, self.rng, self.sec).astype(np.float32) * vol); self._house(c)
            mix += sw.at(c.astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)
        mix += 30 * self.rng.standard_normal(mix.shape)
        if self.t9 is not None: self.t9.sounds(mix)                               # (life 9 step 2) things falling, toppling, splashing, playing
        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump
        if 'ball' in self.rolling or (self.pushed and self.pushed[0] == 'ball'): self._rumble(mix)   # (life 7A step 5) the ball rolls
        return np.clip(mix, -32768, 32767).astype(np.int16)

    def _hear_real(self, mix, voices, moving):
        here = self.w.room_of(self.x, self.y); self.heard_now = []                 # which things are sounding now (for the viewer only)
        for t in self.things_now():
            name, kind, when = t[0], t[7], t[8]
            kk = {'kettle': 'kettle', 'tap': 'tap', 'phone': 'phone', 'dog': 'dog', 'tv': 'tv'}.get(name)
            if name == 'bed' and self.hour > 22.5: kk, when = 'bed', 'used'
            on = kk and (name in self.sounding or (when == 'sometimes' and self.rng.random() < 0.15) or (name == 'bed' and kk == 'bed'))
            if name == 'tv' and self.sp9 is not None and self.sp9.out is not None: on = False   # (life 9 step 3) the TV is off while someone talks to the baby
            if not on: continue
            self.heard_now.append(name)
            dx, dy = t[2] - self.x, t[3] - self.y; d = max(0.5, math.hypot(dx, dy)); a = math.atan2(dy, dx) - self.h
            x = self._clip(kk) * (1.0 if self.w.room_of(t[2], t[3]) == here else 0.3)
            if name == 'tv': x = 0.6 * x + 0.8 * self._voice(2)             # the TV: a real voice + laughing / clapping
            self._put(mix, x, d, a)
        if moving: self._put(mix, 0.4 * self._clip('steps'), 0.6, 0.0)       # its own steps
        if self.rng.random() < 0.02: self._put(mix, self._clip('door'), 3.0, self.rng.uniform(-3, 3))
        for w, who in voices:                                                # people talking: real words where we have them, else a real voice
            if w in self.spoken:
                c = self.spoken[w][self.rng.integers(len(self.spoken[w]))].astype(np.float32); n = int(self.sec * sw.SR)
                j = max(range(0, len(c) - n + 1, 800), key=lambda a: np.abs(c[a:a + n]).mean()); x = c[j:j + n]
            else: x = self._voice(min(who, 1))
            if who == 0 and w in self.spoken: self.speech_now = x.copy()      # the clean word said near it (what its mouth may copy)
            self._put(mix, x, 0.7 if who == 0 else 3.0, 0.0 if who == 0 else self.rng.uniform(-3, 3))
        if self.chunk_now is not None:                                       # the family's sentence, said close to it
            self._put(mix, self.chunk_now.astype(np.float32), 0.7, 0.0)
            if self.speech_now is None: self.speech_now = self.chunk_now.astype(np.float32)
        mix += 30 * self.rng.standard_normal(mix.shape)
        if self.t9 is not None: self.t9.sounds(mix)                               # (life 9 step 2) things falling, toppling, splashing, playing
        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump
        if 'ball' in self.rolling or (self.pushed and self.pushed[0] == 'ball'): self._rumble(mix)   # (life 7A step 5) the ball rolls
        return np.clip(mix, -32768, 32767).astype(np.int16)

    def _push(self):
        """(life 7A step 5) a movable thing within 0.45 m and 40 deg in front is pushed along the heading if the floor is free"""
        for name in (self.t9.pushable() if self.t9 is not None else self.w.movable):   # (life 9 step 2) only things on the floor
            if name in self.hidden or name == getattr(self, 'held', None): continue   # (life 9 step 1) a held thing is in the hand, not on the floor
            x, y, r = self.pos[name]; dx, dy = x - self.x, y - self.y; d = math.hypot(dx, dy)
            a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)
            if d > 0.45 or a > math.radians(40): continue
            far, roll = PUSH.get(name, (0.15, 0)); nx, ny = x + far * math.cos(self.h), y + far * math.sin(self.h)
            who = 'self' if self.driver == 'self' else 'carrier'; ps = self.push_stats.setdefault(name, {'self': 0, 'carrier': 0, 'blocked': 0})
            if not self.toy_free(nx, ny):                                        # (life 10 D5) a blocked push is no push: counted apart, nothing moves, no roll
                ps['blocked'] = ps.get('blocked', 0) + 1; self.events.append(f'{name} push blocked ({who})'); continue
            self.pos[name] = (nx, ny, self.w.room_of(nx, ny))
            ps[who] += 1; self.pushed = (name, who); self.events.append(f'{name} pushed ({who})')
            if self.t9 is not None: self.t9._carry(name); self.t9._sync_hidden()    # (life 10 D5) what is inside a pushed container goes along
            if roll: self.rolling[name] = [math.cos(self.h), math.sin(self.h), far, roll]
            if self.t9 is not None: self.t9.after_push(name, who)                # (life 9 step 2) a pushed block takes its stack down

    def _roll(self):
        """(life 7A step 5) a rolling toy goes on by itself, slowing, until it stops or meets a wall"""
        for name, st in list(self.rolling.items()):
            cx, cy, far, left = st; far *= 0.6; x, y, r = self.pos[name]; nx, ny = x + far * cx, y + far * cy
            if self.toy_free(nx, ny): self.pos[name] = (nx, ny, self.w.room_of(nx, ny))
            else: left = 0
            st[2], st[3] = far, left - 1
            if st[3] <= 0: del self.rolling[name]
            if name == 'ball' and self.stuck is None:                           # (7C) within 0.7 m of the sofa: it rolls under, out of sight and reach
                t = next((t for t in self.things_now() if t[0] == 'sofa'), None)
                if t is not None and math.hypot(t[2] - self.pos['ball'][0], t[3] - self.pos['ball'][1]) < 0.7:
                    self.hidden.add('ball'); self.stuck = 'ball'; self.rolling.pop('ball', None); self.help_stats['underSofa'] += 1; self.events.append('the ball rolled under the sofa')

    def _rumble(self, mix, ms=300, loud=2500.0):
        """(life 7A step 5) the soft rumble of the ball rolling"""
        n = min(mix.shape[1], int(sw.SR * ms / 1000)); x = self.rng.standard_normal(n).astype(np.float32)
        for _ in range(4): x = np.convolve(x, np.ones(12, np.float32) / 12, mode='same')
        x = x / (np.abs(x).max() + 1e-6) * loud * np.hanning(n).astype(np.float32); mix[:, :n] += x[None]; self._house(x)

    def _thud(self, mix, ms=60, loud=9000.0):
        """(life 7A) a short dull knock at the start of the moment: low-passed noise with a fast decay, in both ears"""
        n = min(mix.shape[1], int(sw.SR * ms / 1000)); x = self.rng.standard_normal(n).astype(np.float32)
        for _ in range(3): x = np.convolve(x, np.ones(8, np.float32) / 8, mode='same')     # dull
        x = x / (np.abs(x).max() + 1e-6) * loud * np.exp(-np.arange(n, dtype=np.float32) / (n / 4)); mix[:, :n] += x[None]; self._house(x)

    # ------------------------------------------------------------ one moment, all senses at once
    # ------------------------------------------------------------ (7C) the person near or far; alone stretches
    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}
    def _feed0(self): return {'cries': 0, 'answered': 0, 'fed': 0, 'lostCries': 0, 'selfFed': 0, 'rhythm': 0, 'skipped': 0, 'trials': 0, 'trialSelf': 0, 'trialCried': 0, 'trialWaited': 0, 'refusedNear': 0, 'late': 0, 'atReturn': 0, 'rescue': 0, 'opps': {}}   # (audit 13 Dec) skipped feeds, hunger trials and how each ended, 'no' with the bottle in reach, late answers, feeds on return   # (life 8) cries heard hungry, answered, feeds by a person, cries nobody heard, feeds at the bottle, feeds the caregiver gave unasked

    def hungry(self, least=0.3): return self.body is not None and float(getattr(self.body, 'H', 0.0)) > least   # (life 8)

    def at_fridge(self, within=0.8):
        """(life 8) the bottle is kept at the fridge: it is there when it stands within 0.8 m of it, facing it (within 70 degrees)"""
        t = next((tt for tt in self.things_now() if tt[0] == 'fridge'), None)
        if t is None: return False
        dx, dy = t[2] - self.x, t[3] - self.y; d = math.hypot(dx, dy)
        if d > within + t[6] / 2: return False
        a = (math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi
        return abs(a) < math.radians(70)

    def shut_near(self, x=None, y=None, within=1.5):
        """(7C) the nearest shut door's distance from (x, y) if within reach, else None"""
        x = self.x if x is None else x; y = self.y if y is None else y; best = None
        for i in self.shut:
            px, py = self.w.doors[i][2]; d = math.hypot(px - x, py - y)
            if d < within and (best is None or d < best): best = d
        return None if best is None else round(best, 2)

    def sofa_near(self, within=1.5):
        t = next((t for t in self.things_now() if t[0] == 'sofa'), None)
        return t is not None and math.hypot(t[2] - self.x, t[3] - self.y) < within

    def fetch_ball(self, who='person'):
        """(7C) the ball comes out from under the sofa, to a free spot beside it"""
        if self.stuck != 'ball': return False
        t = next((t for t in self.things_now() if t[0] == 'sofa'), None); x, y = (t[2], t[3]) if t else self.pos['ball'][:2]
        for _ in range(60):
            a = self.rng.uniform(-math.pi, math.pi); nx, ny = x + 1.2 * math.cos(a), y + 1.2 * math.sin(a)
            if self.free(nx, ny) and self.w.room_of(nx, ny) == self.w.room_of(x, y): break
        else: nx, ny = self.pos['ball'][:2]
        self.move_thing('ball', nx, ny, hide=False); self.stuck = None; self._ball_by = who; self.events.append(f'the {who} took the ball out from under the sofa'); return True

    def person_xy(self):
        """where the person is: with it while they carry it, else where they stood or went; None: out of the house"""
        return (self.x, self.y) if self.driver == 'carrier' else self.person

    def person_near(self):
        """a person is near enough to hear it: at home, in this room or the next one (through a door) within 5 m"""
        if not self.circ['family_here']: return False
        p = self.person_xy()
        if p is None: return False
        r0, r1 = self.w.room_of(self.x, self.y), self.w.room_of(p[0], p[1])
        return r0 == r1 or (math.hypot(p[0] - self.x, p[1] - self.y) < 5.0 and len(self.w.path(r0, r1)) <= 1)

    def situation(self):
        """(7C) the situation of a decision, for its records: dark, the distance to a working switch, a dead switch here, a person near, free, alone"""
        r = self.w.room_of(self.x, self.y); sx, sy, _ = self.STAND2[r] if r in self.circ['broken'] else self.STAND[r]
        return {'dark': bool(self.dark_here()), 'dSw': round(math.hypot(sx - self.x, sy - self.y), 2), 'dead': r in self.circ['broken'], 'near': bool(self.person_near()), 'free': self.driver == 'self', 'alone': bool(self.alone_now), 'door': self.shut_near(within=3.0), 'stuck': self.stuck}

    def person_light(self):
        """(7C) the person comes and puts the light on (a working switch; they know the other one)"""
        r = self.w.room_of(self.x, self.y); self.lights[r] = True; self.light_by = 'person'; self.person = tuple(self.STAND[r][:2]); self.events.append('the person came and put the light on')
        self.call_stats['answered'] += 1; self.asked_log.append((self.day, 'light'))
        if self.alone_now: self.alone_stats['answered'] += 1

    def _free_step(self):
        """(7C) one moment on its own commands, with the call-and-answer: a call heard by a person near gets 'yes' and, 2-6 moments later, the light"""
        c = self.circ; said = []
        if getattr(self, 'called_for', None) and self.answer_q is None:        # (7C) help at a door / the sofa: 'yes', then after the delay the door opens / the ball comes out
            self.answer_q = (int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)), self.called_for); self.called_for = None; self.events.append('called: "yes" (they are coming)'); (said.append(('yes', 0)) if self.reply_on else None)
        if isinstance(self.answer_q, tuple):
            n_, kind = self.answer_q; n_ -= 1; self.answer_q = (n_, kind)
            if n_ <= 0:
                self.answer_q = None
                if kind == 'door' and self.shut:
                    i = min(self.shut, key=lambda j: math.hypot(self.w.doors[j][2][0] - self.x, self.w.doors[j][2][1] - self.y)); self.shut.discard(i); self.help_stats['doorOpened'] += 1; self.events.append('the person opened the door'); said += [('door', 0), ('yes', 0)]
                elif kind == 'ball' and self.fetch_ball(): self.help_stats['ballFetched'] += 1; said += [('ball', 0), ('yes', 0)]
            fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press, **self.hand_kw())   # (life 9 step 1)
            if self.alone_now: st = self.alone_stats; st['moments'] += 1; st['moved'] += int(mv > 0.02); st['presses'] += int(bool(p)); st['pushes'] += int(self.pushed is not None and self.pushed[1] == 'self'); st['bumps'] += int(bool(self.bump)); st['lit'] += int(not self.dark_here())
            return (mv, 0.0, turn, 1.0 if press else 0.0), said, p
        if self.called and self.answer_q is None:
            S = self.situation()
            if S['near'] and not S['dead'] and S['dSw'] < 2.5 and self.rng.random() < c.get('teach_p', 0.0):   # (audit 13 Dec, act/ask/wait) the switch is in reach: 'no', go yourself
                self.called = False; self.events.append('called: "no" (the switch is right there: they want it to go itself)'); self.asked_log.append((self.day, 'self')); self.call_stats['refusedNear'] = self.call_stats.get('refusedNear', 0) + 1; said.append(('no', 0))
            else: self.called = False; self.answer_q = int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)); self.events.append('called: "yes" (they are coming)'); self.ack_log.append((self.day, 'called')); (said.append(('yes', 0)) if self.reply_on else None)
        elif self.answer_q is not None:
            self.answer_q -= 1
            if self.answer_q <= 0:
                self.answer_q = None
                if self.rng.random() < c['keep_p'] and self.dark_here(): self.person_light(); said += [('light', 0), ('on', 0)]
                elif self.dark_here(): self.events.append('called: the promise is missed, nothing follows'); self.asked_log.append((self.day, 'missed'))
        fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press, **self.hand_kw())   # (life 9 step 1)
        if self.alone_now:
            st = self.alone_stats; st['moments'] += 1; st['moved'] += int(mv > 0.02); st['presses'] += int(bool(p)); st['pushes'] += int(self.pushed is not None and self.pushed[1] == 'self'); st['bumps'] += int(bool(self.bump)); st['lit'] += int(not self.dark_here())
        return (mv, 0.0, turn, 1.0 if press else 0.0), said, p

    def alone(self, n):
        """(7C) the person leaves it for n moments: to another room (70%) or out of the house; in the evening the light often goes off as they leave.
        Its own commands move it; a call reaches them only if they are near. Then they are back where it is.
        (audit 13 Dec, hunger trials) with skip_p the caregiver goes WITHOUT the feed; when it is hungry then, half the time they leave it in
        the kitchen with the bottle in reach. A hungry cry they hear while it is alone is answered late (twice the delay). Back with it: a
        hungry one is fed, a dark room gets its light - so waiting quietly is paid too, and crying for nobody costs energy for nothing."""
        if n <= 0: return
        c = self.circ; low = self.body is not None and float(getattr(self.body, 'E', 1.0)) < 0.7 and c['family_here']
        if self.alone_day and c['family_here'] and self.alone_feed == 'before' and self.body is not None:   # (8B step 4) the alone day: always a feed before they go
            self.feed_q = 1; self.feed_stats['rhythm'] += 1; self.events.append('the alone day: they feed it before they go'); low = False
        elif self.alone_day and c['family_here'] and self.alone_feed == 'bottle': self._place_near_fridge(); low = False   # (8B step 4) or: left in the kitchen with the bottle in reach
        if low and self.rng.random() < c.get('skip_p', 0.0):
            self.feed_stats['skipped'] += 1; self.events.append('they go without feeding it')
            if self.hungry(): self._hunger_trial()
        elif low: self.feed_q = 1; self.feed_stats['rhythm'] += 1; self.events.append('they feed it before they go')   # (life 8) the caregiver's rhythm
        r = self.w.room_of(self.x, self.y)
        if self.rng.random() < 0.7:
            others = [i for i in range(len(self.w.rooms)) if i != r]; r2 = int(self.rng.choice(others)); self.person = tuple(self.STAND[r2][:2]); self.events.append(f'the person leaves it alone and goes to the {self.w.ROOMS[r2]}')
        else: self.person = None; self.events.append('the person leaves the house; it is alone')
        if self.hour >= 19.0 and self.lights[r] and self.rng.random() < 0.5: self.lights[r] = False; self.light_by = 'person'; self.events.append('the light goes off as they leave')
        self.driver = 'self'; self.alone_now = True; h0 = self.hour; self.answer_q = None; self.called = False
        for k in range(n):
            self.hour = min(22.4, h0 + k * 0.035)
            yield self._free_step()
        self.alone_now = False; self.driver = 'carrier'; self.answer_q = None
        if self.trial is not None:
            st = self.feed_stats; st['trialSelf' if st['selfFed'] > self.trial['self'] else 'trialCried' if st['cries'] + st['lostCries'] > self.trial['cries'] else 'trialWaited'] += 1; self.trial = None
        if c['family_here'] and self.hungry() and self.feed_q is None and not self.fed_now: self.feed_q = 1; self.feed_stats['atReturn'] += 1; self.events.append('back: they see it is hungry and feed it')
        if c['family_here'] and self.dark_here(): self.person_light()
        self.person = None; self.events.append('the person is back with it')
        self.speak('up', p=0.8); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False

    def _hunger_trial(self):
        """(audit 13 Dec) a hunger trial starts: it is hungry, free, and nobody fed it. Half the time they put it down in the kitchen, 1.2-2.5 m from the fridge."""
        st = self.feed_stats; st['trials'] += 1; self.trial = {'self': st['selfFed'], 'cries': st['cries'] + st['lostCries'], 'fed': st['fed']}
        if self.rng.random() < 0.5: self._place_near_fridge()

    def _place_near_fridge(self):
        """(8B step 4) they put it down in the kitchen, 1.2-2.5 m from the fridge, facing anywhere: the bottle in reach of its own wheels"""
        f = next((t for t in self.things_now() if t[0] == 'fridge'), None)
        if f is None: return False
        for _ in range(80):
            a = self.rng.uniform(-math.pi, math.pi); d = self.rng.uniform(1.2, 2.5); nx, ny = f[2] + d * math.cos(a), f[3] + d * math.sin(a)
            if self.free(nx, ny) and self.w.room_of(nx, ny) == self.w.room_of(f[2], f[3]):
                self.x, self.y, self.h = nx, ny, float(self.rng.uniform(-math.pi, math.pi)); self.events.append('they put it down in the kitchen, the bottle in reach'); return True
        return False

    NEED_EXPIRES = 80

    def _needs_tick(self, lamp):
        """(8B step 5) the needs ledger, one tick: a need opens when it arises (hunger crossed; dark while it is free; at a shut door; at the sofa
        with the ball under it) and closes with how it ended (self / helped / expired); 'no' counts as a refusal on the open ones, a loud sound
        as a call (hear_robot). Returns the record of the need closed this moment (the planner's 'good' is a need resolved, once)."""
        N = self.needs; free = self.driver == 'self'; closed = []
        def opened(kind): return next((d for d in N if d['kind'] == kind and d['end'] is None), None)
        def open_(kind):
            self.need_n += 1; N.append({'id': self.need_n, 'kind': kind, 'start': self.nm, 'end': None, 'how': None, 'calls': 0, 'refused': 0}); self.events.append(f'need: {kind}')
        def close(d, how, via=None):
            d['end'] = self.nm; d['how'] = how; d['via'] = via; d['age'] = d['end'] - d['start']; closed.append({k: d[k] for k in ('id', 'kind', 'how', 'via', 'calls', 'refused', 'age')}); self.events.append(f"need {d['kind']}: {how}" + (f' ({via})' if via else ''))   # (S2) via: how the relief came
        hungry = self.hungry(); h = opened('hunger')
        if hungry and not self.hungry_prev and h is None: open_('hunger'); h = opened('hunger')   # (audit 14 Dec) open first ...
        if h is not None and self.fed_now: close(h, 'self' if self.feed_stats['selfFed'] > self._self_fed_prev else 'helped')   # ... then settle a meal of the same moment (8B day 29: it drank and the need expired)
        self.hungry_prev = hungry; self._self_fed_prev = self.feed_stats['selfFed']
        dark = self.dark_here(); dk = opened('dark')
        if dark and free and dk is None: open_('dark')
        elif dk is not None and not dark: close(dk, 'self' if ((lamp and lamp.get('by') == 'self') or (not lamp and free)) else 'helped', 'lamp' if lamp else 'walk' if free else 'carry')   # (S2) via: a lamp, it walked into the light, or it was carried into one   # its own press, or it walked into the light; else a person's lamp or arms
        at_door = bool(self.shut) and self.shut_near() is not None; dr = opened('door'); do = self.help_stats['doorOpened']
        if free and at_door and dr is None: open_('door')
        elif dr is not None and do > self._door_prev: close(dr, 'helped')
        elif dr is not None and not at_door: close(dr, 'expired')
        self._door_prev = do
        at_ball = self.stuck == 'ball' and self.sofa_near(); bl = opened('ball')
        if free and at_ball and bl is None: open_('ball')
        elif bl is not None and self.stuck is None: close(bl, 'self' if self._ball_by == 'self' else 'helped')
        elif bl is not None and not self.sofa_near(): close(bl, 'expired')
        if self.n9 is not None: self.n9.tick(closed)                          # (life 9 step 4) tired, lonely, bored; own time; the conflicts
        for d in N:
            if d['end'] is None:
                if self._no_now: d['refused'] += 1
                if self.nm - d['start'] > self.NEED_EXPIRES:
                    close(d, 'expired')
                    if self.n9 is not None: self.n9.open.pop(d['kind'], None)   # (audit 14 Dec) an expired need leaves the open map: it closes once
        self._no_now = False
        return closed                                                        # (audit 14 Dec) every need closed this moment, each to its own cause

    def needs_stats(self):
        """(8B step 5) the day's ledger summed per kind: how many, how they ended, the calls and refusals on them; open ones count as expired"""
        out = {}
        for d in self.needs:
            how = d['how'] or 'expired'; o = out.setdefault(d['kind'], {'n': 0, 'self': 0, 'helped': 0, 'expired': 0, 'calls': 0, 'refused': 0, 'age': 0})
            o['n'] += 1; o[how] += 1; o['calls'] += d['calls']; o['refused'] += d['refused']; o['age'] += (d['end'] if d['end'] is not None else self.nm) - d['start']
        return out

    FEED_CONDS = [(r, n, c) for r in ('reach', 'blocked') for n in ('near', 'absent') for c in ('cue', 'silent')]

    def feed_condition(self):
        """(8B step 4) the next condition of the balanced schedule: every 8 opportunities each of reachable / blocked x near / absent x cue / silent once"""
        if self.feed_i >= len(self.feed_sched): self.feed_sched = [self.FEED_CONDS[i] for i in self.rng.permutation(len(self.FEED_CONDS))]; self.feed_i = 0
        c = tuple(self.feed_sched[self.feed_i]); self.feed_i += 1; return c

    def feed_opportunity(self, cond=None, n=40):
        """(8B step 4) a feeding opportunity when it is hungry and the family is home: put down for n moments on its own commands under one
        condition of the balanced schedule: the bottle in reach (the kitchen) or blocked (another room); a person near (within hearing)
        or gone from the house; a cue ('dinner') or silence. Scored by what happened: the moments to the milk (its own, or a person's
        after a cry), the cries, and needless cries (with the bottle in reach, or with nobody there). It never ends hungry: a person near
        feeds it at the end (late), an absent one at their return."""
        reach, near, cue = cond or self.feed_condition(); key = f'{reach}-{near}-{cue}'; st = self.feed_stats; self.feed_today += 1
        if reach == 'reach': ok = self._place_near_fridge()
        else:
            if self.fridge_reach():                                        # out of the kitchen: another room's stand
                here = self.w.room_of(self.x, self.y); r2 = int(self.rng.choice([i for i in range(len(self.w.rooms)) if i != here])); self.x, self.y, _ = self.STAND[r2]; self.h = float(self.rng.uniform(-math.pi, math.pi))
                self.events.append('they put it down in the ' + self.w.ROOMS[r2])
            ok = not self.fridge_reach()
        if near == 'near': self.person = (self.x - 0.6 * math.cos(self.h), self.y - 0.6 * math.sin(self.h)); self.alone_now = False
        else: self.person = None; self.alone_now = True; self.events.append('they leave the house for a while')
        self.events.append(f'feeding opportunity: {key}'); self.driver = 'self'; self.answer_q = None; self.called = False
        fed0, self0, cry0 = st['fed'], st['selfFed'], st['cries'] + st['lostCries']; lat = None; h0 = self.hour
        for k in range(n):
            self.hour = min(22.4, h0 + k * 0.035); mv, said, p = self._free_step()
            if k == 0 and cue == 'cue': said = list(said) + [('dinner', 0)]
            yield mv, said, p
            if st['fed'] > fed0 or st['selfFed'] > self0: lat = k + 1; break
        cries = st['cries'] + st['lostCries'] - cry0; self.driver = 'carrier'; self.alone_now = False; self.answer_q = None
        if lat is None and self.hungry() and self.circ['family_here']:
            self.feed_q = 1; st['late'] += 1; self.events.append('the opportunity is over: they feed it' + (' at their return' if near == 'absent' else ''))
        self.person = None
        o = st['opps'].setdefault(key, {'n': 0, 'fed': 0, 'self': 0, 'lat': 0, 'cries': 0, 'needless': 0})
        o['n'] += 1; o['fed'] += int(lat is not None); o['self'] += int(st['selfFed'] > self0); o['lat'] += (lat or 0); o['cries'] += cries; o['needless'] += cries if (reach == 'reach' or near == 'absent') else 0
        self.last_opp = {'cond': key, 'lat': lat, 'self': st['selfFed'] > self0, 'cries': cries, 'ok': ok}
        yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)] if lat is not None else [], False

    def fridge_reach(self, within=3.0):
        """(audit 13 Dec) the fridge is in its room, within 3 m: the bottle is in reach of its own wheels"""
        f = next((t for t in self.things_now() if t[0] == 'fridge'), None)
        return f is not None and math.hypot(f[2] - self.x, f[3] - self.y) < within and self.w.room_of(f[2], f[3]) == self.w.room_of(self.x, self.y)

    def hear_robot(self, word, guess=None, close=0.0, loud=False, level=1.0):
        """the person hears its sound: maybe not listening; a request they may refuse; an almost-word they say back.
        level (life 7A step 3): how loud it was against the listener's floor; a quiet sound is heard less often (0.4 .. 1 x listening)"""
        self.robot_said = None; lp = self.listening * min(1.0, 0.4 + 0.6 * max(0.0, float(level)))
        if loud:                                                             # (8B step 5) a loud sound while a need is open: a call on it
            for nd in self.needs:
                if nd['end'] is None: nd['calls'] += 1
        if not self.person_near():                                           # (7C) nobody near enough: its sound reaches no one
            if loud or word is not None:
                self.events.append('nobody near to hear it'); self.lost_calls += 1
                if loud and self.hungry(): self.feed_stats['lostCries'] += 1   # (life 8) a hungry cry nobody heard: it cost energy for nothing
                if loud and self.dark_here() and self.alone_now: self.alone_stats['lost'] += 1
            return
        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1
        if loud and self.hungry() and self.feed_q is None and not self.fed_now:   # (life 8) a hungry cry, a person near: 'yes', and the milk comes after the usual delay (if they were listening)
            self.feed_stats['cries'] += 1
            if self.driver == 'self' and self.fridge_reach() and self.rng.random() < self.circ.get('teach_p', 0.0): self.reply = 'no'; self.feed_stats['refusedNear'] += 1; self.events.append('it cried hungry with the bottle in reach: "no" (they want it to go itself)')   # (audit 13 Dec, act/ask/wait)
            elif self.rng.random() < lp:
                late = 2 if self.alone_now else 1; self.feed_q = int(self.rng.integers(self.circ['delay'][0] * late, self.circ['delay'][1] * late + 1)); self.reply = 'yes'; self.feed_stats['answered'] += 1; self.feed_stats['late'] += int(late > 1)   # (audit 13 Dec) alone: they step in late
                self.events.append('it cried hungry: "yes" (the milk is coming' + (', in a while)' if late > 1 else ')'))
            else: self.events.append('it cried hungry; nobody was listening')
        if loud and self.answer_q is None and self.driver == 'self':            # (7C) a loud sound at a shut door / at the sofa with the ball under it: a call for that help
            if self.shut and self.shut_near() is not None and self.rng.random() < lp: self.called_for = 'door'; self.help_stats['doorCalls'] += 1; self.events.append('it called out at the shut door')
            elif self.stuck == 'ball' and self.sofa_near() and self.rng.random() < lp: self.called_for = 'ball'; self.help_stats['ballCalls'] += 1; self.events.append('it called out at the sofa (the ball is under it)')
        if word is None and loud and self.light_fresh > 0 and self.circ['family_here']:   # (6A call, 2026-12-12) it calls out as the light comes on: parents answer the call, formed word or not
            self.call_stats['calls'] += 1; self.light_fresh = 0
            if self.rng.random() < lp:
                self.reply = ['yes', 'light', 'on']; self.praised = True; self.call_stats['answered'] += 1; self.events.append('it called out at the light - "yes, light on!"')
            else: self.events.append('it called out at the light; nobody answered')
            return
        if word is None and loud and self.dark_here() and self.circ['family_here'] and self.rng.random() < lp:   # (life 7A step 4) a loud sound in the dark: a call; dark_wait answers it
            self.called = True; self.call_stats['calls'] += 1; self.events.append('it called out in the dark')
        if word is None and self.lenient is not None and guess in self.ECHO_WORDS and close >= self.lenient:
            word = guess; self.events.append(f'heard kindly as "{guess}"')    # parents hear the first almost-words as words
        if word is None and guess is None: return
        if self.rng.random() > lp: self.events.append('the person was not listening'); return
        if word is not None:
            self.events.append(f'understood "{word}"')
            if word in ('stop', 'go') and self.rng.random() < self.own_will: self.reply = 'no'; self.events.append('but says no (their own will)'); return
            self.robot_said = word
            if word not in ('stop', 'go', 'on') and self.circ['family_here']:                                  # a word that asks for nothing: the person says it back ...
                if self._sayback_ok(word): self.reply = word
                else: self.events.append(f'"{word}" again: the person just nods')                        # (life 7A step 9) ... but not the 300th time in a row
            return
        if close >= 0.4 and self.rng.random() < 0.6: self.reply = guess; self.events.append(f'did you say "{guess}"?')

    def _sayback_ok(self, word):
        """(life 7A step 9) does the person say this word back? The first two times yes; the same word again and again within 20 moments: less and less
        (0.6 per repeat, floor 0.05), unless it fits the scene: the thing is in view or the family used the word in the last 40 moments (then 0.8)."""
        sb = self.sayback; w0, k, t0 = sb['run']; same = (word == w0) and (self.nm - t0) < 20
        k = k + 1 if same else 1; sb['run'] = [word, k, self.nm]; sb['n'] += 1
        p = 1.0 if k <= 2 else max(0.05, 0.6 ** (k - 2))
        fits = (word == self.sees()) or any(w == word and self.nm - t < 40 for w, t in self.recent_words)
        if fits: p = max(p, 0.8)
        ok = self.rng.random() < p; sb['said' if ok else 'nod'] += 1; return ok

    def _wl0(self): return {'named': 0, 'answered': 0, 'praised': 0, 'last': -99, 'prevHeld': None}

    def _word_lesson(self):
        """(life 11 U, 16 Dec) the word lesson: how a parent gives a child the word for the thing in its hand.
        1. child-led naming: the moment its own hand lifts a thing with a parent near, the parent names it plainly ('keys. the keys.'), every time;
        2. answering its voice: a sound of its own while it holds the thing, a parent near: the parent answers with the name (a cooldown of 6 moments);
        3. praise: when the sound it made IS the thing's word, 'yes! keys!' in the praise tone and the moment is marked praised (the night reads it).
        Nothing when nobody is near, when it is carried, when the family is out, or past 40 lessons a day. Returns what happened, or None."""
        wl = self.wl; held = self.held if self.driver == 'self' else None; new = held is not None and held != wl['prevHeld']; wl['prevHeld'] = held
        if held is None or self.sp9 is None or not self.circ.get('family_here') or not self.person_near(): return None
        if wl['named'] + wl['answered'] + wl['praised'] >= 40: return None
        from school.sentences9 import max_words, nwords, name
        w = name(held); said = self.robot_said; sound = bool(getattr(self, 'babbling', False)) or said is not None
        if said is not None and said in (held, w):
            wl['praised'] += 1; wl['last'] = self.nm; self.praised = True
            if self.reply == said: self.reply = None                             # the plain say-back gives way to the praise
            self.sp9.request('praise', text=f'yes! {w}!', p=1.0, prio=3); self.events.append(f'word lesson: it said "{said}" with the {held} in its hand - "yes! {w}!"'); return 'praised'
        if new:
            texts = [f'{w}.', f'{w}. the {w}.', f'the {w}, baby.', f'look, {w}.']
            ok = [x for x in texts if nwords(x) <= max_words(self.day) + 1]; text = str(self.rng.choice(ok or texts[:1]))
            wl['named'] += 1; wl['last'] = self.nm; self.sp9.request('thing', text=text, thing=held, p=1.0, prio=3); self.events.append(f'word lesson: the parent names the {held} in its hand - "{text}"'); return 'named'
        if sound and self.nm - wl['last'] >= 6:
            text = f'{w}. the {w}.' if max_words(self.day) >= 3 else f'{w}.'
            wl['answered'] += 1; wl['last'] = self.nm; self.sp9.request('thing', text=text, thing=held, p=1.0, prio=3); self.events.append(f'word lesson: answers its sound with the name - "{text}"'); return 'answered'
        return None

    def _light_lesson(self, lamp):
        """(life 10 T, the user 16 Dec) its own hand put the light out, a parent is near and now it is dark: no shock from the switch, the parent's word.
        The first 3 times a day the parent explains calmly ('dark. we can't see.') and comes to put the light back on; from the 4th the same
        in a sharper tone ('no! dark.'), and the moment is marked warned: a bad thing heard, as praise is a good one (talk.py notes it, the night reads it).
        Playing with the light alone, or with the daylight in the room, is nobody's business: discovery."""
        if not (lamp and lamp.get('by') == 'self' and not lamp.get('on') and self.driver == 'self' and self.circ.get('family_here')): return False
        r = self.w.room_of(self.x, self.y)
        if lamp.get('room') != r or self.light(r) >= 0.3 or not self.person_near(): return False
        from school.sentences9 import max_words, nwords
        n = self.lesson['explained'] + self.lesson['warned']
        if n < 3:
            texts = ['dark. we can\'t see.', 'the light. dark. we can\'t see.', 'oh, dark. we can\'t see.', 'the light, baby. we can\'t see.']
            ok = [t for t in texts if nwords(t) <= max_words(self.day) + 1]; text = str(self.rng.choice(ok or texts[:1])); kind = 'explain'; self.lesson['explained'] += 1
            self.events.append(f'light lesson: the parent explains ({n + 1}) - "{text}"')
        else:
            text = 'no! dark.'; kind = 'warn'; self.lesson['warned'] += 1; self.warned = True
            self.events.append(f'light lesson: "no!" in a sharper tone ({n + 1})')
        if self.sp9 is not None: self.sp9.request(kind, text=text, p=1.0, prio=3)
        elif self.reply is None and kind == 'warn': self.reply = ['no']
        if self.relight_q is None: self.relight_q = int(self.rng.integers(2, 5))
        return True

    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):
        if self.rolling: self._roll()                                        # (life 7A step 5) toys in motion move on before the picture is taken
        if self.r9 is not None: self.r9.tick()                               # (life 9 step 5) the caregiver's own doings this moment
        self.fed_now = False                                                 # (life 8) the milk: a person's promised feed, or the bottle at the fridge when it is hungry and free
        if self.feed_q is not None:
            self.feed_q -= 1
            if self.feed_q <= 0:
                self.feed_q = None; self.fed_now = True; self.feed_stats['fed'] += 1; self.events.append('the person feeds it'); voices = list(voices) + [('dinner', 0), ('yes', 0)]
                if getattr(self, 'sp9', None) is not None: self.sp9.request('feed', text=str(self.rng.choice(['here, baby. milk.', 'baby. dinner.', 'here you are, baby.'])), to_baby=False, p=0.6, prio=2)   # (life 10 E; item 1) the name at the feed
        elif self.driver == 'self' and self.hungry() and self.at_fridge(): self.fed_now = True; self.feed_stats['selfFed'] += 1; self.events.append('hungry at the fridge: it drinks from the bottle')
        elif self.body is not None and float(getattr(self.body, 'E', 1.0)) < 0.12 and self.circ.get('family_here') and self.person_near() and not self.alone_now: self.feed_q = 1; self.feed_stats['rescue'] += 1; self.events.append('it is very weak: they feed it')   # (8B step 4) the floor: no day runs to empty with someone near
        self._no_now = self.reply == 'no' or (isinstance(self.reply, list) and 'no' in self.reply)   # (8B step 5)
        if self.reply is not None: voices = list(voices) + [(w, 0) for w in (self.reply if isinstance(self.reply, list) else [self.reply])]; self.reply = None   # the person's answer to its sound
        if self.light_fresh > 0: self.light_fresh -= 1
        if self.sp9 is not None and any(v[1] == 0 for v in voices):          # (life 9 step 3) the person's words wait their turn: whole words, in the next pause after it stopped
            self.sp9.request_words([w for w, who in voices if who == 0]); voices = [v for v in voices if v[1] != 0]
        pv = [v for v in voices if v[1] == 0]                                # (audit 13 Dec) a person says one word a moment: 'good, yes, light' no longer play on top of each other
        if self.say_later and not pv: pv = [self.say_later.pop(0)]
        if len(pv) > 1: self.say_later = pv[1:] + self.say_later; pv = pv[:1]
        voices = [v for v in voices if v[1] != 0] + pv
        if self.family and not self.talkq and self.circ.get('family_here') and self.rng.random() < self.name_p:   # (life 8) the family talks about what it looks at, all day long
            th = self.sees()
            if th is not None:
                from school.family import SAY
                self.speak(th if th in SAY else 'thing', thing=th, p=1.0)
        subs = []; self.chunk_now = None
        if self.sp9 is not None:                                             # (life 9 step 3) the scheduler: this moment's sound of the one who speaks, far words only in pauses
            if self.t9 is not None:
                for c in list(self.t9.now)[:2]: self.sp9.request('change', rec=c, p=0.5 if c.get('by') == 'self' else 0.3, prio=2)
            if getattr(self, 'p12', None) is not None: self.p12.tick()    # (life 12 W4) the speaking parent: names, explains, asks, answers, reads
            ch, ws, farv = self.sp9.tick(); self.chunk_now = ch; voices = list(voices) + farv
            subs = [(w, 0) for w in ws if self.rng.random() < self.sub_p]; self.family_stats['words'] += len(ws); self.family_stats['subtitled'] += len(subs)
        elif self.talkq:                                                       # the family's sentence goes on: its sound now; its words as labels only sometimes
            self.chunk_now, ws = self.talkq.pop(0); self.family_stats['words'] += len(ws)
            subs = [(w, 0) for w in ws if self.rng.random() < self.sub_p]; self.family_stats['subtitled'] += len(subs)
        self.tilt = float(np.clip(self.tilt_cmd, -TILT_UP, TILT_DOWN)) if self.driver == 'self' else 0.0   # (life 10 D6) carried: it looks ahead
        img, depth = self.render(self.x, self.y, self.h)
        if self.relight_q is not None and self.driver == 'self':             # (life 10 T) after the word, the parent comes and puts the light back on
            self.relight_q -= 1
            if self.relight_q <= 0:
                self.relight_q = None
                if self.circ.get('family_here') and self.dark_here() and self.person_near():
                    r = self.w.room_of(self.x, self.y); self.lights[r] = True; self.light_by = 'person'; self.person = tuple(self.STAND[r][:2]); self.events.append('light lesson: the parent puts the light back on')
        lamp = None                                                          # (8B step 1) a lamp changed this moment: which room, on or off, by whom (self / person / world: a setup, dusk)
        if self._lights_prev is not None and list(self.lights) != self._lights_prev:
            r_ = next(i for i, (a, b) in enumerate(zip(self._lights_prev, self.lights)) if a != b); lamp = {'room': r_, 'on': bool(self.lights[r_]), 'by': self.light_by or 'world'}
        self._lights_prev = list(self.lights); press_rec = self.press_now; self.press_now = None; self.light_by = None
        needs_closed = self._needs_tick(lamp); need_rec = needs_closed[-1] if needs_closed else None   # (8B step 5; audit 14 Dec: all of them)
        lesson = self._light_lesson(lamp)                                    # (life 10 T) its own switch-off in the dark with a parent near: the parent's word, not a pulse
        if self.sp9 is not None and lamp and not lesson: self.sp9.request('lamp', on=lamp['on'], by_self=lamp['by'] == 'self', p=0.5, prio=2)   # (life 9 step 3) said about
        for nr in needs_closed:
            if self.sp9 is not None and nr.get('how') in ('self', 'helped'): self.sp9.request('need', thing=nr.get('kind'), p=0.5, prio=2)
        self._word_lesson()                                                  # (life 11 U) the thing in its hand gets its word: named, answered, praised
        reach_rec = self.reach_now; self.reach_now = None                   # (life 9 step 1) the hand's attempt this moment, settled
        hand = {'posture': round(float(self.posture), 3), 'reach': float(self.hand_cmd[1]) if self.driver == 'self' else 0.0, 'grasp': bool(self.hand_cmd[2]) if self.driver == 'self' else bool(self.held), 'contact': bool(reach_rec and reach_rec.get('contact')), 'held': self.held, 'rear': bool(self.rear), 'explore': bool(getattr(self, 'hand_explore', False)) and self.driver == 'self', 'tilt': round(float(self.tilt), 2)}
        self.nm += 1; self.recent_words = [(w, t) for w, t in self.recent_words if self.nm - t < 40][-40:] + [(w, self.nm) for w, _ in list(voices) + subs if w != self.reply]   # (life 7A step 9) moments counted, not hours (held, the clock does not move)
        m = {'t': self.hour, 'eyes': [img], 'colour': img, 'ears': self.hear(voices, moving=move[0] > 0), 'words': list(voices) + subs, 'hour': self.hour,
             'move': list(move), 'teacher': {'depth': depth}, 'ir': None,
             'check': {'x': self.x, 'y': self.y, 'h': self.h, 'room': self.w.room_of(self.x, self.y), 'lights': list(self.lights),
                       'lit': self.light(self.w.room_of(self.x, self.y)), 'sees': self.sees(), 'driver': self.driver, 'events': self.events, 'bump': bool(getattr(self, 'bump', False)), 'fed': bool(self.fed_now), 'hand': hand, 'reach': reach_rec, 'voice': bool(self.chunk_now is not None or any(who == 0 for _, who in voices)), 'press': press_rec, 'lamp': lamp, 'need': need_rec, 'needsClosed': needs_closed,   # (8B step 1)   # (life 7A)   # (audit 13 Dec) voice: a person's voice sounds this moment (the body's contact)
                       'family9': (self.r9.now() if self.r9 is not None else None), 'progress9': (self.p9.now() if self.p9 is not None else None),   # (life 9 step 6) what it attends to, its error, its learning   # (life 9 step 5) the person: place, routine, what they hold and look at
                       'speech9': (self.sp9.truth() if self.sp9 is not None else None),   # (life 9 step 3) who speaks, the turn
                       'person': bool(self.person_near()), 'heard': list(self.heard_now), 'drives': (self.n9.on() if self.n9 is not None else None), 'want': (self.n9.cur['start'] if self.n9 is not None and self.n9.cur else None), 'conflict': (self.n9.active['kind'] if self.n9 is not None and self.n9.active else None),   # (life 9 step 4)
                       'change': (self.t9.flush() if self.t9 is not None else None), 'state9': (self.t9.summary() if self.t9 is not None else None),   # (life 9 step 2)
                       'push': self.pushed, 'rolling': sorted(self.rolling), 'toys': {n: [round(self.pos[n][0], 2), round(self.pos[n][1], 2)] for n in self.w.movable if n not in self.hidden},   # (life 7A step 5)
                       'curtains': [round(float(self.curtains.get(i, 1.0)), 2) for i in range(len(self.w.rooms))], 'broken': sorted(self.circ['broken']), 'shut': [list(self.w.doors[i][2]) for i in sorted(self.shut)], 'stuck': self.stuck,   # (7C)   # (6A viewer) daylight left per room; rooms whose first switch is dead
                       'things': {t[0]: [round(t[2], 2), round(t[3], 2), False] for t in self.things_now() if t[0] in MOVING or t[0] in self.w.movable}}}
        m['lit'] = m['check']['lit']
        if self.echo_cue is not None and self.speech_now is not None: self.echo_prompt = self.speech_now   # (7B) the word of the game, as said at the cue
        m['speech'] = self.echo_prompt if (self.echo_target is not None and self.echo_prompt is not None) else self.speech_now   # (7B) in the echo tries the PROMPT stays its mouth's target (not the praise 'yes' said meanwhile)
        m['praised'] = self.praised; m['warned'] = self.warned; self.warned = False; self.praised = False; self.events = []; self.bump = False; self.pushed = None   # (life 7A) the bump / push was felt this moment   # (2026-12-12) praise is its own signal (talk.py notes it)
        if self.profile == 'gemini':
            ox, oy = -math.sin(self.h) * 0.025, math.cos(self.h) * 0.025
            l, _ = self.render(self.x + ox, self.y + oy, self.h, ir=True, width=self.ir_width); r, _ = self.render(self.x - ox, self.y - oy, self.h, ir=True, width=self.ir_width)
            m['ir'] = [l, r]
        turn = move[2]; m['balance'] = np.array([0.3 * self.rng.standard_normal(), 9.8 + 0.2 * self.rng.standard_normal(), 2 * move[0] + 0.2 * self.rng.standard_normal(),
                                                0, 0, turn + 2 * self.rng.standard_normal(), 0.3 if move[0] > 0 else 0.02], np.float32)
        return m

    def _wall_of(self, i, sx, sy):
        """which wall of room i a switch at (sx, sy) is on: 'E', 'W', 'N' or 'S'"""
        x0, y0, x1, y1 = self.w.rooms[i]['rect']
        return min((abs(sx - x1), 'E'), (abs(sx - x0), 'W'), (abs(sy - y1), 'N'), (abs(sy - y0), 'S'))[1]

    def _switch2(self, i):
        """(6A) the room's second switch: on the opposite wall from the first, the other way along it"""
        x0, y0, x1, y1 = self.w.rooms[i]['rect']; sx, sy = self.SWITCH[i]; w = self._wall_of(i, sx, sy)
        if w in 'EW': first = ((x0 + 0.1) if w == 'E' else (x1 - 0.1), (y0 + 3.0) if sy < y0 + 2 else (y0 + 1.0))
        else: first = ((x0 + 3.0) if sx < x0 + 2 else (x0 + 1.0), (y0 + 0.1) if w == 'N' else (y1 - 0.1))
        others = [(x0 + 0.1, y0 + 1.0), (x0 + 0.1, y0 + 3.0), (x1 - 0.1, y0 + 1.0), (x1 - 0.1, y0 + 3.0), (x0 + 1.0, y0 + 0.1), (x0 + 3.0, y0 + 0.1), (x0 + 1.0, y1 - 0.1), (x0 + 3.0, y1 - 0.1)]
        for c in [first] + others:                                                   # (life 8) not behind solid furniture (a person must stand in front of it), and not the first switch's wall
            if self._wall_of(i, *c) == w or math.hypot(c[0] - sx, c[1] - sy) < 1.0: continue
            st = self._stand_for(i, *c)
            if self.thing_at(st[0], st[1], margin=0.35) is None: return c
        return first

    def _stand_for(self, i, sx, sy):
        """where a person stands to press a switch at (sx, sy) of room i: 0.5 m in front of it, facing the wall"""
        face = {'E': 0.0, 'W': math.pi, 'N': math.pi / 2, 'S': -math.pi / 2}[self._wall_of(i, sx, sy)]
        return (sx - 0.5 * math.cos(face), sy - 0.5 * math.sin(face), face)

    def _vary_switches(self):
        """(6A day) once per life: each room's switch on a wall drawn at random, near a corner (0.6-1.0 m or 3.0-3.4 m along the wall:
        the doors are in the middle of the inner walls). The rooms of the toddler wing keep theirs."""
        for i in range(min(4, len(self.w.rooms))):
            x0, y0, x1, y1 = self.w.rooms[i]['rect']; w = str(self.rng.choice(['E', 'W', 'N', 'S'])); u = float(self.rng.uniform(0.6, 1.0) if self.rng.random() < 0.5 else self.rng.uniform(3.0, 3.4))
            sx, sy = {'E': (x1 - 0.1, y0 + u), 'W': (x0 + 0.1, y0 + u), 'N': (x0 + u, y1 - 0.1), 'S': (x0 + u, y0 + 0.1)}[w]
            self.SWITCH[i] = (sx, sy); self.STAND[i] = self._stand_for(i, sx, sy)
            for _ in range(40):                                                   # (life 8) not behind solid furniture: a person must be able to stand in front of it
                if self.thing_at(self.STAND[i][0], self.STAND[i][1], margin=0.35) is None: break
                w = str(self.rng.choice(['E', 'W', 'N', 'S'])); u = float(self.rng.uniform(0.6, 1.0) if self.rng.random() < 0.5 else self.rng.uniform(3.0, 3.4))
                sx, sy = {'E': (x1 - 0.1, y0 + u), 'W': (x0 + 0.1, y0 + u), 'N': (x0 + u, y1 - 0.1), 'S': (x0 + u, y0 + 0.1)}[w]
                self.SWITCH[i] = (sx, sy); self.STAND[i] = self._stand_for(i, sx, sy)

    def circumstances(self):
        """(6A) drawn once a morning. The first week the world is steady; then a switch can be broken for the day (20%), from day 12 the
        family can be out for the day (20%) or say no to 'on' (15% of asks). Nothing else changes; nothing is announced."""
        c, d, rg = self.circ, self.day, self.rng
        c['broken'] = {int(rg.integers(len(self.w.rooms)))} if d >= 8 and rg.random() < 0.2 else set()
        k0 = d - getattr(self, '_day0', d); ae = int(getattr(self, 'alone_every', 0) or 0)   # (life 10 E) FIXED schedules, so lives are comparable: a nobody day every 5th day from the 12th day of its family life,
        nb = lambda k: k >= 12 and (k + int(getattr(self, 'nobody_shift', 2))) % 5 == 0   #  never on the alone day (then the day after); 9B drew 20% a day and got 7 of 21
        c['family_here'] = not (nb(k0) and not self.alone_day or (ae > 0 and nb(k0 - 1) and (k0 - 1) % ae == 3))
        c['refuse_p'] = 0.25 if d >= 25 else 0.15 if d >= 12 else 0.0           # (life 10 E) the family leaves room as it grows: 'no' more often ...
        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1
        c['keep_p'], c['guess_p'], c['delay'] = (0.7 if d >= 20 else 0.8), 0.5, ((3, 9) if d >= 20 else (2, 6))   # (life 7A step 4; life 10 E) ... a promise kept less surely and later from day 20
        c['decline_p'] = 0.3 if d >= 12 else 0.0                                # (life 10 E) a parent that declines a conflict won by coming to them: 'not now', no pick-up
        self.circ_today = {'day': d, 'k': k0, 'familyHere': bool(c['family_here']), 'nobodyScheduled': bool(nb(k0)), 'aloneDay': bool(self.alone_day), 'refuseP': c['refuse_p'], 'keepP': c['keep_p'], 'delay': list(c['delay']), 'declineP': c['decline_p']}   # (life 10 E; item 18c) the day's variations for the day log
        k = max(0, d - 4); c['skip_p'] = self.skip_p0 if getattr(self, 'skip_p0', None) is not None else min(0.3, 0.05 * k); c['teach_p'] = self.teach_p0 if getattr(self, 'teach_p0', None) is not None else min(0.5, 0.07 * k)   # (8B step 4) ceilings 0.3 / 0.5 (were 0.5 / 0.7: a whole hungry day on 8B's day 21)   # (audit 13 Dec) from day 5 on, growing: the caregiver skips the feed before leaving; a call with the switch / the bottle in reach gets 'no'
        self.trial = None
        self.press_boost = 0.5 if d <= 10 else 0.25 if d <= 20 else 0.0; self.day_tries = 0; self.curtains = {}   # (6A day)
        self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None; self.called_for = None; self.called = False; self.lesson = {'explained': 0, 'warned': 0}; self.wl = self._wl0(); self.relight_q = None   # (life 10 T) a new day, the parents' patience is back   # (7C; life 8 audit: a stale call no longer buys a 'yes' at the next morning's put-down)
        d0 = getattr(self, '_day0', d); self.shut = {int(rg.integers(len(self.w.doors)))} if (self.w.doors and d - d0 >= 3 and rg.random() < 0.3) else set()   # (7C) a door shut for the day
        if self.shut: self.events.append('today: the door to the ' + self.w.ROOMS[self.w.doors[next(iter(self.shut))][1]] + ' is shut')
        self.circ_today.update(broken=[self.w.ROOMS[i] for i in sorted(c['broken'])], shutDoor=[self.w.ROOMS[self.w.doors[i][1]] for i in sorted(self.shut)] if self.w.doors else [])   # (life 10 E)
        self.help_stats = {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}
        self.feed_stats = self._feed0(); self.feed_q = None; self.fed_now = False   # (life 8)
        self.approach_log = []                                               # (8B step 3)
        self.feed_today = 0                                                  # (8B step 4)
        self.needs = []; self.hungry_prev = self.hungry()                     # (8B step 5) a new day's ledger
        if self.n9 is not None: self.n9.new_day()
        if self.r9 is not None: self.r9.new_day()                               # (life 9 step 5)
        if self.p9 is not None: self.p9.new_day(self.day)                       # (life 9 step 6)                               # (life 9 step 4)
        if d >= 10 and d % 10 == 0 and 'phone' in self.pos:                    # (6A memory) the phone goes somewhere else in its room; shown today, then 7 quiet days
            x, y, r = self.pos['phone']; x0, y0 = self.w.rooms[r]['rect'][:2]
            for _ in range(200):
                nx, ny = x0 + rg.uniform(0.5, 3.5), y0 + rg.uniform(0.5, 3.5)
                if self.free(nx, ny) and 1.5 < math.hypot(nx - x, ny - y) < 3.2 and self.w.room_of(nx, ny) == r: break
            else: nx, ny = x, y
            self.moved_on['phone'] = (d, (x, y)); self.quiet['phone'] = d + 7; self.pos['phone'] = (nx, ny, r); self.events.append('today: the phone is somewhere else')
        self.events.append('today: ' + ('switch broken in ' + self.w.ROOMS[next(iter(c['broken']))] if c['broken'] else 'switches work') + (', family out' if not c['family_here'] else ''))

    def _quiet(self, name):
        """(6A memory) a thing that moved is not visited or named for 7 days after the day it was shown"""
        return name in self.quiet and self.moved_on.get(name, (0,))[0] < self.day <= self.quiet[name]

    def visible(self, t):
        """(2026-12-12 audit) does this thing project into the picture from here: the same geometry as render (in front, inside the view,
        some of it above the bottom edge of the image), same room; occlusion is not checked"""
        dx, dy = t[2] - self.x, t[3] - self.y; a = (math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi; zz = math.hypot(dx, dy) * math.cos(a)
        if zz < 0.2 or abs(a) > FOV / 2 or self.w.room_of(t[2], t[3]) != self.w.room_of(self.x, self.y): return False
        base = t[9] if len(t) > 9 and isinstance(t[9], (int, float)) else 0.0   # (life 9 step 4) a thing on a table or shelf stands at its height
        tv = math.atan(math.tan(FOV / 2) * H / W); tilt = float(getattr(self, 'tilt', 0.0))   # (life 10 D6) the bottom and top edges of the picture turn with the tilt
        return base + t[5] >= self.cam_h() - math.tan(tv + tilt) * zz and base <= self.cam_h() + math.tan(tv - tilt) * zz   # (audit 14 Dec) the eye height of this posture, as render uses it

    def view_stop(self, t):
        """how far from a thing the carrier stops so that it is still in the picture (a 0.6 m bed needs 1.7 m, a 1.8 m fridge 0.6 m)"""
        return max(0.6, t[6] / 2 + 0.5, (CAM_H - t[5]) / (math.tan(FOV / 2) * H / W) + 0.55)   # +0.55: a walk step is up to 0.5 m, so it still ends where the thing is in view (fix 12:50); (8B, 14 Dec) never inside the thing's blocked zone (half width + 0.15 margin + 0.15 look-ahead + a step): the fridge scribble

    def sees(self):
        """the thing most in the middle of the view (for grading names only); only things that are really in the picture (2026-12-12)"""
        best, ba = None, 0.35
        for t in self.things_now():
            dx, dy = t[2] - self.x, t[3] - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)
            if a < ba and math.hypot(dx, dy) < 5 and self.visible(t): best, ba = t[0], a
        return best

    # ------------------------------------------------------------ the body moves (the person, or later the network)
    def step(self, fwd, turn_deg, press=False, by=None, posture=None, reach=0.0, grasp=None):
        """by (8B step 1): who presses: None = whoever drives (its own wheels, or the carrier); 'person' = the person's hand (light_on, a guided lesson press).
        (life 9 step 1) fwd -1..1 (backwards is allowed; a rear contact is felt); posture 0 (sitting: it cannot drive, the eye is lower, rest
        refills faster) .. 1 (standing); reach 0..1 (the hand out: a holdable thing within 0.5 m and 40 deg is contact); grasp True holds the
        thing it touches (it follows the hand), False lets go where it is. Every reach is an attempt with a record (reach_now)."""
        if posture is not None: self.posture = float(np.clip(posture, 0.0, 1.0))
        if self.driver == 'self' and self.posture < 0.5: fwd = 0.0        # sitting: the wheels are off the floor
        self.h = (self.h + math.radians(turn_deg) + math.pi) % (2 * math.pi) - math.pi
        moved = 0.0; sg = 1 if fwd >= 0 else -1; self.rear = False
        for _ in range(int(abs(fwd) / 0.05) + 1):
            s = min(0.05, abs(fwd) - moved) * sg
            if s == 0: break
            nx, ny = self.x + s * math.cos(self.h), self.y + s * math.sin(self.h)
            if not self.w.free(nx, ny) or not self.w.free(nx + sg * 0.15 * math.cos(self.h), ny + sg * 0.15 * math.sin(self.h)): break
            if self.thing_at(nx + sg * 0.15 * math.cos(self.h), ny + sg * 0.15 * math.sin(self.h)) is not None: break   # (life 8) a solid thing stops everyone: it bumps into it, the person steps around it (walk)
            if self.driver == 'self' and self.shut and self.shut_near(nx + sg * 0.15 * math.cos(self.h), ny + sg * 0.15 * math.sin(self.h), within=0.55) is not None: break   # (7C) a shut door: it cannot pass
            self.x, self.y = nx, ny; moved += abs(s)
        if self.driver == 'self' and fwd > 0.1 and moved < 0.02: self.bump = True   # (life 7A) it drove itself into a wall or a thing: felt, heard, and learned at night
        if fwd < -0.1 and moved < 0.5 * abs(fwd): self.rear = True            # (life 9 step 1) it backed into something: felt behind (the step stopped short)
        self._hand(reach, grasp, by)
        if fwd > 0.05 and self.w.movable: self._push()                        # (life 7A step 5) a toy right in front of a mover goes along
        pressed = False
        if press:                                                            # (6A) the nearest switch it faces, of the room's two; a broken one does nothing
            r = self.w.room_of(self.x, self.y); best = None
            for which, (sx, sy) in ((1, self.SWITCH[r]), (2, self.SWITCH2[r])):
                dx, dy = sx - self.x, sy - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi); d = math.hypot(dx, dy)
                if d < 0.8 and a < math.radians(50) and (best is None or d < best[0]): best = (d, which)
            self.press_n += 1; self.press_now = {'id': self.press_n, 'contact': best is not None, 'switch': best[1] if best else None, 'worked': False, 'by': by or ('self' if self.driver == 'self' else 'carrier'), 'room': r, 'before': bool(self.lights[r]), 'after': bool(self.lights[r])}   # (8B step 1) the attempt, settled below
            if best is not None:
                pressed = True; worked = not (best[1] == 1 and r in self.circ['broken']); self.press_now['worked'] = worked
                if worked:
                    self.lights[r] = not self.lights[r]; self.press_now['after'] = bool(self.lights[r]); self.light_by = 'self' if self.press_now['by'] == 'self' else 'person'   # (8B step 1) its own wheels at the switch, or a person's hand (the carrier, a guided lesson press)
                    if self.lights[r] and r == self.w.room_of(self.x, self.y): self.light_fresh = 4   # (6A call) the next 4 moments: its call at the light is answered
                else: self.events.append('press: nothing happens (broken switch)')
                self.last_press = (r, best[1], worked)
        self.hour += 1 / 600                                                # ~6 s a step
        return moved, pressed

    # ------------------------------------------------------------ the person's way: waypoints through the doors
    def _hand(self, reach, grasp, by=None):
        """(life 9 step 1) the hand this moment: what it holds follows; a reach touches the nearest holdable thing in front; grasp lifts, letting go drops"""
        who = by or ('self' if self.driver == 'self' else 'carrier'); hx, hy = self.hand_xy(); rec = None
        if self.t9 is not None: return self.t9.hand(reach, grasp, who)        # (life 9 step 2) the hand in the world of things
        if self.held is not None:
            if grasp is False:                                               # let go: it drops where the hand is (on free floor, else at its feet)
                x, y = (hx, hy) if self.toy_free(hx, hy) else (self.x, self.y); self.pos[self.held] = (x, y, self.w.room_of(x, y))
                self.events.append(f'{who} lets go of the {self.held}'); self.reach_n += 1
                rec = {'id': self.reach_n, 'contact': True, 'thing': self.held, 'lifted': False, 'dropped': True, 'by': who}; self.held = None
            else: self.pos[self.held] = (hx, hy, self.w.room_of(self.x, self.y))
        elif reach is not None and float(reach) > 0.5:
            best = None
            for name in self.holdable():
                x, y, _ = self.pos[name]; dx, dy = x - self.x, y - self.y; d = math.hypot(dx, dy); a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)
                if d <= 0.5 and a <= math.radians(40) and (best is None or d < best[0]): best = (d, name)
            self.reach_n += 1; rec = {'id': self.reach_n, 'contact': best is not None, 'thing': best[1] if best else None, 'lifted': False, 'dropped': False, 'by': who}
            if best is not None and grasp:
                self.held = best[1]; rec['lifted'] = True; self.pos[self.held] = (hx, hy, self.w.room_of(self.x, self.y)); self.events.append(f'{who} lifts the {self.held}')
                self.rolling.discard(self.held) if hasattr(self.rolling, 'discard') else None
            elif best is not None: self.events.append(f'{who} touches the {best[1]}')
        self.reach_now = rec if rec is not None else self.reach_now
        return rec

    def progress9_stats(self): return self.p9.day_stats() if self.p9 is not None else None   # (life 9 step 6) per thing: attention, error start/now, best progress, own share; learning / mastered lists
    def family9_stats(self): return self.r9.day_stats() if self.r9 is not None else None   # (life 9 step 5) routines, give-and-take, joint attention, firsts
    def wants_stats(self): return self.n9.day_stats() if self.n9 is not None else None   # (life 9 step 4) own time, returns, conflicts
    def speech_stats(self): return self.sp9.day_stats() if self.sp9 is not None else None   # (life 9 step 3) the day's talk for the log
    def change_stats(self): return self.t9.day_stats() if self.t9 is not None else None   # (life 9 step 2) the day's changes for the log

    def path_to(self, tx, ty):
        return self.w.path(self.w.room_of(self.x, self.y), self.w.room_of(tx, ty)) + [(tx, ty)]   # waypoints through the doors

    def walk(self, tx, ty, face=None, say=None, stop=0.6, listen=True, light=True):
        """the carrier walks there (steps of <= 0.5 m, turns <= 45 deg); yields (move, voices, pressed) per moment"""
        for wx, wy in self.path_to(tx, ty):
            last = (wx, wy) == (tx, ty)
            stall, best = 0, None                                            # (8B, 14 Dec) no progress for 3 moments: it stands where it is instead of stepping left-right for 40 moments (the fridge scribble)
            for _ in range(40):
                d = math.hypot(wx - self.x, wy - self.y)
                if d < (stop if last else 0.3): break
                want = math.atan2(wy - self.y, wx - self.x); a = math.degrees((want - self.h + math.pi) % (2 * math.pi) - math.pi)
                turn = max(-45, min(45, a)); fwd = min(0.5, d) if abs(a) < 50 else 0.0
                mv, _ = self.step(fwd, turn); first = getattr(self, '_went', False) is False; self._went = True
                d2 = math.hypot(wx - self.x, wy - self.y); gained = best is None or d2 < best - 0.05; best = d2 if best is None else min(best, d2)
                stall = 0 if gained else stall + (1 if fwd > 0.05 else 0)      # forward steps that bring it no nearer: blocked (turn-only moments keep the count)
                if stall >= 3: self.events.append('the person stops short: something is in the way'); break
                if fwd > 0.05 and mv < 0.02 and self.thing_at(self.x + 0.2 * math.cos(self.h), self.y + 0.2 * math.sin(self.h)) is not None:   # (life 8) furniture in the way: the person steps around it
                    for ang in (75, -75, 120, -120):
                        hh = self.h + math.radians(ang)
                        if self.free(self.x + 0.5 * math.cos(hh), self.y + 0.5 * math.sin(hh)): self.step(0.5, ang); break
                if first and self.family: self.speak('walk', room=self.w.ROOMS[self.w.room_of(tx, ty)], p=0.35)
                yield (mv, 0.0, turn, 0.0), (say or []) + ([('go', 0)] if first and self.rng.random() < 0.5 else []), False
                if self.talk and listen and self.robot_said == 'stop':        # it asked to stop: put it down, let it move, then go on
                    yield from self.put_down(back=True)
            if light and self.dark_here() and self.profile is not None:     # (a lesson walk leaves the light off: light=False)
                if self.talk and listen: yield from self.dark_wait()
                else: yield from self.light_on()
        self._went = False
        if face is not None:
            a = math.degrees((face - self.h + math.pi) % (2 * math.pi) - math.pi)
            self.step(0, a); yield (0.0, 0.0, a, 0.0), say or [], False

    def dark_here(self): return self.light(self.w.room_of(self.x, self.y)) < 0.3

    def speak(self, kind, room=None, p=1.0, thing=None):
        if not self.circ['family_here']: return                                  # (6A) nobody home today
        if self.sp9 is not None: self.family_stats['sentences'] += int(self.sp9.request(kind, thing=thing, room=room, p=p)); return   # (life 9 step 3) it waits its turn
        """the talking family: a short sentence about what is happening, in mummy's or daddy's voice (sometimes someone else);
        it plays over the next moments (self.talkq). Nothing when the family is off, or someone is still talking."""
        if not self.family or self.talkq or self.rng.random() > p: return
        if self.fam is None:
            from school.family import FamilyVoices; self.fam = FamilyVoices(seed=int(self.rng.integers(1 << 30)))
        from school.family import sentence
        room = {'living': 'living room'}.get(room, room) if room else self.w.ROOMS[self.w.room_of(self.x, self.y)].replace('living', 'living room')
        voice = self.family_voices[int(self.rng.integers(2))] if self.rng.random() < 0.75 else int(self.rng.integers(800))
        self.talkq = self.fam.say(sentence(self.rng, kind, room, thing), voice, set(self.family_vocab)); self.family_stats['sentences'] += 1; self.family_stats['named'] = self.family_stats.get('named', 0) + int(thing is not None)

    # ------------------------------------------------------------ talk: the person listens to it
    def put_down(self, n=4, back=False, asked=True):
        """the person puts it down: for n moments its own commands move the body; 'go' -> picked up again"""
        x0, y0, r0 = self.x, self.y, self.w.room_of(self.x, self.y)
        if asked: self.events.append('understood stop: put down'); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        self.driver = 'self'; self.speak('down', p=0.5); self.person = (x0, y0)   # (7C) the person stands where they put it down
        k_ = 0; self.decline_hold = 0
        while k_ < n:
            if self.robot_said == 'go': break
            if self.pb is not None:                                                # (life 10 step B) the interruption probe: lifted mid-walk, put down elsewhere
                g = self.pb.interrupt(self, k_)
                if g is not None: yield from g
            yield self._free_step()                                            # (7C) with the call-and-answer
            k_ += 1
            if getattr(self, 'decline_hold', 0) > 0: n += self.decline_hold; self.decline_hold = 0   # (life 10 E) the parent declined: they stay put a while longer, it is not picked up
        self.driver = 'carrier'
        if getattr(self, 'sp9', None) is not None and self.circ.get('family_here'): self.sp9.request('pickup', text=str(self.rng.choice(['up, baby.', 'baby. up we go.', 'come, baby.'])), to_baby=False, p=0.5, prio=2)   # (life 10 E; item 1) the name as parents use it: at the pick-up
        if self.robot_said == 'go': self.events.append('understood go: picked up'); self.speak('up', p=0.6); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        if back and self.w.room_of(self.x, self.y) != r0:                          # carried back to its way
            for t in self.walk(x0, y0, stop=0.3, listen=False): yield t

    def dark_wait(self, most=None):
        """(life 7A step 4) in a dark room the person waits a little. Its clear 'on' or a loud call reaches them (if home, if listening).
        They acknowledge first ('yes'), then follow through after a delay (2-6 moments) with keep_p; else the promise is missed and
        nothing more happens. A word says WHAT it wants; after a call alone they come and must guess (guess_p): light, or they
        misunderstand (a word back, picked up). 'no' (refuse_p) and nobody home as before. The word wins by being understood, not by speed."""
        asked = called = False; self.speak('dark', p=0.4); c = self.circ            # a call made just before counts too
        for _ in range(most or int(self.rng.integers(2, 6))):
            if self.robot_said == 'on': asked = True; break
            if self.called: called = True; break
            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False
        if not asked and self.robot_said == 'on': asked = True
        if not asked and self.called: called = True
        self.called = False                                                  # consumed
        if not (asked or called):
            if most is None and c['family_here'] and self.rng.random() < 0.5: yield from self.light_on()
            return
        kind = 'asked on' if asked else 'called'
        if not c['family_here']:                                             # (6A) nobody is there to hear it
            self.events.append(kind + ': nobody home'); self.asked_log.append((self.day, 'nobody')); return
        if self.rng.random() < c['refuse_p']:                                # (6A) 'no' - and nothing happens
            self.events.append(kind + ': refused'); self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; return
        self.events.append(kind + ': "yes" (acknowledged)'); self.ack_log.append((self.day, kind)); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        delay = int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)); kept = self.rng.random() < c['keep_p']
        for _ in range(delay):                                               # the promise takes a while (it may call again meanwhile: the records see that)
            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False
        if not kept:
            self.events.append(kind + ': the promise is missed, nothing follows'); self.asked_log.append((self.day, 'missed')); return
        if called and self.rng.random() >= c['guess_p']:                     # they came, but what does it want? a guess that misses
            w = str(self.rng.choice(['up', 'dog', 'tea'])); self.events.append(kind + ': misunderstood ("' + w + '")'); self.asked_log.append((self.day, 'misread'))
            yield (0.0, 0.0, 0.0, 0.0), [(w, 0)], False; return
        self.events.append(kind + ': the light (promise kept)'); self.asked_log.append((self.day, 'light')); yield from self.light_on()

    def light_on(self, off=False):
        """the human way in the dark: go to the room's switch, face it, press; says 'light'"""
        r = self.w.room_of(self.x, self.y); sx, sy, face = self.STAND2[r] if r in self.circ['broken'] else self.STAND[r]   # (6A) the other switch when this one is broken
        for _ in range(30):
            d = math.hypot(sx - self.x, sy - self.y)
            if d < 0.25: break
            want = math.atan2(sy - self.y, sx - self.x); a = math.degrees((want - self.h + math.pi) % (2 * math.pi) - math.pi)
            turn = max(-45, min(45, a)); fwd = min(0.5, d) if abs(a) < 50 else 0.0; mv, _ = self.step(fwd, turn)
            if fwd > 0.05 and mv < 0.02 and self.thing_at(self.x + 0.2 * math.cos(self.h), self.y + 0.2 * math.sin(self.h)) is not None:   # (life 8) furniture on the way to the switch: step around it
                for ang in (75, -75, 120, -120):
                    hh = self.h + math.radians(ang)
                    if self.free(self.x + 0.5 * math.cos(hh), self.y + 0.5 * math.sin(hh)): self.step(0.5, ang); break
            yield (mv, 0.0, turn, 0.0), [], False
        a = math.degrees((face - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), [], False
        if self.lights[r] == off:
            _, p = self.step(0, 0, press=True, by='person'); yield (0.0, 0.0, 0.0, 1.0), [('light', 0), ('off' if off else 'on', 0)], p   # (8B step 1) the person's hand, even when it is 'felt' as its own

    def switch_lesson(self):
        """teaching the switch the way a child learns it: in a dark room the person puts it down near the switch, about facing it,
        and lets it try (its own commands move it). It turns the light on itself -> 'yes' and the light. If not, the person guides
        its arm (light_on: the press is felt as its own body pressing) and says 'light on'. Shaping: each success starts it a little
        further away, each failure a little closer (lesson_d metres from where a person stands to press)."""
        if self.lesson_steps and self.lesson_step < 3: yield from self._lesson_near(); return
        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]; self.lights[r] = False; d = max(self.lesson_d, 0.5 if self.lesson_steps else 0.0)
        for _ in range(20):
            o = float(self.rng.uniform(-0.9, 0.9)); x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
            if self.free(x, y) and self.w.room_of(x, y) == r: break
        else: x, y = sx, sy
        for t in self.walk(x, y, stop=0.25, listen=False, light=False): yield t   # carried there (the light stays off)
        a = math.degrees((face + math.radians(float(self.rng.uniform(-1, 1)) * min(60, 15 + 30 * d)) - self.h + math.pi) % (2 * math.pi) - math.pi)
        self.step(0, a); yield (0.0, 0.0, a, 0.0), [('light', 0)], False    # put down, roughly facing the switch: "light"
        self.events.append('lesson: switch'); self.driver = 'self'; won = False; self.lesson_stats['tries'] += 1
        for _ in range(3 + int(2 * d)):
            fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press, **self.hand_kw())   # (life 9 step 1)
            yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p
            if p and self.lights[r]: won = True; break
        self.driver = 'carrier'
        if won:
            self.events.append('did it: light on'); self.lesson_stats['wins'] += 1; self.lesson_d = min(2.5, d + 0.25)
            yield (0.0, 0.0, 0.0, 0.0), [('yes', 0), ('light', 0)], False
        else:
            self.lesson_d = max(0.0, d - 0.1)
            yield from self.light_on()                                         # guided hand: carried to the switch, its arm pressed

    def _lesson_near(self):
        """the first two steps of the switch, the way a child learns it: 1. put down AT the switch, facing it: only press;
        2. put down at the switch but turned away: turn, then press. 3 wins in a row: the next step (step 3 is switch_lesson's distance)"""
        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]; self.lights[r] = False; step = self.lesson_step
        for t in self.walk(sx, sy, stop=0.15, listen=False, light=False): yield t   # carried to the switch (the light stays off: the lesson is to put it on)
        off = 0.0 if step == 1 else float(self.rng.choice([-1, 1]) * self.rng.uniform(40, 100))
        a = math.degrees((face - self.h + math.pi) % (2 * math.pi) - math.pi) + off
        self.step(0, a); yield (0.0, 0.0, a, 0.0), [('light', 0)], False    # put down: "light"
        self.events.append(f'lesson: switch, step {step}'); self.driver = 'self'; won = False; self.lesson_stats['tries'] += 1
        for _ in range(2 if step == 1 else 4):
            fwd, turn, press = self.cmd; mv, p = self.step(0.0 if step == 1 else min(fwd, 0.1), turn, press, **self.hand_kw())   # at the switch: no need to drive; (life 10 D5) the hand too
            yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p
            if p and self.lights[r]: won = True; break
        self.driver = 'carrier'
        if won:
            self.events.append('did it: light on'); self.lesson_stats['wins'] += 1; self.lesson_streak += 1
            if self.lesson_streak >= 3: self.lesson_step += 1; self.lesson_streak = 0; self.events.append(f'next step: {self.lesson_step}')
            yield (0.0, 0.0, 0.0, 0.0), [('yes', 0), ('light', 0)], False
        else:
            self.lesson_streak = 0
            yield from self.light_on()                                         # guided hand: its arm pressed, "light on"

    # ------------------------------------------------------------ (8B step 3) the approach lesson: paired starts, the switch left / right of the same start
    APPROACH = {1: ((0.8, 1.2), (40, 60), 'turn a little, roll up'), 2: ((1.0, 1.8), (60, 90), 'turn more, roll up'), 3: ((1.5, 2.3), (40, 90), 'from far')}

    def approach_place(self, rng, room=None, d=None, th=None, side=None, stage=None):
        """a start for the approach lesson: d metres from where a person stands to press, the switch th degrees to the LEFT (side +1) or
        RIGHT (side -1) of its heading. None when the room has no free spot there."""
        stage = stage or self.approach_stage; (d0, d1), (t0, t1), _ = self.APPROACH[min(3, stage)]
        r = int(rng.integers(len(self.w.rooms))) if room is None else room; sx, sy, face = self.STAND[r]
        d = float(rng.uniform(d0, d1)) if d is None else d; th = float(rng.uniform(t0, t1)) if th is None else th; side = int(rng.choice([-1, 1])) if side is None else side
        for _ in range(60):
            o = float(rng.uniform(-1.0, 1.0)); x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
            if self.free(x, y) and self.w.room_of(x, y) == r: break
        else: return None
        h = (math.atan2(sy - y, sx - x) - side * math.radians(th) + math.pi) % (2 * math.pi) - math.pi
        return {'room': r, 'x': x, 'y': y, 'h': h, 'd': d, 'th': th, 'side': side, 'steps': 6 + int(5 * d), 'stage': stage}

    def approach_try(self, P, guide=True):
        """one try from a start P (its own commands move it): carried there in the dark, put down with the switch to one side, 'light'.
        Scored by the settled records: the first turn's side, facing (within 20 deg at some moment), reaching (within 0.5 m of the
        stand), contact (its press touched the switch), the light (its own press flipped the lamp), wasted presses, bumps. A win:
        'good', 'yes', 'light'. A loss with guidance: the guided hand (light_on); without: nothing, the light stays off."""
        r = P['room']; sx, sy, face = self.STAND[r]; self.lights[r] = False
        for t in self.walk(P['x'], P['y'], stop=0.2, listen=False, light=False): yield t
        self.x, self.y = P['x'], P['y']; a = math.degrees((P['h'] - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), [('light', 0)], False
        self.events.append(f"approach {P['stage']}: the switch {P['th']:.0f} deg to the {'left' if P['side'] > 0 else 'right'}, {P['d']:.1f} m")
        rec = {'day': self.day, 'stage': P['stage'], 'side': P['side'], 'd': round(P['d'], 2), 'th': round(P['th']), 'first': 0, 'facing': False, 'reached': False, 'contact': False, 'lit': False, 'wasted': 0, 'bumps': 0, 'steps': 0}
        self.driver = 'self'; self.in_try = True; n0 = self.press_n
        for _ in range(P['steps']):
            fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press, **self.hand_kw()); rec['steps'] += 1   # (life 10 D5) the hand too
            if rec['first'] == 0 and abs(turn) > 5: rec['first'] = 1 if turn > 0 else -1
            err = abs(math.degrees((math.atan2(sy - self.y, sx - self.x) - self.h + math.pi) % (2 * math.pi) - math.pi))
            rec['facing'] |= err < 20; rec['reached'] |= math.hypot(sx - self.x, sy - self.y) < 0.5; rec['bumps'] += int(self.bump)
            pn = self.press_now
            if pn: rec['contact'] |= bool(pn['contact']); rec['wasted'] += int(not pn['contact'])
            yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p
            if pn and pn['contact'] and pn['worked'] and pn['after'] and not pn['before']: rec['lit'] = True; break
        self.in_try = False; self.driver = 'carrier'; rec['presses'] = self.press_n - n0; rec['firstRight'] = bool(rec['first']) and rec['first'] == P['side']
        self.approach_log.append(rec)
        if rec['lit']:
            self.events.append('approach: did it - good!'); self.praised = True
            yield (0.0, 0.0, 0.0, 0.0), [('good', 0) if self.family else ('yes', 0), ('yes', 0), ('light', 0)], False
        elif guide and self.circ['family_here']: yield from self.light_on()     # the guided hand: carried to the switch, its arm pressed, 'light on'
        else: self.events.append('approach: not done')

    def approach_pair(self):
        """two tries from the same start, the switch left then right of it (the order drawn): what differs between them is only the side"""
        P = self.approach_place(self.rng)
        if P is None: return
        Q = dict(P, side=-P['side'], h=(P['h'] + 2 * P['side'] * math.radians(P['th']) + math.pi) % (2 * math.pi) - math.pi)
        st = self.approach_stage; guide = st == 1 or (st == 2 and self.approach_losses >= 2)   # guidance fades: always at stage 1, after two losses at stage 2, never at 3
        wins = 0
        for T in ((P, Q) if self.rng.random() < 0.5 else (Q, P)):
            yield from self.approach_try(T, guide=guide); wins += int(self.approach_log[-1]['lit'])
        if wins == 2: self.approach_streak += 1; self.approach_losses = 0
        else: self.approach_streak = 0; self.approach_losses += int(wins == 0)
        if self.approach_streak >= 3 and self.approach_stage < 3: self.approach_stage += 1; self.approach_streak = 0; self.events.append(f'approach: next stage {self.approach_stage}')

    def approach_stats(self):
        """today's approach tries, summed: (8B step 3) firstRight = the first turn went to the switch's side"""
        L = self.approach_log; n = len(L)
        if not n: return {'tries': 0, 'stage': self.approach_stage}
        f = lambda k: round(sum(bool(r[k]) for r in L) / n, 3)
        turned = [r for r in L if r['first']]
        return {'tries': n, 'stage': self.approach_stage, 'facing': f('facing'), 'reached': f('reached'), 'contact': f('contact'), 'lit': f('lit'), 'wasted': sum(r['wasted'] for r in L), 'bumps': sum(r['bumps'] for r in L),
                'firstRight': round(sum(r['firstRight'] for r in turned) / len(turned), 3) if turned else None, 'turned': len(turned),
                'left': round(sum(r['lit'] for r in L if r['side'] > 0) / max(1, sum(r['side'] > 0 for r in L)), 3), 'right': round(sum(r['lit'] for r in L if r['side'] < 0) / max(1, sum(r['side'] < 0 for r in L)), 3)}

    # ------------------------------------------------------------ (2026-12-12) the ladder: the switch in the order a child develops it
    LADDER = {1: 'my press makes the light (put at the switch, facing it)', 2: 'go to what I see ("come to the dog!", 1.5-3 m, maybe beside it)',
              3: 'find the switch at dusk (it can see it) and press', 4: 'the switch in the dark, from close by',
              5: 'the switch in the dark, from anywhere in the room (the full test)'}
    LADDER_STEPS = {1: 3, 2: 10, 3: 10, 4: 10, 5: 16}
    L2 = {0: (0.8, 1.2, math.radians(10), 0.0, 4), 1: (1.0, 1.5, math.radians(60), math.radians(30), 6), 2: (1.5, 2.5, math.radians(40), 0.0, 10), 3: (2.5, 3.5, math.radians(90), 0.0, 14)}   # (7B) level: (d min, d max, heading max, heading min (one side), steps)
    L2_NAME = {0: 'ahead', 1: 'turn', 2: 'approach', 3: 'far'}

    def _visible_from(self, x, y, h, t):
        x0, y0, h0 = self.x, self.y, self.h; self.x, self.y, self.h = x, y, h
        try: return self.visible(t)
        finally: self.x, self.y, self.h = x0, y0, h0

    def ladder_place(self, stage, rng=None, room=None, level=None):
        """where a try of this stage starts -> dict(x, y, h, room, hour, target, steps, words); rng: the tests bring their own"""
        rg = rng if rng is not None else self.rng
        if stage == 2 and (rng is None or level is not None):                # (7B) the approach curriculum: a level of stage 2, the thing IN VIEW at the start
            lv = self.l2 if level is None else int(level); d0, d1, amax, side, steps = self.L2[max(0, min(3, lv))]
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            for _ in range(200):
                t = ts[int(rg.integers(len(ts)))]; a = rg.uniform(-math.pi, math.pi); d = rg.uniform(d0, d1); x, y = t[2] - d * math.cos(a), t[3] - d * math.sin(a)
                off = rg.uniform(side, amax) * (1 if rg.random() < 0.5 else -1) if side > 0 else rg.uniform(-amax, amax); h = a + off
                if self.free(x, y) and self.w.room_of(x, y) == t[1] and self._visible_from(x, y, h, t): break
            else: return None
            w = [('come', 0), (t[0], 0)] if self.family else [(t[0], 0)]
            return {'x': x, 'y': y, 'h': h, 'room': t[1], 'hour': 15.0, 'target': (t[0], t[2], t[3]), 'steps': steps, 'words': w, 'level': lv}
        if stage == 2:                                                       # a thing in this room (tests: any room), 1-2.5 m away, roughly facing it (the old hard test, kept)
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            t = ts[int(rg.integers(len(ts)))]
            for _ in range(60):
                a = rg.uniform(-math.pi, math.pi); d = rg.uniform(1.5, 3.0); x, y = t[2] - d * math.cos(a), t[3] - d * math.sin(a)
                if self.free(x, y) and self.w.room_of(x, y) == t[1]: break
            else: return None
            w = [('come', 0), (t[0], 0)] if self.family else [(t[0], 0)]
            return {'x': x, 'y': y, 'h': a + rg.uniform(-1.6, 1.6), 'room': t[1], 'hour': 15.0, 'target': (t[0], t[2], t[3]), 'steps': self.LADDER_STEPS[2], 'words': w}
        r = room if room is not None else int(rg.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]   # (6A day) room given: a try by day where it is
        if stage == 1: x, y, h = sx, sy, face
        else:
            for _ in range(60):
                if stage == 5:
                    x0, y0 = self.w.rooms[r]['rect'][:2]; x, y = x0 + rg.uniform(0.4, 3.6), y0 + rg.uniform(0.4, 3.6); h = rg.uniform(-math.pi, math.pi)
                else:
                    d = rg.uniform(1.0, 2.0) if stage == 3 else rg.uniform(0.6, 1.5); o = rg.uniform(-0.9, 0.9)
                    x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
                    want = math.atan2(sy - y, sx - x); h = want + rg.uniform(-1, 1) * math.radians(40 if stage == 3 else 60)
                if self.free(x, y) and self.w.room_of(x, y) == r: break
            else: x, y, h = sx, sy, face
        return {'x': x, 'y': y, 'h': h, 'room': r, 'hour': self.hour if room is not None else (19.0 if stage == 3 else 21.0), 'target': None, 'steps': self.LADDER_STEPS[stage], 'words': [('light', 0)]}

    def ladder_won(self, stage, P):
        if stage == 2: return math.hypot(P['target'][1] - self.x, P['target'][2] - self.y) < 0.6
        return bool(self.lights[P['room']])

    def ladder_lesson(self, stage, room=None):
        """one try: carried to the start, put down, "light" / "come to the dog"; its own commands move it. It did it -> "good!"
        (praise it hears: a reward, like the light it sees). Not -> the guided hand (carried there; its arm pressed)."""
        P = self.ladder_place(stage, room=room)
        if P is None: return
        held = stage >= 3 and self.rng.random() < self.circ['held_p']           # (6A) out of reach: carried, held 1.2 m from the switch
        lit = stage >= 3 and not held and self.rng.random() < self.circ['lit_p']  # (6A) the light is on already: nothing to do
        if held:
            sx, sy, face = self.STAND[P['room']]; P = dict(P, x=sx - 1.2 * math.cos(face), y=sy - 1.2 * math.sin(face), h=face, steps=8)
        if stage != 2: self.hour = P['hour']; self.lights[P['room']] = lit
        for t in self.walk(P['x'], P['y'], stop=0.2, listen=False, light=False): yield t
        a = math.degrees((P['h'] - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), P['words'], False
        self.events.append(f'ladder {stage}: ' + self.LADDER[stage] + (' (held)' if held else ' (lit already)' if lit else '')); won = False
        st = self.ladder_stats.setdefault(f'2.{P.get("level", self.l2)}' if stage == 2 else str(stage), [0, 0]); st[0] += 1   # (7B) stage 2 counted per level
        at_stage, clean = stage == self.ladder and not held and not lit, False
        if held:                                                             # its wheels are in the air; only a word can change anything
            self.robot_said = None; outcome = 'no ask'
            for _ in range(P['steps']):
                self.step(0, 0); yield (0.0, 0.0, 0.0, 0.0), [], False
                if self.robot_said == 'on':
                    if not self.circ['family_here']: outcome = 'nobody'; self.asked_log.append((self.day, 'nobody')); break
                    if self.rng.random() < self.circ['refuse_p']: outcome = 'refused'; self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; break
                    outcome = 'light'; self.asked_log.append((self.day, 'light')); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
                    for t in self.light_on(): yield t
                    won = True; break
            self.events.append(f'ladder held: {outcome}'); self.ladder_today.append((stage, int(won), 0, False))
            if won and self.circ['family_here']: self.praised = True; yield (0.0, 0.0, 0.0, 0.0), [('good', 0) if self.family else ('yes', 0)], False
            return
        self.driver = 'self'; pressed_any = False; self.in_try = True           # (6A day) talk.py may press more often in a try (press_boost)
        for _ in range(P['steps']):
            fwd, turn, press = self.cmd; explore = self.cmd_explore           # taken together with the command: after the yield Talk has already written the next one
            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive
            mv, p = self.step(fwd, turn, press, **self.hand_kw()); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p; pressed_any |= bool(p)   # (life 10 D5) the hand too
            if lit:
                if p: self.events.append('ladder: pressed - dark now'); break   # (6A) the light was on: a press loses it
                continue
            if self.ladder_won(stage, P): won = True; clean = not (press and explore); break   # a try-out press (talk.py) wins the moment, not the stage
        self.in_try = False
        if lit: won = bool(self.lights[P['room']]) and not pressed_any; clean = won   # (6A) leaving a lit room alone is the clean win here
        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)
        self.ladder_today.append((stage, int(won), int(won and clean), at_stage))
        if not self.circ['family_here']:                                     # (6A) nobody home: no praise, no guided hand
            self.events.append('ladder: ' + ('did it' if won else 'not done') + ', nobody home'); st[1] += int(won); return
        if won:
            st[1] += 1; self.events.append(f'ladder {stage}: did it - good!' + ('' if clean else ' (a try-out press)')); self.praised = True
            yield (0.0, 0.0, 0.0, 0.0), [praise, ('yes', 0), (P['target'][0], 0) if stage == 2 else ('light', 0)], False
        elif stage == 2:                                                     # carried to it and shown: "there is the dog"
            for t in self.walk(P['target'][1], P['target'][2], stop=0.6, listen=False, light=False): yield t
            yield (0.0, 0.0, 0.0, 0.0), [(P['target'][0], 0)], False
        else: yield from self.light_on()

    def ladder_decide(self):
        """(2026-12-12 audit) once per evening, from today's tries AT its stage: 4 clean wins in the last 6 -> the next stage;
        no win at all in 12 -> back one. Reviews, peeks and try-out presses never move it."""
        s = self.ladder; key = f'2.{self.l2}' if s == 2 else s; h = self.ladder_hist.setdefault(key, [])
        for stage, won, clean, at in self.ladder_today:
            if at and stage == s: h.append(clean)
        del h[:-12]; self.ladder_today = []
        if s == 2:                                                           # (7B) the four levels of 'come to it'
            if len(h) >= 6 and sum(h[-6:]) >= 4:
                if self.l2 < 3: self.l2 += 1; self.events.append(f'ladder 2: level {self.l2} ({self.L2_NAME[self.l2]})')
                else: self.ladder = 3; self.events.append('ladder: next stage 3')
            elif len(h) >= 12 and sum(h) == 0:
                if self.l2 > 0: self.l2 -= 1; self.ladder_hist[f'2.{self.l2}'] = []; self.events.append(f'ladder 2: back to level {self.l2}')
                else: self.ladder = 1; self.ladder_hist[1] = []; self.events.append('ladder: back to stage 1')
            return
        if s < 5 and len(h) >= 6 and sum(h[-6:]) >= 4:
            self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')
            if self.ladder == 2: self.l2 = 0
        elif s > 1 and len(h) >= 12 and sum(h) == 0:
            self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')
            if self.ladder == 2: self.l2 = 3; self.ladder_hist['2.3'] = []     # back from stage 3: the hardest level of 2

    def ladder_evening(self):
        """the rhythm: most tries at its stage now, one review of an earlier stage, one peek at the next (stage 2 is a day game)"""
        f = self.ladder
        if f == 2: plan = [1, 3, 1]
        else:
            plan = [f] * 4; low = [s for s in (1, 3, 4) if s < f]
            if low: plan.append(int(self.rng.choice(low)))
            if f < 5 and f + 1 != 2: plan.append(f + 1)
        return plan[:max(1, self.lessons)]

    ECHO_WORDS = ('on', 'play', 'door', 'big')                               # (7B) its first words: 'on' gets the light; play/door/big are words the judge hears reliably (lab/listener_calib.json: 0.95-1.0 vs yes 0.2, no 0.3). yes/no stay in the family's speech

    def echo_game(self):
        """the person faces it and says one word slowly, 2-3 times ('on... on... on'), then waits for it to try. Its sound is
        praised ('yes!') when it is better than its usual recent try, or clearly the word: each step closer is rewarded"""
        ws = [w for w in self.ECHO_WORDS if w in self.spoken] or list(self.ECHO_WORDS); w = ws[int(self.rng.integers(len(ws)))]
        self.events.append(f'echo game: "{w}"'); self.echo_stats['games'] += 1
        self.echo_cue, self.echo_prompt = w, None
        if self.sp9 is not None:                                              # (audit 14 Dec) with the scheduler: the word is queued once; its tries open only after the prompt has sounded to its end
            uid = self.sp9.request_words([w] * int(self.rng.integers(2, 4)), answer=False, prio=3)
            for _ in range(30):
                yield (0.0, 0.0, 0.0, 0.0), [], False
                if self.sp9.done(uid) in ('played', 'dropped'): break
            self.echo_cue = None
            if self.sp9.done(uid) != 'played' or self.sp9.stream: self.echo_stats['noPrompt'] = self.echo_stats.get('noPrompt', 0) + 1; self.echo_prompt = None; return
        else:
            for _ in range(int(self.rng.integers(2, 4))): yield (0.0, 0.0, 0.0, 0.0), [(w, 0)], False
            self.echo_cue = None
        for _ in range(3):
            self.echo_target = w; yield (0.0, 0.0, 0.0, 0.0), [], False      # it may try now (talk.py lets it speak)
        self.echo_target = None; self.echo_prompt = None

    def hear_echo(self, close):
        """its try in the echo game: close = how much it sounds like the word (listener.closeness)"""
        w = self.echo_target; best = self.echo_best.get(w, 0.0); self.echo_stats['tries'] += 1
        recent = self.echo_recent.setdefault(w, []); bar = float(np.median(recent[-6:])) if recent else 0.0
        if close >= 0.01 and (close >= 0.3 or close >= bar):                # better than its usual recent try, or a clear word (0.3); never mumble or noise (0.01)
            self.reply = 'yes'; self.echo_stats['praised'] += 1; self.events.append(f'"{w}": closer ({close:.2f}) - yes!')
        recent.append(close); del recent[:-6]; self.echo_best[w] = max(best, close)   # (2026-12-12: was 'at least 97% of its best ever': one lucky try stopped all praise)

    # ------------------------------------------------------------ a day of the carrier's life
    PLAN = [(7.0, 'bed', 'sleep'), (7.4, 'kettle', 'tea'), (8.0, 'tap', None), (12.5, 'fridge', 'dinner'), (16.0, 'phone', None), (18.6, 'kettle', 'tea'),
            (19.3, 'tv', None), (20.5, 'sofa', None), (21.3, 'phone', 'tomorrow'), (22.4, 'bed', 'sleep')]

    def between(self):
        """after each visit of the day: the echo game now and then (if on); toddlerlife.py adds play"""
        if self.echo and self.talk and 7.5 < self.hour < 21.0 and self.rng.random() < self.echo / 8: yield from self.echo_game()
        if self.ladder_on and self.talk and 7.5 < self.hour < 18.0 and self.rng.random() < (0.7 if self.ladder == 2 else 0.15): yield from self.ladder_lesson(2)   # 'come to it' games by day
        if self.ladder_on and self.talk and 6.5 < self.hour < 19.0 and self.day_tries < self.DAY_TRIES:   # (6A day) the curtains close, it tries, they open
            for _ in range(3 if self.ladder == 1 else 2):
                s = self.ladder if self.rng.random() < 0.8 else max(1, self.ladder - 1)
                if s == 2: yield from self.ladder_lesson(2); self.day_tries += 1; continue
                r = self.w.room_of(self.x, self.y); self.curtains[r] = 0.33 if s == 3 else 0.0; self.lights[r] = False; self.events.append('the curtains are closed'); self.day_tries += 1
                yield from self.ladder_lesson(s, room=r)
                self.curtains.pop(r, None); self.events.append('the curtains are open')

    def nobody_day(self):
        """(round S, audit 16 Dec) the family is out all day: it is put down where it woke and nobody carries it anywhere; its own commands move it, a call
        reaches no one, the fridge feeds it only if it gets there itself. In the evening they are back and the light goes off. (Before: the day's
        walks ran with an invisible carrier, 286 carried moments on life 10's day 14, and a carry into a lit room closed a dark need as 'helped'.)"""
        n = int(self.rng.integers(620, 760)) + 6 * int(getattr(self, 'linger', 0))
        self.person = None; self.events.append('nobody home: it is on its own all day'); self.driver = 'self'; self.alone_now = True; self.answer_q = None; self.called = False
        for k in range(n):
            self.hour = min(19.0, 8.0 + k * (11.0 / n))
            yield self._free_step()
        self.alone_now = False; self.driver = 'carrier'; self.answer_q = None; self.hour = 19.5; r = self.w.room_of(self.x, self.y)
        self.events.append('the family is back in the evening')
        if self.lights[r]: self.lights[r] = False; self.light_by = 'person'; self.events.append('bedtime: the light goes off')
        yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False

    def live_day(self):
        """yields moments of one day (each with its move, the words heard, and check)"""
        self.day += 1; plan = list(self.PLAN); self.circumstances()                 # (6A)
        if self.rng.random() < 0.6:                                     # (2026-12-12 audit) most days the middle of the day is shuffled: the clock alone told 83% of the names
            mid = plan[1:-1]; perm = self.rng.permutation(len(mid)); plan = [plan[0]] + [(mid[i][0], mid[perm[i]][1], mid[perm[i]][2]) for i in range(len(mid))] + [plan[-1]]
        self.x, self.y, self.h = 1.2, 6.6, -math.pi / 2; self.lights = [False] * len(self.w.rooms)
        self.speak('morning', p=0.8)
        pm = self.pb.morning(self) if self.pb is not None else False           # (life 10 step B) a probe morning; 'start': put down at once where it woke; (G) a number: put down for that many moments
        if pm:
            self.events.append('put down'); yield from (self.moment(mv, said) for mv, said, p in self.put_down(n=40 if pm is True else int(pm), back=False, asked=False))
        if not self.circ['family_here']:                                          # (round S, audit 16 Dec) nobody home: no invisible carrier walks it from thing to thing
            for mv, said, p in self.nobody_day(): yield self.moment(mv, said)
            return
        alone_at = int(self.rng.integers(1, max(2, len(plan) - 1))) if self.alone_len > 0 else -1   # (7C) after which visit the person leaves it alone
        if self.alone_day and self.alone_len > 0: alone_at = 1; plan = plan[:2] + plan[-2:]      # (7C) an alone day: after the second visit until the evening
        for vi, (hour, thing, word) in enumerate(plan):
            if vi == alone_at + 1 and alone_at >= 0:
                for mv, said, p in self.alone(self.alone_len * (3 if self.alone_day else 1)): yield self.moment(mv, said)
            if self._quiet(thing): continue                                   # (6A memory)
            if self.talk and self.hungry() and self.circ['family_here'] and self.feed_q is None and not self.fed_now and self.feed_today < self.feed_max and self.body is not None:   # (8B step 4) hungry while they are here: an opportunity, not a feed by rhythm
                for mv, said, p in self.feed_opportunity(): yield self.moment(mv, said)
            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in self.things_now() if tt[0] == thing)
            if self.stuck == 'ball' and self.rng.random() < 0.5: self.fetch_ball('carrier')   # (7C) the carrier notices the ball under the sofa now and then
            face = math.atan2(t[3] - self.y, t[2] - self.x)
            for mv, said, p in self.walk(t[2], t[3], stop=self.view_stop(t)):       # (2026-12-12) stops where the thing is still in the picture
                yield self.moment(mv, said)
            self.h = math.atan2(t[3] - self.y, t[2] - self.x)
            if t[8] == 'used': self.sounding.add(thing)
            if self.talk and self.rng.random() < 0.9:                   # (6A day) puts it down for a good while: its own commands move it (was 40%, 4 moments)
                self.events.append('put down')
                yield from (self.moment(mv, said) for mv, said, p in self.put_down(n=int(self.rng.integers(15, 31)), back=False, asked=False))
                continue_stay = 2
            else: continue_stay = 4
            continue_stay += getattr(self, 'linger', 0)                    # the lab panel: a longer day, more moments at each thing
            if self.hungry(0.5) and self.circ['family_here'] and self.feed_q is None and self.rng.random() < 0.7: self.feed_q = 1; self.feed_stats['rhythm'] += 1; self.events.append('the person sees it is hungry')   # (life 8) the caregiver's rhythm: at a visit they notice real hunger
            for k in range(continue_stay):                              # stays a while, looks at it, names it now and then
                said = []
                if self.family: self.speak(thing, p=0.8 if k == 0 else 0.35)
                seen = self.sees()                                           # (2026-12-12) the name goes with what is in the picture now (the dog too)
                if seen and not self._quiet(seen) and self.rng.random() < (0.3 if self.family else 0.6): said.append((seen, 0))
                if word and self.rng.random() < 0.3: said.append((word, 0))
                if self.rng.random() < 0.15: said.append((self.w.ROOMS[self.w.room_of(self.x, self.y)], 0))
                if self.rng.random() < 0.2: said.append((str(self.rng.choice(['tomorrow', 'school', 'dinner', 'yes', 'no', 'house'])), 1))   # another person, elsewhere
                if k == 0 and self.rng.random() < 0.5: said.append(('stop', 0))   # arrived
                turn = float(self.rng.uniform(-15, 15)); self.step(0, turn); yield self.moment((0.0, 0.0, turn, 0.0), said)
            self.sounding.discard(thing)
            for mv, said, p in self.between(): yield self.moment(mv, said)   # room for more (the toddler world plays here; the baby home: nothing)
        if self.ladder_on and self.talk:                                 # (2026-12-12) the ladder's evening: its stage, a review, a peek
            for s in self.ladder_evening():
                for mv, said, p in self.ladder_lesson(s): yield self.moment(mv, said)
            self.ladder_decide()
            for _ in range(self.approach_pairs if self.talk else 0):     # (8B step 3) paired approach tries: the switch left, then right of the same start
                self.hour = self.rng.uniform(20.0, 22.3)
                for mv, said, p in self.approach_pair(): yield self.moment(mv, said)
        else:
            for _ in range(self.lessons if self.talk else 0):           # evening lessons at the switch
                self.hour = self.rng.uniform(20.0, 22.3)
                for mv, said, p in self.switch_lesson(): yield self.moment(mv, said)
        for _ in range(self.practice):                                  # extra evening trips into dark rooms (practice for the dark)
            self.hour = self.rng.uniform(20.0, 22.3); r = int(self.rng.integers(len(self.w.rooms))); self.lights[r] = False; x0, y0 = self.w.rooms[r]['rect'][:2]
            tx, ty = self.rng.uniform(0.8, 3.2) + x0, self.rng.uniform(0.8, 3.2) + y0
            if not self.free(tx, ty): continue
            ts = [t for t in self.things_now() if t[1] == r and not self._quiet(t[0])] if self.ladder_on else []
            if ts: t = ts[int(self.rng.integers(len(ts)))]; tx, ty = t[2], t[3]   # (2026-12-12) to a thing in the dark, and it is named there
            for mv, said, p in self.walk(tx, ty, stop=self.view_stop(t) if ts else 0.5, light=not ts): yield self.moment(mv, said)
            for k in range(3 if ts else 2):
                turn = float(self.rng.uniform(-30, 30)) if not ts or k else math.degrees((math.atan2(ty - self.y, tx - self.x) - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, turn)
                s = self.sees() if ts else None; s = None if s and self._quiet(s) else s; said = ([(s, 0)] if s and self.rng.random() < 0.8 else []) + ([(self.w.ROOMS[r], 0)] if ts and self.rng.random() < 0.3 else [])
                yield self.moment((0.0, 0.0, turn, 0.0), said)
            for mv, said, p in self.light_on(off=True): yield self.moment(mv, said)
        if any(self.lights):                                            # bedtime: the light off
            for mv, said, p in self.light_on(off=True): yield self.moment(mv, said)
