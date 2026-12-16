"""build_ui.py - makes ui/index.html from the viewer's index.html (the same 3D home), with the caregiver panel in place of play mode.
Run again after the viewer changes: python3 build_ui.py"""
import os, re
APP = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(APP, '..', 'viewer', 'index.html'); DST = os.path.join(APP, 'ui', 'index.html')
s = open(SRC).read()

def cut(s, a, b, new):
    i = s.index(a); j = s.index(b, i); return s[:i] + new + s[j:]

s = s.replace('living-net — its life in 3D', 'living-net — you are the caregiver')
s = re.sub(r'<div class="sub" style="margin-bottom:6px"><a href="/v2/".*?</div>\n', '', s, count=1, flags=re.S)
s = s.replace('</style>', '#tabTests,#tabLab,#tabs a{display:none} #playp{width:470px} #playp .tg{display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;font-size:12px;margin:6px 0} #playp .tg label{display:flex;gap:6px;align-items:center} #playp input[type=number]{width:64px} #playp .st{font-size:12px;color:var(--dim);margin:4px 0} #playp .days button{margin:2px;padding:2px 6px;font-size:11px}\n</style>', 1)

PANEL = r'''const playKeyFor = () => null;   // (caregiver) no kept-self play buttons here
let PL = { on: false, seq: 0, timer: null, state: null, frames: [], mic: null, idx: [], idxT: 0, watching: null };
const KEY = () => localStorage.getItem('labKey') || '';
async function api(body) { const key = KEY(); if (!key) { playMsg('enter the lab password first'); return { ok: false }; }
  try { return await (await fetch('api/cmd', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key, ...body }) })).json(); } catch (e) { return { ok: false, error: 'no connection' }; } }
function playMsg(t) { const el = $('cgMsg'); if (el) el.textContent = t; }
const cmd = (c, extra) => api({ cmd: c, ...(extra || {}) }).then(j => { if (!j.ok) playMsg('refused: ' + (j.error || '')); else playMsg(''); });
const setT = (k, v) => cmd('set', { key2: k, value: v });
let cgBuilt = false, cgWords = '';
function playDraw() {
  const st = PL.state || {}, alive = ['living', 'paused', 'night', 'loading'].includes(st.state), free = st.driver === 'self', T = st.toggles || {};
  if (!cgBuilt) {
    $('playp').innerHTML = `<b>🧑‍🍼 You are the caregiver</b> <span class="note" id="cgHead"></span>
      <div class="row"><input type="password" id="cgKey" placeholder="lab password" style="width:140px" value="${KEY()}"><button id="cgKeySave">use</button><span id="cgMsg" class="note"></span></div>
      <div class="st" id="cgStatus"></div>
      <div class="row" style="gap:12px;align-items:flex-start"><div class="pad"><span></span><button id="plF" title="forward (↑ / W)">↑</button><span></span><button id="plL" title="turn left (← / A)">↶</button><button id="plB" title="back (↓ / S)">↓</button><button id="plR" title="turn right (→ / D)">↷</button></div>
      <div><button id="plCarry"></button> <button id="plLight">Light here</button><br><button id="cgPlay" class="go"></button> <button id="cgEnd">End the day now</button> <button class="stop" id="cgQuit">End session</button><br>
      <button id="cgMic">🎙 microphone off</button> <span id="cgLevel" class="note"></span></div></div>
      <div class="note" id="cgDrive" style="margin-top:4px"></div>
      <div class="note">say a recorded word to it:</div><div class="words" id="cgWords"></div>
      <div class="tg" id="cgT">
        <label><input type="checkbox" data-t="house"> the house fills idle moments (visits, alone stretches)</label>
        <label>alone stretch <input type="number" data-n="alone" min="0" max="300" step="10"> moments</label>
        <label><input type="checkbox" data-t="family"> the family is home</label>
        <label><input type="checkbox" data-t="variations"> broken switches / shut doors</label>
        <label><input type="checkbox" data-t="night"> night: it learns from the day</label>
        <label>night steps <input type="number" data-n="night_steps" min="2" max="200"></label>
        <label>moments a day <input type="number" data-n="moments" min="200" max="3000" step="100"></label>
        <label><input type="checkbox" data-t="beside"> allow the night beside a life run (memory!)</label></div>
      <div class="note" id="cgDaysT">lived days here:</div><div class="days" id="cgDays"></div>
      <div class="log" id="cgLog"></div>`;
    cgBuilt = true;
    $('cgKeySave').onclick = async () => { localStorage.setItem('labKey', $('cgKey').value.trim()); const j = await api({ cmd: 'check' }); playMsg(j.ok ? 'password ok' : 'refused: ' + (j.error || '')); };
    $('plF').onclick = () => cmd('fwd'); $('plB').onclick = () => cmd('back'); $('plL').onclick = () => cmd('left'); $('plR').onclick = () => cmd('right');
    $('plCarry').onclick = () => cmd((PL.state || {}).driver === 'self' ? 'carry' : 'free'); $('plLight').onclick = () => cmd('light');
    $('cgPlay').onclick = () => cmd((PL.state || {}).running ? 'pause' : 'play'); $('cgEnd').onclick = () => { if (confirm('End the day now? The night follows (if on) and a new day begins.')) cmd('endday'); };
    $('cgQuit').onclick = () => { if (confirm('End the session? The day so far is kept and the self is saved.')) cmd('quit'); };
    $('cgMic').onclick = () => PL.mic ? micOff() : micOn();
    $('cgT').querySelectorAll('[data-t]').forEach(c => c.onchange = e => setT(c.dataset.t, e.target.checked));
    $('cgT').querySelectorAll('[data-n]').forEach(c => c.onchange = e => setT(c.dataset.n, +e.target.value));
  }
  $('cgHead').textContent = alive ? `day ${st.day} · a copy of ${String(st.self_from || '').split('/').slice(-2, -1)[0] || 'the self'} (${st.age} days old)` : (st.state === 'ended' ? 'the session ended' : st.state === 'refused' || st.state === 'failed' ? 'could not start: ' + (st.error || '') : 'no session (start it from the workspace: sh caregiver/start.sh)');
  if (alive) {
    const h = st.hour == null ? '' : `${String(Math.floor(st.hour)).padStart(2, '0')}:${String(Math.round((st.hour % 1) * 60)).padStart(2, '0')}`;
    $('cgStatus').innerHTML = `<b>${st.state === 'night' ? '🌙 night: it learns' : st.running ? '▶ living' : '⏸ paused'}</b> · moment ${st.moments} of ${st.of} · ${h} · it spoke ${st.talk ? st.talk.said : '–'}× (understood ${st.talk ? st.talk.understood : '–'}) · you spoke ${st.talk ? st.talk.youSpoke : '–'} moments${st.life ? ' · <b style="color:#f0b429">a life run is alive on this pod</b>' : ''} · ${st.free} MB free`;
    $('plCarry').textContent = free ? 'Pick it up' : 'Put it down'; $('plCarry').classList.toggle('on', !free);
    $('cgPlay').textContent = st.running ? 'Pause' : 'Play'; $('cgPlay').disabled = st.state === 'night';
    $('cgDrive').innerHTML = st.state === 'night' ? 'the night: its learning steps run, then the next day begins' : free ? '<b style="color:var(--accent)">Put down: its own commands move it now</b>' + (st.segment ? ' · the house is busy with it' : '') : (st.segment ? 'the house carries it now (your key takes over)' : 'You carry it: one key = one step; stand still and the house may take over after a while');
    const ws = (st.words || []).join(','); if (ws !== cgWords) { cgWords = ws; $('cgWords').innerHTML = (st.words || []).map(w => `<button data-w="${w}">${w}</button>`).join(''); $('cgWords').querySelectorAll('[data-w]').forEach(b => b.onclick = () => cmd('say', { word: b.dataset.w })); }
    const act = document.activeElement;
    $('cgT').querySelectorAll('[data-t]').forEach(c => { if (c !== act) c.checked = !!T[c.dataset.t]; });
    $('cgT').querySelectorAll('[data-n]').forEach(c => { if (c !== act && T[c.dataset.n] != null) c.value = T[c.dataset.n]; });
  } else { $('cgStatus').innerHTML = st.state === 'loading' ? 'a session is starting: it copies and loads the self (about half a minute)' : `<div style="line-height:1.9"><button class="go" id="cgStart">Start a session</button> <span class="note">it goes on with its own copy; the first time it takes the newest self of the life the lab points at (about half a minute)</span><br>
      <label><input type="checkbox" id="cgSNight"> night on: it learns from each day</label> &nbsp; <label><input type="checkbox" id="cgSBeside" checked> beside a life run (memory!)</label> &nbsp; <label><input type="checkbox" id="cgSFresh"> fresh: the life's newest self again, its days with you left behind</label> &nbsp; moments a day <input type="number" id="cgSMom" value="1000" style="width:60px"></div>`; $('cgDrive').textContent = '';
    if ($('cgStart')) $('cgStart').onclick = () => { cmd('start', { night: $('cgSNight').checked, beside: $('cgSBeside').checked, fresh: $('cgSFresh').checked, moments: +$('cgSMom').value || 1000 }); playMsg('asked the pod to start a session…'); }; }
  $('cgLog').textContent = (st.log || []).slice().reverse().join('\n');
}
async function daysList() {
  try { PL.idx = await (await fetch('data/index.json?' + Date.now())).json(); } catch (e) { PL.idx = []; }
  const el = $('cgDays'); if (!el) return;
  el.innerHTML = PL.idx.slice().reverse().map(d => `<button data-d="${d.day}" title="${d.moments} moments · it spoke ${d.said}× · understood ${d.understood} · you spoke ${d.youSpoke} · night ${d.night === true ? 'kept' : d.night === false ? 'undone' : 'none'}">day ${d.day}</button>`).join('') + (PL.watching ? ' <button id="cgBack" class="go">back to now</button>' : '');
  el.querySelectorAll('[data-d]').forEach(b => b.onclick = () => watchDay(+b.dataset.d));
  if ($('cgBack')) $('cgBack').onclick = () => { PL.watching = null; PL.seq = 0; PL.frames = []; S.data = null; daysList(); };
}
async function watchDay(day) {
  let d; try { d = await (await fetch(`days/day-${String(day).padStart(3, '0')}.json?` + Date.now())).json(); } catch (e) { playMsg('that day is not reachable from here'); return; }
  PL.watching = day; S.data = d; buildWorld(d.world); S.ep = d.episodes[0]; soundNote(); buildMarks(S.ep); S.t = 0; S.playing = true; $('play').textContent = 'Pause'; $('time').max = S.ep.frames.length - 1; lastShown = -1; buildTrail(S.ep); buildOwn(S.ep); daysList();
}
async function playPoll() {
  try { PL.state = await (await fetch('data/state.json?' + Date.now())).json(); } catch (e) { PL.state = null; }
  const st = PL.state || {};
  if (Date.now() - PL.idxT > 30000) { PL.idxT = Date.now(); daysList(); }
  if (!PL.watching && ['living', 'paused', 'night'].includes(st.state)) {
    if (!S.data || !S.data.play) { try { const w = await (await fetch('data/world.json?' + Date.now())).json(); S.data = { play: true, world: w.world, age_days: w.age_days, self: w.self || 'caregiver', episodes: [] }; buildWorld(w.world); PL.frames = []; PL.seq = 0; } catch (e) {} }
    try { const t = await (await fetch('data/tail.json?' + Date.now())).json(); const nw = t.frames.filter(f => f.seq > PL.seq);
      if (nw.length) { PL.seq = nw[nw.length - 1].seq; PL.frames.push(...nw); PL.frames = PL.frames.slice(-400);
        if (!S.ep || S.ep.kind !== 'play') { S.ep = { kind: 'play', talk: true, title: 'You are the caregiver', frames: PL.frames }; S.data.episodes = [S.ep]; }
        S.ep.frames = PL.frames; $('time').max = PL.frames.length - 1; buildTrail(S.ep); buildOwn(S.ep); S.t = PL.frames.length - 1; S.playing = false; lastShown = -1;
        const v = nw.filter(f => f.voice).pop(); if (v && S.sound !== 'off') playB64(v.voice); } } catch (e) {}
  }
  playDraw(); }
function playMode(on) {
  PL.on = on; $('playp').classList.toggle('show', on); $('legend').style.display = on ? 'none' : ''; clearInterval(PL.timer); clearInterval(liveT);
  if (on) { $('sound').value = 'voice'; S.sound = 'voice'; S.liveName = null; $('liveInfo').innerHTML = 'Its days with you: recorded like a life, trained at night when the night is on.'; playPoll(); PL.timer = setInterval(playPoll, 600); }
}
// ---- your voice: the microphone -> 16 kHz int16 half-seconds -> api/mic -> its ears
async function micOn() {
  const key = KEY(); if (!key) { playMsg('enter the lab password first'); return; }
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); } catch (e) { playMsg('no microphone: ' + e.message); return; }
  const ac = new AudioContext(); const src = ac.createMediaStreamSource(stream); const proc = ac.createScriptProcessor(4096, 1, 1); const mute = ac.createGain(); mute.gain.value = 0;
  const rate = ac.sampleRate; let buf = [], acc = 0, level = 0;
  const flush = () => { const n = buf.reduce((a, b) => a + b.length, 0); if (!n) return; const all = new Float32Array(n); let o = 0; for (const b of buf) { all.set(b, o); o += b.length; } buf = []; acc = 0;
    const ratio = rate / 16000, m = Math.floor(n / ratio), out = new Int16Array(m); let pk = 0;
    for (let i = 0; i < m; i++) { const a0 = Math.floor(i * ratio), a1 = Math.max(a0 + 1, Math.floor((i + 1) * ratio)); let sum = 0; for (let j = a0; j < a1 && j < n; j++) sum += all[j]; const v = Math.max(-1, Math.min(1, sum / (a1 - a0))); out[i] = v * 32767; pk = Math.max(pk, Math.abs(v)); }
    level = pk; $('cgLevel').textContent = pk > 0.05 ? '●'.repeat(Math.min(8, Math.round(pk * 10))) : '·';
    fetch('api/mic', { method: 'POST', headers: { 'x-key': key, 'Content-Type': 'application/octet-stream' }, body: out.buffer }).catch(() => {}); };
  proc.onaudioprocess = e => { const x = e.inputBuffer.getChannelData(0); buf.push(Float32Array.from(x)); acc += x.length; if (acc >= rate * 0.5) flush(); };
  src.connect(proc); proc.connect(mute); mute.connect(ac.destination);
  PL.mic = { stream, ac, proc }; $('cgMic').textContent = '🎙 microphone ON (it hears you)'; $('cgMic').classList.add('on'); playMsg('');
}
function micOff() { try { PL.mic.proc.disconnect(); PL.mic.stream.getTracks().forEach(t => t.stop()); PL.mic.ac.close(); } catch (e) {} PL.mic = null; $('cgMic').textContent = '🎙 microphone off'; $('cgMic').classList.remove('on'); $('cgLevel').textContent = ''; }
document.addEventListener('keydown', e => {
  if (!PL.on || !PL.state || !['living', 'paused'].includes(PL.state.state) || (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName))) return;
  const k = { ArrowUp: 'fwd', w: 'fwd', W: 'fwd', ArrowDown: 'back', s: 'back', S: 'back', ArrowLeft: 'left', a: 'left', A: 'left', ArrowRight: 'right', d: 'right', D: 'right' }[e.key];
  if (k) { e.preventDefault(); cmd(k); } });
'''
s = cut(s, 'let PL = {', 'async function liveRefresh()', PANEL)
BOOT = r'''$('selfSel').innerHTML = '<option value="play">🧑‍🍼 you are the caregiver (live)</option>'; $('selfSel').value = 'play'; playMode(true);
'''
s = cut(s, "const list = await (await fetch('data/index.json')).json();", '</script>', BOOT)
# the old play helpers at the top that call the lab api
s = re.sub(r'let SELVES = \[\];.*?\n', '\n', s, count=1)
s = re.sub(r'function playKeyFor\(.*?\n', '\n', s, count=1)
s = re.sub(r'async function startPlay\(.*?\n', '\n', s, count=1)
os.makedirs(os.path.dirname(DST), exist_ok=True); open(DST, 'w').write(s)
print('ui/index.html written', len(s), 'bytes; leftovers:', [k for k in ('playKeyFor', 'startPlay', 'SELVES', 'data/play/', 'api/lab') if k in s])
