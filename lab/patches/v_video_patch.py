# viewer: download a day or a whole life as a video (webm) from the 3D view, with the chosen sound channels mixed in (16 Dec)
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

# 1. the panel, under the sound row
rep('<div class="sub" id="clock"></div>', '''<div class="row"><button id="vidBtn" title="download this day, or its whole life, as a video of the 3D view with the sounds you tick">⬇ Video</button><span class="note" id="vidState" style="margin:0"></span></div>
    <div id="vidPanel" class="note" style="display:none;border:1px solid var(--accent);border-radius:8px;padding:8px;margin-top:4px">
      <b>Video of the 3D view</b> (webm, recorded live in this tab: keep the tab visible while it records)<br>
      <label><input type="radio" name="vidScope" value="day" checked> this day / episode</label> &nbsp; <label><input type="radio" name="vidScope" value="life"> its whole life (every day of this run, in order)</label><br>
      sound: <label><input type="checkbox" class="vidCh" value="ears"> its ears</label> <label><input type="checkbox" class="vidCh" value="house" checked> the house</label> <label><input type="checkbox" class="vidCh" value="voice"> its voice</label> <label><input type="checkbox" class="vidCh" value="mind"> inner sound</label> <label><input type="checkbox" class="vidCh" value="thought"> thinking</label><br>
      speed <select id="vidSpeed"><option value="1">1× (real time: a day ≈ 6 min)</option><option value="2" selected>2×</option><option value="4">4×</option><option value="8">8×</option></select>
      size <select id="vidSize"><option value="1280x720" selected>1280×720</option><option value="1920x1080">1920×1080</option><option value="0">as shown</option></select>
      <label><input type="checkbox" id="vidText" checked> day, clock and words written on the picture</label><br>
      <button id="vidStart">● Record and download</button> <button id="vidStop" style="display:none">■ Stop (keeps what is recorded)</button>
      <div class="note" id="vidNote" style="margin:4px 0 0">The sounds are the same files the Sound menu plays; ticked ones are mixed. Its voice and its thinking sound only at the moments it spoke / thought, as in the player. At 2× the sound plays twice as fast.</div>
    </div>
    <div class="sub" id="clock"></div>''')

# 2. the loop follows the audio clock while recording
rep('''  if (S.ep && S.playing) { S.t += dt / MOMENT * S.speed; if (S.t >= S.ep.frames.length - 1) { S.t = S.ep.frames.length - 1; S.playing = false; $('play').textContent = 'Play'; } }
  if (S.ep) apply(S.t);
  controls.update(); renderer.render(scene, camera); requestAnimationFrame(loop);''',
'''  if (REC.on && S.ep) { S.t = Math.max(0, (AC.currentTime - REC.t0) / MOMENT * REC.speed); if (S.t >= S.ep.frames.length - 1) { S.t = S.ep.frames.length - 1; S.playing = false; } recSchedule(); }
  else if (S.ep && S.playing) { S.t += dt / MOMENT * S.speed; if (S.t >= S.ep.frames.length - 1) { S.t = S.ep.frames.length - 1; S.playing = false; $('play').textContent = 'Play'; } }
  if (S.ep) apply(S.t);
  controls.update(); renderer.render(scene, camera); if (REC.on) recDraw(); requestAnimationFrame(loop);''')

# 3. no window resize and no live refresh while recording
rep("function resize() { const r = host.getBoundingClientRect();", "function resize() { if (REC.on) return; const r = host.getBoundingClientRect();")
rep("  if (!S.liveName) return;", "  if (!S.liveName || REC.on) return;")

