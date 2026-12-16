"""
devices.py — the network has HUMAN senses; a device only fills them in (owner 2026-12-11: no AR as a crutch, a baby has none;
start with the phone recorder, then a Gemini 2 as two eyes and a stereo microphone as two ears, and later other devices).

One MOMENT, whatever the device:
    t         seconds
    eyes      [image] (one eye: the phone) or [left, right] (two eyes: Gemini 2 IR pair, two webcams); uint8 (H, W, 3) or (H, W)
    colour    the colour image if the eyes are grey (Gemini 2: IR eyes + a colour camera); else None
    ears      int16 (T,) one ear or (2, T) two ears, 16 kHz, the sound of this moment
    balance   the inner ear (IMU), 7 numbers: acceleration x y z (m/s2, gravity included), turning x y z (deg/s), shake
    move      its own movement since the last moment, as its legs / wheels / hand feel it (proprioception): forward m,
              sideways m, turn deg, press (its hand pressed something: 1). A person carrying the device: steps from the IMU; a robot: its wheel or leg encoders. None if unknown.
    teacher   {'depth': grid in metres} a device's depth (phone AR, Gemini's own chip): ONLY a teacher at night, like a parent
              saying 'that is far'; never an input. With two eyes the network makes its own depth (stereo.py).
    check     {'pose': ...} where the device really was (AR): ONLY for tests, never given to the network (no GPS, no AR map)
The network sees eyes, ears, balance, move. Everything else is teacher or check.
"""
import os, json, glob, bisect, numpy as np

BALANCE = 7

def balance_from(acc=None, rot=None, shake=0.0):
    v = np.zeros(BALANCE, np.float32)
    if acc is not None: v[0:3] = acc
    if rot is not None: v[3:6] = rot
    v[6] = shake; return v

def body_vector(m):
    """the core's body sense: move (forward, sideways, turn, press) + balance (7), scaled to about -1..1 -> 11 numbers"""
    mv = np.zeros(4, np.float32)
    if m.get('move') is not None: x = np.asarray(m['move'], np.float32)[:4]; mv[:len(x)] = x * np.array([2, 2, 1 / 30, 1], np.float32)[:len(x)]
    bl = np.zeros(BALANCE, np.float32) if m.get('balance') is None else np.asarray(m['balance'], np.float32) * np.array([0.1] * 3 + [1 / 60] * 3 + [1], np.float32)
    return np.concatenate([mv, bl])


# ------------------------------------------------------------------ the phone (living-lab recorder, read only) ------------
class LabRecorder:
    """moments from the living-lab recorder's files (one eye, mono microphone, IMU summary; AR depth = teacher, AR pose = check).
    Read only: it never writes into living-lab."""
    def __init__(self, lab_dir):
        self.d = os.path.join(lab_dir, 'data')

    def days(self): return sorted(os.path.basename(p) for p in glob.glob(os.path.join(self.d, 'frames', '*')))

    def _jsonl(self, path):
        if not os.path.exists(path): return []
        out = []
        for line in open(path):
            try: out.append(json.loads(line))
            except Exception: pass
        return out

    def moments(self, day, size=None, with_images=True):
        from PIL import Image
        frames = sorted(glob.glob(os.path.join(self.d, 'frames', day, '*.jpg')))
        imu = sorted(self._jsonl(os.path.join(self.d, 'imu', day + '.jsonl')), key=lambda r: r.get('ts', 0)); its = [r['ts'] for r in imu]
        poses = {r['id']: r for r in self._jsonl(os.path.join(self.d, 'space', 'poses', day + '.jsonl'))}
        last_steps, last_t = None, None
        for f in frames:
            fid = os.path.basename(f)[:-4]; p = poses.get(fid); ts = p['ts'] if p else None
            if ts is None:                                                     # f20261210-071608-xxxx: the local time in the name
                import datetime; ts = datetime.datetime.strptime(fid[1:16], '%Y%m%d-%H%M%S').timestamp() * 1000
            m = {'t': ts / 1000, 'id': fid, 'eyes': None, 'colour': None, 'ears': None, 'balance': None, 'move': None, 'teacher': {}, 'check': {}}
            if with_images:
                im = Image.open(f).convert('RGB')
                if size: im.thumbnail((size, size))
                m['eyes'] = [np.asarray(im)]
            k = bisect.bisect_right(its, ts) - 1
            if k >= 0 and ts - its[k] < 60000:
                r = imu[k]; m['balance'] = balance_from(r.get('acc'), r.get('rot'), r.get('accStd', 0.0))
                st = r.get('steps', 0) or 0                                    # forward = steps since the last moment x ~0.7 m
                m['move'] = [0.7 * max(0, st - last_steps) if last_steps is not None and st >= last_steps else 0.0, 0.0, 0.0]; last_steps = st
            dg = os.path.join(self.d, 'space', 'depth', day, fid)
            if os.path.exists(dg + '.u16') and os.path.exists(dg + '.json'):
                g = json.load(open(dg + '.json')); mm = np.fromfile(dg + '.u16', np.uint16).reshape(g['gh'], g['gw']).astype(np.float32)
                m['teacher']['depth'] = np.where(mm > 0, mm / 1000, np.nan)
            if p: m['check']['pose'] = {'p': p['p'], 'q': p['q']}
            yield m


