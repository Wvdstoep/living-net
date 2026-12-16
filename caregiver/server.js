// the caregiver app (15 Dec 2026): a static server for the 3D home + the caregiver panel, and the bridge to caregiver.py:
//   POST /api/cmd  {key, cmd, ...}        -> io/in/<ts>.json     (caregiver.py reads and removes them)
//   POST /api/mic  (body: int16 16 kHz)   -> io/mic/<ts>.pcm     (your voice, half-second pieces; header x-key)
//   GET  /data/*  state.json, tail.json, world.json, index.json, log.json (written by caregiver.py)
//   GET  /days/day-NNN.json  a lived day's frames from /app/local/runs/caregiver/live (if this container sees it)
//   GET  /vendor/*  three.js from the viewer
// The key is the lab password (viewer/lab/.key: first key or scrypt:salt:hash), the same as the lab desk. No dependencies.
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const root = __dirname, port = +process.env.PORT || 8080;
const UI = path.join(root, 'ui'), DATA = path.join(root, 'data'), IO = path.join(root, 'io'), VENDOR = path.join(root, '..', 'viewer', 'vendor');
const LOCAL = process.env.CAREGIVER_LOCAL || '/app/local/runs/caregiver';
const KEYF = path.join(root, '..', 'viewer', 'lab', '.key');
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.css': 'text/css', '.wav': 'audio/wav' };
const CMDS = ['start', 'fwd', 'back', 'left', 'right', 'carry', 'free', 'light', 'say', 'pause', 'play', 'endday', 'quit', 'set'];
const SETKEYS = ['moments', 'house', 'alone', 'family', 'variations', 'night', 'beside', 'night_steps'];
let tries = [];
function labKey() { try { return fs.readFileSync(KEYF, 'utf8').trim(); } catch (e) { return ''; } }
function hashPw(pw, salt) { return crypto.scryptSync(String(pw), salt, 32).toString('hex'); }
function same(a, b) { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); }
function keyOk(given) { const k = labKey(); if (!k || !given) return false; if (k.startsWith('scrypt:')) { const [, salt, h] = k.split(':'); return same(hashPw(given, salt), h); } return same(given, k); }
function send(res, code, obj) { res.writeHead(code, { 'Content-Type': 'application/json', 'Cache-Control': 'no-cache' }); res.end(JSON.stringify(obj)); }
function gate(res, key) { const now = Date.now(); tries = tries.filter(t => now - t < 60000); if (tries.length >= 10) { send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' }); return false; }
  if (!keyOk(key || '')) { tries.push(now); send(res, 403, { ok: false, error: 'wrong password' }); return false; } return true; }
function body(req, max, cb) { const parts = []; let n = 0; req.on('data', c => { n += c.length; if (n > max) req.destroy(); else parts.push(c); }); req.on('end', () => cb(Buffer.concat(parts))); }
function drop(dir, name, buf, res) { fs.mkdir(dir, { recursive: true }, () => fs.writeFile(path.join(dir, name + '.tmp'), buf, err => err ? send(res, 500, { ok: false, error: 'could not write' }) : fs.rename(path.join(dir, name + '.tmp'), path.join(dir, name), e2 => send(res, e2 ? 500 : 200, { ok: !e2 })))); }
http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p === '/') p = '/index.html';
  if (p === '/api/cmd' && req.method === 'POST') return body(req, 8000, b => {
    let q; try { q = JSON.parse(b.toString('utf8')); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!gate(res, q.key)) return;
    if (q.cmd === 'check') return send(res, 200, { ok: true });
    if (!CMDS.includes(q.cmd)) return send(res, 400, { ok: false, error: 'unknown command' });
    const c = { cmd: q.cmd, at: new Date().toISOString() };
    if (q.cmd === 'start') { const st = { at: c.at, night: !!q.night, fresh: !!q.fresh, beside: q.beside !== false, moments: Math.max(50, Math.min(5000, Number(q.moments) || 1000)) }; return drop(IO, 'start.json', Buffer.from(JSON.stringify(st)), res); }
    if (q.cmd === 'say') c.word = String(q.word || '').slice(0, 20);
    if (q.cmd === 'set') { if (!SETKEYS.includes(q.key2)) return send(res, 400, { ok: false, error: 'unknown setting' }); c.key = q.key2; c.value = typeof q.value === 'boolean' ? q.value : Number(q.value); }
    drop(path.join(IO, 'in'), Date.now() + '-' + crypto.randomBytes(3).toString('hex') + '.json', Buffer.from(JSON.stringify(c)), res);
  });
  if (p === '/api/mic' && req.method === 'POST') { if (!gate(res, req.headers['x-key'])) return; return body(req, 400000, b => { if (b.length < 320) return send(res, 200, { ok: true, empty: true }); drop(path.join(IO, 'mic'), Date.now() + '-' + crypto.randomBytes(3).toString('hex') + '.pcm', b, res); }); }
  if (p === '/api/local') { return fs.access(path.join(LOCAL, 'live'), err => send(res, 200, { ok: !err, local: LOCAL })); }
  let f;
  if (p.startsWith('/data/')) f = path.normalize(path.join(DATA, p.slice(6)));
  else if (p.startsWith('/vendor/')) f = path.normalize(path.join(VENDOR, p.slice(8)));
  else if (p.startsWith('/days/')) f = path.normalize(path.join(LOCAL, 'live', p.slice(6)));
  else f = path.normalize(path.join(UI, p));
  const okRoot = [DATA, VENDOR, path.join(LOCAL, 'live'), UI].some(r => f.startsWith(r));
  if (!okRoot || p.split('/').some(s => s.startsWith('.'))) { res.writeHead(404); return res.end('not found'); }
  fs.readFile(f, (err, buf) => {
    if (err) { res.writeHead(404); return res.end('not found'); }
    res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream', 'Cache-Control': p.startsWith('/vendor/') ? 'max-age=86400' : 'no-cache' });
    res.end(buf);
  });
}).listen(port, () => console.log('caregiver on', port, 'local days:', LOCAL));
