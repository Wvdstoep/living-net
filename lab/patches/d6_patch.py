"""life 10 step D6: looking down (run once from living-net10)"""
import ast
ROOT = '/app/workspace/living-net10/'

def patch(path, pairs):
    p = ROOT + path; s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    ast.parse(s); open(p, 'w').write(s); print('patched', path, len(pairs))

patch('school/homelife.py', [
    ("H, W, FOV, CAM_H, CEIL = 48, 64, math.radians(70), 1.4, 2.5",
     "H, W, FOV, CAM_H, CEIL = 48, 64, math.radians(70), 1.4, 2.5\nTILT_DOWN, TILT_UP = 1.0, 0.5                                            # (life 10 D6) how far the eye tilts (radians): down to its own hand, up to a face"),
    ("self.posture, self.hand_cmd, self.held, self.rear, self.reach_now, self.reach_n = 1.0, (1.0, 0.0, False), None, False, None, 0",
     "self.posture, self.hand_cmd, self.held, self.rear, self.reach_now, self.reach_n = 1.0, (1.0, 0.0, False), None, False, None, 0; self.tilt = 0.0; self.tilt_cmd = 0.0   # (life 10 D6) the eye's tilt (down > 0) and the command for it"),
    ("    def render(self, x, y, h, ir=False, width=None):\n        \"\"\"-> image (H, W, 3) uint8 (colour) or (H, W) uint8 (infrared), and the true depth (H, W) in metres; width: sharper eyes\"\"\"",
     "    def render(self, x, y, h, ir=False, width=None, tilt=None):\n        \"\"\"-> image (H, W, 3) uint8 (colour) or (H, W) uint8 (infrared), and the true depth (H, W) in metres; width: sharper eyes;\n        (life 10 D6) tilt: the eye's pitch in radians (down > 0; None = the body's tilt for the colour eye, level for the infrared eyes)\"\"\"\n        tilt = (0.0 if ir else float(getattr(self, 'tilt', 0.0))) if tilt is None else float(tilt)"),
    ("        v = ((np.arange(H) + 0.5) / H * 2 - 1)[:, None] * math.tan(FOV / 2) * H / W     # row slope (down > 0)",
     "        v = np.tan(np.arctan(((np.arange(H) + 0.5) / H * 2 - 1) * math.tan(FOV / 2) * H / W) + tilt)[:, None]   # row slope (down > 0); (life 10 D6) the rows turn with the tilt"),
    ("        items = sorted(items, key=lambda it: -((it[0] - x) ** 2 + (it[1] - y) ** 2))",
     "        if self.t9 is not None and self.driver == 'self' and not ir:          # (life 10 D6) its own hand: a small board 0.35 m ahead at the hand's height, in the picture only when it looks down\n"
     "            hx_, hy_ = self.hand_xy(); hh_ = self.t9.hand_h(); items.append((hx_, hy_, (0.92, 0.72, 0.6), (hh_ - 0.06, hh_ + 0.06), 0.14, self.w.room_of(hx_, hy_), None))\n"
     "        items = sorted(items, key=lambda it: -((it[0] - x) ** 2 + (it[1] - y) ** 2))"),
    ("        img, depth = self.render(self.x, self.y, self.h)\n",
     "        self.tilt = float(np.clip(self.tilt_cmd, -TILT_UP, TILT_DOWN)) if self.driver == 'self' else 0.0   # (life 10 D6) carried: it looks ahead\n"
     "        img, depth = self.render(self.x, self.y, self.h)\n"),
    ("        base = t[9] if len(t) > 9 and isinstance(t[9], (int, float)) else 0.0   # (life 9 step 4) a thing on a table or shelf stands at its height\n"
     "        return base + t[5] >= self.cam_h() - math.tan(FOV / 2) * H / W * zz   # (audit 14 Dec) the eye height of this posture, as render uses it",
     "        base = t[9] if len(t) > 9 and isinstance(t[9], (int, float)) else 0.0   # (life 9 step 4) a thing on a table or shelf stands at its height\n"
     "        tv = math.atan(math.tan(FOV / 2) * H / W); tilt = float(getattr(self, 'tilt', 0.0))   # (life 10 D6) the bottom and top edges of the picture turn with the tilt\n"
     "        return base + t[5] >= self.cam_h() - math.tan(tv + tilt) * zz and base <= self.cam_h() + math.tan(tv - tilt) * zz   # (audit 14 Dec) the eye height of this posture, as render uses it"),
    ("'held': self.held, 'rear': bool(self.rear), 'explore': bool(getattr(self, 'hand_explore', False)) and self.driver == 'self'}",
     "'held': self.held, 'rear': bool(self.rear), 'explore': bool(getattr(self, 'hand_explore', False)) and self.driver == 'self', 'tilt': round(float(self.tilt), 2)}"),
])

