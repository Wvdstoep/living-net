# viewer patch 10 (16 Dec): one central highlights setting (the dropdown turns the narrator on by itself) and a button that
# makes the highlights of the chosen days on demand (POST /api/highlights -> lab/hl_worker.py); Record makes missing ones first.
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'index.html')
s = open(P).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]; s = s.replace(old, new)

# 1. the narrator is no longer a sound tick: it comes with the highlights setting
rep('''<label><input type="checkbox" class="vidCh" value="narrator"> the narrator (highlights)</label> ''', '')

# 2. the button and its status line under the highlights dropdown
rep('''      <label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>''',
'''      <div class="row" style="margin:4px 0"><button id="vidMake" title="lab/highlights.py on the pod: one DeepSeek call through your Featherless token and the piper voice per day, about 20 s a day; only when you press this (or Record with highlights chosen). Shift-click remakes days that have them already.">✎ make the highlights for the chosen days</button><div class="note" id="hlState" style="margin-top:3px"></div></div>
      <label><input type="checkbox" id="vidText" checked> day, clock and words on the picture</label>''')

# 3. the narrator channel follows the dropdown
rep('''REC.hl = $('vidHlMode').value; REC.cap = null;''', '''REC.hl = $('vidHlMode').value; if (REC.hl && !REC.chans.includes('narrator')) REC.chans.push('narrator'); REC.cap = null;''')

# 4. Record: with highlights chosen, days without them are made first
rep('''  const fast = $('vidFast').checked && 'VideoEncoder' in window && 'VideoFrame' in window;
''', '''  if (REC.hl) { const miss = await hlMissing(units); if (miss.length && !(await hlMake(miss, false))) return; }
  const fast = $('vidFast').checked && 'VideoEncoder' in window && 'VideoFrame' in window;
''')

# 5. the functions
rep('''async function hlPlan(u, n) {''', '''async function hlMissing(units) {                                  // (16 Dec) the chosen recorded days that have no data/hl/<key>/day-NNN.json yet
  const out = []; for (const u of units) { const m = u.self.match(/^live\\/([^/]+)\\/day-(\\d+)$/); if (!m) continue;
    let ok = false; try { ok = (await fetch(`data/hl/${m[1]}/day-${m[2]}.json`, { method: 'HEAD' })).ok; } catch (e) {} if (!ok) out.push({ run: m[1], day: +m[2] }); }
  return out; }
async function hlMake(list, force) {                                // (16 Dec) asks the pod (lab/hl_worker.py) to make them and waits; true when every day is there
  const st = $('hlState'); if (!list.length) { st.textContent = 'nothing to make'; return true; }
  let key = localStorage.getItem('labKey') || ''; if (!key) { key = prompt('Lab password (the same as the Lab tab): making highlights calls DeepSeek through your Featherless token') || ''; if (!key) { st.textContent = 'no password, nothing made'; return false; } localStorage.setItem('labKey', key); }
  const byRun = {}; for (const x of list) (byRun[x.run] = byRun[x.run] || []).push(x.day);
  for (const run in byRun) { let r; try { r = await (await fetch('api/highlights', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key, run, days: byRun[run], force: !!force }) })).json(); } catch (e) { r = { ok: false, error: 'no answer from the viewer' }; }
    if (!r.ok) { st.textContent = 'not queued: ' + (r.error || '?'); if (/password/.test(r.error || '')) localStorage.removeItem('labKey'); return false; } }
  const t0 = Date.now(), total = list.length; st.textContent = `queued ${total} day${total > 1 ? 's' : ''} on the pod…`;
  while (true) { await new Promise(r => setTimeout(r, 3000)); let q = null; try { q = await (await fetch('data/hl/status.json?' + Date.now())).json(); } catch (e) {}
    const mm = Math.round((Date.now() - t0) / 1000);
    if (!q) { st.textContent = `waiting for the pod's worker (lab/hl_worker.py)… ${mm}s`; if (mm > 120) { st.textContent = 'the pod\\'s worker is not answering (is lab/hl_worker.py running?)'; return false; } continue; }
    if (q.busy) { st.textContent = `${q.note || 'making'} · ${q.done || 0} of ${q.of || total} done · ${mm}s`; continue; }
    const left = await hlMissing(list.map(x => ({ self: `live/${x.run}/day-${String(x.day).padStart(3, '0')}` })));
    if (!left.length && !force) { st.textContent = `done: ${total} day${total > 1 ? 's' : ''} have their highlights (${mm}s)`; return true; }
    if (q.last && q.last.ok && force) { st.textContent = `remade ${q.last.done} day${q.last.done > 1 ? 's' : ''} (${mm}s)`; return true; }
    if (q.last && !q.last.ok) { st.textContent = 'failed: ' + (q.last.error || '?'); return false; }
    if (mm > 1800) { st.textContent = 'gave up waiting after 30 minutes'; return false; } }
}
$('vidMake').onclick = async e => { const units = recUnits(); if (!units.length) { $('hlState').textContent = 'no days chosen'; return; }
  const all = units.filter(u => /^live\\/[^/]+\\/day-\\d+$/.test(u.self)).map(u => { const m = u.self.match(/^live\\/([^/]+)\\/day-(\\d+)$/); return { run: m[1], day: +m[2] }; });
  const list = e.shiftKey ? all : await hlMissing(units); if (!list.length) { $('hlState').textContent = all.length ? 'every chosen day has its highlights already (Shift-click to remake them)' : 'only recorded days (day-NNN) can have highlights'; return; }
  $('vidMake').disabled = true; try { await hlMake(list, e.shiftKey); } finally { $('vidMake').disabled = false; } };
async function hlPlan(u, n) {''')

open(P, 'w').write(s); print('applied', len(s))
