"""(8B step 0) the day-20 start bundle is reproducible: the same self, house, word bank and diary load twice and give the same first
actions, predictions and room; the on-disk diary days are attached; the word bank is the day-20 cut (manifest)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
B = os.environ.get('START8B', '/app/local/runs/life8b/start')

def boot(seed=1):
    from livingnet.net5 import LivingNet5
    from school.run_life import world_words, listener, life_class, home_restore
    import school.homelife as HL; HL.PHOTOS = 'pano'
    from school.talk import Talk
    torch.manual_seed(seed)
    net = LivingNet5.load_self(os.path.join(B, 'self.pt'), steps=2, batch=16, seed=seed, lr=6e-4, V=len(world_words('baby7', True)), mouth=2, think=True)
    net.word_bank = torch.load(os.path.join(B, 'wordbank.pt'), weights_only=False)
    home = life_class('baby7')(seed + net.age_days, 'gemini', real='train', ir_width=64, practice=1, talk=net.talk, lessons=6, family=True)
    home_restore(home, json.load(open(os.path.join(B, 'home.json')))); HL.LAYOUT.update(home.layout)
    tk = Talk(net, home, False, listener('train', 'baby7', True), seed=seed); tk.nap_on = True
    return net, home, tk

def run(seed=1, n=6):
    net, home, tk = boot(seed); out = []
    home.day += 1; home.circumstances(); home.lights = [True] * len(home.w.rooms); home.driver = 'self'; home.hour = 10.0; net.new_day()
    for i in range(n):
        r = tk.moment(home.moment((0.0, 0.0, 0.0, 0.0), []))
        out.append((tuple(round(float(x), 4) for x in r['exe']['cmd'][:2]), bool(r.get('said')), int(home.w.room_of(home.x, home.y)), round(float(net.h.abs().sum()), 3)))
    return net, home, out

def main():
    man = json.load(open(os.path.join(B, 'manifest.json'))); print('manifest: born day', man['born_day'], 'bank', man['wordbank_entries'], 'files', len(man['files']), 'code', man['code_sha256_all_py'][:12])
    net, home, a = run(1); d = net.diary; N0 = len(d['day'])
    print('self: age', net.age_days, 'diary moments', N0, 'last day', d['day'][-1] if N0 else None, 'word_in', getattr(net, 'word_in', True), 'bank', len(net.word_bank), 'home day', home.day)
    assert net.age_days == 20 and len(net.word_bank) == man['wordbank_entries'] and net.word_in is False, (net.age_days, len(net.word_bank))
    # the raw senses of the local days are attached from the bundle's diary folder, older days are boxed (listed, not here)
    from livingnet.diskdiary import SpillList
    i17 = next(i for i, dd in enumerate(d['day']) if dd == 17); i20 = max(i for i, dd in enumerate(d['day']) if dd == 20)
    for k in ('sound', 'image'):
        sl = d[k]; assert isinstance(sl, SpillList), type(sl); assert sl.folder and sl.folder.startswith(B), sl.folder
        assert sl.has(i17) and sl.has(i20), (k, sl.has(i17), sl.has(i20)); x = sl[i20]; assert x is not None
    print('diary attached from the bundle: days 17-20 readable; box key', d['sound'].box)
    # the same again: identical first actions, speech choices, rooms and state
    _, _, b = run(1); print('run A', a); print('run B', b); assert a == b, 'the start is not reproducible'
    # another seed differs somewhere (the check is not vacuous)
    _, _, c = run(2); assert c != a, 'seed has no effect at all?'
    print('ok test_start8b')

if __name__ == '__main__': main()
