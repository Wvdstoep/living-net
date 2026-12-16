# viewer video export, part 4 (user's word): a shape choice. 16:9 (YouTube) = telemetry left and right, the 3D room in the centre;
# 9:16 (Shorts, TikTok) = telemetry above and under; 'as shown' = one column at the right. The telemetry flows into columns.
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

# UI: shape + size
rep('''      size <select id="vidSize"><option value="1280x720" selected>1280×720</option><option value="1920x1080">1920×1080</option><option value="0">as shown</option></select>''',
'''      shape <select id="vidShape"><option value="16:9" selected>16:9 YouTube: telemetry left and right, the room in the centre</option><option value="9:16">9:16 Shorts / TikTok: telemetry above and under</option><option value="1:1">1:1 square: telemetry above and under</option><option value="shown">as shown: one column at the right</option></select>
      size <select id="vidSize"><option value="720" selected>720p</option><option value="1080">1080p</option></select>''')

# layout at the start of a recording
rep('''  const size = $('vidSize').value; const r = host.getBoundingClientRect(); const [W, H] = size === '0' ? [Math.round(r.width), Math.round(r.height)] : size.split('x').map(Number);''',
'''  const r = host.getBoundingClientRect(); REC.lay = recLayout($('vidShape').value, +$('vidSize').value, REC.tele, r.width / Math.max(1, r.height)); const W = REC.lay.w, H = REC.lay.h;''')
rep('''  REC.pw = REC.tele ? Math.round(W * 0.3) : 0; const W3 = W - REC.pw;
  S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(W3, H, false); camera.aspect = W3 / H; camera.updateProjectionMatrix();''',
'''  const V = REC.lay.v; S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(V.w, V.h, false); camera.aspect = V.w / V.h; camera.updateProjectionMatrix();''')

