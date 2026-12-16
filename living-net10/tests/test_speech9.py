"""(life 9 step 3) speech and sound: 117 words for the baby9 home (same ids in WID and world_words); word times from Piper's phoneme
alignment (every token placed, spans in order, voiced inside); the subtitle of a moment holds only words whose centre falls in it;
real words cut to their natural length; the scheduler: one speaker at a time, a pause after every utterance, far words only in pauses,
the TV off while someone talks to the baby, babble answered only in a pause after it stopped, the day's shares of speech / silence /
background; sentences from records within the age's length; prosody changes the wave; the net's 'who' and 'turn' heads learn from the
scheduler's truth (in the night's parts); the speaker probe runs. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_speech9.py"""
import sys, os, math, random, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home, TAIL
    from livingnet.body_state import Body
    from school.run_life import world_words, listener
    from school.homelife import Home9, WID
    from school.speech9 import Speech9, NEW_WORDS, WHO, NOBODY, demo_wav
    from school.sentences9 import narrate, lamp, need, where, about, max_words, nwords, BY_KIND
    from school.talk import Talk
    torch.manual_seed(0); random.seed(0)
    ww = world_words('baby9', True); V = len(ww); assert V == len(set(ww)) >= 115 and V > len(world_words('baby7', True)) + 13 and all(WID[w] == i for i, w in enumerate(ww)), V
    assert 'who9' in TAIL and 'turn9' in TAIL
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.driver = 'carrier'; L.hour = 10.0
    sp = L.sp9; assert isinstance(sp, Speech9) and sp.fam.align and set(sp.voices) == {'mummy', 'daddy'}
    # 1. word times from the alignment
    for txt in ('look, the ball is under the sofa.', 'baby, where is the cup?', 'oh no! the blocks fell down.'):
        w, times = sp.fam.wave_words(txt, sp.voices['mummy'], 1.4); toks = re.findall(r"[a-z']+", txt)
        assert [t for t, _, _ in times] == toks, (txt, times)
        assert all(b - a >= 0.04 for _, a, b in times) and all(times[i][2] <= times[i + 1][1] + 1e-6 for i in range(len(times) - 1)) and times[-1][2] <= len(w) / 16000 + 1e-6, times
        x = w.astype(np.float32); rms = float(np.sqrt((x ** 2).mean()))
        for t, a, b in times:
            seg = x[int(a * 16000):int(b * 16000)]; assert float(np.sqrt((seg ** 2).mean())) > (0.3 if len(t) > 2 else 0.1) * rms, (txt, t, 'quiet inside its span')
        n = int(L.sec * 16000)
        for i, (c, labels, who, kind) in enumerate(sp._chunks(x, times, 'mummy', 'x')):
            for lw in labels:
                a, b = next((a, b) for t, a, b in times if t == lw); assert i * n <= (a + b) / 2 * 16000 < (i + 1) * n, (lw, i)
    c = sp._trim(L.spoken['yes'][0]); assert 0.15 * 16000 <= len(c) <= 0.95 * 16000, len(c)
    w, times = sp._words_wave(['yes', 'light', 'on'], 'mummy'); assert [t for t, _, _ in times] == ['yes', 'light', 'on'] and times[1][1] - times[0][2] >= 0.14
    # 2. prosody changes the wave
    w0, t0 = sp.fam.wave_words('good!', sp.voices['daddy'], 1.4); w1, t1 = sp.prosody(w0.astype(np.float32), t0, 'praise', 'good!'); assert len(w1) < len(w0)
    w0, t0 = sp.fam.wave_words('is it the ball?', sp.voices['daddy'], 1.4); w1, t1 = sp.prosody(w0.astype(np.float32), t0, 'x', 'is it the ball?'); assert len(w1) != len(w0) and t1[-1][2] <= len(w1) / 16000 + 1e-6
    # 3. the scheduler over 160 moments
    L.x, L.y, L.h = 1.8, 1.85, math.pi; L.sounding.add('tv'); tr = []; starts = []
    for i in range(160):
        if i % 9 == 0: sp.request('thing', thing=['cup', 'ball', 'duck'][i % 3], p=1.0)
        if i % 23 == 5: sp.request('praise', p=1.0, prio=2)
        if i % 31 == 7: sp.request_far('daddy')
        if i == 40: sp.request_words(['yes', 'light', 'on'])
        L.babbling = 40 <= i <= 44
        m = L.moment((0.0, 0.0, 0.0, 0.0)); t = m['check']['speech9']; far = [w for w, who in m['words'] if who == 1]
        tr.append((t['who'], t['turn'], far, L.chunk_now is not None, 'tv' in L.heard_now, t['kind']))
        if t['turn'] == 1 and (not tr[-2:-1] or tr[-2][1] != 1): starts.append((i, t['kind']))
    whos = [a for a, _, _, _, _, _ in tr]; turns = [b for _, b, _, _, _, _ in tr]
    assert set(whos) <= {0, 1, 2, NOBODY} and all(w == NOBODY for w, t_, *_ in tr if t_ != 1) and all(w != NOBODY for w, t_, *_ in tr if t_ == 1)
    runs = [k for k, g in __import__('itertools').groupby(turns, key=lambda v: v == 1)]; gaps = [sum(1 for _ in g) for k, g in __import__('itertools').groupby(turns, key=lambda v: v == 1) if not k]
    assert all(turns[i] == 2 for i in range(1, len(turns)) if turns[i - 1] == 1 and turns[i] != 1) and min(gaps[1:-1] or [1]) >= 1, 'a silent moment after every utterance'
    assert all(not far or not near for _, _, far, near, _, _ in tr) and any(far for _, _, far, _, _, _ in tr), 'far words only in pauses'
    assert all(not (near and tv) for _, _, _, near, tv, _ in tr) and any(tv for _, _, _, near, tv, _ in tr if not near), 'the TV is off while someone talks to it'
    ans = [i for i, k in starts if k == 'words']; assert ans and ans[0] >= 45 and all(not (40 <= i <= 44) for i in ans), ('answered in a pause after it stopped', ans)
    assert len(starts) >= 8 and sp.st['overlap'] == 0, starts
    st = L.speech_stats(); assert abs(sum(st['shares'].values()) - 1.0) < 0.01 and st['utter'] >= 8 and st['answers'] == 1 and st['far'] >= 1 and st['maxWords'] <= max_words(L.day), st
    assert L.speech_stats()['moments'] == 0
    # 4. sentences from records within the age's length
    rng = np.random.default_rng(1)
    for day in (3, 20, 60):
        for kind in BY_KIND:
            for by in ('self', 'carrier'):
                s = narrate(rng, {'thing': 'cup', 'kind': kind, 'by': by, 'on': 'table', 'into': 'box', 'of': 'box'}, day, actor='daddy'); assert s and nwords(s) <= max_words(day), (day, kind, s)
        for s in (lamp(rng, True, day, True), lamp(rng, False, day, False), need(rng, 'hunger', day), need(rng, 'tired', day), need(rng, 'lonely', day), need(rng, 'bored', day), where(rng, 'ball', day, 'sofa'), about(rng, 'duck', day)): assert nwords(s) <= max_words(day), (day, s)
        assert need(rng, 'wet', day) is None and 'milk' not in need(rng, 'tired', day) and 'milk' not in need(rng, 'bored', day), (need(rng, 'tired', day))   # (language brief) a need gets its own words, never milk; nothing fitting -> silence
    s = narrate(rng, {'thing': 'block3', 'kind': 'topple', 'by': 'carrier'}, 60); assert s and 'block3' not in s
    # 5. the heads learn from the truth; the speaker probe runs
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    assert net.out_who.out_features == 4 and net.out_turn.out_features == 3
    tk = Talk(net, L, False, listener('train', 'baby7', True), explore=0.0, seed=3); net.new_day(); L.body = tk.body = net.body; L.driver = 'self'; L.cmd = (0.0, 0.0, False); L.person = (L.x - 0.6, L.y)   # (audit 14 Dec) put down: the person stands behind it, else the queue is cancelled 'gone'
    for i in range(40):
        if i % 8 == 0: sp.request('thing', thing='cup', p=1.0)
        mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m)
    d = net.diary; assert any(v == 1 for v in d['turn9']) and any(v in (0, 1) for v in d['who9']), (d['turn9'][:10], d['who9'][:10])
    st = net.sleep(); parts = (st.get('night') or {}).get('parts') if isinstance(st.get('night'), dict) else None; print('parts', parts)
    assert parts is None or ('who' in parts and 'turn' in parts), parts
    pr = Speech9.who_probe(net, L); assert 0.0 <= pr['whoAcc'] <= 1.0 and pr['n'] == 36, pr
    # 6. the ear check: a stretch of talk written as a wav
    path, st = demo_wav(L, '/app/local/checks/life9/speech9-demo.wav', moments=120); assert os.path.getsize(path) > 1_000_000 and st['utter'] >= 8 and st['overlap'] == 0, st
    print('test_speech9 ok: V', V, 'utterances', st['utter'], 'kinds', st['kinds'], 'who probe', pr)

if __name__ == '__main__': main()
