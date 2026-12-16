"""(round S, audit 16 Dec) probes10 imitate: the showing happens in a lit room (the person puts the light on first), and the record keeps the
room's brightness at the demo. usage: python3 s3_probe_patch.py <code dir>"""
import sys, ast
root = sys.argv[1]
p = root + '/school/probes10.py'; s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, ('NOT ONCE', s.count(old), old[:90])
    s = s.replace(old, new)

rep("""            for i, b in enumerate(BLOCKS): t9._land(b, spot[0] + 0.22 * math.cos(2.1 * i), spot[1] + 0.22 * math.sin(2.1 * i), 'person', kind='put', dz=0.6)""",
"""            if home.light(r) < 0.3: home.lights[r] = True; home.light_by = 'person'; home.events.append('probe: the person puts the light on first')   # (S3) a showing in the dark (life 10 day 13: brightness 0.03) shows nothing
            T['lit'] = round(float(home.light(r)), 2)
            for i, b in enumerate(BLOCKS): t9._land(b, spot[0] + 0.22 * math.cos(2.1 * i), spot[1] + 0.22 * math.sin(2.1 * i), 'person', kind='put', dz=0.6)""")
rep("""                rec = {'kind': 'imitate', 'day': home.day, 'demo': T['demo'], 'var': T['var'], 'cue': T['cue'],""",
    """                rec = {'kind': 'imitate', 'day': home.day, 'demo': T['demo'], 'var': T['var'], 'cue': T['cue'], 'litAtDemo': T.get('lit'),""")
rep("import math, numpy as np\n", "import math, numpy as np\nfrom school.ledger10 import AWAY   # (S3b) the empty-probe record used AWAY without importing it: a NameError on the evening the self opened the emptied box\n")
ast.parse(s); open(p, 'w').write(s); print('S3 applied to', root)
