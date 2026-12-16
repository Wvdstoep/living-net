# viewer patch 15: the sound of a finished life (its wav files live on the box since 12 Dec) is fetched for the video and
# released afterwards (lab/hl_worker.py removes it again; a 2-hour sweep catches a closed tab).
p = '/app/workspace/living-net-eval/viewer/index.html'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:80]; s = s.replace(old, new)

rep("""async function hlMake(list, force) {""",
"""async function sndMissing(units) {                                 // (patch 15) the chosen recorded days whose ticked sound files are not on the server (on the box since 12 Dec)
  const chans = REC.chans.filter(c => c !== 'narrator'); const out = []; if (!chans.length) return out;
  for (const u of units) { const m = u.self.match(/^live\\/([^/]+)\\/day-(\\d+)$/); if (!m) continue; let miss = false;
    for (const c of chans) { let ok = false; try { ok = (await fetch(`data/live/${m[1]}/day-${m[2]}-${c}.wav`, { method: 'HEAD' })).ok; } catch (e) {} if (!ok) { miss = true; break; } }
    if (miss) out.push({ run: m[1], day: +m[2] }); }
  return out; }
async function sndFetch(list) {                                     // (patch 15) asks the pod's worker to bring those days' sound from the box; true when it is there
  const st = $('vidState'); let key = localStorage.getItem('labKey') || '';
  if (!key) { key = prompt('Lab password: the sound of this day is on the storage box and is fetched for this video only') || ''; if (!key) { st.textContent = 'no password: no sound fetched'; return false; } localStorage.setItem('labKey', key); }
  const byRun = {}; for (const x of list) (byRun[x.run] = byRun[x.run] || []).push(x.day);
  for (const run in byRun) { let r; try { r = await (await fetch('api/sound', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key, run, days: byRun[run] }) })).json(); } catch (e) { r = { ok: false, error: 'no answer from the viewer' }; }
    if (!r.ok) { st.textContent = 'sound not fetched: ' + (r.error || '?'); if (/password/.test(r.error || '')) localStorage.removeItem('labKey'); return false; } }
  const t0 = Date.now(); st.textContent = `fetching the sound of ${list.length} day${list.length > 1 ? 's' : ''} from the storage box…`;
  while (true) { await new Promise(r => setTimeout(r, 3000)); let q = null; try { q = await (await fetch('data/hl/sound.json?' + Date.now())).json(); } catch (e) {}
    const mm = Math.round((Date.now() - t0) / 1000);
    if (!q) { st.textContent = `waiting for the pod's worker (lab/hl_worker.py)… ${mm}s`; if (mm > 120) { st.textContent = 'the pod\\'s worker is not answering (is lab/hl_worker.py running?)'; return false; } continue; }
    if (q.busy) { st.textContent = `${q.note || 'fetching'} · ${mm}s`; continue; }
    const left = await sndMissing(list.map(x => ({ self: `live/${x.run}/day-${String(x.day).padStart(3, '0')}` })));
    if (!left.length) { st.textContent = `sound fetched from the box (${mm}s); recording…`; REC.fetched = list; return true; }
    if (q.last && !q.last.ok) { st.textContent = 'sound not fetched: ' + (q.last.error || '?'); return false; }
    if (mm > 1800) { st.textContent = 'gave up waiting for the box after 30 minutes'; return false; } }
}
async function sndRelease() {                                       // (patch 15) after the video: the fetched sound goes off the server again (the worker deletes only what it fetched)
  const list = REC.fetched || []; REC.fetched = null; if (!list.length) return; const key = localStorage.getItem('labKey') || ''; if (!key) return;
  const byRun = {}; for (const x of list) (byRun[x.run] = byRun[x.run] || []).push(x.day);
  for (const run in byRun) { try { await fetch('api/sound', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key, run, days: byRun[run], release: true }) }); } catch (e) {} }
  $('vidState').textContent += ' · the fetched sound is removed from the server again';
}
async function hlMake(list, force) {""")

rep("""  if (REC.hl) { const miss = await hlMissing(units); if (miss.length && !(await hlMake(miss, false))) return; }""",
"""  if (REC.hl) { const miss = await hlMissing(units); if (miss.length && !(await hlMake(miss, false))) return; }
  REC.fetched = null; { const miss = await sndMissing(units); if (miss.length && !(await sndFetch(miss))) return; }   // (patch 15) sound on the box only: fetched for this video""")

rep("""  $('vidStart').style.display = ''; $('vidStop').style.display = 'none';
  if ($('selfSel').value !== o.self)""",
"""  $('vidStart').style.display = ''; $('vidStop').style.display = 'none'; sndRelease();
  if ($('selfSel').value !== o.self)""")
open(p, 'w').write(s); print('viewer patch 15 applied')
