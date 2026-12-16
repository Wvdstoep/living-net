# server.js: POST /api/private {key[, file]} -> the list of the owner's private publishing notes (living-net-eval/private/publish),
# or one of them as a download. Lab password needed; names only from that folder's own listing.
p = '/app/workspace/living-net-eval/viewer/server.js'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:80]; s = s.replace(old, new)
rep("""http.createServer((req, res) => {""",
"""const PRIV = path.join(root, '..', 'private', 'publish');           // (16 Dec) the owner's publishing notes: never served by GET, only here with the lab password
function priv(req, res) {
  let body = '';
  req.on('data', c => { body += c; if (body.length > 4000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many wrong keys, wait a minute' });
    let q; try { q = JSON.parse(body); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }
    let names = []; try { names = fs.readdirSync(PRIV).filter(n => /^[\\w.-]+$/.test(n) && fs.statSync(path.join(PRIV, n)).isFile()).sort(); } catch (e) {}
    if (!q.file) return send(res, 200, { ok: true, files: names.map(n => { const st = fs.statSync(path.join(PRIV, n)); return { name: n, size: st.size, mtime: st.mtime.toISOString() }; }) });
    const n = String(q.file); if (!names.includes(n)) return send(res, 404, { ok: false, error: 'no such note' });
    fs.readFile(path.join(PRIV, n), (err, buf) => { if (err) return send(res, 500, { ok: false, error: 'could not read it' });
      res.writeHead(200, { 'Content-Type': n.endsWith('.md') ? 'text/markdown; charset=utf-8' : 'application/octet-stream', 'Content-Disposition': `attachment; filename="${n}"`, 'Cache-Control': 'no-store' }); res.end(buf); });
  });
}
http.createServer((req, res) => {""")
rep("""  if (p === '/api/sound') {""",
"""  if (p === '/api/private') { if (req.method === 'POST') return priv(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) the owner's private publishing notes, lab password
  if (p === '/api/sound') {""")
open(p, 'w').write(s); print('server patched')
