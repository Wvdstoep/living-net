p = '/app/workspace/living-net-eval/viewer/server.js'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:80]; s = s.replace(old, new)
rep("""http.createServer((req, res) => {""",
"""function sound(req, res) {                                        // (16 Dec) {key, run, days, release} -> lab/hl/in/ for lab/hl_worker.py: the wav files of a finished life's day from the box, or their removal
  let body = '';
  req.on('data', c => { body += c; if (body.length > 8000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }
    const run = String(q.run || '').slice(0, 60), days = (Array.isArray(q.days) ? q.days : []).map(Number).filter(d => Number.isInteger(d) && d > 0 && d < 10000).slice(0, 60);
    if (!/^[\\w.-]+$/.test(run) || !days.length) return send(res, 400, { ok: false, error: 'which life and days?' });
    const r = { kind: q.release ? 'release' : 'sound', run, days, at: new Date().toISOString() };
    const f = path.join(LAB, 'hl', 'in', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
    fs.mkdir(path.join(LAB, 'hl', 'in'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(r), err => err ? send(res, 500, { ok: false, error: 'could not write the request' }) : send(res, 200, { ok: true, queued: days.length })));
  });
}
http.createServer((req, res) => {""")
rep("""  if (p === '/api/highlights') {""",
"""  if (p === '/api/sound') { if (req.method === 'POST') return sound(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) the sound of a finished life, from the box for one video
  if (p === '/api/highlights') {""")
open(p, 'w').write(s); print('server patched')
