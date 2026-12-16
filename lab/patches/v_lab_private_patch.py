# viewer Lab tab: a card "Your publishing notes (private)" that lists private/publish through POST /api/private (lab password)
# and downloads each note, or all of them. The list is kept in privFiles so the Lab tab's redraw keeps it.
p = '/app/workspace/living-net-eval/viewer/index.html'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:80]; s = s.replace(old, new)
rep("""  <div class="card"><h3>Lab desk notes</h3>""",
"""  ${privCard()}
  <div class="card"><h3>Lab desk notes</h3>""")
rep("""function labLiving() {""",
"""let privFiles = null, privMsg = '';                                   // (16 Dec) the owner's private publishing notes (not on GitHub)
const PRIVHELP = { 'PUBLISH.md': 'the plan: name, ORCID, Zenodo DOI, arXiv or OSF, pre-registration', 'OSF.md': 'the OSF preprint form, every field ready to paste',
  'ARXIV.md': 'the arXiv package: title, abstract, categories', 'RELEASE-v0.1.md': 'the GitHub release text (v0.1)', 'OUTREACH.md': 'who to write to, posts for X and Mastodon' };
function privCard() {
  const rows = (privFiles || []).map(f => `<tr><td><b>${esc(f.name)}</b><div class="note">${esc(PRIVHELP[f.name] || '')}</div></td><td class="note">${(f.size / 1024).toFixed(1)} KB · ${esc(f.mtime.slice(0, 16).replace('T', ' '))} UTC</td><td><button data-priv="${esc(f.name)}">⬇ download</button></td></tr>`).join('');
  return `<div class="card"><h3>🔒 Your publishing notes (private)</h3><p class="note">Kept on your server only, not on GitHub. The lab password above opens them.</p>
    <div class="row"><button id="privShow">${privFiles ? 'refresh the list' : 'show my notes'}</button>${privFiles && privFiles.length ? ' <button id="privAll">⬇ download all</button>' : ''} <span class="note">${esc(privMsg)}</span></div>
    ${privFiles ? (privFiles.length ? `<table>${rows}</table>` : '<p class="note">No notes in the private folder.</p>') : ''}</div>`;
}
async function privCall(body) { const key = ($('labKey') ? $('labKey').value.trim() : '') || localStorage.getItem('labKey') || '';
  if (!key) { privMsg = 'type the lab password first'; labDraw(); return null; }
  try { return await fetch('api/private', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.assign({ key }, body)) }); }
  catch (e) { privMsg = 'could not reach the server'; labDraw(); return null; } }
async function privList() { const r = await privCall({}); if (!r) return; const j = await r.json().catch(() => ({}));
  if (!j.ok) { privMsg = 'refused: ' + (j.error || r.status); privFiles = null; } else { privFiles = j.files; privMsg = ''; } labDraw(); }
async function privGet(name) { const r = await privCall({ file: name }); if (!r) return;
  if (!r.ok) { const j = await r.json().catch(() => ({})); privMsg = 'refused: ' + (j.error || r.status); labDraw(); return; }
  const b = await r.blob(), a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
function privWire() { if ($('privShow')) $('privShow').onclick = privList;
  if ($('privAll')) $('privAll').onclick = async () => { for (const f of privFiles || []) { await privGet(f.name); await new Promise(r => setTimeout(r, 400)); } };
  $('lab').querySelectorAll('[data-priv]').forEach(b => b.onclick = () => privGet(b.dataset.priv)); }
function labLiving() {""")
rep("""  $('labCheck').onclick = () => labSend('check');""",
"""  $('labCheck').onclick = () => labSend('check'); privWire();""")
open(p, 'w').write(s); print('lab card added')
