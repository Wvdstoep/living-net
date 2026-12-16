# viewer patch 11 (16 Dec): the setup explainer (data/hl/<key>/setup.json, two parts) opens every highlights video, and the
# explainer card sits in a band under the room instead of over the picture.
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'viewer', 'index.html')
s = open(P).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]; s = s.replace(old, new)

# 1. hlPlan: the setup parts first, chained, then the day's intro
rep("""  await add(d.intro || {}, 0, 0, `day ${d.day} · ${d.life}`, (d.intro || {}).text || '', false);
  for (const h of d.highlights || [])""",
"""  let su = null; try { const r = await fetch(base + 'setup.json'); if (r.ok) su = await r.json(); } catch (e) {}   // (patch 11) the explainer of the setup, once per life
  let at = 0; for (const part of (su && su.parts) || []) { await add(part, at, at, part.title, part.text, false); at = segs[segs.length - 1].i1 + 1; }
  await add(d.intro || {}, at, at, `day ${d.day} · ${d.life}`, (d.intro || {}).text || '', false);
  for (const h of d.highlights || [])""")

# 2. the card in a band under the room: the room is drawn smaller when a highlights mode is on
rep("""  const g = REC.g, cv = REC.cv, V = REC.lay.v; g.fillStyle = '#0c0f12'; g.fillRect(0, 0, cv.width, cv.height); g.drawImage(renderer.domElement, V.x, V.y, V.w, V.h);""",
"""  const g = REC.g, cv = REC.cv, V0 = REC.lay.v, band = REC.hl ? Math.round(V0.h * 0.2) : 0, V = { x: V0.x, y: V0.y, w: V0.w, h: V0.h - band };   // (patch 11) a band under the room for the card
  g.fillStyle = '#0c0f12'; g.fillRect(0, 0, cv.width, cv.height); g.drawImage(renderer.domElement, V.x, V.y, V.w, V.h);""")
rep("""  recCaption(V);
  if (!REC.text || !S.ep) return;""", """  if (band) recCaption({ x: V0.x, y: V0.y + V.h, w: V0.w, h: band });
  if (!REC.text || !S.ep) return;""")
rep("""  const c = REC.cap; if (!c || !c.text) return; const g = REC.g, fs = Math.max(11, Math.round(Math.min(V.h / 26, V.w / 40))), lh = Math.round(fs * 1.3), pad = Math.round(fs * 0.7), tw = V.w - 4 * pad;""",
"""  const c = REC.cap; if (!c || !c.text) return; const g = REC.g, fs = Math.max(11, Math.round(Math.min(V.h / 7.5, V.w / 50))), lh = Math.round(fs * 1.3), pad = Math.round(fs * 0.6), tw = V.w - 4 * pad;   // (patch 11) sized for the band""")
rep("""  const h = pad * 2 + fs * 1.25 + lh * lines.length, y0 = V.y + V.h - h - pad;
  g.fillStyle = 'rgba(12,15,18,0.84)'; g.fillRect(V.x + pad, y0, V.w - 2 * pad, h); g.textBaseline = 'top';""",
"""  const h = Math.min(V.h, pad * 2 + fs * 1.25 + lh * lines.length), y0 = V.y + Math.round((V.h - h) / 2);
  g.fillStyle = '#161b21'; g.fillRect(V.x + pad, y0, V.w - 2 * pad, h); g.textBaseline = 'top';""")
open(P, 'w').write(s); print('applied', len(s))
