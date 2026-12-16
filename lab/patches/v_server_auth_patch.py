# server.js: a real sign-in (16 Dec, the owner: "lab pass is broken, add a proper auth system, one time signup").
# One owner account in lab/.auth.json (name + scrypt hash), created once with a one-time setup code (lab/.signup.json,
# sha256 of the code + expiry, made by lab/auth_setup.py); afterwards signup is closed. Sessions: a random token in an
# HttpOnly, Secure, SameSite=Strict cookie, its sha256 kept in lab/.sessions.json (30 days). Once the account exists the
# old lab key no longer opens anything. Dot files are never served by GET (the static rule refuses names starting with '.').
p = '/app/workspace/living-net-eval/viewer/server.js'; s = open(p).read()
def rep(old, new, n=1):
    global s; assert s.count(old) == n, (s.count(old), old[:80]); s = s.replace(old, new)

rep("""function send(res, code, obj) {""",
"""const AUTHF = path.join(LAB, '.auth.json'), SIGNF = path.join(LAB, '.signup.json'), SESSF = path.join(LAB, '.sessions.json'), DAY = 86400000;
function readJ(f) { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { return null; } }
function writeJ(f, o) { fs.writeFileSync(f + '.tmp', JSON.stringify(o), { mode: 0o600 }); fs.renameSync(f + '.tmp', f); }
function sha(t) { return crypto.createHash('sha256').update(String(t)).digest('hex'); }
let sessions = readJ(SESSF) || {};
function account() { return readJ(AUTHF); }
function cookieOf(req, name) { for (const part of String(req.headers.cookie || '').split(';')) { const i = part.indexOf('='); if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim(); } return ''; }
function sessionUser(req) { const t = cookieOf(req, 'lnsess'); if (!t) return null; const s = sessions[sha(t)]; if (!s || s.exp < Date.now()) return null; return s.user; }
function newSession(res, user) { const t = crypto.randomBytes(32).toString('hex'); const now = Date.now();
  for (const k of Object.keys(sessions)) if (sessions[k].exp < now) delete sessions[k];
  sessions[sha(t)] = { user, exp: now + 30 * DAY }; writeJ(SESSF, sessions);
  res.setHeader('Set-Cookie', `lnsess=${t}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=${30 * 86400}`); }
function authOk(req, q) { if (sessionUser(req)) return true; return !account() && keyOk((q && q.key) || ''); }   // the old key only until the owner account exists
function auth(req, res) {
  let body = '';
  req.on('data', c => { body += c; if (body.length > 4000) req.destroy(); });
  req.on('end', () => {
    const now = Date.now(); tries = tries.filter(t => now - t < 60000);
    let q; try { q = JSON.parse(body || '{}'); } catch (e) { return send(res, 400, { ok: false, error: 'not json' }); }
    const acc = account(), a = String(q.action || 'state');
    if (a === 'state') return send(res, 200, { ok: true, signedUp: !!acc, user: sessionUser(req) });
    if (a === 'logout') { const t = cookieOf(req, 'lnsess'); if (t) { delete sessions[sha(t)]; writeJ(SESSF, sessions); }
      res.setHeader('Set-Cookie', 'lnsess=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0'); return send(res, 200, { ok: true }); }
    if (tries.length >= 10) return send(res, 429, { ok: false, error: 'too many tries, wait a minute' });
    const name = String(q.name || '').trim(), pw = String(q.password || '');
    if (a === 'signup') {
      if (acc) return send(res, 409, { ok: false, error: 'the owner account exists already: sign in' });
      const sc = readJ(SIGNF); if (!sc || sc.exp < now) return send(res, 403, { ok: false, error: 'no valid setup code on the server (ask Claude for a new one)' });
      if (!same(sha(String(q.code || '').trim()), sc.hash)) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong setup code' }); }
      if (!/^[\\w .@-]{2,40}$/.test(name)) return send(res, 400, { ok: false, error: 'a name of 2 to 40 letters, digits, spaces, . @ - _' });
      if (pw.length < 10 || pw.length > 200) return send(res, 400, { ok: false, error: 'the password needs at least 10 characters' });
      const salt = crypto.randomBytes(16).toString('hex');
      writeJ(AUTHF, { name, salt, hash: hashPw(pw, salt), created: new Date().toISOString() });
      try { fs.unlinkSync(SIGNF); } catch (e) {}
      newSession(res, name); return send(res, 200, { ok: true, user: name }); }
    if (a === 'login') {
      if (!acc) return send(res, 409, { ok: false, error: 'no account yet: sign up first' });
      if (name.toLowerCase() !== String(acc.name).toLowerCase() || !same(hashPw(pw, acc.salt), acc.hash)) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong name or password' }); }
      newSession(res, acc.name); return send(res, 200, { ok: true, user: acc.name }); }
    if (a === 'passwd') {
      const u = sessionUser(req); if (!u || !acc) return send(res, 403, { ok: false, error: 'sign in first' });
      if (!same(hashPw(pw, acc.salt), acc.hash)) { tries.push(now); return send(res, 403, { ok: false, error: 'the current password is wrong' }); }
      const np = String(q.newpw || ''); if (np.length < 10 || np.length > 200) return send(res, 400, { ok: false, error: 'the new password needs at least 10 characters' });
      const salt = crypto.randomBytes(16).toString('hex'); writeJ(AUTHF, Object.assign(acc, { salt, hash: hashPw(np, salt), changed: new Date().toISOString() }));
      sessions = {}; newSession(res, acc.name); return send(res, 200, { ok: true }); }   // every other session ends with the old password
    return send(res, 400, { ok: false, error: 'unknown action' });
  });
}
function send(res, code, obj) {""")

rep("""    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab key' }); }""",
"""    if (!authOk(req, q)) { tries.push(now); return send(res, 403, { ok: false, error: account() ? 'sign in first (Lab tab)' : 'wrong lab key' }); }""")
rep("""    if (!keyOk(q.key || '')) { tries.push(now); return send(res, 403, { ok: false, error: 'wrong lab password' }); }""",
"""    if (!authOk(req, q)) { tries.push(now); return send(res, 403, { ok: false, error: account() ? 'sign in first (Lab tab)' : 'wrong lab password' }); }""", 3)
rep("""    if (q.action === 'setpw') {""", """    if (q.action === 'setpw' && account()) return send(res, 400, { ok: false, error: 'use the account password change (Lab tab)' });
    if (q.action === 'setpw') {""")
rep("""  if (p === '/api/lab') {""", """  if (p === '/api/auth') { if (req.method === 'POST') return auth(req, res); res.writeHead(405); return res.end('POST only'); }   // (16 Dec) sign-in: one owner account, one-time signup
  if (p === '/api/lab') {""")
open(p, 'w').write(s); print('auth patched')
