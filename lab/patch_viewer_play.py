"""patch_viewer_play.py (the user, 2026-12-13): the viewer
  1. the C1 section (real photos through a frozen copy of life 4/5, every 10 days) is gone: those runs are over
  2. play with any day that has a kept self: a 🎮 mark behind such days in the day picker, a '🎮 play with this day' button in the
     day line, and a picker of all kept selves in the play card (was: one button, the newest self of life 4)
  3. the sound note for live days says when inner sound / thinking are kept (7B code) instead of 'never'
Idempotent; backup /app/local/checks/life7b/index.pre_play.html. Run: python3 lab/patch_viewer_play.py"""
import os, re, shutil
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(EV, 'viewer', 'index.html'); s = open(P).read()
if 'playKeyFor' in s: print('already patched'); raise SystemExit
shutil.copy2(P, '/app/local/checks/life7b/index.pre_play.html')

def rep(old, new, n=1):
    global s; assert s.count(old) == n, (old[:80], s.count(old)); s = s.replace(old, new)

# 1. C1 out
i = s.index('// C1 every 10 days'); j = s.index('\nasync function', i); j2 = s.index('\nfunction ', i); j = min(j, j2) + 1
s = s[:i] + s[j:]
rep("  let C1 = null; try { const r = await fetch('data/c1-history.json', { cache: 'no-store' }); if (r.ok) C1 = await r.json(); } catch (e) {}\n", '')
rep('  html += c1HTML(C1);\n', '')
rep("  if (C1 && C1.length && $('cvC1')) drawChart($('cvC1'), [{ color: '#4cc38a', pts: C1.map(r => [r.age_days, r.wordSure]) }, { color: '#5aa9e6', pts: C1.map(r => [r.age_days, r.drawnWordSure]) }]);\n", '')

# 2. kept selves
rep("const S = { data: null, ep: null, t: 0, playing: true, speed: 1, follow: false, low: true, objs: {}, sound: 'off', voice: false, said: '' };",
    "const S = { data: null, ep: null, t: 0, playing: true, speed: 1, follow: false, low: true, objs: {}, sound: 'off', voice: false, said: '' };\n"
    "let SELVES = [];                                                   // (2026-12-13) kept selves you can play with: data/play/selves.json (lab/play_selves.py)\n"
    "function playKeyFor(name, day) { if (!name || !name.startsWith('live/')) return null; const run = name.split('/')[1]; const k = SELVES.find(x => x.run === run && x.day === day && !x.newest) || SELVES.find(x => x.run === run && x.day === day); return k ? k.key : null; }\n"
    "async function startPlay(key) { playMsg('starting…'); const j = await playApi({ action: 'play', run: key, settings: {} }); if ($('selfSel').value !== 'play') { $('selfSel').value = 'play'; playMode(true); } playMsg(j.ok ? 'asked; loading its self takes ~30 s' : 'refused: ' + j.error); }")
rep("let liveRuns = []; try { liveRuns = await (await fetch('data/live/runs.json?' + Date.now())).json(); } catch (e) {}",
    "let liveRuns = []; try { liveRuns = await (await fetch('data/live/runs.json?' + Date.now())).json(); } catch (e) {}\n"
    "try { SELVES = (await (await fetch('data/play/selves.json?' + Date.now())).json()).selves || []; } catch (e) {}")
rep("${isReal ? 'the real recordings (2 days of living-lab, 434 photos)' : 'day ' + x.day}${x.test ? ' ✎ test day' : ''}",
    "${isReal ? 'the real recordings (2 days of living-lab, 434 photos)' : 'day ' + x.day}${x.test ? ' ✎ test day' : ''}${SELVES.some(z => z.run === r.key && z.day === x.day && !z.newest) ? ' 🎮' : ''}")
rep("${ep.talkDay ? ` · said ${ep.talkDay.said}, understood ${ep.talkDay.understood}` : ''}`; }",
    "${ep.talkDay ? ` · said ${ep.talkDay.said}, understood ${ep.talkDay.understood}` : ''}`;\n"
    "  const pk = playKeyFor(S.liveName, d.age_days);                   // (2026-12-13) a kept self of this day: play with it\n"
    "  if (pk && d.live) { $('liveInfo').innerHTML += ` · <button id=\"livePlay\" title=\"a copy of this day's self lives in real time: you are the person\">🎮 play with this day</button>`; $('livePlay').onclick = () => startPlay(pk); } }")
rep("A copy of the newest saved self of the run you pick in the Lab lives here in real time.", "A copy of the self you pick here (the newest of a run, or a kept test day: 🎮 in the day list) lives here in real time.")
rep("<div class=\"row\"><button class=\"go\" id=\"plStart\">Start play (newest self of life 4)</button> <span id=\"playMsg\" class=\"note\"></span></div>`;",
    "<div class=\"row\"><select id=\"plSel\">${SELVES.map(x => `<option value=\"${x.key}\" ${x.key === PL.pick ? 'selected' : ''}>${x.name}</option>`).join('')}</select> <button class=\"go\" id=\"plStart\">Start play</button> <span id=\"playMsg\" class=\"note\"></span></div>`;")
rep("  if ($('plStart')) $('plStart').onclick = async () => { playMsg('starting…'); const j = await playApi({ action: 'play', run: 'life4', settings: {} }); playMsg(j.ok ? 'asked; loading its self takes ~30 s' : 'refused: ' + j.error); };",
    "  if ($('plSel')) $('plSel').onchange = e => { PL.pick = e.target.value; };\n"
    "  if ($('plStart')) $('plStart').onclick = () => startPlay($('plSel') ? $('plSel').value : (SELVES[0] || {}).key);")
# 3. the sound note
rep("live days keep what its ears heard and its voice (from day 10 on); not its inner sound.", "live days of life 7A keep what its ears heard and its voice; its inner sound and its thinking are kept from the 7B code on (the next life, or 7A continued in it).")
open(P, 'w').write(s); print('viewer patched')