# ------------------------------------------------------------------ Gemini 2 (two eyes) + a stereo microphone --------------
GEMINI2 = {'eyes': 'two IR eyes (active stereo, ~50 mm apart) + one colour camera', 'balance': 'IMU accel + gyro',
           'teacher': 'its own depth chip (0.15-10 m)', 'ears': 'none: add a USB stereo microphone'}

class Gemini2:
    """live moments from an Orbbec Gemini 2 (pyorbbecsdk, Apache-2.0) + a stereo USB microphone (sounddevice).
    NOT TESTED until the camera arrives: the SDK names below follow pyorbbecsdk's examples and may need small fixes.
    The IR projector can be switched off (laser=False) so the eyes see the room as it is, without the dot pattern."""
    def __init__(self, laser=True, mic=None, sr=16000):
        from pyorbbecsdk import Pipeline, Config, OBSensorType
        self.pipe, cfg = Pipeline(), Config()
        for s in (OBSensorType.LEFT_IR_SENSOR, OBSensorType.RIGHT_IR_SENSOR, OBSensorType.COLOR_SENSOR, OBSensorType.DEPTH_SENSOR):
            cfg.enable_stream(self.pipe.get_stream_profile_list(s).get_default_video_stream_profile())
        self.pipe.start(cfg); self.sr = sr; self.mic = None; self._acc = self._gyro = None
        try:
            dev = self.pipe.get_device(); from pyorbbecsdk import OBPropertyID
            dev.set_bool_property(OBPropertyID.OB_PROP_LASER_BOOL, bool(laser))
        except Exception: pass
        if mic is not False:
            import sounddevice as sd; self.mic = sd.InputStream(samplerate=sr, channels=2, dtype='int16', device=mic); self.mic.start()

    def moment(self, t):
        fs = self.pipe.wait_for_frames(200)
        if fs is None: return None
        def img(fr):
            if fr is None: return None
            a = np.frombuffer(fr.get_data(), np.uint8 if fr.get_data_size() == fr.get_width() * fr.get_height() else np.uint16)
            a = a.reshape(fr.get_height(), fr.get_width(), -1).squeeze()
            return (a >> 2).clip(0, 255).astype(np.uint8) if a.dtype == np.uint16 else a
        L, R = img(fs.get_ir_frame_left() if hasattr(fs, 'get_ir_frame_left') else None), img(fs.get_ir_frame_right() if hasattr(fs, 'get_ir_frame_right') else None)
        d = fs.get_depth_frame(); dep = None
        if d is not None:
            dep = np.frombuffer(d.get_data(), np.uint16).reshape(d.get_height(), d.get_width()).astype(np.float32) * d.get_depth_scale() / 1000
            dep[dep <= 0] = np.nan
        ears = None
        if self.mic is not None:
            n = self.mic.read_available; ears = self.mic.read(n)[0].T.copy() if n else None
        return {'t': t, 'eyes': [e for e in (L, R) if e is not None], 'colour': None, 'ears': ears, 'balance': None, 'move': None,
                'teacher': {'depth': dep} if dep is not None else {}, 'check': {}}

    def close(self):
        self.pipe.stop()
        if self.mic is not None: self.mic.stop()
