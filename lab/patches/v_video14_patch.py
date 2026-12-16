# viewer patch 14: the outro no longer gets cut off at the last moment. It becomes a 'hold' segment after the day:
# the last picture stays, dimmed, with a summary card of the day, while the narrator finishes (fast and live export).
import sys
p = '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:90])
    s = s.replace(old, new)

rep("""  await add(d.outro || {}, n - 1, n - 1, 'the end of the day', (d.outro || {}).text || '', true);""",
"""  { const q = await need(d.outro || {}); const len = Math.max(q.len, Math.ceil(3 * REC.speed / MOMENT)); segs.push({ i0: n, i1: n + len - 1, title: 'the end of the day', text: (d.outro || {}).text || '', buf: q.buf, hold: true, sum: d.summary || {}, day: d.day, life: d.life, today: d.today || '' }); }   // (patch 14) the outro holds the last picture after the day, as long as its narration""")

rep("""      else if (REC.hl === 'day') { marks = await hlPlan(units[u], n); if (!marks) { marks = []; skipped.push(units[u].self); } }""",
"""      else if (REC.hl === 'day') { marks = await hlPlan(units[u], n); if (!marks) { marks = []; skipped.push(units[u].self); } const ho = marks.find(mk => mk.hold); if (ho) plan.push(ho); }   // (patch 14) the held end after the day""")

rep("""        if (marks) for (const mk of marks) if (mk.buf) { const src = oc.createBufferSource();""",
"""        if (marks) for (const mk of marks) if (mk.buf && !mk.hold) { const src = oc.createBufferSource();""")

rep("""          for (let i = sg.i0; i <= sg.i1; i++, base++) { const f = ep.frames[i]; for (const c of REC.chans) {""",
"""          for (let i = sg.i0; i <= sg.i1; i++, base++) { if (i >= n) continue; const f = ep.frames[i]; for (const c of REC.chans) {""")

rep("""          const f = ep.frames[i]; if (REC.lay.panels.length) await recPreload(i, f); if (marks) REC.cap = marks.find(mk => i >= mk.i0 && i <= mk.i1) || null;
          for (let k = 0; k < fpm; k++) { S.t = i + k / fpm; apply(S.t);""",
"""          const f = ep.frames[Math.min(i, n - 1)]; if (REC.lay.panels.length) await recPreload(Math.min(i, n - 1), f); if (marks) REC.cap = marks.find(mk => i >= mk.i0 && i <= mk.i1) || null; REC.hold = sg.hold ? sg : null;
          for (let k = 0; k < fpm; k++) { S.t = i < n ? i + k / fpm : n - 1; apply(S.t);""")

rep("""      REC.cap = null; t0 += M * MOMENT / REC.speed;""",
"""      REC.cap = null; REC.hold = null; t0 += M * MOMENT / REC.speed;""")

rep("""  if (band) recCaption({ x: V0.x, y: V0.y + V.h, w: V0.w, h: band });""",
"""  if (REC.hold) recEndCard(V); if (band) recCaption({ x: V0.x, y: V0.y + V.h, w: V0.w, h: band });""")

