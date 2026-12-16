#!/usr/bin/env python3
"""v_video8_patch.py (16 Dec 2026) - viewer/index.html: HIGHLIGHTS in the video export + 'you hear' in the telemetry.
  - 'highlights only' (#vidHl): each chosen day is cut to the segments of viewer/data/hl/<key>/day-NNN.json (made by lab/highlights.py):
    an intro, the special moments, an outro; each with an explainer card drawn over the bottom of the room and the narrator's voice
    (sound channel 'narrator') mixed in; a segment lasts at least as long as its narration; a day without highlights is skipped.
  - the telemetry panel starts with 'You hear': every ticked sound channel and what it carries at this moment (the owner: the
    watchers must see what they are hearing).
  - fast mode and the real-time recorder both follow the segments; the file name ends in -highlights.
Idempotent: refuses when already applied.
"""
import os, sys, re
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'index.html')
s = open(P).read()
if 'function hlPlan(' in s: print('already applied'); sys.exit(0)

def rep(a, b):
    global s
    assert s.count(a) == 1, 'not unique / missing: ' + a[:80]
    s = s.replace(a, b)

# 1. the panel: the narrator channel and the highlights switch
rep('<label><input type="checkbox" class="vidCh" value="ears"> its ears</label>',
    '<label><input type="checkbox" class="vidCh" value="ears"> its ears</label> <label><input type="checkbox" class="vidCh" value="narrator"> the narrator (highlights)</label>')
rep('<label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>',
    '<label title="lab/highlights.py finds the special moments of a day (lifts, the box, returns from memory, words understood, feeding, crying, conflicts, thinking first, the light) and writes an explainer and a narration for each"><input type="checkbox" id="vidHl"> <b>highlights only</b>: the special moments of each day, each with an explainer card and the narrator (a day without highlights yet is skipped)</label><br>\n      <label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>')

# 2. the handler: REC.hl, the file name
rep("REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.speed", "REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.hl = $('vidHl').checked; REC.cap = null; REC.speed")
rep("-${REC.speed}x.webm`;", "-${REC.speed}x${REC.hl ? '-highlights' : ''}.webm`;")

# 3. recLoadUnit remembers the day's programme (the 'today:' event)
rep("  for (const c of REC.chans) if (urls[c]) REC.bufs[c] = await buffer(urls[c]);\n}",
    "  for (const c of REC.chans) if (urls[c] && c !== 'narrator') REC.bufs[c] = await buffer(urls[c]);\n  REC.today = ''; for (const f of ep.frames.slice(0, 40)) for (const e of (f.events || [])) if (String(e).startsWith('today:')) REC.today = String(e).slice(6).trim();\n}")

