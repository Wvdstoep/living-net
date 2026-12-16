# patch_viewer_leaks.py (2026-12-13): the viewer broke after a while of watching a live day. Three causes, all fixed here (idempotent):
#  1. sound buffers: live sound urls carry ?n=<moments>, so every live refresh fetched + decoded a new 3.5 MB wav and cached the old ones for ever
#  2. labels / rays / thought lines / trail lines: textures, geometries and materials were never disposed (Group.clear() only unlinks them)
#  3. no recovery when the browser dropped the WebGL context
import re, sys, os, shutil, time
P = os.path.join(os.path.dirname(__file__), '..', 'viewer', 'index.html'); s = open(P).read(); s0 = s
bk = '/app/local/checks/life7c/index.pre_leaks.html'
if not os.path.exists(bk): os.makedirs(os.path.dirname(bk), exist_ok=True); shutil.copy(P, bk)

def rep(old, new, count=1):
    global s
    if new in s: return
    assert s.count(old) == count, (old[:60], s.count(old))
    s = s.replace(old, new)

# 2. a wipe() that frees what a group holds, used wherever .clear() was
rep("\nfunction buildWorld(w) {\n  if (S.objs.world) scene.remove(S.objs.world);",
    "\nfunction wipe(g) {                       // (2026-12-13) free the GPU side of everything in a group, then empty it: Group.clear() alone leaks textures and geometries\n  g.traverse(o => { if (o === g) return; if (o.geometry) o.geometry.dispose(); const ms = Array.isArray(o.material) ? o.material : [o.material]; ms.forEach(m => { if (!m) return; if (m.map) m.map.dispose(); m.dispose(); }); });\n  g.clear();\n}\n\nfunction buildWorld(w) {\n  if (S.objs.world) { wipe(S.objs.world); scene.remove(S.objs.world); }")
rep("r.bubble.clear(); if (!text) return;", "wipe(r.bubble); if (!text) return;")
rep("r.mindTag.clear(); if (!thought && !spoke) return;", "wipe(r.mindTag); if (!thought && !spoke) return;")
rep("const r = S.objs.robot; r.thinks.clear(); if (!th || !th.cands) return;", "const r = S.objs.robot; wipe(r.thinks); if (!th || !th.cands) return;")
rep("const r = S.objs.robot; r.rays.clear(); if (!near) return;", "const r = S.objs.robot; wipe(r.rays); if (!near) return;")
rep("const G = S.objs.own; G.clear(); G.visible = !!S.ownMap;", "const G = S.objs.own; wipe(G); G.visible = !!S.ownMap;")
rep("const T = S.objs.trail; T.clear(); const fr = ep.frames; if (fr.length < 2) return;", "const T = S.objs.trail; wipe(T); const fr = ep.frames; if (fr.length < 2) return;")
rep("if (key !== S.shutKey) { S.shutKey = key; if (S.objs.shutG) scene.remove(S.objs.shutG);", "if (key !== S.shutKey) { S.shutKey = key; if (S.objs.shutG) { wipe(S.objs.shutG); scene.remove(S.objs.shutG); }")

# the trail, marks and own map are rebuilt only when the day grew (not on every 5 s refresh)
rep("  $('time').max = S.ep.frames.length - 1; buildTrail(S.ep); buildMarks(S.ep); buildOwn(S.ep);\n  if (atEnd && S.ep.frames.length > n0)",
    "  $('time').max = S.ep.frames.length - 1; if (S.ep !== old || S.ep.frames.length !== n0) { buildTrail(S.ep); buildMarks(S.ep); buildOwn(S.ep); }   // (2026-12-13) rebuilt only when the day grew\n  if (atEnd && S.ep.frames.length > n0)")

# 1. one decoded buffer per sound file, refetched only when the moment to play lies past what it holds; at most 8 files kept
old_buf = """let AC = null; const buffers = {};
async function buffer(url) {
  if (!url) return null; if (buffers[url]) return buffers[url];
  try { AC = AC || new AudioContext(); const b = await (await fetch(url)).arrayBuffer(); buffers[url] = await AC.decodeAudioData(b); } catch (e) { buffers[url] = null; }
  return buffers[url];
}"""
new_buf = """let AC = null; const buffers = {}, bufOrder = [];
async function buffer(url, need) {           // (2026-12-13) one decoded buffer per file (the live ?n=... grows every refresh): refetch only when the wanted second is past what it holds; 8 files at most
  if (!url) return null; const key = url.split('?')[0]; const have = buffers[key];
  if (have && (have.url === url || have.pending || (have.buf && need !== undefined && need <= have.buf.duration))) return have.buf;
  if (!have) { bufOrder.push(key); while (bufOrder.length > 8) delete buffers[bufOrder.shift()]; }
  const slot = buffers[key] = { url, buf: have ? have.buf : null, pending: true };
  try { AC = AC || new AudioContext(); const b = await (await fetch(url)).arrayBuffer(); slot.buf = await AC.decodeAudioData(b); } catch (e) {}
  slot.pending = false; return slot.buf;
}"""
rep(old_buf, new_buf)
for k in ('audio', 'house', 'voice', 'thought', 'mind'):
    rep(f"buf = await buffer(S.ep.{k}); start = i * MOMENT;", f"start = i * MOMENT; buf = await buffer(S.ep.{k}, start + MOMENT);")

# 3. if the browser drops the WebGL context (memory pressure on a phone), the page reloads itself where it was
rep("buildRobot(); resize(); requestAnimationFrame(loop);",
    "buildRobot(); resize(); requestAnimationFrame(loop);\nrenderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); console.warn('WebGL context lost: reloading'); setTimeout(() => location.reload(), 800); });   // (2026-12-13) recover instead of a black view")

if s != s0: open(P, 'w').write(s); print('patched')
else: print('already patched')
