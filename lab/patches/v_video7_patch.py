# viewer video export, part 7 (user's word, 16 Dec evening): pick the life and the days inside the panel; FAST mode: WebCodecs (VP9 + Opus)
# encodes as fast as the computer renders, streamed to a file chosen up front (Chrome/Edge), instead of recording in real time.
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

# 1. the panel: life + days, fast mode
rep('''      <label><input type="radio" name="vidScope" value="day" checked> this day / episode</label> &nbsp; <label><input type="radio" name="vidScope" value="life"> its whole life (every day of this run, in order)</label><br>''',
'''      life <select id="vidLife"></select><br>
      days from <select id="vidFrom"></select> to <select id="vidTo"></select> <button id="vidAll" title="every day of this life, in order">all days</button><br>
      <label><input type="checkbox" id="vidFast" checked> fast: encode as fast as this computer renders, no playback meanwhile (Chrome / Edge; the file is chosen first and written while it goes)</label>
      frames/s <select id="vidFps"><option value="10">10</option><option value="20" selected>20</option><option value="30">30</option></select><br>''')

# 2. the muxer
rep("import { OrbitControls } from './vendor/OrbitControls.js';", "import { OrbitControls } from './vendor/OrbitControls.js';\nimport * as WM from './vendor/webm-muxer.esm.js';   // (16 Dec) webm-muxer 5.1.4, MIT: WebM out of WebCodecs chunks")

