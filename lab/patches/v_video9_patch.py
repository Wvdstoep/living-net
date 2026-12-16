#!/usr/bin/env python3
"""v_video9_patch.py (16 Dec 2026) - viewer/index.html: the highlights switch becomes a choice of three (the owner: the whole day as
video, with the explainer card and the narrator added WHEN a special moment happens):
  none | only the special moments (short video) | the whole day, highlights shown as they happen (intro at the start, outro at the end).
Fast mode and the real-time recorder both: in 'day' mode the plan is the whole day and the highlight segments are marks: the card
is drawn while a mark lasts and its narration starts at the mark's first moment. File names: -highlights (only) / -narrated (day).
Idempotent."""
import os, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'index.html')
s = open(P).read()
if 'vidHlMode' in s: print('already applied'); sys.exit(0)

def rep(a, b):
    global s
    assert s.count(a) == 1, 'not unique / missing: ' + a[:90]
    s = s.replace(a, b)

# 1. the panel
rep('<input type="checkbox" id="vidHl"> <b>highlights only</b>: the special moments of each day, each with an explainer card and the narrator (a day without highlights yet is skipped)</label><br>',
    '<b>highlights</b> <select id="vidHlMode"><option value="">none</option><option value="day">the whole day, with the explainer card and the narrator when a special moment happens</option><option value="only">only the special moments: a short video of them with explainer cards and the narrator</option></select> (from lab/highlights.py; a day without highlights yet: \'only\' skips it, \'whole day\' records it plain)</label><br>')

# 2. the handler
rep("REC.hl = $('vidHl').checked; REC.cap = null;", "REC.hl = $('vidHlMode').value; REC.cap = null;")
rep("-${REC.speed}x${REC.hl ? '-highlights' : ''}.webm`;", "-${REC.speed}x${REC.hl === 'only' ? '-highlights' : REC.hl === 'day' ? '-narrated' : ''}.webm`;")

# 3. fast mode: marks in 'day' mode
rep("      let plan = [{ i0: 0, i1: n - 1 }]; if (REC.hl) { plan = await hlPlan(units[u], n); if (!plan) { skipped.push(units[u].self); $('vidState').textContent = `no highlights made yet for ${units[u].self}: skipped`; continue; } }",
    "      let plan = [{ i0: 0, i1: n - 1 }], marks = null;\n      if (REC.hl === 'only') { plan = await hlPlan(units[u], n); if (!plan) { skipped.push(units[u].self); $('vidState').textContent = `no highlights made yet for ${units[u].self}: skipped`; continue; } }\n      else if (REC.hl === 'day') { marks = await hlPlan(units[u], n); if (!marks) { marks = []; skipped.push(units[u].self); } }")
rep("        for (const sg of plan) { if (sg.buf) { const src = oc.createBufferSource(); src.buffer = sg.buf; src.connect(g); src.start(base * MOMENT / REC.speed); }",
    "        if (marks) for (const mk of marks) if (mk.buf) { const src = oc.createBufferSource(); src.buffer = mk.buf; src.connect(g); src.start(mk.i0 * MOMENT / REC.speed); }   // the narration at the moment the highlight happens\n        for (const sg of plan) { if (sg.buf) { const src = oc.createBufferSource(); src.buffer = sg.buf; src.connect(g); src.start(base * MOMENT / REC.speed); }")
rep("          const f = ep.frames[i]; if (REC.lay.panels.length) await recPreload(i, f);\n          for (let k = 0; k < fpm; k++) { S.t = i + k / fpm; apply(S.t); recCamera(); renderer.render(scene, camera); recDraw();\n            const vf = new VideoFrame(REC.cv, { timestamp: Math.round((t0 + (q * fpm + k) * dt) * 1e6)",
    "          const f = ep.frames[i]; if (REC.lay.panels.length) await recPreload(i, f); if (marks) REC.cap = marks.find(mk => i >= mk.i0 && i <= mk.i1) || null;\n          for (let k = 0; k < fpm; k++) { S.t = i + k / fpm; apply(S.t); recCamera(); renderer.render(scene, camera); recDraw();\n            const vf = new VideoFrame(REC.cv, { timestamp: Math.round((t0 + (q * fpm + k) * dt) * 1e6)")
rep("${REC.hl ? `highlight ${sg.k} of ${sg.of}, ` : ''}moment ${q + 1} of ${M}", "${REC.hl === 'only' ? `highlight ${sg.k} of ${sg.of}, ` : REC.cap ? `${REC.cap.title}, ` : ''}moment ${q + 1} of ${M}")
rep("  if (!nf) throw new Error(skipped.length ? 'no highlights made yet for these days (lab/highlights.py)' : 'nothing recorded');\n  const note = skipped.length ? ` · skipped ${skipped.length} day(s) without highlights` : '';",
    "  if (!nf) throw new Error(skipped.length ? 'no highlights made yet for these days (lab/highlights.py)' : 'nothing recorded');\n  const note = skipped.length ? (REC.hl === 'day' ? ` · ${skipped.length} day(s) without highlights yet, recorded plain` : ` · skipped ${skipped.length} day(s) without highlights`) : '';")

# 4. the real-time recorder
rep("        REC.on = false; await recLoadUnit(units[k]); let plan = null; if (REC.hl) { plan = await hlPlan(units[k], S.ep.frames.length); if (!plan) { $('vidState').textContent = `no highlights made yet for ${units[k].self}: skipped`; continue; } }",
    "        REC.on = false; await recLoadUnit(units[k]); let plan = null, marks = null; if (REC.hl === 'only') { plan = await hlPlan(units[k], S.ep.frames.length); if (!plan) { $('vidState').textContent = `no highlights made yet for ${units[k].self}: skipped`; continue; } }\n        else if (REC.hl === 'day') marks = (await hlPlan(units[k], S.ep.frames.length)) || [];")
rep("        REC.sched = 0; jump(plan ? plan[0].i0 : 0); renderer.render(scene, camera); recDraw(); REC.on = true; S.playing = true;",
    "        REC.sched = 0; jump(plan ? plan[0].i0 : 0); renderer.render(scene, camera); recDraw(); REC.on = true; S.playing = true;\n        if (marks) for (const mk of marks) if (mk.buf) { const src = AC.createBufferSource(); src.buffer = mk.buf; src.connect(REC.gain); src.start(REC.t0 + mk.i0 * MOMENT / REC.speed); }")
rep("          if (plan && S.t >= seg().i1 + 1) { si++;", "          if (marks) REC.cap = marks.find(mk => S.t >= mk.i0 && S.t <= mk.i1 + 1) || null;\n          if (plan && S.t >= seg().i1 + 1) { si++;")

open(P, 'w').write(s); print('applied', len(s))