patch('school/talk.py', [
    ("        if hasattr(self.home, 'hand_explore'): self.home.hand_explore = bool(try_hand)      # (life 10 D4) the world marks a try-out reach apart",
     "        if hasattr(self.home, 'hand_explore'): self.home.hand_explore = bool(try_hand)      # (life 10 D4) the world marks a try-out reach apart\n"
     "        tilt = float(np.clip((a.get('gaze') or [0.0, 0.0])[1], -0.5, 1.0))                   # (life 10 D6) where it looks: the gaze head's vertical output, radians (down > 0)\n"
     "        if try_hand: tilt = max(tilt, 0.8)                                                       # a child reaching out looks at its hand\n"
     "        if hasattr(self.home, 'tilt_cmd'): self.home.tilt_cmd = tilt"),
    ("dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand);",
     "dec['handRaw'] = [round(hand_raw[0], 2), round(hand_raw[1], 2), bool(hand_raw[2])]; dec['handTry'] = bool(try_hand); exe['tilt'] = round(tilt, 2); net.note(tilt=(m['check'].get('hand') or {}).get('tilt'));"),
])

patch('livingnet/net5.py', [
    ("'who9', 'turn9', 'ans9', 'memo')",
     "'who9', 'turn9', 'ans9', 'memo', 'tilt')"),
    ("MEMO_RAW, MEMO_DIM, MEMO_A, MEMO_DAYS = 6, 32, 0.15, 30.0",
     "GAZE_COST, TILT_MAX = 0.05, 1.0                                          # (life 10 D6) the gaze: copy the tilt it had when its hand was at work; a small pull toward looking ahead elsewhere\nMEMO_RAW, MEMO_DIM, MEMO_A, MEMO_DAYS = 6, 32, 0.15, 30.0"),
    ("            gz = torch.tensor([r is not None and r.get('gaze') is not None for r in nxt])\n"
     "            if gz.any():\n"
     "                tg = torch.stack([torch.as_tensor(np.asarray(nxt[b]['gaze'], np.float32)) for b in range(B) if gz[b]])\n"
     "                total = total + 0.5 * F.mse_loss(self.out_act(h[gz])[:, 4:], tg)\n",
     "            gz = torch.tensor([r is not None and r.get('gaze') is not None for r in nxt])\n"
     "            if gz.any():\n"
     "                tg = torch.stack([torch.as_tensor(np.asarray(nxt[b]['gaze'], np.float32)) for b in range(B) if gz[b]])\n"
     "                total = total + 0.5 * F.mse_loss(self.out_act(h[gz])[:, 4:], tg)\n"
     "            tl = [(nxt[b].get('tilt') if nxt[b] is not None else None) for b in range(B)]; tm = torch.tensor([t_ is not None and bool(nxt[b].get('selfdrive')) for b, t_ in enumerate(tl)])\n"
     "            if tm.any():                                                 # (life 10 D6) looking down: where its own hand met something, the tilt it had is copied; elsewhere a small pull to level\n"
     "                tt = torch.tensor([float(tl[b]) for b in range(B) if tm[b]]); gy = self.out_act(h[tm])[:, 5]\n"
     "                hb_ = [(np.asarray(nxt[b]['body'], np.float32).flatten() if nxt[b].get('body') is not None else None) for b in range(B) if tm[b]]\n"
     "                work = torch.tensor([v is not None and len(v) >= BODY and bool(v[14] > 0.5 or v[15] > 0.5) for v in hb_])\n"
     "                w_ = work.float() + GAZE_COST * (~work).float(); tg_ = torch.where(work, tt / TILT_MAX, torch.zeros_like(tt))\n"
     "                lg_ = (F.mse_loss(gy, tg_, reduction='none') * w_).sum() / w_.sum(); total = total + 0.5 * lg_; self._part('gaze', lg_)\n"),
])

patch('school/ledger10.py', [
    ("'pickups': {'direct': 0, 'plan': 0, 'explore': 0}, 'opportunities':",
     "'lookDown': 0, 'liftsLookingDown': 0, 'pickups': {'direct': 0, 'plan': 0, 'explore': 0}, 'opportunities':"),
    ("        if drv == 'self' and not held and float(hand.get('reach') or 0) > 0.5 and not hand.get('contact'): day['emptyReaches'] += 1\n",
     "        if drv == 'self' and not held and float(hand.get('reach') or 0) > 0.5 and not hand.get('contact'): day['emptyReaches'] += 1\n"
     "        if drv == 'self' and float(hand.get('tilt') or 0) > 0.3: day['lookDown'] += 1                                          # (life 10 D6) moments it looked down\n"),
    ("                    src = pickup_source(f); t['liftsBy'][src] += 1; day['pickups'][src] += 1; ep_pick = True   # (A3) who initiated the pickup\n",
     "                    src = pickup_source(f); t['liftsBy'][src] += 1; day['pickups'][src] += 1; ep_pick = True   # (A3) who initiated the pickup\n"
     "                    day['liftsLookingDown'] += int(float(hand.get('tilt') or 0) > 0.3)                                                  # (D6) ... and whether it looked at its hand\n"),
    ("empty reaches {L.get('emptyReaches', 0)}; releases placed",
     "empty reaches {L.get('emptyReaches', 0)}; looked down {L.get('lookDown', 0)} moments, lifts looking down {L.get('liftsLookingDown', 0)}; releases placed"),
])
print('ok')
