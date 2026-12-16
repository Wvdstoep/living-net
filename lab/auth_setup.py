"""auth_setup.py (16 Dec 2026): makes the one-time setup code for the viewer's owner account.
The code itself is printed once; the server keeps only its sha256 (viewer/lab/.signup.json, mode 600) and an expiry.
Signing up uses the code up and deletes the file; once viewer/lab/.auth.json exists this script refuses.
Run from living-net-eval: python3 lab/auth_setup.py [hours valid, default 24]"""
import os, sys, json, time, secrets, hashlib
LAB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'viewer', 'lab')
if os.path.exists(os.path.join(LAB, '.auth.json')): sys.exit('the owner account exists already: no setup code needed')
hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24
A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
code = '-'.join(''.join(secrets.choice(A) for _ in range(5)) for _ in range(4))
f = os.path.join(LAB, '.signup.json'); tmp = f + '.tmp'
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, 'w') as o: json.dump({'hash': hashlib.sha256(code.encode()).hexdigest(), 'exp': int((time.time() + hours * 3600) * 1000)}, o)
os.replace(tmp, f)
print(code, '(valid', hours, 'h, one use)')