# 4. fast mode follows the segments; hlPlan and recCaption before recTitle
i0 = s.index('async function recFast(units, fname) {'); i1 = s.index('function recTitle(f) {')
NEW_FAST = r'''async function hlPlan(u, n) {                                     // highlights mode: the segments of a unit from data/hl/<key>/day-NNN.json, each long enough for its narration
  const m = u.self.match(/^live\/([^/]+)\/(day-\d+)$/); if (!m) return null;
  let d; try { const r = await fetch(`data/hl/${m[1]}/${m[2]}.json`); if (!r.ok) return null; d = await r.json(); } catch (e) { return null; }
  const narr = REC.chans.includes('narrator'), base = `data/hl/${m[1]}/`;
  const need = async h => { let buf = null; if (narr && h.wav) { try { buf = await buffer(base + h.wav); } catch (e) {} } const dur = buf ? buf.duration : (h.dur || 0); return { buf, len: Math.ceil(dur * REC.speed / MOMENT) + 2 }; };
  const segs = []; const add = async (h, a, b, title, text, tail) => { const q = await need(h); if (b - a + 1 < q.len) { if (tail) a = Math.max(0, b - q.len + 1); else b = Math.min(n - 1, a + q.len - 1); } segs.push({ i0: a, i1: b, title, text, buf: q.buf }); };
  await add(d.intro || {}, 0, 0, `day ${d.day} · ${d.life}`, (d.intro || {}).text || '', false);
  for (const h of d.highlights || []) await add(h, Math.min(n - 1, h.i0), Math.min(n - 1, h.i1), `${h.at} · ${h.title}`, h.text, false);
  await add(d.outro || {}, n - 1, n - 1, 'the end of the day', (d.outro || {}).text || '', true);
  const out = []; for (const sg of segs) { if (out.length && sg.i0 <= out[out.length - 1].i1) sg.i0 = out[out.length - 1].i1 + 1; if (sg.i0 <= sg.i1) out.push(sg); }
  out.forEach((sg, k) => { sg.k = k + 1; sg.of = out.length; }); return out;
}
function recCaption(V) {                                           // the explainer card of the highlight being drawn
  const c = REC.cap; if (!c || !c.text) return; const g = REC.g, fs = Math.max(11, Math.round(Math.min(V.h / 26, V.w / 40))), lh = Math.round(fs * 1.3), pad = Math.round(fs * 0.7), tw = V.w - 4 * pad;
  g.font = `400 ${fs}px system-ui, sans-serif`; const lines = []; for (const para of String(c.text).split('\n')) { let line = ''; for (const w of para.split(/\s+/)) { const t = line ? line + ' ' + w : w; if (g.measureText(t).width > tw && line) { lines.push(line); line = w; } else line = t; } if (line) lines.push(line); }
  const h = pad * 2 + fs * 1.25 + lh * lines.length, y0 = V.y + V.h - h - pad;
  g.fillStyle = 'rgba(12,15,18,0.84)'; g.fillRect(V.x + pad, y0, V.w - 2 * pad, h); g.textBaseline = 'top';
  g.fillStyle = '#f0b429'; g.font = `600 ${fs}px system-ui, sans-serif`; g.fillText(`${c.title}${c.of ? '   ·   ' + c.k + ' of ' + c.of : ''}`, V.x + 2 * pad, y0 + pad, tw);
  g.fillStyle = '#f2f2f2'; g.font = `400 ${fs}px system-ui, sans-serif`; lines.forEach((l, j) => g.fillText(l, V.x + 2 * pad, y0 + pad + fs * 1.25 + j * lh, tw));
}
async function recFast(units, fname) {                            // WebCodecs: every frame drawn and encoded as fast as it goes; the sound mixed offline per day; in highlights mode only the segments
  const fps = +$('vidFps').value, W = REC.lay.w, H = REC.lay.h, fpm = Math.max(1, Math.round(fps * MOMENT / REC.speed)), dt = MOMENT / REC.speed / fpm;
  let target, writable = null; if (REC.handle) { writable = await REC.handle.createWritable(); target = new WM.FileSystemWritableFileStreamTarget(writable); } else target = new WM.ArrayBufferTarget();
  const audio = REC.chans.length ? { codec: 'A_OPUS', sampleRate: 48000, numberOfChannels: 1 } : undefined;
  const mux = new WM.Muxer({ target, video: { codec: 'V_VP9', width: W, height: H, frameRate: fps }, audio, firstTimestampBehavior: 'offset' });
  const vcfg = { codec: 'vp09.00.10.08', width: W, height: H, bitrate: H >= 1080 ? 8e6 : 4e6, framerate: fps };
  if (!(await VideoEncoder.isConfigSupported(vcfg)).supported) throw new Error('this browser cannot encode VP9 (untick fast)');
  const venc = new VideoEncoder({ output: (c, m) => mux.addVideoChunk(c, m), error: e => { REC.err = e; } }); venc.configure(vcfg);
  let aenc = null; if (audio) { aenc = new AudioEncoder({ output: (c, m) => mux.addAudioChunk(c, m), error: e => { REC.err = e; } }); aenc.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: 1, bitrate: 96000 }); }
  let t0 = 0, nf = 0, skipped = [];
  try {
    for (let u = 0; u < units.length && !REC.stop; u++) {
      await recLoadUnit(units[u]); const ep = S.ep, n = ep.frames.length; S.playing = false; REC.imgs = {};
      let plan = [{ i0: 0, i1: n - 1 }]; if (REC.hl) { plan = await hlPlan(units[u], n); if (!plan) { skipped.push(units[u].self); $('vidState').textContent = `no highlights made yet for ${units[u].self}: skipped`; continue; } }
      const M = plan.reduce((a, sg) => a + sg.i1 - sg.i0 + 1, 0);
      if (aenc) { const len = Math.ceil(M * MOMENT / REC.speed * 48000) + 4800; const oc = new OfflineAudioContext(1, len, 48000); const g = oc.createGain(); g.gain.value = 0.9; g.connect(oc.destination); let base = 0;
        for (const sg of plan) { if (sg.buf) { const src = oc.createBufferSource(); src.buffer = sg.buf; src.connect(g); src.start(base * MOMENT / REC.speed); }
          for (let i = sg.i0; i <= sg.i1; i++, base++) { const f = ep.frames[i]; for (const c of REC.chans) { const buf = REC.bufs[c]; if (!buf) continue; if (c === 'voice' && !f.said) continue; if (c === 'thought' && !(f.think && f.think.heard)) continue; if (i * MOMENT >= buf.duration) continue;
            const src = oc.createBufferSource(); src.buffer = buf; src.playbackRate.value = REC.speed; src.connect(g); src.start(base * MOMENT / REC.speed, i * MOMENT, MOMENT); } } }
        const ab = await oc.startRendering(); const data = ab.getChannelData(0), total = Math.round(M * MOMENT / REC.speed * 48000);
        for (let q = 0; q < total; q += 48000) { const m = Math.min(48000, total - q); const ad = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: m, numberOfChannels: 1, timestamp: Math.round((t0 + q / 48000) * 1e6), data: data.slice(q, q + m) }); aenc.encode(ad); ad.close(); } }
      let q = 0;
      for (const sg of plan) { REC.cap = sg.text ? sg : null;
        for (let i = sg.i0; i <= sg.i1 && !REC.stop; i++, q++) {
          const f = ep.frames[i]; if (REC.lay.panels.length) await recPreload(i, f);
          for (let k = 0; k < fpm; k++) { S.t = i + k / fpm; apply(S.t); recCamera(); renderer.render(scene, camera); recDraw();
            const vf = new VideoFrame(REC.cv, { timestamp: Math.round((t0 + (q * fpm + k) * dt) * 1e6), duration: Math.round(dt * 1e6) }); venc.encode(vf, { keyFrame: nf % (fps * 5) === 0 }); vf.close(); nf++;
            while (venc.encodeQueueSize > 8) await new Promise(r => setTimeout(r, 4)); if (REC.err) throw REC.err; }
          if (q % 4 === 0) { const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `encoding ${units.length > 1 ? `day ${u + 1} of ${units.length}: ` : ''}${REC.hl ? `highlight ${sg.k} of ${sg.of}, ` : ''}moment ${q + 1} of ${M} · ${nf} frames · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; await new Promise(r => setTimeout(r, 0)); }
        } }
      REC.cap = null; t0 += M * MOMENT / REC.speed;
    }
    await venc.flush(); if (aenc) await aenc.flush(); mux.finalize();
  } finally { try { venc.close(); } catch (e) {} try { aenc && aenc.close(); } catch (e) {} }
  if (!nf) throw new Error(skipped.length ? 'no highlights made yet for these days (lab/highlights.py)' : 'nothing recorded');
  const note = skipped.length ? ` · skipped ${skipped.length} day(s) without highlights` : '';
  if (writable) { await writable.close(); $('vidState').textContent = `saved ${fname} (${nf} frames, ${Math.round(t0)} s of video)${note}`; }
  else { recSave(new Blob([target.buffer], { type: 'video/webm' }), fname); if (note) $('vidState').innerHTML += esc(note); }
}
'''
s = s[:i0] + NEW_FAST + s[i1:]

