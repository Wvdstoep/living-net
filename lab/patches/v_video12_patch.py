# viewer patch 12 (16 Dec): the title, description and hashtags of the chosen day (from data/hl/<key>/day-NNN.json 'social')
# shown in the video panel with copy buttons; refreshed when the day changes and after the highlights are made.
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'index.html')
s = open(P).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]; s = s.replace(old, new)

rep('''<div class="note" id="hlState" style="margin-top:3px"></div></div>''',
'''<div class="note" id="hlState" style="margin-top:3px"></div></div>
      <div id="hlSocial" style="display:none;margin:4px 0;border:1px solid #2a323a;border-radius:6px;padding:6px"><b>for the upload page</b> <span class="note" id="hlSocialDay"></span><br>
        <div class="row" style="margin:3px 0"><input id="hlTitle" readonly style="width:78%"> <button class="hlCopy" data-for="hlTitle">copy</button></div>
        <div class="row" style="margin:3px 0"><textarea id="hlDesc" readonly rows="4" style="width:78%;resize:vertical"></textarea> <button class="hlCopy" data-for="hlDesc">copy</button></div>
        <div class="row" style="margin:3px 0"><input id="hlTags" readonly style="width:78%"> <button class="hlCopy" data-for="hlTags">copy</button></div>
        <div class="row" style="margin:3px 0"><button class="hlCopy" data-for="all">copy all three</button> <span class="note" id="hlCopied"></span></div></div>''')

rep('''async function hlMissing(units) {''', '''async function hlSocial() {                                         // (patch 12) the chosen first day's title / description / hashtags, if it has highlights
  const box = $('hlSocial'); const units = recUnits(); const u = units.find(x => /^live\\/[^/]+\\/day-\\d+$/.test(x.self)); if (!u) { box.style.display = 'none'; return; }
  const m = u.self.match(/^live\\/([^/]+)\\/(day-\\d+)$/); let d = null; try { const r = await fetch(`data/hl/${m[1]}/${m[2]}.json`); if (r.ok) d = await r.json(); } catch (e) {}
  if (!d || !d.social) { box.style.display = 'none'; return; }
  const so = d.social; $('hlTitle').value = so.title || ''; $('hlDesc').value = so.description || ''; $('hlTags').value = (so.hashtags || []).join(' ');
  $('hlSocialDay').textContent = `${d.life}, day ${d.day}` + (units.length > 1 ? ' (the first chosen day)' : '') + (d.by === 'template' ? ' · plain template, no model' : ''); $('hlCopied').textContent = ''; box.style.display = '';
}
document.querySelectorAll('.hlCopy').forEach(b => b.onclick = async () => { const k = b.dataset.for; const t = k === 'all' ? `${$('hlTitle').value}\\n\\n${$('hlDesc').value}\\n\\n${$('hlTags').value}` : $(k).value;
  try { await navigator.clipboard.writeText(t); $('hlCopied').textContent = 'copied'; } catch (e) { const el = k === 'all' ? $('hlDesc') : $(k); el.select(); document.execCommand('copy'); $('hlCopied').textContent = 'copied'; } });
$('vidFrom').addEventListener('change', hlSocial); $('vidTo').addEventListener('change', hlSocial); $('vidLife').addEventListener('change', () => setTimeout(hlSocial, 50)); $('vidBtn').addEventListener('click', () => setTimeout(hlSocial, 50));
async function hlMissing(units) {''')

# after the highlights are made (button or Record), refresh
rep('''    if (!left.length && !force) { st.textContent = `done: ${total} day${total > 1 ? 's' : ''} have their highlights (${mm}s)`; return true; }
    if (q.last && q.last.ok && force) { st.textContent = `remade ${q.last.done} day${q.last.done > 1 ? 's' : ''} (${mm}s)`; return true; }''',
'''    if (!left.length && !force) { st.textContent = `done: ${total} day${total > 1 ? 's' : ''} have their highlights (${mm}s)`; hlSocial(); return true; }
    if (q.last && q.last.ok && force) { st.textContent = `remade ${q.last.done} day${q.last.done > 1 ? 's' : ''} (${mm}s)`; hlSocial(); return true; }''')
open(P, 'w').write(s); print('applied', len(s))
