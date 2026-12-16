# viewer video export, part 5 (user's word): choose the camera angle before the export (previewed in the viewer at once),
# follow the robot or keep the whole home in view, with a zoom
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

rep('''      <label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>''',
'''      angle <select id="vidAngle" title="the viewer shows the chosen angle at once; drag the view to fine-tune it, 'as you see now' keeps that"><option value="now" selected>as you see now</option><option value="35,0">front, low (35°)</option><option value="50,0">front, the player's view (50°)</option><option value="35,-40">front-left, low</option><option value="35,40">front-right, low</option><option value="70,0">high (70°)</option><option value="89,0">straight from above</option><option value="20,0">very low (20°)</option></select>
      camera <select id="vidCam"><option value="follow" selected>follows the robot</option><option value="free">fixed: the whole home</option></select>
      zoom <select id="vidZoom"><option value="1">as now</option><option value="0.7" selected>closer (0.7)</option><option value="0.5">close (0.5)</option><option value="1.4">further (1.4)</option></select><br>
      <label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>''')

rep('''$('vidStop').onclick = () => { REC.stop = true; };''',
'''$('vidStop').onclick = () => { REC.stop = true; };
function camOffset(zoom) {                                        // the camera relative to what it looks at: the chosen angle (elevation, azimuth) at the current distance, or the view as it is
  const cur = camera.position.clone().sub(controls.target), dist = cur.length() * zoom, a = $('vidAngle').value;
  if (a === 'now') return cur.multiplyScalar(zoom);
  const [el, az] = a.split(',').map(x => x * Math.PI / 180); return new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(dist);
}
$('vidAngle').onchange = () => { if (REC.on || $('vidAngle').value === 'now') return; const off = camOffset(1); camera.position.copy(controls.target).add(off); camera.lookAt(controls.target); controls.update(); };   // preview in the viewer''')

rep('''REC.tele = $('vidTele').checked; REC.imgs = {};''',
'''REC.tele = $('vidTele').checked; REC.imgs = {}; REC.cam = $('vidCam').value;
  REC.off = camOffset(+$('vidZoom').value); if (REC.cam === 'follow') controls.enabled = false;
  else { controls.target.copy(P(...(S.centre || [4, 4]), 0)); camera.position.copy(controls.target).add(REC.off); camera.lookAt(controls.target); controls.update(); }''')

# the loop: follow the robot, no orbit controls meanwhile
rep('''  if (S.ep) apply(S.t);
  controls.update(); renderer.render(scene, camera); if (REC.on) recDraw(); requestAnimationFrame(loop);''',
'''  if (S.ep) apply(S.t);
  if (REC.on && REC.cam === 'follow' && S.ep) { const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) { controls.target.lerp(P(f.x, f.y, 0.5), 0.12); camera.position.copy(controls.target).add(REC.off); camera.lookAt(controls.target); } }
  else controls.update();
  renderer.render(scene, camera); if (REC.on) recDraw(); requestAnimationFrame(loop);''')

rep('''  const o = REC.old; S.sound = o.sound; S.speed = o.speed; S.playing = false;''',
'''  controls.enabled = true; controls.update();
  const o = REC.old; S.sound = o.sound; S.speed = o.speed; S.playing = false;''')
open(p, 'w').write(s)
print('video5 patch ok')
