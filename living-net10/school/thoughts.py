"""
thoughts.py — reads a moment of its thinking out for people (the viewer only; it changes nothing in the network).

The network thinks in its own senses: imagined steps of its core, no words. To let us follow, what it imagined is read out
through ITS OWN parts, never ours:
  what it expects to hear / name there   its word head (out_words) on the imagined state
  where it thinks it would be            the room read-out of the viewer (the same probe as its room belief)
  how good that would be                 its worth head (out_value)
  what its inner voice sounds like       its own mouth + decoder, heard by the same listener the person uses
The thinking sound is that inner voice, only at moments it really thinks: it pondered extra steps, or it seriously weighed
speaking (saying it was worth about as much as staying quiet, or more). Other moments are silent.
"""
import numpy as np, torch

N_WAVE = 4000


def move_words(c):
    fwd, turn, press = c
    if press: return 'press (the switch?)'
    if fwd < 0.05: return 'wait'
    side = 'left' if turn < 0 else 'right'
    return f"go {'sharp ' if abs(turn) >= 30 else ''}{side}"


@torch.no_grad()
def _read(net, h, W, rooms, words):
    w = torch.log_softmax(net.out_words(h), 1) - net.alpha * torch.log(net._p0() + 1e-9)
    i = int(w[0].argmax()); r = int(torch.softmax(h @ W, 1)[0].argmax()) if W is not None else None
    return words[i], (rooms[r] if r is not None else None)


def thought(net, think, W, rooms, words, listener=None, wish=None, said=None):   # wish: kept for callers; cands[0] is the wish
    """think: the dict plan()/ponder() gave (with explain=True). -> (line for people, wave or None), and drops the private keys"""
    k = think.get('steps', 0); h1 = think.pop('_h1', None); j = think.pop('_j', None); wave = think.pop('_wave', None)
    parts = [f'thinks {k} extra step{"s" if k > 1 else ""} first' if k else 'quick look ahead']
    cands = think.get('cands') or []
    if h1 is not None and cands:
        cs = [(c['fwd'], c['turn'], c['press']) for c in cands]
        best_word, best_room = _read(net, h1[j:j + 1], W, rooms, words)
        room = (best_room if 'room' in best_room else best_room + ' room') if best_room else None
        same = j == 0 or abs(cands[j]['v'] - cands[0]['v']) < 1e-3
        what = f"keeps its first wish ({move_words(cs[0])})" if same else f"changes its mind: {move_words(cs[j])} instead of {move_words(cs[0])}"
        line = f"{what} → expects '{best_word}'" + (f" in the {room}" if room else '') + f", worth {cands[j]['v']:.2f}" + ('' if same else f" vs {cands[0]['v']:.2f}")
        parts.append(line)
    vs, vq = think.get('vSay'), think.get('vQuiet')
    weighed = vs is not None and abs(vs - vq) >= 0.01 and vs >= vq - 0.05   # its inner voice changed what it expects, and speaking was in the running
    if vs is not None:
        guess = None
        if wave is not None and listener is not None:
            g, _ = listener.hear(wave); guess = g or getattr(listener, 'guess', None)
        sound = f"its inner voice sounds like '{guess}'" if guess else 'its inner voice is a mumble'
        if weighed or said: parts.append(f"{sound}; saying it: {vs:.2f}, quiet: {vq:.2f} → {'speaks' if said else 'stays quiet'}")
        else: parts.append(f"{sound}; it makes no difference yet ({vs:.2f}) → {'speaks' if said else 'stays quiet'}")
    real = k > 0 or weighed or bool(said and vs is not None)          # it really thought: extra steps, a real weighing of speaking, or it spoke after thinking
    out_wave = None
    if real and wave is not None:
        out_wave = np.zeros(N_WAVE, np.float32); n = min(N_WAVE, len(wave)); out_wave[:n] = wave[:n]
    think['line'] = ' · '.join(parts); think['heard'] = out_wave is not None
    return think['line'], out_wave
