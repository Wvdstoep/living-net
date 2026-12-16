// a tiny static server for the 3D viewer (no dependencies), plus the lab desk:
// POST /api/lab {key, action, run, settings, name, until_toddler} drops a request into lab/inbox/ for lab/controller.py
// (in the workspace), which alone starts runs and writes the settings a run reads each day. Without the right key: refused.
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const root = __dirname, port = +process.env.PORT || 8080;
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.css': 'text/css', '.wav': 'audio/wav' };
const LAB = path.join(root, 'lab'), ACTIONS = ['apply', 'stop', 'new', 'continue', 'play', 'playstop'], CMDS = ['fwd', 'back', 'left', 'right', 'carry', 'free', 'light', 'say', 'follow', 'pause', 'quit'];
let tries = [];                                                   // wrong keys: at most 10 a minute
function labKey() { try { return fs.readFileSync(path.join(LAB, '.key'), 'utf8').trim(); } catch (e) { return ''; } }
function hashPw(pw, salt) { return crypto.scryptSync(String(pw), salt, 32).toString('hex'); }
function keyOk(given) {                                         // lab/.key holds either the first key, or scrypt:salt:hash of the person's own password
  const k = labKey(); if (!k || !given) return false;
  if (k.startsWith('scrypt:')) { const [, salt, h] = k.split(':'); return same(hashPw(given, salt), h); }
  return same(given, k); }
function same(a, b) { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); }
function send(res, code, obj) { res.writeHead(code, { 'Content-Type': 'application/json', 'Cache-Control': 'no-cache' }); res.end(JSON.stringify(obj)); }
function lab(req, res) {
  let body = '';
  req.on('data', c => { body += c; if (body.length > 8000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab key' }); }
    if (q.action === 'check') return send(res, 200, { ok: true });
    if (q.action === 'setpw') {                                    // the person's own password replaces the key; only its hash is kept
      const pw = String(q.newpw || ''); if (pw.length < 8 || pw.length > 200) return send(res, 400, { ok: false, error: 'the new password needs at least 8 characters' });
      const salt = crypto.randomBytes(16).toString('hex'), f = path.join(LAB, '.key');
      return fs.writeFile(f + '.tmp', 'scrypt:' + salt + ':' + hashPw(pw, salt) + '\n', err => err ? send(res, 500, { ok: false, error: 'could not save it' }) : fs.rename(f + '.tmp', f, e2 => e2 ? send(res, 500, { ok: false, error: 'could not save it' }) : send(res, 200, { ok: true, set: true }))); }
    if (q.action === 'cmd') {                                     // play mode: straight to the play session (school/play.py), no waiting for the lab desk
      if (!CMDS.includes(q.cmd)) return send(res, 400, { ok: false, error: 'unknown play command' });
      const c = { cmd: q.cmd, word: typeof q.word === 'string' ? q.word.slice(0, 20) : undefined, on: !!q.on };
      const f = path.join(LAB, 'play', 'in', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
      return fs.mkdir(path.join(LAB, 'play', 'in'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(c), err => send(res, err ? 500 : 200, { ok: !err }))); }
    if (!ACTIONS.includes(q.action)) return send(res, 400, { ok: false, error: 'unknown action' });
    const r = { action: q.action, run: typeof q.run === 'string' ? q.run.slice(0, 20) : undefined, name: typeof q.name === 'string' ? q.name.slice(0, 60) : undefined,
      until_toddler: !!q.until_toddler, settings: (q.settings && typeof q.settings === 'object') ? q.settings : {}, at: new Date().toISOString() };
    const f = path.join(LAB, 'inbox', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
    fs.mkdir(path.join(LAB, 'inbox'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(r), err => err ? send(res, 500, { ok: false, error: 'could not write the request' }) : send(res, 200, { ok: true, queued: r.action })));
  });
}
function highlights(req, res) {                                   // (16 Dec) {key, run, days:[1,2,..], force} -> lab/hl/in/ for lab/hl_worker.py: one DeepSeek call + voice a day, only on a person's word
  let body = '';
  req.on('data', c => { body += c; if (body.length > 8000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }
    const run = String(q.run || '').slice(0, 60), days = (Array.isArray(q.days) ? q.days : []).map(Number).filter(d => Number.isInteger(d) && d > 0 && d < 10000).slice(0, 400);
    if (!/^[\w.-]+$/.test(run) || !days.length) return send(res, 400, { ok: false, error: 'which life and days?' });
    const r = { run, days, force: !!q.force, at: new Date().toISOString() };
    const f = path.join(LAB, 'hl', 'in', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
    fs.mkdir(path.join(LAB, 'hl', 'in'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(r), err => err ? send(res, 500, { ok: false, error: 'could not write the request' }) : send(res, 200, { ok: true, queued: days.length })));
  });
}
function sound(req, res) {                                        // (16 Dec) {key, run, days, release} -> lab/hl/in/ for lab/hl_worker.py: the wav files of a finished life's day from the box, or their removal
  let body = '';
  req.on('data', c => { body += c; if (body.length > 8000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }
    const run = String(q.run || '').slice(0, 60), days = (Array.isArray(q.days) ? q.days : []).map(Number).filter(d => Number.isInteger(d) && d > 0 && d < 10000).slice(0, 60);
    if (!/^[\w.-]+$/.test(run) || !days.length) return send(res, 400, { ok: false, error: 'which life and days?' });
    const r = { kind: q.release ? 'release' : 'sound', run, days, at: new Date().toISOString() };
    const f = path.join(LAB, 'hl', 'in', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
    fs.mkdir(path.join(LAB, 'hl', 'in'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(r), err => err ? send(res, 500, { ok: false, error: 'could not write the request' }) : send(res, 200, { ok: true, queued: days.length })));
  });
}
http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p === '/') p = '/index.html'; if (p.endsWith('/')) p += 'index.html';   // (2026-12-13) /v2/ -> /v2/index.html
  if (p === '/api/lab') { if (req.method === 'POST') return lab(req, res); res.writeHead(405); return res.end('POST only'); }
  if (p === '/api/sound') { if (req.method === 'POST') return sound(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) the sound of a finished life, from the box for one video
  if (p === '/api/highlights') { if (req.method === 'POST') return highlights(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) the video panel asks for the highlights of chosen days
  const f = path.normalize(path.join(root, p));
  if (!f.startsWith(root) || f.endsWith('server.js') || p.split('/').some(s => s.startsWith('.')) || p.startsWith('/lab/inbox') || p.startsWith('/lab/done') || p.startsWith('/lab/play') || p.startsWith('/lab/hl')) { res.writeHead(404); return res.end('not found'); }
  fs.readFile(f, (err, buf) => {
    if (err) { res.writeHead(404); return res.end('not found'); }
    res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream', 'Cache-Control': p.startsWith('/vendor/') ? 'max-age=86400' : 'no-cache' });
    res.end(buf);
  });
}).listen(port, () => console.log('viewer on', port));