rep("""function recDraw() {""",
"""function recEndCard(V) {                                           // (patch 14) the summary of the day over the held last picture, while the outro is spoken
  const h = REC.hold, s = h.sum || {}, sp = s.speech || {}, g = REC.g; const rows = [];
  if (h.today) rows.push(['today', h.today]);
  if (sp.sounds != null) rows.push(['sounds it made', sp.sounds + (sp.firstSoundOfItsLife ? ' (the first of its life)' : '')]);
  if (sp.closestToWords && sp.closestToWords.length) rows.push(['came closest to', sp.closestToWords.slice(0, 6).join(', ')]);
  rows.push(['understood as words', (sp.understoodWords && sp.understoodWords.length) ? sp.understoodWords.join(', ') : (s.understood ? String(s.understood) : 'none')]);
  if (s.thingsHandled != null) rows.push(['things handled', `${s.thingsHandled} · lifts ${s.lifts || 0}`]);
  if (s.lightsSelf != null) rows.push(['lights it put on itself', s.lightsSelf]);
  if (s.carriedMoments != null) rows.push(['moments carried', s.carriedMoments]);
  if (s.thoughtFirst != null) rows.push(['first thought at moment', s.thoughtFirst]);
  if (s.bumps != null) rows.push(['bumps', s.bumps]);
  const fs = Math.max(11, Math.round(Math.min(V.h / 22, V.w / 40))), lh = Math.round(fs * 1.45), pad = fs;
  const cw = Math.min(V.w - 2 * pad, Math.round(fs * 30)), ch = pad * 2 + fs * 1.6 + lh * rows.length, x0 = V.x + Math.round((V.w - cw) / 2), y0 = V.y + Math.round((V.h - ch) / 2);
  g.fillStyle = 'rgba(12,15,18,0.55)'; g.fillRect(V.x, V.y, V.w, V.h); g.fillStyle = 'rgba(22,27,33,0.96)'; g.fillRect(x0, y0, cw, ch); g.textBaseline = 'top';
  g.fillStyle = '#f0b429'; g.font = `600 ${Math.round(fs * 1.15)}px system-ui, sans-serif`; g.fillText(`The end of day ${h.day}${h.life ? ' · ' + h.life : ''}`, x0 + pad, y0 + pad, cw - 2 * pad);
  const lw = Math.round(cw * 0.42); rows.forEach(([k, v], j) => { const y = y0 + pad + fs * 1.6 + j * lh; g.fillStyle = '#9ab'; g.font = `400 ${fs}px system-ui, sans-serif`; g.fillText(k, x0 + pad, y, lw - pad); g.fillStyle = '#f2f2f2'; g.font = `500 ${fs}px system-ui, sans-serif`; g.fillText(String(v), x0 + lw, y, cw - lw - pad); });
}
function recDraw() {""")

# the live (MediaRecorder) path
rep("""        if (marks) for (const mk of marks) if (mk.buf) { const src = AC.createBufferSource(); src.buffer = mk.buf; src.connect(REC.gain); src.start(REC.t0 + mk.i0 * MOMENT / REC.speed); }""",
"""        if (marks) for (const mk of marks) if (mk.buf && !mk.hold) { const src = AC.createBufferSource(); src.buffer = mk.buf; src.connect(REC.gain); src.start(REC.t0 + mk.i0 * MOMENT / REC.speed); }""")

rep("""          if (plan && S.t >= seg().i1 + 1) { si++; if (si >= plan.length) { S.playing = false; break; }""",
"""          if (plan && S.t >= seg().i1 + 1) { si++; if (si >= plan.length || seg().hold) { S.playing = false; break; }""")

rep("""        REC.cap = null; await new Promise(r => setTimeout(r, 400));""",
"""        { const ho = (plan || marks || []).find(sg => sg.hold); if (ho && !REC.stop) {   // (patch 14) the end of the day: the last picture held with the summary card while the outro is spoken
            const n = S.ep.frames.length; REC.p0 = performance.now() - (n - 1) * MOMENT / REC.speed * 1000; REC.sched = n; S.t = n - 1; S.playing = false; REC.cap = ho; REC.hold = ho;
            if (ho.buf) { const src = AC.createBufferSource(); src.buffer = ho.buf; src.connect(REC.gain); src.start(AC.currentTime + 0.2); }
            const tEnd = performance.now() + (ho.i1 - ho.i0 + 1) * MOMENT / REC.speed * 1000 + 300;
            while (!REC.stop && performance.now() < tEnd) { $('vidState').textContent = `recording the end of the day · ${Math.ceil((tEnd - performance.now()) / 1000)} s`; await new Promise(r => setTimeout(r, 250)); } } }
        REC.cap = null; REC.hold = null; await new Promise(r => setTimeout(r, 400));""")

open(p, 'w').write(s); print('patch 14 applied')