# 4. the recorder
rep('// ---------------------------------------------------------------- tests over its life', r'''// ---------------------------------------------------------------- video: a day or a whole life of the 3D view as a webm, with the chosen sound channels mixed (16 Dec)
const REC = { on: false, t0: 0, speed: 1, chans: [], sched: 0, bufs: {}, rec: null, chunks: [], cv: null, g: null, dest: null, units: [], unit: 0, stop: false, t00: 0, text: true, old: null };
$('vidBtn').onclick = () => { const p = $('vidPanel'); p.style.display = p.style.display === 'none' ? '' : 'none'; };
$('vidStop').onclick = () => { REC.stop = true; };
function recUnits() {                                              // what to record: [{self, ep}] in order
  const scope = document.querySelector('input[name=vidScope]:checked').value, cur = $('selfSel').value;
  if (scope === 'day' || !S.data) return [{ self: cur, ep: +$('epSel').value || 0 }];
  if (cur.startsWith('live/')) {                                     // every finished day of this run, in order; the day it is living now is left out
    const run = cur.split('/')[1]; const opts = [...$('selfSel').options].map(o => o.value).filter(v => v.startsWith('live/' + run + '/day-')).sort();
    return opts.map(v => ({ self: v, ep: 0 })); }
  return S.data.episodes.map((e, i) => ({ self: cur, ep: i }));
}
function recTitle(f) {
  const ep = S.ep, d = S.data; const day = (S.liveName || '').match(/day-(\d+)/); const hh = f.hour != null ? `${String(Math.floor(f.hour)).padStart(2, '0')}:${String(Math.floor((f.hour % 1) * 60)).padStart(2, '0')}` : '';
  const who = d && d.name ? d.name : (S.liveName || '').split('/')[1] || ''; const i = Math.floor(S.t);
  const top = `${who}${day ? ' · day ' + (+day[1]) : (d && d.age_days != null ? ' · ' + d.age_days + ' days old' : '')} · ${hh} · moment ${i + 1} of ${ep.frames.length}`;
  const said = f.said ? (f.understood ? `it says “${f.understood}”` : (f.own ? `it says ~${f.own}` : 'it makes a sound')) : '';
  const heard = (f.heard && f.heard[0] && f.heard[0][0]) ? `hears “${f.heard[0][0]}”` : ''; const ev = (f.events || []).slice(0, 2).join(' · ');
  return [top, [said, heard, ev].filter(Boolean).join(' · ')];
}
function recDraw() {                                              // the 3D picture plus two lines of text on the export canvas
  const g = REC.g, cv = REC.cv; g.drawImage(renderer.domElement, 0, 0, cv.width, cv.height);
  if (!REC.text || !S.ep) return; const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (!f) return;
  const [a, b] = recTitle(f); const fs = Math.round(cv.height / 36); g.font = `600 ${fs}px system-ui, sans-serif`; g.textBaseline = 'top';
  const pad = Math.round(fs * 0.5); const w = Math.max(g.measureText(a).width, b ? g.measureText(b).width : 0) + pad * 2;
  g.fillStyle = 'rgba(16,20,24,0.78)'; g.fillRect(pad, pad, w, (b ? 2.3 : 1.3) * fs + pad); g.fillStyle = '#f2f2f2'; g.fillText(a, pad * 2, pad * 1.5);
  if (b) { g.fillStyle = f.said ? '#f0b429' : '#bcd'; g.fillText(b, pad * 2, pad * 1.5 + fs * 1.1); }
}
function recSchedule() {                                          // sound: every ticked channel, moment by moment, on the audio clock (8 s ahead)
  const ep = S.ep, n = ep.frames.length, upto = Math.min(n, Math.floor(S.t) + Math.ceil(8 * REC.speed / MOMENT));
  for (; REC.sched < upto; REC.sched++) { const i = REC.sched, f = ep.frames[i], at = REC.t0 + i * MOMENT / REC.speed; if (at < AC.currentTime - 0.05) continue;
    for (const c of REC.chans) { const buf = REC.bufs[c]; if (!buf) continue;
      if (c === 'voice' && !f.said) continue; if (c === 'thought' && !(f.think && f.think.heard)) continue;
      if (i * MOMENT >= buf.duration) continue;
      const src = AC.createBufferSource(); src.buffer = buf; src.playbackRate.value = REC.speed; src.connect(REC.gain); src.start(at, i * MOMENT, MOMENT); } }
}
async function recLoadUnit(u) {                                   // load the self / episode and decode its sound files
  if ($('selfSel').value !== u.self || !S.data) { $('selfSel').value = u.self; await loadSelf(u.self); }
  if (+$('epSel').value !== u.ep) { $('epSel').value = u.ep; } setEpisode(u.ep); S.playing = false;
  REC.bufs = {}; const ep = S.ep, urls = { ears: ep.audio, house: ep.house, voice: ep.voice, mind: ep.mind, thought: ep.thought };
  for (const c of REC.chans) if (urls[c]) REC.bufs[c] = await buffer(urls[c]);
}
$('vidStart').onclick = async () => {
  if (REC.on || !S.ep) return; unlockAudio(); AC = AC || new AudioContext();
  const units = recUnits(); if (!units.length) return;
  REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.speed = +$('vidSpeed').value; REC.text = $('vidText').checked;
  const size = $('vidSize').value; const r = host.getBoundingClientRect(); const [W, H] = size === '0' ? [Math.round(r.width), Math.round(r.height)] : size.split('x').map(Number);
  REC.old = { sound: S.sound, speed: S.speed, pr: renderer.getPixelRatio(), w: r.width, h: r.height, playing: S.playing, live: S.liveName, self: $('selfSel').value, ep: +$('epSel').value };
  S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(W, H, false); camera.aspect = W / H; camera.updateProjectionMatrix();
  REC.cv = document.createElement('canvas'); REC.cv.width = W; REC.cv.height = H; REC.g = REC.cv.getContext('2d');
  REC.dest = AC.createMediaStreamDestination(); REC.gain = AC.createGain(); REC.gain.gain.value = 0.9; REC.gain.connect(REC.dest); REC.gain.connect(AC.destination);
  const stream = new MediaStream([...REC.cv.captureStream(30).getVideoTracks(), ...(REC.chans.length ? REC.dest.stream.getAudioTracks() : [])]);
  const mime = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'].find(m => window.MediaRecorder && MediaRecorder.isTypeSupported(m));
  if (!mime) { $('vidState').textContent = 'this browser cannot record video (use Chrome, Edge or Firefox)'; return; }
  REC.chunks = []; REC.rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: H >= 1080 ? 8e6 : 4e6, audioBitsPerSecond: 128000 });
  REC.rec.ondataavailable = e => { if (e.data && e.data.size) REC.chunks.push(e.data); };
  const name0 = (units[0].self.startsWith('live/') ? units[0].self.split('/')[1] : units[0].self).replace(/[^\w.-]+/g, '_');
  const fname = `${name0}-${units.length > 1 ? 'life' : (units[0].self.match(/day-\d+/) || ['ep' + units[0].ep])[0]}-${REC.speed}x.webm`;
  REC.rec.onstop = () => { const blob = new Blob(REC.chunks, { type: 'video/webm' }); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = fname; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 5000);
    $('vidState').textContent = `saved ${fname} (${(blob.size / 1e6).toFixed(1)} MB)`; };
  REC.stop = false; $('vidStart').style.display = 'none'; $('vidStop').style.display = ''; REC.t00 = performance.now();
  try {
    REC.rec.start(1000); REC.on = true;
    for (let k = 0; k < units.length && !REC.stop; k++) {
      REC.on = false; await recLoadUnit(units[k]); REC.sched = 0; S.t = 0; lastShown = -1; apply(0); renderer.render(scene, camera); recDraw();
      REC.t0 = AC.currentTime + 0.3; REC.on = true; S.playing = true;
      while (!REC.stop && S.playing) { await new Promise(r => setTimeout(r, 250));
        const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `recording ${units.length > 1 ? `day ${k + 1} of ${units.length}: ` : ''}moment ${Math.floor(S.t) + 1} of ${S.ep.frames.length} · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; }
      await new Promise(r => setTimeout(r, 400));                      // the last moment's sound
    }
  } catch (e) { console.error(e); $('vidState').textContent = 'recording failed: ' + e.message; }
  REC.on = false; try { REC.rec.stop(); } catch (e) {}
  try { REC.gain.disconnect(); } catch (e) {}
  const o = REC.old; S.sound = o.sound; S.speed = o.speed; S.playing = false; $('play').textContent = 'Play'; renderer.setPixelRatio(o.pr); REC.old = null; resize();
  $('vidStart').style.display = ''; $('vidStop').style.display = 'none';
  if (units.length > 1 && $('selfSel').value !== o.self) { $('selfSel').value = o.self; await loadSelf(o.self); if (o.ep) { $('epSel').value = o.ep; setEpisode(o.ep); } }
};

// ---------------------------------------------------------------- tests over its life''')
open(p, 'w').write(s)
print('video patch ok')
