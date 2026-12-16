# viewer video export, part 3: wall clock for the picture (the audio clock can stand still in some browsers), a save-again link, day in the file name
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

rep("  if (REC.on && S.ep) { S.t = Math.max(0, (AC.currentTime - REC.t0) / MOMENT * REC.speed);",
    "  if (REC.on && S.ep) { S.t = Math.max(0, (performance.now() - REC.p0) / 1000 / MOMENT * REC.speed);")
rep("      REC.t0 = AC.currentTime + 0.3; REC.on = true; S.playing = true;",
    "      REC.p0 = performance.now() + 300; REC.t0 = AC.currentTime + 0.3; REC.on = true; S.playing = true;   // the same instant on both clocks: picture by the wall clock, sound on the audio clock")
rep("""  const fname = `${name0}-${units.length > 1 ? 'life' : (units[0].self.match(/day-\\d+/) || ['ep' + units[0].ep])[0]}-${REC.speed}x.webm`;""",
    """  const dayName = units[0].self.endsWith('/now') && S.data ? 'day-' + String(S.data.age_days).padStart(3, '0') : (units[0].self.match(/day-\\d+/) || ['ep' + units[0].ep])[0];
  const fname = `${name0}-${units.length > 1 ? 'life' : dayName}-${REC.speed}x.webm`;""")
rep("""document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 5000);
    $('vidState').textContent = `saved ${fname} (${(blob.size / 1e6).toFixed(1)} MB)`; };""",
    """document.body.appendChild(a); a.click(); setTimeout(() => a.remove(), 5000);
    if (REC.lastUrl) URL.revokeObjectURL(REC.lastUrl); REC.lastUrl = a.href;
    $('vidState').innerHTML = `saved ${fname} (${(blob.size / 1e6).toFixed(1)} MB) · <a href="${a.href}" download="${fname}" style="color:var(--accent)">save again</a>`; };""")
open(p, 'w').write(s)
print('video3 patch ok')
