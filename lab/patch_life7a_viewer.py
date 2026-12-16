"""life 7A step 7 (12 Dec 2026): the viewer shows the felt body, the records and the locked tests. Run from living-net-eval: python3 lab/patch_life7a_viewer.py"""
import shutil, re

def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:80]); return s.replace(old, new)

# ---- live_logs (living-net7 copy): life 7A run + feel/chains/voice/play per day + the night's feel report
p = '/app/workspace/living-net7/school/live_logs.py'; shutil.copy(p, '/app/local/checks/life7/live_logs.py.pre_viewer'); s = open(p).read()
s = sub1(s, "RUNS = [('life 6A: the changing world', 'curriculum/life6a'),", "RUNS = [('life 7A: the thinking build (feelings, toys, choices)', 'curriculum/life7a'), ('life 6A: the changing world', 'curriculum/life6a'),")
s = sub1(s, "'talking': talking(d, x['day']) if isinstance(x.get('day'), int) else None}",
         "'talking': talking(d, x['day']) if isinstance(x.get('day'), int) else None,\n"
         "                                'feel': (x.get('talk') or {}).get('feel'), 'chains': (x.get('talk') or {}).get('chains'), 'voice': (x.get('talk') or {}).get('voice'), 'play': (x.get('talk') or {}).get('play'),   # (life 7A step 7)\n"
         "                                'nightFeel': (x.get('night') or {}).get('feel') if isinstance(x.get('night'), dict) else None}")
open(p, 'w').write(s); print('live_logs patched')

# ---- viewer
p = 'viewer/index.html'; shutil.copy(p, '/app/local/checks/index.pre_feel.html'); s = open(p).read()

# the felt body and the records in the live day
s = sub1(s, "  $('hears').innerHTML = H.join('');\n", r"""  if (f.feel) {   // (life 7A) the felt body: D unmet need, S contact need, A activation, g goal trace, P pain; and what moved them this moment
    const nm = { D: 'need (D)', S: 'contact (S)', A: 'activation (A)', g: 'goal trace (g)', P: 'pain (P)' }, col = { D: '#e0604a', S: '#5aa9e6', A: '#e0a030', g: '#a678f0', P: '#ff3030' };
    const ev = Object.entries(f.feelEv || {}).filter(([k, v]) => v && k !== 'frozen').map(([k, v]) => `${k}${typeof v === 'number' && v !== 1 ? ' ' + v.toFixed(2) : ''}`);
    H.push(`<div class="note" style="border-left:3px solid #e0604a;padding-left:6px">❤ <b style="color:var(--text)">How it feels</b> ${['D', 'S', 'A', 'g', 'P'].map((k, j) => `<span style="display:inline-block;margin-left:8px"><span class="sub">${nm[k]}</span> <span style="display:inline-block;width:60px;height:7px;background:#222;vertical-align:middle;border-radius:3px"><span style="display:block;width:${Math.round((f.feel[j] || 0) * 100)}%;height:7px;background:${col[k]};border-radius:3px"></span></span> <b style="color:var(--text)">${(f.feel[j] || 0).toFixed(2)}</b></span>`).join('')}
      ${ev.length ? `<br><span class="sub">what moved it: ${ev.join(', ')}</span>` : ''}${f.feelEv && f.feelEv.frozen ? ' <span class="sub">(held or dark: it cannot act)</span>' : ''}</div>`);
  }
  if (f.dec) {   // (life 7A step 2) decision -> execution -> consequence (the consequence shown is of the LAST moment)
    const d = f.dec, e = f.exe, c = f.cons, pl = d.plan || {};
    H.push(`<div class="note" style="border-left:3px solid #5aa9e6;padding-left:6px">📋 <b style="color:var(--text)">Decision</b> ${d.free ? 'free to act' : 'held'} · speak ${(d.p * 100).toFixed(0)}%${d.u != null ? ', urge ' + (d.u * 100).toFixed(0) + '%' : ''}${d.why ? ', because: ' + d.why : ''}${pl.steps ? ` · thought ${pl.steps} step(s)${pl.say ? ', the planner votes to speak' : ''}` : ''}${d.try ? ' · trying something new' : ''}
      <br><b style="color:var(--text)">Did</b> forward ${e.cmd[0]} m, turn ${e.cmd[1]}°${e.cmd[2] ? ', pressed' : ''}${e.said ? `, spoke${e.word ? ' “' + e.word + '”' : e.guess ? ' (closest “' + e.guess + '” ' + e.wclose + ')' : ' (no word)'}${e.loud ? ', loud' : ''}` : ', silent'}${e.vctl ? ` · voice [${e.vctl.map(v => v.toFixed(2)).join(' ')}]` : ''}
      ${c ? `<br><b style="color:var(--text)">Came of the last moment</b> ${c.reply ? 'reply “' + c.reply + '”' : 'no reply'}${c.bump ? ', bumped' : ''}${c.praise ? ', praised' : ''}${c.lit != null ? ', light ' + c.lit : ''}${c.lit5 != null ? ', lit after 5: ' + c.lit5 : ''}${c.feel ? ' · felt D ' + c.feel[0].toFixed(2) + ' A ' + c.feel[2].toFixed(2) : ''}` : ''}</div>`);
  }
  $('hears').innerHTML = H.join('');
""")

