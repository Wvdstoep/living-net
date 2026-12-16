# viewer: sign-in instead of the lab password (16 Dec). The Lab tab shows one of three forms: create the owner account
# (once, with the setup code), sign in, or "signed in as" with sign out and a password change. The session cookie goes
# with every request by itself, so the video panel, play mode and the private notes no longer ask for a password.
p = '/app/workspace/living-net-eval/viewer/index.html'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:90]; s = s.replace(old, new)

old_row = s[s.index('  <div class="row">Lab password <input type="password" id="labKey"'):]
old_row = old_row[:old_row.index('</details></div>') + len('</details></div>')]
rep(old_row, """  ${authRow()}""")

rep("""  $('labCheck').onclick = () => labSend('check'); privWire();
  $('labSetPw').onclick = async () => {""", """  authWire(); privWire();
  if (false) $('labSetPw').onclick = async () => {""")

rep("""async function labSend(action, extra) {
  const key = $('labKey').value.trim(); localStorage.setItem('labKey', key);""",
"""let AUTH = { signedUp: false, user: null }, authMsg = '';                 // (16 Dec) the owner's sign-in (server: /api/auth)
async function authCall(body) { try { const r = await fetch('api/auth', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); return await r.json(); } catch (e) { return { ok: false, error: 'could not reach the server' }; } }
async function authState() { const j = await authCall({ action: 'state' }); if (j.ok) AUTH = { signedUp: j.signedUp, user: j.user }; return AUTH; }
function authRow() {
  if (AUTH.user) return `<div class="row">🔓 Signed in as <b>${esc(AUTH.user)}</b> <button id="authOut">sign out</button> <span id="labMsg" class="note">${esc(authMsg)}</span>
    <details style="margin-left:auto"><summary class="note" style="cursor:pointer">change your password</summary><div class="row">Current <input type="password" id="authCur" size="14" autocomplete="current-password"> New <input type="password" id="authNew" size="14" autocomplete="new-password" placeholder="at least 10 characters"> again <input type="password" id="authNew2" size="14" autocomplete="new-password"> <button id="authPw">save</button></div><div class="note">Only a scrambled form (hash) is kept on the server. Other signed-in browsers are signed out.</div></details></div>`;
  if (!AUTH.signedUp) return `<div class="card" style="margin:10px 0"><h3>Create the owner account (once)</h3><p class="note">The lab is yours alone: one account, made once; after that nobody can sign up again. You need the one-time setup code Claude gave you in the chat.</p>
    <div class="row">Name <input type="text" id="authName" size="18" autocomplete="username"> Password <input type="password" id="authPw1" size="16" autocomplete="new-password" placeholder="at least 10 characters"> again <input type="password" id="authPw2" size="16" autocomplete="new-password"></div>
    <div class="row">Setup code <input type="text" id="authCode" size="26" autocomplete="off"> <button class="go" id="authSignup">create the account</button> <span id="labMsg" class="note">${esc(authMsg)}</span></div></div>`;
  return `<div class="row">🔒 Sign in: name <input type="text" id="authName" size="16" autocomplete="username"> password <input type="password" id="authPw1" size="16" autocomplete="current-password"> <button class="go" id="authIn">sign in</button> <span id="labMsg" class="note">${esc(authMsg)}</span></div>`;
}
function authWire() {
  const done = async j => { authMsg = j.ok ? '' : ('refused: ' + (j.error || '?')); await authState(); labDraw(); };
  if ($('authOut')) $('authOut').onclick = async () => { await authCall({ action: 'logout' }); authMsg = 'signed out'; privFiles = null; await authState(); labDraw(); };
  if ($('authIn')) { const go = async () => done(await authCall({ action: 'login', name: $('authName').value, password: $('authPw1').value })); $('authIn').onclick = go; $('authPw1').onkeydown = e => { if (e.key === 'Enter') go(); }; }
  if ($('authSignup')) $('authSignup').onclick = async () => { if ($('authPw1').value !== $('authPw2').value) { authMsg = 'the two passwords differ'; labDraw(); return; }
    done(await authCall({ action: 'signup', name: $('authName').value, password: $('authPw1').value, code: $('authCode').value })); };
  if ($('authPw')) $('authPw').onclick = async () => { if ($('authNew').value !== $('authNew2').value) { authMsg = 'the two new passwords differ'; labDraw(); return; }
    const j = await authCall({ action: 'passwd', password: $('authCur').value, newpw: $('authNew').value }); authMsg = j.ok ? 'password changed' : ('refused: ' + j.error); labDraw(); };
}
authState().then(() => { if (typeof labDraw === 'function' && labS) labDraw(); });
async function labSend(action, extra) {
  const key = localStorage.getItem('labKey') || '';""")

# the other callers: no password prompts any more, the session cookie travels by itself
rep("""  if (!key) { playMsg('put your lab password in the Lab tab first'); return { ok: false }; }""",
"""  if (!key && !AUTH.user) { playMsg('sign in in the Lab tab first'); return { ok: false }; }""")
rep("""async function playApi(body) { const key = localStorage.getItem('labKey') || ($('labKey') ? $('labKey').value.trim() : '');""",
"""async function playApi(body) { const key = localStorage.getItem('labKey') || '';""")
i = s.index("prompt('Lab password: the sound of this day is on the storage box"); a = s.rfind('\n', 0, i) + 1; b = s.index('\n', i)
line = s[a:b]; new = line[:line.index('if (!key) {')] + "if (!key && !AUTH.user) { st.textContent = 'sign in in the Lab tab first: the sound of this day is on the storage box'; return false; }"
s = s[:a] + new + s[b:]
i = s.index("prompt('Lab password (the same as the Lab tab): making highlights"); a = s.rfind('\n', 0, i) + 1; b = s.index('\n', i)
line = s[a:b]; j0 = line.index('if (!key) {'); new = line[:j0] + "if (!key && !AUTH.user) { st.textContent = 'sign in in the Lab tab first'; return false; }"
s = s[:a] + new + s[b:]
rep("""const list = REC.fetched || []; REC.fetched = null; if (!list.length) return; const key = localStorage.getItem('labKey') || ''; if (!key) return;""",
"""const list = REC.fetched || []; REC.fetched = null; if (!list.length) return; const key = localStorage.getItem('labKey') || ''; if (!key && !AUTH.user) return;""")
rep("""async function privCall(body) { const key = ($('labKey') ? $('labKey').value.trim() : '') || localStorage.getItem('labKey') || '';
  if (!key) { privMsg = 'type the lab password first'; labDraw(); return null; }""",
"""async function privCall(body) { const key = localStorage.getItem('labKey') || '';
  if (!key && !AUTH.user) { privMsg = 'sign in first (above)'; labDraw(); return null; }""")
rep("""<p class="note">Kept on your server only, not on GitHub. The lab password above opens them.</p>""",
"""<p class="note">Kept on your server only, not on GitHub. Your sign-in above opens them.</p>""")
rep("""  const keep = $('labKey') ? $('labKey').value : null; $('lab').innerHTML = h; if (keep !== null) $('labKey').value = keep;""",
"""  const keepN = $('authName') ? $('authName').value : null; $('lab').innerHTML = h; if (keepN !== null && $('authName')) $('authName').value = keepN;""")
open(p, 'w').write(s); print('viewer auth patched')
