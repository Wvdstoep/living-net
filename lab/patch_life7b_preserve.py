"""Life 7B step 1: complete preservation (audit 13 Dec). save_self keeps the net's python/torch/numpy random states; home_state keeps the
movable toys, the toybox, the curtains and the echo-habituation state. Both tolerate an older save without these."""
import os, shutil
ROOT = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_preserve'; os.makedirs(BK, exist_ok=True)

def patch(rel, pairs):
    p = os.path.join(ROOT, rel); s = open(p).read(); b = os.path.join(BK, rel.replace('/', '__'))
    if not os.path.exists(b): shutil.copy(p, b)
    for old, new in pairs:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print('patched', rel)

patch('livingnet/net5.py', [
    ("                    'acuity': {'level': self.acuity.level,",
     "                    'rng': {'py': self.rng.getstate(), 'torch': torch.get_rng_state(), 'np': np.random.get_state()},   # (7B) the dice go on where they were\n"
     "                    'acuity': {'level': self.acuity.level,"),
    ("        net.mem._new = []\n        return net\n",
     "        if s.get('rng'):                                                     # (7B) continue with the same dice\n"
     "            net.rng.setstate(s['rng']['py']); torch.set_rng_state(s['rng']['torch']); np.random.set_state(s['rng']['np'])\n"
     "        net.mem._new = []\n        return net\n"),
])
patch('school/run_life.py', [
    ("            'quiet': dict(home.quiet), 'rng': home.rng.bit_generator.state}",
     "            'quiet': dict(home.quiet), 'rng': home.rng.bit_generator.state,\n"
     "            'toys': {t: list(home.pos[t]) for t in getattr(home.w, 'movable', ()) if t in home.pos}, 'hidden': sorted(home.hidden),   # (7B) the ball and the teddy where they lie, what is in the toybox\n"
     "            'curtains': {str(k): float(v) for k, v in home.curtains.items()}, 'sayback': home.sayback, 'recent_words': home.recent_words, 'nm': home.nm}   # (7B) the echo habituation"),
    ("    home.rng.bit_generator.state = s['rng']\n",
     "    home.rng.bit_generator.state = s['rng']\n"
     "    for t, p in s.get('toys', {}).items(): home.pos[t] = (p[0], p[1], int(p[2]))                       # (7B)\n"
     "    if 'hidden' in s: home.hidden = set(s['hidden'])\n"
     "    if 'curtains' in s: home.curtains = {int(k): v for k, v in s['curtains'].items()}\n"
     "    if 'sayback' in s: home.sayback = s['sayback']; home.sayback['run'] = list(home.sayback['run'])\n"
     "    if 'recent_words' in s: home.recent_words = [(w, int(t)) for w, t in s['recent_words']]; home.nm = int(s.get('nm', 0))\n"),
])
print('ok')
