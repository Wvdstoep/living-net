"""patch_viewer_life8.py (13 Dec 2026): the feel panel shows life 8's five new feelings and the two stores (energy, rest) when a frame has them;
older frames (5 feelings) look as before. Idempotent; backup viewer/index.pre_life8.html."""
import os, shutil
V = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'viewer', 'index.html')
s = open(V).read()
OLD = """    const nm = { D: 'need (D)', S: 'contact (S)', A: 'activation (A)', g: 'goal trace (g)', P: 'pain (P)' }, col = { D: '#e0604a', S: '#5aa9e6', A: '#e0a030', g: '#a678f0', P: '#ff3030' };
    const ev = Object.entries(f.feelEv || {}).filter(([k, v]) => v && k !== 'frozen').map(([k, v]) => `${k}${typeof v === 'number' && v !== 1 ? ' ' + v.toFixed(2) : ''}`);
    H.push(`<div class="note" style="border-left:3px solid #e0604a;padding-left:6px">❤ <b style="color:var(--text)">How it feels</b> ${['D', 'S', 'A', 'g', 'P'].map((k, j) =>"""
NEW = """    const nm = { D: 'need (D)', S: 'contact (S)', A: 'activation (A)', g: 'goal trace (g)', P: 'pain (P)', B: 'boredom (B)', H: 'hunger (H)', T: 'stress (T)', W: 'weakness (W)', Z: 'satisfaction (Z)', Y: 'tiredness (Y)' },
      col = { D: '#e0604a', S: '#5aa9e6', A: '#e0a030', g: '#a678f0', P: '#ff3030', B: '#888', H: '#f08030', T: '#d03060', W: '#707090', Z: '#50c070', Y: '#6080c0' };
    const keys = f.feel.length >= 11 ? ['D', 'S', 'A', 'g', 'P', 'B', 'H', 'T', 'W', 'Z', 'Y'] : f.feel.length >= 6 ? ['D', 'S', 'A', 'g', 'P', 'B'] : ['D', 'S', 'A', 'g', 'P'];   // (life 8) eleven feelings
    const ev = Object.entries(f.feelEv || {}).filter(([k, v]) => v && k !== 'frozen' && k !== 'E' && k !== 'R').map(([k, v]) => `${k}${typeof v === 'number' && v !== 1 ? ' ' + v.toFixed(2) : ''}`);
    const bar = (label, v, c) => `<span style="display:inline-block;margin-left:8px"><span class="sub">${label}</span> <span style="display:inline-block;width:90px;height:9px;background:#222;vertical-align:middle;border-radius:3px"><span style="display:block;width:${Math.round(Math.max(0, Math.min(1, v)) * 100)}%;height:9px;background:${c};border-radius:3px"></span></span> <b style="color:var(--text)">${v.toFixed(2)}</b></span>`;
    if (f.energy != null) H.push(`<div class="note" style="border-left:3px solid #f0a030;padding-left:6px">🍼 <b style="color:var(--text)">Its stores</b> ${bar('energy (food)', f.energy, f.energy < 0.25 ? '#ff3030' : f.energy < 0.5 ? '#f0a030' : '#50c070')}${f.rest != null ? bar('rest (sleep)', f.rest, f.rest < 0.25 ? '#ff3030' : '#6080c0') : ''} <span class="sub">(life 8: it drains with time, moving and crying; milk fills it; a night fills the rest)</span></div>`);
    H.push(`<div class="note" style="border-left:3px solid #e0604a;padding-left:6px">❤ <b style="color:var(--text)">How it feels</b> ${keys.map((k, j) =>"""
if NEW in s: print('already applied')
else:
    assert s.count(OLD) == 1, s.count(OLD)
    b = V.replace('index.html', 'index.pre_life8.html')
    if not os.path.exists(b): shutil.copy2(V, b)
    open(V, 'w').write(s.replace(OLD, NEW)); print('patched viewer')
