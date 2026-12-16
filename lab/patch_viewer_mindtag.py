#!/usr/bin/env python3
"""(2026-12-13) viewer: a stacked label above the robot's head.
   purple line = its thought in words (the inner voice, think.line), yellow line = what it then spoke (said / understood).
   One above the other so thinking-before-speaking and speaking are visible at a glance in the 3D view."""
import io, os, shutil, sys
P = '/app/workspace/living-net-eval/viewer/index.html'
BK = '/app/local/checks/life7b/index.pre_mindtag.html'
s = io.open(P, encoding='utf-8').read()
if 'function setMindTag' in s:
    print('already patched'); sys.exit(0)
os.makedirs(os.path.dirname(BK), exist_ok=True); shutil.copy(P, BK)

# 1. a group above the speech bubble that holds the two stacked labels
A = "  const bubble = new THREE.Group(); bubble.position.y = 1.45; R.add(bubble);"
assert s.count(A) == 1
s = s.replace(A, A + "\n  const mindTag = new THREE.Group(); mindTag.position.y = 1.95; R.add(mindTag);   // (2026-12-13) stacked above the head: purple = its thought in words, yellow = what it spoke")

# 2. the setter, next to setBubble
B = "function setThink(th) {"
assert s.count(B) == 1
NEW = r'''function mindLine(th) {                       // the inner-voice part of think.line, shortened for the 3D label
  if (!th) return '';
  const L = th.line || '';
  const m = L.match(/inner voice sounds like '([^']+)'/); const ends = L.includes('→ speaks') ? '→ speaks' : (L.includes('→ quiet') || L.includes('stays quiet') ? '→ stays quiet' : '');
  if (m) { const sv = th.vSay !== undefined ? ` (say ${th.vSay.toFixed(2)} vs quiet ${(th.vQuiet || 0).toFixed(2)})` : ''; return `💭 '${m[1]}'${sv} ${ends}`.trim(); }
  if (L) return '💭 ' + (L.length > 70 ? L.slice(0, 68) + '…' : L);
  return th.heard ? '💭 (inner voice)' : '';
}
function setMindTag(f) {
  const r = S.objs.robot; if (!r.mindTag) return;
  const th = f.think; const thought = (th && (th.heard || th.line)) ? mindLine(th) : '';
  const spoke = f.said ? (f.understood ? `🗣 “${f.understood}” — understood` : (f.own ? `🗣 ~${f.own} — not understood` : '🗣 ~~~ (babble)')) : (thought ? '🤐 stayed quiet' : '');
  const key = thought + '|' + spoke; if (r.mindKey === key) return; r.mindKey = key;
  r.mindTag.clear(); if (!thought && !spoke) return;
  let y = 0;
  if (spoke) { const l = label(spoke, { size: 30, scale: 0.26, bg: f.said ? 'rgba(240,180,41,0.95)' : 'rgba(120,120,120,0.75)', fg: f.said ? '#111' : '#eee' }); l.position.y = y; r.mindTag.add(l); y += 0.3; }
  if (thought) { const l = label(thought, { size: 30, scale: 0.26, bg: 'rgba(166,120,240,0.95)', fg: '#111' }); l.position.y = y; r.mindTag.add(l); }
}
'''
s = s.replace(B, NEW + B)

# 3. the robot group must carry the new group
import re
C = re.search(r"S\.objs\.robot = \{[^\n]*\}", s)
assert C, 'robot object literal not found'
lit = C.group(0); assert 'bubble' in lit
newlit = lit.replace('bubble', 'bubble, mindTag', 1) if 'mindTag' not in lit else lit
s = s.replace(lit, newlit)

# 4. per-moment update, right after setThink
D = "  setThink(f.think);\n"
assert s.count(D) == 1
s = s.replace(D, D + "  setMindTag(f);                                                   // (2026-12-13) purple thought / yellow speech stacked above the head\n")
io.open(P, 'w', encoding='utf-8').write(s)
print('patched; backup', BK)