# 3. the pickers, the units, the camera, the saving
rep('''function recUnits() {                                              // what to record: [{self, ep}] in order
  const scope = document.querySelector('input[name=vidScope]:checked').value, cur = $('selfSel').value;
  if (scope === 'day' || !S.data) return [{ self: cur, ep: +$('epSel').value || 0 }];
  if (cur.startsWith('live/')) {                                     // every finished day of this run, in order; the day it is living now is left out
    const run = cur.split('/')[1]; const opts = [...$('selfSel').options].map(o => o.value).filter(v => v.startsWith('live/' + run + '/day-')).sort();
    return opts.map(v => ({ self: v, ep: 0 })); }
  return S.data.episodes.map((e, i) => ({ self: cur, ep: i }));
}''',
'''function vidLives() {                                              // the lives the viewer knows: each live run with its finished days; each snapshot self with its episodes
  const out = []; for (const og of $('selfSel').querySelectorAll('optgroup')) { const days = [...og.querySelectorAll('option')].map(o => ({ v: o.value, t: o.textContent })).filter(o => !o.v.endsWith('/now'));
    if (og.label.startsWith('Snapshots')) days.forEach(o => out.push({ key: o.v, name: o.t.split(' — ')[0], snap: true })); else if (days.length) out.push({ key: days[0].v.split('/').slice(0, 2).join('/'), name: og.label, days: days.slice().sort((a, b) => a.v < b.v ? -1 : 1) }); }
  return out; }
const esc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;');
async function vidDaysFill() { const L = vidLives().find(l => l.key === $('vidLife').value); if (!L) return; let days = L.days || [];
  if (L.snap) { try { const d = await (await fetch('data/' + L.key + '.json')).json(); days = d.episodes.map((e, i) => ({ v: L.key + '#' + i, t: e.title })); } catch (e) { days = []; } }
  const opts = days.map(o => `<option value="${esc(o.v)}">${esc(o.t)}</option>`).join(''); $('vidFrom').innerHTML = opts; $('vidTo').innerHTML = opts;
  const cur = $('selfSel').value, ci = days.findIndex(o => o.v === cur || o.v === cur + '#' + $('epSel').value); if (days.length) { $('vidFrom').value = days[ci >= 0 ? ci : 0].v; $('vidTo').value = days[ci >= 0 ? ci : 0].v; } }
function vidLifeFill() { const ls = vidLives(); $('vidLife').innerHTML = ls.map(l => `<option value="${esc(l.key)}">${esc(l.name)}</option>`).join(''); const cur = $('selfSel').value; const m = ls.find(l => l.snap ? l.key === cur : cur.startsWith(l.key + '/')); if (m) $('vidLife').value = m.key; vidDaysFill(); }
$('vidLife').onchange = vidDaysFill; $('vidAll').onclick = () => { $('vidFrom').selectedIndex = 0; $('vidTo').selectedIndex = $('vidTo').options.length - 1; };
function recUnits() {                                              // what to record: [{self, ep}] from the panel's life and days
  const opts = [...$('vidFrom').options].map(o => o.value); let a = opts.indexOf($('vidFrom').value), b = opts.indexOf($('vidTo').value);
  if (a < 0 || b < 0) return S.data ? [{ self: $('selfSel').value, ep: +$('epSel').value || 0 }] : []; if (a > b) [a, b] = [b, a];
  return opts.slice(a, b + 1).map(v => { const m = v.match(/^(.*)#(\\d+)$/); return m ? { self: m[1], ep: +m[2] } : { self: v, ep: 0 }; });
}
function recCamera() { if (REC.cam !== 'follow' || !S.ep) return; const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) { controls.target.lerp(P(f.x, f.y, 0.5), 0.12); camera.position.copy(controls.target).add(REC.off); camera.lookAt(controls.target); } }
function recSave(blob, fname) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = fname; a.click(); if (REC.lastUrl) URL.revokeObjectURL(REC.lastUrl); REC.lastUrl = a.href;
  $('vidState').innerHTML = `saved ${esc(fname)} (${(blob.size / 1e6).toFixed(1)} MB) · <a href="${a.href}" download="${esc(fname)}" style="color:var(--accent)">save again</a>`; }
async function recPreload(i, f) {                                 // fast mode: its eye pictures decoded before the moment is drawn
  for (const [k, b] of [['e', f.eye], ['i', f.ir]]) { if (!b || REC.imgs[k + i]) continue; const img = new Image(); img.src = 'data:image/png;base64,' + b; try { await img.decode(); } catch (e) {}
    const ks = Object.keys(REC.imgs); if (ks.length > 12) delete REC.imgs[ks[0]]; REC.imgs[k + i] = { img, ok: true }; } }
async function recFast(units, fname) {                            // WebCodecs: every frame drawn and encoded as fast as it goes; the sound mixed offline per day
  const fps = +$('vidFps').value, W = REC.lay.w, H = REC.lay.h, fpm = Math.max(1, Math.round(fps * MOMENT / REC.speed)), dt = MOMENT / REC.speed / fpm;
  let target, writable = null; if (REC.handle) { writable = await REC.handle.createWritable(); target = new WM.FileSystemWritableFileStreamTarget(writable); } else target = new WM.ArrayBufferTarget();
  const audio = REC.chans.length ? { codec: 'A_OPUS', sampleRate: 48000, numberOfChannels: 1 } : undefined;
  const mux = new WM.Muxer({ target, video: { codec: 'V_VP9', width: W, height: H, frameRate: fps }, audio, firstTimestampBehavior: 'offset' });
  const vcfg = { codec: 'vp09.00.10.08', width: W, height: H, bitrate: H >= 1080 ? 8e6 : 4e6, framerate: fps };
  if (!(await VideoEncoder.isConfigSupported(vcfg)).supported) throw new Error('this browser cannot encode VP9 (untick fast)');
  const venc = new VideoEncoder({ output: (c, m) => mux.addVideoChunk(c, m), error: e => { REC.err = e; } }); venc.configure(vcfg);
  let aenc = null; if (audio) { aenc = new AudioEncoder({ output: (c, m) => mux.addAudioChunk(c, m), error: e => { REC.err = e; } }); aenc.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: 1, bitrate: 96000 }); }
  let t0 = 0, nf = 0;
  try {
    for (let u = 0; u < units.length && !REC.stop; u++) {
      await recLoadUnit(units[u]); const ep = S.ep, n = ep.frames.length; S.playing = false; REC.imgs = {};
      if (aenc) { const len = Math.ceil(n * MOMENT / REC.speed * 48000) + 4800; const oc = new OfflineAudioContext(1, len, 48000); const g = oc.createGain(); g.gain.value = 0.9; g.connect(oc.destination);
        for (let i = 0; i < n; i++) { const f = ep.frames[i]; for (const c of REC.chans) { const buf = REC.bufs[c]; if (!buf) continue; if (c === 'voice' && !f.said) continue; if (c === 'thought' && !(f.think && f.think.heard)) continue; if (i * MOMENT >= buf.duration) continue;
          const src = oc.createBufferSource(); src.buffer = buf; src.playbackRate.value = REC.speed; src.connect(g); src.start(i * MOMENT / REC.speed, i * MOMENT, MOMENT); } }
        const ab = await oc.startRendering(); const data = ab.getChannelData(0), total = Math.round(n * MOMENT / REC.speed * 48000);
        for (let q = 0; q < total; q += 48000) { const m = Math.min(48000, total - q); const ad = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: m, numberOfChannels: 1, timestamp: Math.round((t0 + q / 48000) * 1e6), data: data.slice(q, q + m) }); aenc.encode(ad); ad.close(); } }
      for (let i = 0; i < n && !REC.stop; i++) {
        const f = ep.frames[i]; if (REC.lay.panels.length) await recPreload(i, f);
        for (let k = 0; k < fpm; k++) { S.t = i + k / fpm; apply(S.t); recCamera(); renderer.render(scene, camera); recDraw();
          const vf = new VideoFrame(REC.cv, { timestamp: Math.round((t0 + (i * fpm + k) * dt) * 1e6), duration: Math.round(dt * 1e6) }); venc.encode(vf, { keyFrame: nf % (fps * 5) === 0 }); vf.close(); nf++;
          while (venc.encodeQueueSize > 8) await new Promise(r => setTimeout(r, 4)); if (REC.err) throw REC.err; }
        if (i % 4 === 0) { const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `encoding ${units.length > 1 ? `day ${u + 1} of ${units.length}: ` : ''}moment ${i + 1} of ${n} · ${nf} frames · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; await new Promise(r => setTimeout(r, 0)); }
      }
      t0 += n * MOMENT / REC.speed;
    }
    await venc.flush(); if (aenc) await aenc.flush(); mux.finalize();
  } finally { try { venc.close(); } catch (e) {} try { aenc && aenc.close(); } catch (e) {} }
  if (writable) { await writable.close(); $('vidState').textContent = `saved ${fname} (${nf} frames, ${Math.round(t0)} s of video)`; }
  else recSave(new Blob([target.buffer], { type: 'video/webm' }), fname);
}''')

