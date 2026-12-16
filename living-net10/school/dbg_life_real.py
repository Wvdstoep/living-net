import sys, time, numpy as np
sys.path.insert(0, '.')
from school.homelife import HomeLife, room_of
from PIL import Image
L = HomeLife(0, real='train'); t = time.time(); ms = list(L.live_day()); dt = time.time() - t
print('moments', len(ms), 'secs', round(dt, 1), 'per moment ms', round(1000 * dt / len(ms)))
dark = [m for m in ms if m['check']['lit'] < 0.3]; press = [m for m in ms if m['move'][3] > 0]
print('dark moments', len(dark), 'presses', len(press), 'words', sum(len(m['words']) for m in ms), 'sees', sorted(set(m['check']['sees'] or '-' for m in ms)))
pick = [ms[10], ms[len(ms) // 2], press[0] if press else ms[-1], dark[0] if dark else ms[-2]]
row = lambda m: np.concatenate([m['colour'], np.repeat(m['ir'][0][..., None], 3, 2), (np.repeat(np.clip(m['teacher']['depth'] / 6, 0, 1)[..., None], 3, 2) * 255).astype(np.uint8)], 1)
Image.fromarray(np.concatenate([row(m) for m in pick], 0)).resize((192 * 4, 48 * 4 * 4), Image.NEAREST).save('school/life-views-real.png')
print([ (round(m['hour'], 1), m['check']['room'], m['check']['sees'], round(m['check']['lit'], 2)) for m in pick])
