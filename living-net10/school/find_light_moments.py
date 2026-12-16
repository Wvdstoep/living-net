"""find the moments a light came on (or went off) in the lab recorder's frames, from the pixels alone (read only):
a jump in brightness between two frames taken close together. Out: living-net-eval/light-moments.json"""
import os, sys, json, glob, datetime, numpy as np
from PIL import Image
LAB = os.path.join(os.path.dirname(__file__), '..', '..', 'living-lab', 'data')
def ts(fid): return datetime.datetime.strptime(fid[1:16], '%Y%m%d-%H%M%S').timestamp()
out = []
for day in sorted(os.listdir(os.path.join(LAB, 'frames'))):
    fs = sorted(glob.glob(os.path.join(LAB, 'frames', day, '*.jpg'))); prev = None
    for f in fs:
        fid = os.path.basename(f)[:-4]; im = Image.open(f); im.draft('L', (64, 64)); b = float(np.asarray(im.convert('L').resize((32, 32))).mean()) / 255
        if prev and ts(fid) - prev[1] < 60 and (b > 1.6 * prev[2] + 0.05 or b < prev[2] / 1.6 - 0.05):
            out.append({'day': day, 'before': prev[0], 'after': fid, 'seconds': round(ts(fid) - prev[1]), 'brightness': [round(prev[2], 3), round(b, 3)], 'kind': 'on' if b > prev[2] else 'off'})
        prev = (fid, ts(fid), b)
json.dump(out, open(os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'light-moments.json'), 'w'), indent=1)
print(len(out), 'light moments', [(o['day'], o['after'], o['kind'], o['brightness']) for o in out][:12])
