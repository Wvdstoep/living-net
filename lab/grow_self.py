"""grow_self.py (2026-12-12): life 4 grows, keeping all it knows.
  - words: its vocabulary grows to the talking family's (school/family.py; old words keep their numbers)
  - core: H 256 -> 512 units; ears: the old ear + a bigger new one beside it (livingnet/ear.py WideEar); hearing into the core 64 -> 128
New parts start switched off toward everything old (their outgoing weights are zero), so at the moment of growth it acts, says
and fills in exactly as before; they learn as it lives. Its optimizer starts fresh (a warm-up night, as when words were added).
Usage (from living-net; no run living on this self):  python3 ../living-net-eval/lab/grow_self.py <self.pt> <out self.pt>"""
import sys, os, torch; sys.path.insert(0, '.')
from livingnet.net5 import LivingNet5
from livingnet.ear import Ear, WideEar
from school.run_life import world_words
H1, EAR1, D2, CH2, W2 = 512, 128, 128, 256, 96

def grow(old_p, new_p):
    V = len(world_words('baby', family=True))
    n0 = LivingNet5.load_self(old_p, steps=12, batch=16, seed=0, V=V, mouth=2, think=True)
    H0, E0 = n0.H, n0.ear_dim; assert H0 < H1
    n1 = LivingNet5(V, d_eye=n0.d_eye, H=H1, home=n0.home, alpha=n0.alpha, steps=12, batch=16, seed=0, window=n0.window, burn=n0.burn, carry=n0.carry,
                    blind=n0.blind, ear_dim=EAR1, ears=WideEar(n0.ears, Ear(d=D2, w=W2, ch=CH2)), eyes=n0.eyes, stereo=n0.stereo, acuity=n0.acuity,
                    mouth=2, talk=n0.talk, think=n0.think)
    sd0, sd1 = n0.state_dict(), n1.state_dict(); out = {}; e_at = 128 + 128 + 64 + 32 + 32 + 32   # where hearing enters the core
    def core_cols(w0, w1):                                           # old input columns -> their new places (hearing block widened)
        w1[:, :e_at + E0] = w0[:, :e_at + E0]; w1[:, e_at + EAR1:] = w0[:, e_at + E0:]; w1[:, e_at + E0:e_at + EAR1] = 0
    for k, w1 in sd1.items():
        k0 = k.replace('ears.a.', 'ears.') if k.startswith('ears.a.') else k
        if k.startswith('ears.b.') or k0 not in sd0: out[k] = w1; continue           # the new ear: as born
        w0 = sd0[k0]
        if w0.shape == w1.shape: out[k] = w0.clone(); continue
        w = w1.clone()
        if k == 'core.weight_ih':
            for c in range(3):
                r0, r1 = slice(c * H0, (c + 1) * H0), slice(c * H1, c * H1 + H0); blk = w[r1].clone(); core_cols(w0[r0], blk); w[r1] = blk
        elif k == 'core.weight_hh':
            for c in range(3): w[c * H1:c * H1 + H0, :H0] = w0[c * H0:(c + 1) * H0]; w[c * H1:c * H1 + H0, H0:] = 0
        elif k in ('core.bias_ih', 'core.bias_hh'):
            for c in range(3): w[c * H1:c * H1 + H0] = w0[c * H0:(c + 1) * H0]
        elif k == 'ear.weight': w[:E0, :w0.shape[1]] = w0; w[:E0, w0.shape[1]:] = 0
        elif k == 'ear.bias': w[:E0] = w0
        elif k == 'focus_q.weight': w[:] = 0; w[:, :H0] = w0[:, :H0]; w[:, H1:] = w0[:, H0:]
        elif w0.dim() == 2 and w0.shape[1] == H0 and w1.shape[1] == H1 and w1.shape[0] >= w0.shape[0]:   # a head reading the core
            w[:] = 0; w[:w0.shape[0], :H0] = w0
        elif w0.dim() == 1 and w1.shape[0] > w0.shape[0]: w[:] = 0; w[:w0.shape[0]] = w0                 # its bias (out_sound: new ear rows)
        else: raise SystemExit(f'cannot grow {k}: {tuple(w0.shape)} -> {tuple(w1.shape)}')
        out[k] = w
    n1.load_state_dict(out)
    n1.mem = n0.mem; n1.diary = n0.diary; n1.age_days, n1.nights, n1.trained = n0.age_days, n0.nights, n0.trained
    n1.h = torch.cat([n0.h, torch.zeros(H1 - H0)]); n1.yes_word, n1.no_word = n0.yes_word, n0.no_word
    n1.opt = torch.optim.Adam(n1.parameters(), n0.opt.param_groups[0]['lr'])
    n1.save_self(new_p + '.part'); os.replace(new_p + '.part', new_p)
    c0, c1 = sum(p.numel() for p in n0.parameters()), sum(p.numel() for p in n1.parameters())
    print(f'grown: {c0 / 1e6:.2f} M -> {c1 / 1e6:.2f} M parameters; words {n0.words_grown} -> {V}; core {H0} -> {H1}; ears {n0.ears.d_out} -> {n1.ears.d_out}', flush=True)
    return n0, n1

if __name__ == '__main__': grow(sys.argv[1], sys.argv[2])