# 4. the loop: idle in fast mode; the camera through recCamera
rep('''  if (REC.on && REC.cam === 'follow' && S.ep) { const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) { controls.target.lerp(P(f.x, f.y, 0.5), 0.12); camera.position.copy(controls.target).add(REC.off); camera.lookAt(controls.target); } }
  else controls.update();''',
'''  if (REC.on && REC.cam === 'follow' && S.ep) recCamera(); else controls.update();''')
rep('''function loop(now) {
  const dt = (now - prev) / 1000; prev = now;''',
'''function loop(now) {
  const dt = (now - prev) / 1000; prev = now; if (REC.fast) { requestAnimationFrame(loop); return; }   // fast export draws its own frames''')

# 5. the start handler, whole
i0 = s.index("$('vidStart').onclick = async () => {"); i1 = s.index('// ---------------------------------------------------------------- tests over its life')
s = s[:i0] + r'''$('vidStart').onclick = async () => {
  if (REC.on || REC.fast || !S.ep) return; unlockAudio(); AC = AC || new AudioContext();
  const units = recUnits(); if (!units.length) { $('vidState').textContent = 'no days chosen'; return; }
  REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.speed = +$('vidSpeed').value; REC.text = $('vidText').checked; REC.tele = $('vidTele').checked; REC.imgs = {}; REC.cam = $('vidCam').value; REC.err = null; REC.handle = null; REC.rec = null;
  const fast = $('vidFast').checked && 'VideoEncoder' in window && 'VideoFrame' in window;
  const name0 = (units[0].self.startsWith('live/') ? units[0].self.split('/')[1] : units[0].self).replace(/[^\w.-]+/g, '_');
  const dayOf = u => u.self.endsWith('/now') && S.data ? 'day-' + String(S.data.age_days).padStart(3, '0') : (u.self.match(/day-\d+/) || ['ep' + u.ep])[0];
  const fname = `${name0}-${units.length > 1 ? dayOf(units[0]) + '-to-' + dayOf(units[units.length - 1]) : dayOf(units[0])}-${REC.speed}x.webm`;
  if (fast && window.showSaveFilePicker) { try { REC.handle = await showSaveFilePicker({ suggestedName: fname, types: [{ description: 'WebM video', accept: { 'video/webm': ['.webm'] } }] }); } catch (e) { $('vidState').textContent = 'no file chosen'; return; } }
  const r = host.getBoundingClientRect(); REC.lay = recLayout($('vidShape').value, +$('vidSize').value, REC.tele, r.width / Math.max(1, r.height)); const W = REC.lay.w, H = REC.lay.h;
  REC.old = { sound: S.sound, speed: S.speed, pr: renderer.getPixelRatio(), w: r.width, h: r.height, playing: S.playing, live: S.liveName, self: $('selfSel').value, ep: +$('epSel').value };
  REC.off = camOffset(+$('vidZoom').value); if (REC.cam === 'follow') controls.enabled = false;
  else { controls.target.copy(P(...(S.centre || [4, 4]), 0)); camera.position.copy(controls.target).add(REC.off); camera.lookAt(controls.target); controls.update(); }
  const V = REC.lay.v; S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(V.w, V.h, false); camera.aspect = V.w / V.h; camera.updateProjectionMatrix();
  { const sc = Math.min(r.width / V.w, r.height / V.h), cs = renderer.domElement.style; cs.width = Math.round(V.w * sc) + 'px'; cs.height = Math.round(V.h * sc) + 'px'; cs.marginLeft = Math.round((r.width - V.w * sc) / 2) + 'px'; cs.marginTop = Math.round((r.height - V.h * sc) / 2) + 'px'; }
  REC.cv = document.createElement('canvas'); REC.cv.width = W; REC.cv.height = H; REC.g = REC.cv.getContext('2d');
  REC.stop = false; $('vidStart').style.display = 'none'; $('vidStop').style.display = ''; REC.t00 = performance.now();
  try {
    if (fast) { REC.fast = true; await recFast(units, fname); }
    else {
      REC.dest = AC.createMediaStreamDestination(); REC.gain = AC.createGain(); REC.gain.gain.value = 0.9; REC.gain.connect(REC.dest); REC.gain.connect(AC.destination);
      const stream = new MediaStream([...REC.cv.captureStream(30).getVideoTracks(), ...(REC.chans.length ? REC.dest.stream.getAudioTracks() : [])]);
      const mime = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'].find(m => window.MediaRecorder && MediaRecorder.isTypeSupported(m));
      if (!mime) throw new Error('this browser cannot record video (use Chrome, Edge or Firefox)');
      REC.chunks = []; REC.rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: H >= 1080 ? 8e6 : 4e6, audioBitsPerSecond: 128000 });
      REC.rec.ondataavailable = e => { if (e.data && e.data.size) REC.chunks.push(e.data); };
      REC.rec.onstop = () => recSave(new Blob(REC.chunks, { type: 'video/webm' }), fname);
      REC.rec.start(1000); REC.on = true;
      for (let k = 0; k < units.length && !REC.stop; k++) {
        REC.on = false; await recLoadUnit(units[k]); REC.sched = 0; S.t = 0; lastShown = -1; apply(0); renderer.render(scene, camera); recDraw();
        REC.p0 = performance.now() + 300; REC.t0 = AC.currentTime + 0.3; REC.on = true; S.playing = true;
        while (!REC.stop && S.playing) { await new Promise(r => setTimeout(r, 250));
          const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `recording ${units.length > 1 ? `day ${k + 1} of ${units.length}: ` : ''}moment ${Math.floor(S.t) + 1} of ${S.ep.frames.length} · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; }
        await new Promise(r => setTimeout(r, 400));
      }
    }
  } catch (e) { console.error(e); $('vidState').textContent = 'recording failed: ' + e.message; }
  REC.on = false; REC.fast = false; try { if (REC.rec && REC.rec.state !== 'inactive') REC.rec.stop(); } catch (e) {} try { REC.gain && REC.gain.disconnect(); } catch (e) {}
  controls.enabled = true; controls.update();
  const o = REC.old; S.sound = o.sound; S.speed = o.speed; S.playing = false; $('play').textContent = 'Play'; renderer.setPixelRatio(o.pr); REC.old = null; { const cs = renderer.domElement.style; cs.marginLeft = cs.marginTop = ''; } resize();
  $('vidStart').style.display = ''; $('vidStop').style.display = 'none';
  if ($('selfSel').value !== o.self) { $('selfSel').value = o.self; await loadSelf(o.self); } if (+$('epSel').value !== o.ep && S.data && S.data.episodes[o.ep]) { $('epSel').value = o.ep; setEpisode(o.ep); }
};

''' + s[i1:]

# 6. fill the pickers once the self list exists, and when the self changes
rep("if (new URLSearchParams(location.search).get('tab') === 'tests') setTimeout", "vidLifeFill();\nif (new URLSearchParams(location.search).get('tab') === 'tests') setTimeout")
rep("$('selfSel').onchange = e => { if (e.target.value === 'play') { playMode(true); return; } playMode(false); loadSelf(e.target.value); };",
    "$('selfSel').onchange = e => { if (e.target.value === 'play') { playMode(true); return; } playMode(false); loadSelf(e.target.value); vidLifeFill(); };")
open(p, 'w').write(s)
print('video7 patch ok')