# 5. recDraw draws the caption
rep("  if (!REC.text || !S.ep) return; const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (!f) return;",
    "  recCaption(V);\n  if (!REC.text || !S.ep) return; const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (!f) return;")

# 6. the telemetry: 'You hear' first in part A
rep("  if (partA) {\n    const ew = Math.round((tw - pad) / 2)",
    r'''  if (partA) {
    if (REC.chans && REC.chans.length) { head('You hear'); const snd = (f.sounding && f.sounding.length) ? '♪ ' + f.sounding.join(', ') : 'nothing is sounding';
      for (const c of REC.chans) {
        if (c === 'ears') txt(`its ears: ${snd} · loudness ${f.loud}` + ((f.heard && f.heard.length) ? ` · a person says “${f.heard.join(' ')}”` : ''), (f.sounding && f.sounding.length) || (f.heard && f.heard.length) ? '#f0b429' : '#d8dde2');
        else if (c === 'house') txt(`the house: ${snd}`, (f.sounding && f.sounding.length) ? '#f0b429' : '#d8dde2');
        else if (c === 'voice') txt(f.said ? `its voice: 🗣 ${f.understood ? 'says “' + f.understood + '”' : 'a sound' + (f.own ? ', closest “' + f.own + '”' : '')}` : 'its voice: quiet now', f.said ? '#f0b429' : '#d8dde2');
        else if (c === 'mind') txt(`its inner sound${f.mindLoud != null ? ' · ' + f.mindLoud : ''}`, '#c9a8ff');
        else if (c === 'thought') txt((f.think && f.think.heard) ? `its thinking: 💭 ${f.think.line || 'now'}` : 'its thinking: silent now', (f.think && f.think.heard) ? '#c9a8ff' : '#d8dde2');
        else if (c === 'narrator') txt(REC.cap ? `the narrator: ${REC.cap.title}` : 'the narrator: between highlights', REC.cap ? '#f0b429' : '#d8dde2'); } }
    const ew = Math.round((tw - pad) / 2)''')

