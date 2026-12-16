"""
bodies.py — the network's ACTIONS are the same for every body (owner 2026-12-11: "the network should output actions we can
translate later in movement in wheels or legs").

The network says, every moment (net5.act()):
    move    forward (m/s), sideways (m/s), turn (deg/s)  — where it wants its body to go, in its own frame
    press   its hand: press what is in front of it now (a light switch, a button) when > 0
    gaze    where to look next in its view: x, y (-1..1, 0 = straight ahead)
A BODY turns that into its own motors. The network never needs to know which body it has: what the body then really did
comes back as its 'move' sense (wheel encoders / leg odometry), so it learns its body as a person learns theirs.
"""
import math


class Wheels:
    """two driven wheels (differential drive): no sideways; -> left, right wheel speed in m/s, limited"""
    def __init__(self, track=0.30, vmax=0.5):
        self.track, self.vmax = track, vmax
    def command(self, act):
        f, _, turn = act['move']; w = math.radians(turn)
        l, r = f - w * self.track / 2, f + w * self.track / 2; s = max(1.0, abs(l) / self.vmax, abs(r) / self.vmax)
        return {'left': l / s, 'right': r / s}
    def felt(self, left, right, dt):
        """wheel encoders -> the network's 'move' sense: forward m, sideways m, turn deg in dt"""
        return [(left + right) / 2 * dt, 0.0, math.degrees((right - left) / self.track * dt)]


class Omni:
    """mecanum / omni wheels: can go sideways; -> the four wheel speeds (front-left, front-right, rear-left, rear-right)"""
    def __init__(self, lx=0.15, ly=0.15, vmax=0.5):
        self.k, self.vmax = lx + ly, vmax
    def command(self, act):
        f, s, turn = act['move']; w = math.radians(turn) * self.k
        v = [f - s - w, f + s + w, f + s - w, f - s + w]; m = max(1.0, max(abs(x) for x in v) / self.vmax)
        return dict(zip(('fl', 'fr', 'rl', 'rr'), [x / m for x in v]))


class Legs:
    """legs: the walking itself is a gait controller's job (as the spinal cord's); the network gives it the same three numbers"""
    def __init__(self, vmax=0.4, side_max=0.2, turn_max=60):
        self.lim = (vmax, side_max, turn_max)
    def command(self, act):
        return {'gait': {'vx': max(-self.lim[0], min(self.lim[0], act['move'][0])), 'vy': max(-self.lim[1], min(self.lim[1], act['move'][1])),
                         'yaw_rate_deg': max(-self.lim[2], min(self.lim[2], act['move'][2]))}}


class Head:
    """a pan-tilt head (or a crop on a wide camera): gaze -> angles"""
    def __init__(self, fov_x=90, fov_y=60):
        self.fx, self.fy = fov_x, fov_y
    def command(self, act):
        gx, gy = act['gaze']; return {'pan_deg': gx * self.fx / 2, 'tilt_deg': -gy * self.fy / 2}


class Hand:
    """a hand / gripper / a pushing finger: press -> push"""
    def command(self, act): return {'push': act.get('press', -1) > 0}
