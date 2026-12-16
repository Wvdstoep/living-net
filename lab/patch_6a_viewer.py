"""(6A viewer) the life-6 world in the 3D viewer: second switch per room, broken switch, curtains, the moving phone"""
import re
R = '/app/workspace/living-net6/'
def edit(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old)); s = s.replace(old, new)
    open(path, 'w').write(s); print('edited', path)

edit(R + 'school/homelife.py', [
    ("        self.layout = {'switch': dict(self.SWITCH), 'stand': dict(self.STAND)}\n",
     "        self.layout = {'switch': dict(self.SWITCH), 'stand': dict(self.STAND)}\n"),
    ("        self.SWITCH2 = {i: self._switch2(i) for i in range(len(self.w.rooms))}; self.STAND2 = {i: self._stand_for(i, *self.SWITCH2[i]) for i in self.SWITCH2}",
     "        self.SWITCH2 = {i: self._switch2(i) for i in range(len(self.w.rooms))}; self.STAND2 = {i: self._stand_for(i, *self.SWITCH2[i]) for i in self.SWITCH2}; self.layout['switch2'] = dict(self.SWITCH2)"),
    ("'lit': self.light(self.w.room_of(self.x, self.y)), 'sees': self.sees(), 'driver': self.driver, 'events': self.events}}",
     "'lit': self.light(self.w.room_of(self.x, self.y)), 'sees': self.sees(), 'driver': self.driver, 'events': self.events,\n"
     "                       'curtains': [round(float(self.curtains.get(i, 1.0)), 2) for i in range(len(self.w.rooms))], 'broken': sorted(self.circ['broken']),   # (6A viewer) daylight left per room; rooms whose first switch is dead\n"
     "                       'things': {t[0]: [round(t[2], 2), round(t[3], 2), False] for t in self.things_now() if t[0] in MOVING or t[0] in self.w.movable}}}"),
    ("LAYOUT = {}   # (6A) the life's switch layout",
     "MOVING = ('phone',)   # (6A memory) things that move house during a life: the viewer follows them frame by frame\nLAYOUT = {}   # (6A) the life's switch layout"),
])
edit(R + 'school/world.py', [
    ("                           'switch': _lay('switch', i, r['switch']), 'stand': _lay('stand', i, r['stand'])[:2]} for i, r in enumerate(self.rooms)],",
     "                           'switch': _lay('switch', i, r['switch']), 'stand': _lay('stand', i, r['stand'])[:2], 'switch2': _lay('switch2', i, None)} for i, r in enumerate(self.rooms)],"),
    ("'sound': t[7], 'movable': t[0] in self.movable} for t in self.THINGS],",
     "'sound': t[7], 'movable': t[0] in self.movable or t[0] in _moving()} for t in self.THINGS],"),
    ("class World:",
     "def _moving():\n    \"\"\"(6A memory) the things that move house during a life (school.homelife.MOVING), for the viewer\"\"\"\n    try:\n        from school.homelife import MOVING; return MOVING\n    except Exception: return ()\n\n\nclass World:"),
])
edit(R + 'school/liveview.py', [
    ("        if 'things' in c: f['things'] = c['things']; f['sib'] = c.get('sib')\n",
     "        if 'things' in c: f['things'] = c['things']; f['sib'] = c.get('sib')\n        if 'curtains' in c: f['curtains'] = c['curtains']; f['broken'] = c.get('broken', [])   # (6A viewer)\n"),
])
V = '/app/workspace/living-net-eval/viewer/index.html'
edit(V, [
    ("S.objs.switches = []; S.objs.wallMeshes = [];", "S.objs.switches = []; S.objs.switches2 = []; S.objs.shades = []; S.objs.wallMeshes = [];"),
    ("    sw.position.copy(P(sx, sy, 1.2)); g.add(sw); S.objs.switches.push(sw);\n",
     "    sw.position.copy(P(sx, sy, 1.2)); g.add(sw); S.objs.switches.push(sw);\n"
     "    if (r.switch2) {                                                                  // life 6: a second switch in every room (one of the two may be dead on a day)\n"
     "      const [tx, ty] = r.switch2; const sw2 = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.2, 0.14), new THREE.MeshStandardMaterial({ color: 0x777777, emissive: 0x000000 }));\n"
     "      sw2.position.copy(P(tx, ty, 1.2)); g.add(sw2); S.objs.switches2[i] = sw2;\n"
     "    }\n"
     "    const shade = new THREE.Mesh(new THREE.PlaneGeometry(r.x1 - r.x, r.y1 - r.y), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.6, depthWrite: false, side: THREE.DoubleSide }));\n"
     "    shade.rotation.x = -Math.PI / 2; shade.position.copy(P(cx, cy, 2.45)); shade.visible = false; g.add(shade); S.objs.shades[i] = shade;   // life 6: the curtains are closed by day\n"),
    ("  const day = Math.max(0, Math.min(1, (f.hour - 6) / 1.5, (19.5 - f.hour) / 1.5)); ambient.intensity = 0.12 + 0.5 * day; sun.intensity = 0.1 + 0.8 * day;\n",
     "  const day = Math.max(0, Math.min(1, (f.hour - 6) / 1.5, (19.5 - f.hour) / 1.5)); ambient.intensity = 0.12 + 0.5 * day; sun.intensity = 0.1 + 0.8 * day;\n"
     "  S.objs.shades.forEach((s, j) => { if (!s) return; const c = f.curtains ? f.curtains[j] : 1; s.visible = c < 0.99 && day > 0.05; s.material.opacity = 0.75 * (1 - c) * day; });   // life 6: closed curtains darken the room by day\n"
     "  S.objs.switches2.forEach((sw2, j) => { if (!sw2) return; const br = !!(f.broken && f.broken.includes(j)); sw2.material.emissive.set(f.lights[j] ? 0xf0b429 : 0x000000); S.objs.switches[j].material.color.set(br ? 0x8a3a3a : 0x777777); if (br) S.objs.switches[j].material.emissive.set(0x000000); });   // life 6: a dead first switch shows red\n"),
    ("<b>Arm out</b>: it presses.", "<b>Arm out</b>: it presses. Life 6: two switches a room (a red one is dead today), a dark ceiling = the curtains are closed, the phone moves house every 10th day."),
])
print('viewer patch done')