# 7. the real-time recorder follows the segments
rep(r'''        REC.on = false; await recLoadUnit(units[k]); REC.sched = 0; S.t = 0; lastShown = -1; apply(0); renderer.render(scene, camera); recDraw();
        REC.p0 = performance.now() + 300; REC.t0 = AC.currentTime + 0.3; REC.on = true; S.playing = true;
        while (!REC.stop && S.playing) { await new Promise(r => setTimeout(r, 250));
          const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `recording ${units.length > 1 ? `day ${k + 1} of ${units.length}: ` : ''}moment ${Math.floor(S.t) + 1} of ${S.ep.frames.length} · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; }
        await new Promise(r => setTimeout(r, 400));''',
r'''        REC.on = false; await recLoadUnit(units[k]); let plan = null; if (REC.hl) { plan = await hlPlan(units[k], S.ep.frames.length); if (!plan) { $('vidState').textContent = `no highlights made yet for ${units[k].self}: skipped`; continue; } }
        let si = 0; const seg = () => plan ? plan[si] : null, jump = i => { REC.p0 = performance.now() + 300 - i * MOMENT / REC.speed * 1000; REC.t0 = AC.currentTime + 0.3 - i * MOMENT / REC.speed; REC.sched = i; S.t = i; lastShown = -1; apply(i); REC.cap = seg();
          const sg = seg(); if (sg && sg.buf) { const src = AC.createBufferSource(); src.buffer = sg.buf; src.connect(REC.gain); src.start(AC.currentTime + 0.3); } };
        REC.sched = 0; jump(plan ? plan[0].i0 : 0); renderer.render(scene, camera); recDraw(); REC.on = true; S.playing = true;
        while (!REC.stop && S.playing) { await new Promise(r => setTimeout(r, 250));
          if (plan && S.t >= seg().i1 + 1) { si++; if (si >= plan.length) { S.playing = false; break; } REC.on = false; jump(seg().i0); REC.on = true; }
          const mm = Math.round((performance.now() - REC.t00) / 1000); $('vidState').textContent = `recording ${units.length > 1 ? `day ${k + 1} of ${units.length}: ` : ''}${plan ? `highlight ${seg().k} of ${seg().of}, ` : ''}moment ${Math.floor(S.t) + 1} of ${S.ep.frames.length} · ${Math.floor(mm / 60)}:${String(mm % 60).padStart(2, '0')}`; }
        REC.cap = null; await new Promise(r => setTimeout(r, 400));''')

open(P, 'w').write(s); print('applied', len(s))
