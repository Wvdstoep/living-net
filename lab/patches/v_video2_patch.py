# viewer video export, part 2 (16 Dec, user's word mid-build): the network's telemetry drawn as a column beside the 3D view
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

rep('''<label><input type="checkbox" id="vidText" checked> day, clock and words written on the picture</label><br>''',
'''<label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label> <label><input type="checkbox" id="vidTele" checked> the network's telemetry beside it (eye, beliefs, feelings, decision, hand)</label><br>''')

rep('''  REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.speed = +$('vidSpeed').value; REC.text = $('vidText').checked;''',
'''  REC.chans = [...document.querySelectorAll('.vidCh:checked')].map(x => x.value); REC.speed = +$('vidSpeed').value; REC.text = $('vidText').checked; REC.tele = $('vidTele').checked; REC.imgs = {};''')

# the 3D picture takes the left part when the column is on
rep('''  S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(W, H, false); camera.aspect = W / H; camera.updateProjectionMatrix();''',
'''  REC.pw = REC.tele ? Math.round(W * 0.3) : 0; const W3 = W - REC.pw;
  S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(W3, H, false); camera.aspect = W3 / H; camera.updateProjectionMatrix();''')

rep('''function recDraw() {                                              // the 3D picture plus two lines of text on the export canvas
  const g = REC.g, cv = REC.cv; g.drawImage(renderer.domElement, 0, 0, cv.width, cv.height);''',
'''function recImg(key, b64) {                                      // its eye pictures (base64 png in the frame) as images, a few kept
  if (!b64) return null; const have = REC.imgs[key]; if (have) return have.ok ? have.img : (have.img.complete && have.img.naturalWidth ? (have.ok = true, have.img) : null);
  const ks = Object.keys(REC.imgs); if (ks.length > 12) delete REC.imgs[ks[0]];
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; REC.imgs[key] = { img, ok: false }; return null;
}
function recPanel(f) {                                            // the network's telemetry: the side panel of the player, drawn on the picture
  const g = REC.g, cv = REC.cv, x0 = cv.width - REC.pw, pw = REC.pw, W = S.data.world; let y = 0;
  g.fillStyle = '#111519'; g.fillRect(x0, 0, pw, cv.height); const fs = Math.max(9, Math.round(cv.height / 54)), lh = fs * 1.35, pad = Math.round(fs * 0.7), x = x0 + pad, tw = pw - 2 * pad;
  const txt = (t, c = '#d8dde2', bold = false) => { g.font = `${bold ? 600 : 400} ${fs}px system-ui, sans-serif`; g.fillStyle = c; g.textBaseline = 'top'; let s = String(t); while (s.length > 1 && g.measureText(s).width > tw) s = s.slice(0, -1); g.fillText(s, x, y); y += lh; };
  const head = t => { y += lh * 0.3; txt(t, '#f0b429', true); };
  const bar = (k, v, s, c, signed) => { g.font = `400 ${fs}px system-ui, sans-serif`; g.fillStyle = '#9aa3ab'; g.fillText(k, x, y); const bx = x + Math.round(tw * 0.34), bw = Math.round(tw * 0.42), by = y + Math.round(fs * 0.25), bh = Math.max(3, Math.round(fs * 0.55));
    g.fillStyle = '#242a30'; g.fillRect(bx, by, bw, bh); const vv = Math.max(-1, Math.min(1, v || 0)); g.fillStyle = c || '#5aa9e6';
    if (signed) g.fillRect(bx + bw / 2 + (vv < 0 ? vv * bw / 2 : 0), by, Math.abs(vv) * bw / 2, bh); else g.fillRect(bx, by, Math.max(0, vv) * bw, bh);
    g.fillStyle = '#d8dde2'; g.fillText(s, bx + bw + pad / 2, y); y += lh; };
  // eye and infrared
  const ew = Math.round((tw - pad) / 2), eh = Math.round(ew * 0.75); y = pad;
  const ie = recImg('e' + Math.floor(S.t), f.eye), ii = f.ir ? recImg('i' + Math.floor(S.t), f.ir) : null;
  g.fillStyle = '#000'; g.fillRect(x, y, ew, eh); g.fillRect(x + ew + pad, y, ew, eh); g.imageSmoothingEnabled = false;
  if (ie) g.drawImage(ie, x, y, ew, eh); if (ii) g.drawImage(ii, x + ew + pad, y, ew, eh); g.imageSmoothingEnabled = true; y += eh + 2;
  g.font = `400 ${Math.round(fs * 0.85)}px system-ui, sans-serif`; g.fillStyle = '#9aa3ab'; g.fillText('what its eyes get', x, y); g.fillText(f.ir ? 'infrared' : 'no infrared', x + ew + pad, y); y += lh;
  // state
  txt(f.driver === 'network' ? 'the network drives' : f.driver === 'self' ? (f.alone ? 'ALONE: its own commands move it' : 'put down: its own commands move it') : f.driver === 'random' ? 'random walker (yardstick)' : 'held by the person', f.driver === 'network' || f.driver === 'self' ? '#f0b429' : '#d8dde2');
  txt(`${f.closed ? 'eyes closed · ' : ''}${f.lit < 0.3 ? 'dark here' : 'lit here'} (${f.lit})${f.sees ? ' · in view: ' + f.sees : ''} · surprise ${f.surprise}`);
  (f.events || []).slice(0, 2).forEach(e => txt(e, '#50c070'));
  if (f.sounding && f.sounding.length) txt('♪ ' + f.sounding.join(', ') + ` · loudness ${f.loud}`, '#f0b429'); else txt(`loudness ${f.loud}`);
  if (f.heard && f.heard.length) txt(`a person says: “${f.heard.join(' ')}”`, '#bcd');
  head('Believes it is in'); f.roomBelief.forEach((p, r) => bar(W.rooms[r].name, p, (p * 100).toFixed(0) + '%', r === f.room ? '#50c070' : '#5aa9e6'));
  head('Expects to hear'); f.words.slice(0, 3).forEach(([w, p]) => bar(w, p, (p * 100).toFixed(0) + '%', w === f.sees ? '#50c070' : '#5aa9e6'));
  if (f.act) { head('Its commands'); bar('forward', f.act.fwd / 0.5, f.act.fwd.toFixed(2) + ' m', '#5aa9e6', true); bar('turn', f.act.turn / 45, f.act.turn.toFixed(0) + '°', '#5aa9e6', true); bar('press', f.act.press / 5, f.act.press.toFixed(1), f.act.press > 0 ? '#f0b429' : '#5aa9e6', true);
    if (f.act.posture != null) { bar('posture', f.act.posture, f.act.posture >= 0.5 ? 'stand' : 'sit', '#50c070'); bar('reach', f.act.reach, f.act.reach.toFixed(2)); bar('grasp', f.act.grasp / 5, f.act.grasp > 0 ? 'close' : 'open', f.act.grasp > 0 ? '#f0b429' : '#5aa9e6', true); } }
  if (f.sayP != null) { head('Voice'); txt(`wants to speak ${(f.sayP * 100).toFixed(0)}%` + (f.said ? (f.understood ? ` · 🗣 said “${f.understood}”` : ` · 🗣 spoke${f.own ? ', closest “' + f.own + '”' : ''}`) : '') + (f.why ? ` (${f.why})` : ''), f.said ? '#f0b429' : '#d8dde2');
    txt(`this movement is mine: ${f.agency == null ? '–' : (f.agency * 100).toFixed(0) + '%'}${f.mindLoud != null ? ' · inner sound ' + f.mindLoud : ''}${f.thoughtLoud != null ? ' · thinking ' + f.thoughtLoud : ''}`); }
  if (f.think) { const t = f.think; head('Thinking'); if (t.line) txt('💭 ' + t.line, '#c9a8ff'); txt(`thought ${t.steps} step(s)` + (t.vSay != null ? ` · say ${(t.vSay * 100).toFixed(0)}% vs quiet ${(t.vQuiet * 100).toFixed(0)}%` : '') + ((t.cands || []).length ? ` · ${t.cands.length} moves tried` : '')); }
  if (f.feel) { const nm = ['need D', 'contact S', 'activation A', 'goal g', 'pain P', 'boredom B', 'hunger H', 'stress T', 'weakness W', 'satisfaction Z', 'tiredness Y', 'learning L'], col = ['#e0604a', '#5aa9e6', '#e0a030', '#a678f0', '#ff3030', '#888', '#f08030', '#d03060', '#707090', '#50c070', '#6080c0', '#f0d040'];
    head('How it feels' + (f.energy != null ? ` · energy ${f.energy.toFixed(2)} rest ${(f.rest ?? 0).toFixed(2)}` : '')); f.feel.slice(0, 12).forEach((v, j) => bar(nm[j], v, v.toFixed(2), col[j]));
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
function recDraw() {                                              // the 3D picture, the telemetry column and two lines of text on the export canvas
  const g = REC.g, cv = REC.cv; g.drawImage(renderer.domElement, 0, 0, cv.width - REC.pw, cv.height);
  if (REC.pw && S.ep) { const f = S.ep.frames[Math.min(S.ep.frames.length - 1, Math.floor(S.t))]; if (f) try { recPanel(f); } catch (e) {} }''')
open(p, 'w').write(s)
print('video2 patch ok')