# the panel: flows into columns inside a given rectangle, part 'a' (eye, state, beliefs, commands) / 'b' (voice, thinking, feelings, decision, body) / 'all'
i0 = s.index('function recPanel(f) {'); i1 = s.index('function recDraw() {')
s = s[:i0] + r'''function recLayout(shape, size, tele, shownAspect) {       // where the room and the telemetry go on the picture
  let W, H; if (shape === '16:9') { H = size; W = Math.round(size * 16 / 9); } else if (shape === '9:16') { W = size; H = Math.round(size * 16 / 9); } else if (shape === '1:1') { W = H = Math.round(size * 1.5); } else { H = size; W = Math.round(size * shownAspect / 2) * 2; }
  if (!tele) return { w: W, h: H, v: { x: 0, y: 0, w: W, h: H }, panels: [] };
  if (shape === '16:9') { const pw = Math.round(W * 0.21); return { w: W, h: H, v: { x: pw, y: 0, w: W - 2 * pw, h: H }, panels: [{ x: 0, y: 0, w: pw, h: H, part: 'a' }, { x: W - pw, y: 0, w: pw, h: H, part: 'b' }] }; }
  if (shape === '9:16' || shape === '1:1') { const vh = Math.round(W * (shape === '1:1' ? 0.56 : 0.72)), ph = Math.round((H - vh) / 2); return { w: W, h: H, v: { x: 0, y: ph, w: W, h: vh }, panels: [{ x: 0, y: 0, w: W, h: ph, part: 'a' }, { x: 0, y: ph + vh, w: W, h: H - ph - vh, part: 'b' }] }; }
  const pw = Math.round(W * 0.3); return { w: W, h: H, v: { x: 0, y: 0, w: W - pw, h: H }, panels: [{ x: W - pw, y: 0, w: pw, h: H, part: 'all' }] };
}
function recPanel(f, R) {                                         // the network's telemetry (the side panel of the player) drawn into the rectangle R, flowing into columns
  const g = REC.g, W = S.data.world, part = R.part; g.fillStyle = '#111519'; g.fillRect(R.x, R.y, R.w, R.h);
  const wide = R.w > R.h * 1.6, ncol = wide ? (R.w > 1500 ? 4 : 3) : 1, cw = Math.floor(R.w / ncol);
  const fs = Math.max(9, Math.min(22, Math.round(Math.min(cw / 22, R.h / (wide ? 22 : 54))))), lh = fs * 1.35, pad = Math.round(fs * 0.7), tw = cw - 2 * pad; let col = 0, x = R.x + pad, y = R.y + pad, done = false;
  const nl = h => { if (y + h > R.y + R.h - pad / 2) { col++; if (col >= ncol) { done = true; return false; } x = R.x + pad + col * cw; y = R.y + pad; } return true; };
  const txt = (t, c = '#d8dde2', bold = false) => { if (done || !nl(lh)) return; g.font = `${bold ? 600 : 400} ${fs}px system-ui, sans-serif`; g.fillStyle = c; g.textBaseline = 'top'; let s = String(t); while (s.length > 1 && g.measureText(s).width > tw) s = s.slice(0, -1); g.fillText(s, x, y); y += lh; };
  const head = t => { if (done) return; y += lh * 0.3; txt(t, '#f0b429', true); };
  const bar = (k, v, sv, c, signed) => { if (done || !nl(lh)) return; g.font = `400 ${fs}px system-ui, sans-serif`; g.fillStyle = '#9aa3ab'; g.fillText(k, x, y); const bx = x + Math.round(tw * 0.36), bw = Math.round(tw * 0.4), by = y + Math.round(fs * 0.25), bh = Math.max(3, Math.round(fs * 0.55));
    g.fillStyle = '#242a30'; g.fillRect(bx, by, bw, bh); const vv = Math.max(-1, Math.min(1, v || 0)); g.fillStyle = c || '#5aa9e6';
    if (signed) g.fillRect(bx + bw / 2 + (vv < 0 ? vv * bw / 2 : 0), by, Math.abs(vv) * bw / 2, bh); else g.fillRect(bx, by, Math.max(0, vv) * bw, bh);
    g.fillStyle = '#d8dde2'; g.fillText(sv, bx + bw + pad / 2, y); y += lh; };
  const partA = part === 'a' || part === 'all', partB = part === 'b' || part === 'all';
  if (partA) {
    const ew = Math.round((tw - pad) / 2), eh = Math.round(ew * 0.75); if (nl(eh + lh + 2)) {
      const ie = recImg('e' + Math.floor(S.t), f.eye), ii = f.ir ? recImg('i' + Math.floor(S.t), f.ir) : null;
      g.fillStyle = '#000'; g.fillRect(x, y, ew, eh); g.fillRect(x + ew + pad, y, ew, eh); g.imageSmoothingEnabled = false;
      if (ie) g.drawImage(ie, x, y, ew, eh); if (ii) g.drawImage(ii, x + ew + pad, y, ew, eh); g.imageSmoothingEnabled = true; y += eh + 2;
      g.font = `400 ${Math.round(fs * 0.85)}px system-ui, sans-serif`; g.fillStyle = '#9aa3ab'; g.fillText('what its eyes get', x, y); g.fillText(f.ir ? 'infrared' : 'no infrared', x + ew + pad, y); y += lh; }
    txt(f.driver === 'network' ? 'the network drives' : f.driver === 'self' ? (f.alone ? 'ALONE: its own commands move it' : 'put down: its own commands move it') : f.driver === 'random' ? 'random walker (yardstick)' : 'held by the person', f.driver === 'network' || f.driver === 'self' ? '#f0b429' : '#d8dde2');
    txt(`${f.closed ? 'eyes closed · ' : ''}${f.lit < 0.3 ? 'dark here' : 'lit here'} (${f.lit})${f.sees ? ' · in view: ' + f.sees : ''} · surprise ${f.surprise}`);
    (f.events || []).slice(0, 2).forEach(e => txt(e, '#50c070'));
    if (f.sounding && f.sounding.length) txt('♪ ' + f.sounding.join(', ') + ` · loudness ${f.loud}`, '#f0b429'); else txt(`loudness ${f.loud}`);
    if (f.heard && f.heard.length) txt(`a person says: “${f.heard.join(' ')}”`, '#bcd');
    head('Believes it is in'); f.roomBelief.forEach((p, r) => bar(W.rooms[r].name, p, (p * 100).toFixed(0) + '%', r === f.room ? '#50c070' : '#5aa9e6'));
    head('Expects to hear'); f.words.slice(0, 3).forEach(([w, p]) => bar(w, p, (p * 100).toFixed(0) + '%', w === f.sees ? '#50c070' : '#5aa9e6'));
    if (f.act) { head('Its commands'); bar('forward', f.act.fwd / 0.5, f.act.fwd.toFixed(2) + ' m', '#5aa9e6', true); bar('turn', f.act.turn / 45, f.act.turn.toFixed(0) + '°', '#5aa9e6', true); bar('press', f.act.press / 5, f.act.press.toFixed(1), f.act.press > 0 ? '#f0b429' : '#5aa9e6', true);
      if (f.act.posture != null) { bar('posture', f.act.posture, f.act.posture >= 0.5 ? 'stand' : 'sit', '#50c070'); bar('reach', f.act.reach, f.act.reach.toFixed(2)); bar('grasp', f.act.grasp / 5, f.act.grasp > 0 ? 'close' : 'open', f.act.grasp > 0 ? '#f0b429' : '#5aa9e6', true); } }
  }
  if (partB) {
    if (f.sayP != null) { head('Voice'); txt(`wants to speak ${(f.sayP * 100).toFixed(0)}%` + (f.said ? (f.understood ? ` · 🗣 said “${f.understood}”` : ` · 🗣 spoke${f.own ? ', closest “' + f.own + '”' : ''}`) : '') + (f.why ? ` (${f.why})` : ''), f.said ? '#f0b429' : '#d8dde2');
      txt(`this movement is mine: ${f.agency == null ? '–' : (f.agency * 100).toFixed(0) + '%'}${f.mindLoud != null ? ' · inner sound ' + f.mindLoud : ''}${f.thoughtLoud != null ? ' · thinking ' + f.thoughtLoud : ''}`); }
    if (f.think) { const t = f.think; head('Thinking'); if (t.line) txt('💭 ' + t.line, '#c9a8ff'); txt(`thought ${t.steps} step(s)` + (t.vSay != null ? ` · say ${(t.vSay * 100).toFixed(0)}% vs quiet ${(t.vQuiet * 100).toFixed(0)}%` : '') + ((t.cands || []).length ? ` · ${t.cands.length} moves tried` : '')); }
    if (f.feel) { const nm = ['need D', 'contact S', 'activation A', 'goal g', 'pain P', 'boredom B', 'hunger H', 'stress T', 'weakness W', 'satisfaction Z', 'tiredness Y', 'learning L'], col9 = ['#e0604a', '#5aa9e6', '#e0a030', '#a678f0', '#ff3030', '#888', '#f08030', '#d03060', '#707090', '#50c070', '#6080c0', '#f0d040'];
      head('How it feels' + (f.energy != null ? ` · energy ${f.energy.toFixed(2)} rest ${(f.rest ?? 0).toFixed(2)}` : '')); f.feel.slice(0, 12).forEach((v, j) => bar(nm[j], v, v.toFixed(2), col9[j]));
      const ev = Object.entries(f.feelEv || {}).filter(([k, v]) => v && k !== 'frozen' && k !== 'E' && k !== 'R').map(([k, v]) => k + (typeof v === 'number' && v !== 1 ? ' ' + v.toFixed(2) : '')); if (ev.length) txt('moved by: ' + ev.join(', '), '#9aa3ab'); }
    if (f.dec) { const d = f.dec, e = f.exe || {}, pl = d.plan || {}; head('Decision'); txt(`${d.free ? 'free to act' : 'held'} · speak ${(d.p * 100).toFixed(0)}%${d.u != null ? ', urge ' + (d.u * 100).toFixed(0) + '%' : ''}${d.why ? ', because: ' + d.why : ''}${pl.steps ? ' · thought ' + pl.steps : ''}`);
      if (e.cmd) txt(`did: forward ${e.cmd[0]} m, turn ${e.cmd[1]}°${e.cmd[2] ? ', pressed' : ''}${e.said ? ', spoke' + (e.word ? ' “' + e.word + '”' : '') : ', silent'}`); }
    if (f.hand || f.life9) { const hd = f.hand || {}, l9 = f.life9 || {}, pg = l9.progress9, sp = l9.speech9, fm = l9.family9, who = ['mummy', 'daddy', 'someone', 'nobody']; head('Body and life 9');
      if (f.hand) txt(`hand: ${hd.posture < 0.5 ? 'sitting' : 'standing'}${hd.held ? ', holding ' + hd.held : ''}${hd.reach ? ', reaching ' + hd.reach.toFixed(2) : ''}${hd.grasp ? ', grasp closed' : ''}${hd.contact ? ', contact' : ''}`, hd.held ? '#f0b429' : '#d8dde2');
      if (pg) txt(`attends to ${pg.key || 'nothing'}${pg.err != null ? ', error ' + pg.err.toFixed(2) : ''}, learning ${pg.learn.toFixed(2)}`);
      if (sp) txt(`voice near it: ${who[sp.who] || 'nobody'}${sp.turn === 1 ? ' speaking' : ''}${sp.kind ? ' (' + sp.kind + ')' : ''}`);
      if (l9.drives) txt('drives: ' + (Object.entries(l9.drives).map(([k, v]) => k + ' ' + v.toFixed(2)).join(', ') || 'none') + (l9.want ? ' · want ' + (typeof l9.want === 'string' ? l9.want : JSON.stringify(l9.want)) : ''));
      if (fm) txt(`the person: ${fm.routine || 'idle'}${fm.held ? ', holds ' + fm.held : ''}${fm.look ? ', looks at ' + fm.look : ''}`); }
  }
}
''' + s[i1:]

