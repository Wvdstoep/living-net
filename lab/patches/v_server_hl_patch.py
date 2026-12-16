# viewer/server.js: POST /api/highlights {key, run, days, force} -> viewer/lab/hl/in/ for lab/hl_worker.py (lab password needed)
import os, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'server.js')
s = open(P).read()
old = "  if (p === '/api/lab') { if (req.method === 'POST') return lab(req, res); res.writeHead(405); return res.end('POST only'); }\n"
new = old + "  if (p === '/api/highlights') { if (req.method === 'POST') return highlights(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) the video panel asks for the highlights of chosen days\n"
assert s.count(old) == 1; s = s.replace(old, new)
old2 = "http.createServer((req, res) => {\n"
new2 = '''function highlights(req, res) {                                   // (16 Dec) {key, run, days:[1,2,..], force} -> lab/hl/in/ for lab/hl_worker.py: one DeepSeek call + voice a day, only on a person's word
  let body = '';
  req.on('data', c => { body += c; if (body.length > 8000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }
    const run = String(q.run || '').slice(0, 60), days = (Array.isArray(q.days) ? q.days : []).map(Number).filter(d => Number.isInteger(d) && d > 0 && d < 10000).slice(0, 400);
    if (!/^[\\w.-]+$/.test(run) || !days.length) return send(res, 400, { ok: false, error: 'which life and days?' });
    const r = { run, days, force: !!q.force, at: new Date().toISOString() };
    const f = path.join(LAB, 'hl', 'in', now + '-' + crypto.randomBytes(3).toString('hex') + '.json');
    fs.mkdir(path.join(LAB, 'hl', 'in'), { recursive: true }, () => fs.writeFile(f, JSON.stringify(r), err => err ? send(res, 500, { ok: false, error: 'could not write the request' }) : send(res, 200, { ok: true, queued: days.length })));
  });
}
''' + old2
assert s.count(old2) == 1; s = s.replace(old2, new2)
old3 = "p.startsWith('/lab/play')) {"
new3 = "p.startsWith('/lab/play') || p.startsWith('/lab/hl')) {"
assert s.count(old3) == 1; s = s.replace(old3, new3)
open(P, 'w').write(s); print('server patched', len(s))
