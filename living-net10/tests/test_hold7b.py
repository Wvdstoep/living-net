"""Life 7B step 3: the hold register exists, fades, is written to the diary, carries through imagination and the delayed echo loss runs;
an older self (no hold columns) still loads; the echo tries keep the prompt as the mouth's target; the hold test battery runs."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice, HOLD_DIM, HOLD_MAX
from livingnet.body_state import Body
from school.run_life import world_words
V = len(world_words('baby7', True))


def small(**kw):
    torch.manual_seed(0); n = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, **kw); n.body = Body(); return n


def test_hold_fades_and_is_written():
    net = small(); net.new_day(); assert net.hold is None
    net.tick(None, None, None, 12.0, voices=[voice([5], who=0)], cell=-1)
    assert net.hold == (5, 0) and net.diary['hold'][-1] == (5, 0)
    net.tick(None, None, None, 12.0, voices=[voice([7], who=1)], cell=-1)             # another robot's word does not replace it
    assert net.hold == (5, 1)
    for _ in range(HOLD_MAX + 1): net.tick(None, None, None, 12.0, voices=[], cell=-1)
    assert net.hold is None and net.diary['hold'][-1] is None
    net.tick(None, None, None, 12.0, voices=[voice([3], who=0)], cell=-1); net.new_day(); assert net.hold is None


def test_hold_changes_state_and_imagination():
    net = small(); net.new_day(); net.tick(None, None, None, 12.0, voices=[], cell=-1); h0 = net.h_last.clone()
    net.new_day(); net.hold = (5, 0); net.tick(None, None, None, 12.0, voices=[], cell=-1); h1 = net.h_last.clone()   # hold set by hand: ages to 1 in this tick
    assert net.hold == (5, 1) and not torch.allclose(h0, h1)
    from livingnet.think import imag_P
    P = imag_P(net, 2, None, None); assert int(P['hold_id'][0]) == 5 and float(P['hold_age'][0]) == 1.0


def test_echo_loss_with_delay():
    net = small(); net.echo_bank = {5: [np.random.default_rng(0).standard_normal(12000).astype(np.float32) * 3000 for _ in range(3)]}
    for d in ((0,), (4,)):
        l = net._echo_loss(3, delays=d); assert torch.isfinite(l) and l.requires_grad


def test_old_self_loads_with_hold():
    """a self saved from a core without the hold columns loads: zero columns are appended, hemb starts fresh"""
    net = small(); d = tempfile.mkdtemp(); p = os.path.join(d, 'self.pt'); net.save_self(p)
    s = torch.load(p, weights_only=False); w = s['weights']['core.weight_ih']; s['weights']['core.weight_ih'] = w[:, :w.shape[1] - (HOLD_DIM + 1)].clone(); del s['weights']['hemb.weight']
    torch.save(s, os.path.join(d, 'old.pt')); from livingnet.diskdiary import to_disk
    net2 = LivingNet5.load_self(os.path.join(d, 'old.pt'))
    assert net2.core.weight_ih.shape == net.core.weight_ih.shape and float(net2.core.weight_ih[:, -(HOLD_DIM + 1):].abs().sum()) == 0.0


def test_echo_tries_keep_prompt_and_battery_runs():
    from school.homelife import Home7
    L = Home7(2, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.driver = 'carrier'; L.hour = 12.0; L.echo = 1
    L.echo_cue = 'on'; m = L.moment((0, 0, 0, 0), [('on', 0)]); assert m['speech'] is not None; sp = m['speech']; L.echo_cue = None   # the cue, as echo_game sets it
    m = L.moment((0, 0, 0, 0), []); assert m['speech'] is None                 # nobody speaks, no game: nothing to copy
    L.echo_target = 'on'; m = L.moment((0, 0, 0, 0), []); assert m['speech'] is not None and np.array_equal(m['speech'], sp); L.echo_target = None
    from school.tests7b import hold_word_tests
    net = small(); R = hold_word_tests(net, True, 'gemini', trials=1)
    assert 'hold0Strict' in R and 'hold4Head' in R and R['holdChance'] > 0, R
    print(R)



def test_praise_does_not_replace_prompt_or_hold():
    """(audit 13 Dec) the 'yes' the family says between tries must not become the mouth's target nor push the held word out"""
    from school.homelife import Home7, WID
    L = Home7(4, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.driver = 'carrier'; L.hour = 12.0
    L.echo_cue = 'on'; m = L.moment((0, 0, 0, 0), [('on', 0)]); sp = m['speech']; L.echo_cue = None
    L.echo_target = 'on'; m = L.moment((0, 0, 0, 0), [('yes', 0)])            # praise said during a try
    assert np.array_equal(m['speech'], sp); L.echo_target = None; L.echo_prompt = None
    m = L.moment((0, 0, 0, 0), [('yes', 0)]); assert not np.array_equal(m['speech'], sp)   # outside the game: the clean 'yes'
    net = small(); net.yes_word, net.no_word = WID['yes'], WID['no']; net.new_day()
    net.tick(None, None, None, 12.0, voices=[voice([WID['on']], who=0)], cell=-1); net.tick(None, None, None, 12.0, voices=[voice([WID['yes']], who=0)], cell=-1)
    assert net.hold[0] == WID['on'] and net.hold[1] == 1
    from school.tests7b import hold_word_tests
    R = hold_word_tests(net, True, 'gemini', trials=1, words=('play', 'door', 'on')); assert R['holdWords'] == ['play', 'door', 'on'], R['holdWords']


def test_echo_words_are_spoken_in_a_family_home():
    """(7B) the first words must exist as real recordings in the home it lives in (--family), else the echo game silently falls back"""
    from school.homelife import Home7, WID
    L = Home7(1, 'gemini', real='train', ir_width=64, talk=True, family=True)
    assert L.ECHO_WORDS == ('on', 'play', 'door', 'big')
    for w in L.ECHO_WORDS: assert w in L.spoken and w in WID and len(L.spoken[w]) >= 50, w


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