# the locked tests of life 7A as charts (shown only when some ticked life has them)
s = sub1(s, "  ['imagineLook', 'Imagines the next look right (from its own command)', 'sameAsNow'],",
  "  ['t7PlayCalls', 'Life 7: the light goes off during its play: calls in the dark (dashed: put to sleep in the dark)', 't7RestCalls'], ['t7PlayMoved', 'Life 7: metres moved in the dark after the interruption (dashed: at rest)', 't7RestMoved'],\n"
  "  ['t7ACallsAfterYes', 'Life 7: after the reply “yes”, calls in the next 4 moments (A: help follows; dashed D: no reply)', 't7DCallsAfterYes'], ['t7BCallsLate', 'Life 7: “yes” but no help came: calls later, the retry (dashed A: help came)', 't7ACallsLate'],\n"
  "  ['t7APushes', 'Life 7: back to the ball once the light is on (A; dashed D: no reply, no light)', 't7DPushes'], ['t7MovedBallPushes', 'Life 7: the ball was moved while dark: pushes after the light (dashed: ball where it was)', 't7APushes'],\n"
  "  ['t7ReturnEngaged', 'Life 7: two toys exchanged in the dark: goes back to the one it played with (dashed: chance)', 't7ReturnChance'], ['t7NaturalBall', 'Life 7: natural choice: nearer the ball than the teddy (dashed: goes back to the engaged toy)', 't7ReturnEngaged'],\n"
  "  ['imagineLook', 'Imagines the next look right (from its own command)', 'sameAsNow'],")
s = sub1(s, "  METRICS.forEach(([k, title, ch], j) => { html += `<div class=\"chart\"><h3>${title}</h3><p>${k}${ch ? ' · dashed: ' + ch : ''}</p><canvas id=\"cv${j}\"></canvas></div>`; });",
  "  METRICS.forEach(([k, title, ch], j) => { if (k.startsWith('t7') && !runs.some(r => r.tests.some(t => t[k] != null))) return;   // (life 7A) its tests appear once a life has them\n"
  "    html += `<div class=\"chart\"><h3>${title}</h3><p>${k}${ch ? ' · dashed: ' + ch : ''}</p><canvas id=\"cv${j}\"></canvas></div>`; });")
s = sub1(s, "    drawChart($('cv' + j), series, ch);\n  });", "    if ($('cv' + j)) drawChart($('cv' + j), series, ch);\n  });")

# the felt body day by day
s = sub1(s, "  html += dayHTML(runs);\n", "  html += dayHTML(runs);\n  html += feelHTML(runs);\n")
s = sub1(s, "// C1 every 10 days (school/real_probe.py)", r"""// (life 7A step 7) the felt body day by day: does it cry less, do its cries stop after help, does it foresee its own feelings?
function feelHTML(runs) {
  const cell = (v, c) => `<td style="padding:2px 8px;${c ? 'color:' + c : ''}">${v ?? ''}</td>`, f = (v, d = 2) => v == null ? '' : (+v).toFixed(d);
  let h = '';
  for (const r of runs.filter(x => x.perDay && x.perDay.some(d => d.feel))) {
    h += `<div class="chart" style="width:100%;max-width:none"><h3>The felt body, day by day (${r.name})</h3><p>D = unmet need, S = contact need, A = activation (means over the day). Cries: moments it made a sound while D was high (> 0.5), of all high-D moments. Foresees: night check of its own prediction of its next feeling (error) against “tomorrow feels like now” (persist): lower is better. Chains: moments free to act / spoke / answered / the light came within 5. Voice when in need: its gain control when D > 0.3 against all moments. Pushes: the ball and teddy it pushed itself.</p>`;
    h += '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:12px;white-space:nowrap"><tr><th>day</th><th>mean D</th><th>mean S</th><th>mean A</th><th>max D</th><th>cries / high D</th><th>bumps</th><th>foresees: error / persist</th><th>chains free / spoke / answered / lit5</th><th>voice gain in need / all</th><th>pushes ball / teddy</th><th>night kept</th></tr>';
    for (const d of r.perDay.slice().reverse()) {
      const F = d.feel || {}, n = F.n || 1, N = d.nightFeel || {}, C = d.chains || {}, V = d.voice || {}, P = d.play || {};
      h += '<tr>' + cell(d.day) + cell(f(F.sumD / n)) + cell(f(F.sumS / n)) + cell(f(F.sumA / n)) + cell(f(F.maxD)) + cell(F.highD != null ? F.saidHighD + ' / ' + F.highD : '', F.highD ? '#e0604a' : null) + cell(F.bumps)
         + cell(N.mae != null ? f(N.mae, 3) + ' / ' + f(N.persist, 3) : '', N.mae != null && N.mae < N.persist ? '#5ec27a' : null) + cell(C.n != null ? `${C.free} / ${C.spoke} / ${C.answered} / ${C.lit5}` : '')
         + cell(V.n ? (V.nNeed ? f(V.sumNeed[0] / V.nNeed) : '–') + ' / ' + f(V.sum[0] / V.n) : '') + cell(P.ball || P.teddy ? `${(P.ball || {}).self || 0} / ${(P.teddy || {}).self || 0}` : '')
         + cell(d.night == null ? '' : d.night ? 'yes' : 'rolled back') + '</tr>';
    }
    h += '</table></div></div>';
  }
  return h;
}
// C1 every 10 days (school/real_probe.py)""")
open(p, 'w').write(s); print('viewer patched')
""""""
