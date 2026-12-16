# viewer video export, part 6: the on-screen canvas keeps the video's shape while recording (letterboxed), the download link is not added to the page
import sys
p = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net-eval/viewer/index.html'
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)

rep('''  const V = REC.lay.v; S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(V.w, V.h, false); camera.aspect = V.w / V.h; camera.updateProjectionMatrix();''',
'''  const V = REC.lay.v; S.sound = 'off'; renderer.setPixelRatio(1); renderer.setSize(V.w, V.h, false); camera.aspect = V.w / V.h; camera.updateProjectionMatrix();
  { const sc = Math.min(r.width / V.w, r.height / V.h), cs = renderer.domElement.style; cs.width = Math.round(V.w * sc) + 'px'; cs.height = Math.round(V.h * sc) + 'px'; cs.marginLeft = Math.round((r.width - V.w * sc) / 2) + 'px'; cs.marginTop = Math.round((r.height - V.h * sc) / 2) + 'px'; }   // on screen: the same shape, letterboxed''')
rep('''renderer.setPixelRatio(o.pr); REC.old = null; resize();''',
'''renderer.setPixelRatio(o.pr); REC.old = null; { const cs = renderer.domElement.style; cs.marginLeft = cs.marginTop = ''; } resize();''')
rep('''document.body.appendChild(a); a.click(); setTimeout(() => a.remove(), 5000);''', '''a.click();''')
open(p, 'w').write(s)
print('video6 patch ok')