# recDraw: the room in its rectangle, the panels, the two text lines on the room
rep('''  const g = REC.g, cv = REC.cv; g.drawImage(renderer.domElement, 0, 0, cv.width - REC.pw, cv.height);
  if (REC.pw && S.ep) { const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) try { recPanel(f); } catch (e) {} }''',
'''  const g = REC.g, cv = REC.cv, V = REC.lay.v; g.fillStyle = '#0c0f12'; g.fillRect(0, 0, cv.width, cv.height); g.drawImage(renderer.domElement, V.x, V.y, V.w, V.h);
  if (S.ep && REC.lay.panels.length) { const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) for (const R of REC.lay.panels) try { recPanel(f, R); } catch (e) {} }''')
rep('''  const [a, b] = recTitle(f); const fs = Math.round(cv.height / 36); g.font = `600 ${fs}px system-ui, sans-serif`; g.textBaseline = 'top';
  const pad = Math.round(fs * 0.5); const w = Math.max(g.measureText(a).width, b ? g.measureText(b).width : 0) + pad * 2;
  g.fillStyle = 'rgba(16,20,24,0.78)'; g.fillRect(pad, pad, w, (b ? 2.3 : 1.3) * fs + pad); g.fillStyle = '#f2f2f2'; g.fillText(a, pad * 2, pad * 1.5);
  if (b) { g.fillStyle = f.said ? '#f0b429' : '#bcd'; g.fillText(b, pad * 2, pad * 1.5 + fs * 1.1); }''',
'''  const [a, b] = recTitle(f); const fs = Math.max(10, Math.round(Math.min(V.h / 30, V.w / 48))); g.font = `600 ${fs}px system-ui, sans-serif`; g.textBaseline = 'top';
  const pad = Math.round(fs * 0.5); const w = Math.min(V.w - 2 * pad, Math.max(g.measureText(a).width, b ? g.measureText(b).width : 0) + pad * 2);
  g.fillStyle = 'rgba(16,20,24,0.78)'; g.fillRect(V.x + pad, V.y + pad, w, (b ? 2.3 : 1.3) * fs + pad); g.fillStyle = '#f2f2f2'; g.fillText(a, V.x + pad * 2, V.y + pad * 1.5, w - pad * 2);
  if (b) { g.fillStyle = f.said ? '#f0b429' : '#bcd'; g.fillText(b, V.x + pad * 2, V.y + pad * 1.5 + fs * 1.1, w - pad * 2); }''')
open(p, 'w').write(s)
print('video4 patch ok')
