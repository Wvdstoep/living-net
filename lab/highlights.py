#!/usr/bin/env python3
"""highlights.py (16 Dec 2026) - the special moments of a recorded day, each with an explainer text and a spoken narration,
for the viewer's video export ('highlights only' in the classic 3D view). Nothing is edited by hand:

  1. every frame of the day (viewer/data/live/<key>/day-NNN.json, the lived episode) is scored on what the simulation recorded:
     the hand's changes (lift, open, close, put into / on, stack, give, push, squeak...), the lamp it switched itself, the events the
     home wrote (understood "word", fed, cried, conflict, back to the X from memory, the echo and word lessons, left alone, ...),
     real thinking (steps ahead before acting). A thing handled for the first time in its life scores extra (memory.json per life).
  2. moments close together merge into one segment (3 s before the first, 7 s after the last); the best MAX segments of the day
     are kept, in the order of the day; an intro and an outro frame the day.
  3. the words: a language model on Featherless (the owner's token at /app/local/secrets/featherless.token, mode 600, read only here,
     never printed; --model picks the model) turns the facts of each segment into one or two spoken sentences and a short title, with
     the rule to say only what the facts say; without the token, or with --no-llm, a plain template does it.
  4. the voice: piper (the family's TTS model, one fixed narrator speaker) speaks every text to a 16 kHz wav.

Output (small, read by the viewer): viewer/data/hl/<key>/day-NNN.json + day-NNN-hNN.wav, -intro.wav, -outro.wav.

  python3 lab/highlights.py curriculum_life11-s1 2 3        # these days
  python3 lab/highlights.py curriculum_life11-s1 --all      # every recorded day of that life that has no highlights yet
  python3 lab/highlights.py --new                           # the same for every life the viewer shows (the hourly watch runs this)
  options: --max 8  --no-llm  --no-voice  --force  --model deepseek-ai/DeepSeek-V4.1-Flash  --speaker 850
"""
import os, sys, json, re, math, time, argparse, wave, collections, glob

EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = os.path.join(EV, 'viewer', 'data', 'live'); OUT = os.path.join(EV, 'viewer', 'data', 'hl')
KEY_PATH = '/app/local/secrets/featherless.token'; API = 'https://api.featherless.ai/v1/chat/completions'; MODEL = 'deepseek-ai/DeepSeek-V4.1-Flash'   # Featherless (thinking off: 2 s an answer, faithful; zai-org/GLM-5.3-Flash is the second choice; Kimi-K3 invents): OpenAI-style chat completions
VOICE_MODEL = os.path.join(EV, 'datasets', 'voices', 'en_US-libritts_r-medium.onnx'); SPEAKER = 850   # a held-out voice: never one of the family's training voices
MOMENT = 0.5; PRE, POST, GAP, SEED = 6, 14, 8, 3

def clock(h):
    if h is None: return ''
    return '%02d:%02d' % (int(h) % 24, int((h % 1) * 60))

def nice(n):
    n = str(n or 'thing'); m = re.match(r'^([a-z]+)(\d+)$', n)
    return f'{m.group(1)} {m.group(2)}' if m else n.replace('_', ' ')

def room_name(world, idx):
    try:
        r = (world or {}).get('rooms') or []; r = r[int(idx)]
        return r.get('name') if isinstance(r, dict) else str(r)
    except Exception: return None

# ---------- 1. the moments ----------
CHANGE = {   # kind by self -> (score, text, title)
    'lift': (10, 'it lifts the {t} with its own hand', 'lifts the {t}'), 'open': (9, 'it opens the {t}', 'opens the {t}'), 'close': (7, 'it closes the {t}', 'closes the {t}'),
    'in': (12, 'it puts the {t} into the {into}', '{t} into the {into}'), 'on': (8, 'it puts the {t} on the {on}', '{t} on the {on}'), 'put': (6, 'it puts the {t} down on the {on}', 'puts the {t} down'),
    'stack': (12, 'it stacks the {t} on the {on}', 'stacks the {t}'), 'give': (9, 'it gives the {t} to the person', 'gives the {t}'), 'out': (9, 'it takes the {t} out of the {of}', '{t} out of the {of}'),
    'push': (3, 'it pushes the {t}', 'pushes the {t}'), 'nudge': (1, 'it nudges the {t}', 'nudges the {t}'), 'touch': (1, 'it touches the {t}', 'touches the {t}'),
    'drop': (3, 'it drops the {t}', 'drops the {t}'), 'fall': (2, 'the {t} falls from its hand', 'the {t} falls'), 'play': (7, 'it starts the {t} playing', 'plays the {t}'),
    'squeak': (7, 'it squeezes the {t} and it squeaks', 'the {t} squeaks'), 'shake': (5, 'it shakes the {t}', 'shakes the {t}'), 'topple': (2, 'it topples the {t}', 'topples the {t}'),
    'fill': (6, 'it fills the {t}', 'fills the {t}'), 'spill': (4, 'it spills the {t}', 'spills the {t}'), 'try': (2, 'it tries to take the {t}', 'reaches for the {t}')}
PERSON = {'lift': (2, 'the person lifts the {t}'), 'put': (2, 'the person puts the {t} on the {on}'), 'in': (3, 'the person puts the {t} into the {into}'), 'stack': (3, 'the person stacks the {t} on the {on}'),
          'give': (6, 'the person gives it the {t}'), 'open': (3, 'the person opens the {t}'), 'close': (2, 'the person closes the {t}'), 'out': (3, 'the person takes the {t} out of the {of}'), 'fill': (3, 'the person fills the {t}'), 'shake': (3, 'the person shakes the {t}')}
EVENTS = [   # (regex on the event string, score, text or None = the string itself, title, kind)
    (r'^understood "(.+?)"', 10, 'it says "{1}" and the person understands it', 'understood: {1}', 'understood'),
    (r'^back to the (\w+)', 9, 'it goes back to the {1} by itself, from memory: the {1} was not in sight', 'back to the {1} from memory', 'memory'),
    (r'^the person feeds it', 6, 'the person feeds it', 'fed', 'fed'), (r'^it cried hungry; nobody', 6, 'it cries from hunger, but nobody is listening', 'cries hungry, nobody near', 'cry'),
    (r'^it cried hungry', 5, 'it cries from hunger', 'cries hungry', 'cry'), (r'^it cried', 4, None, 'cries', 'cry'),
    (r'^conflict toy-vs-parent', 5, 'two wants pull at once: the toy or the parent', 'toy or parent', 'conflict'), (r'^conflict (.+)', 4, 'two wants pull at once: {1}', 'a conflict', 'conflict'),
    (r'^the person came and put the light on', 6, 'it asked, and the person comes and puts the light on', 'the person brings light', 'help'),
    (r'^it called out in the dark', 2, 'it calls out in the dark', 'calls out in the dark', 'call'), (r'^it called out at the light', 2, 'it calls out at the light', 'calls at the light', 'call'),
    (r'^nobody near to hear it', 1, None, 'nobody near', 'call'), (r'^the person was not listening', 1, None, 'not heard', 'call'),
    (r'^echo game', 3, 'the echo game: the person says a word and waits for its try', 'the echo game', 'lesson'), (r'^word lesson:.*yes!', 6, 'the word lesson: its try is praised', 'praised', 'lesson'),
    (r'^word lesson:.*names the (\w+)', 3, 'the word lesson: the person names the {1}', 'the {1} is named', 'lesson'), (r'^word lesson', 2, None, 'word lesson', 'lesson'),
    (r'^light lesson:.*explains', 4, 'the light lesson: the person explains the switch', 'the light lesson', 'lesson'), (r'^light lesson', 2, None, 'light lesson', 'lesson'),
    (r'^did you say "(.+?)"', 5, 'the person hears something like "{1}" in its sound and asks back: did you say {1}?', 'did you say {1}?', 'talk'),
    (r'^did you say', 4, 'the person asks: did you say that?', 'did you say', 'talk'),
    (r'^word lesson:.*answers its sound with the name - "(.+?)"', 5, 'the word lesson: the person answers its sound with the word "{1}"', 'answered with "{1}"', 'lesson'),
    (r'^it called out at the light - "(.+?)"', 3, 'it calls out at the light: "{1}"', 'calls "{1}" at the light', 'call'),
    (r'^called: "(.+?)" \(they are coming\)', 5, 'it calls "{1}", and they are coming', 'calls "{1}": they come', 'call'),
    (r'^called: "(.+?)" \(acknowledged\)', 4, 'it calls "{1}" and the person answers it', 'calls "{1}": answered', 'call'),
    (r'^it cried hungry: "(.+?)" \(the milk is coming\)', 7, 'it cries from hunger, a sound like "{1}", and the milk is coming', 'cries "{1}": the milk comes', 'cry'), (r'^the person leaves it alone', 5, 'the person leaves it alone', 'left alone', 'alone'),
    (r'^the person is back with it', 4, 'the person is back with it', 'the person is back', 'alone'), (r'^the person stops short', 2, None, 'the person stops short', 'person'),
    (r'^person lifts the (\w+)', 2, 'the person lifts the {1}', 'the person lifts the {1}', 'person'), (r'^person puts the (\w+)', 2, 'the person puts the {1} down', 'the person puts the {1}', 'person'),
    (r'^person touches the (\w+)', 2, 'the person touches the {1}', 'the person touches the {1}', 'person'), (r'^person looks at the (\w+)', 2, 'the person looks at the {1}', 'joint attention', 'person'),
    (r'^(\w+) pushed \(self\)', 3, 'it pushes the {1}', 'pushes the {1}', 'push'), (r'^(\w+) push blocked \(self\)', 2, 'it pushes the {1} but it does not move', '{1} does not move', 'push'),
    (r'^ladder (\d+)', 1.5, 'the light ladder, step {1}: at the switch', 'light ladder {1}', 'ladder'), (r'^approach', 2, 'it approaches the thing it was asked to', 'approach', 'ladder'),
    (r'^put down', 2, 'the person puts it down', 'put down', 'carry'), (r'^need: (\w+)', 2, 'a need shows: {1}', 'need: {1}', 'need'),
    (r'^the curtains are (\w+)', 1, 'the curtains are {1}', 'curtains {1}', 'house'), (r'^the blocks falls', 1, 'the blocks fall', 'the blocks fall', 'house'),
    (r'^imitat', 6, None, 'imitation', 'imitation'), (r'^bump', 1, 'it bumps into something', 'bump', 'bump'), (r'^gave up', 3, None, 'gives up', 'give up')]
EVENTS = [(re.compile(p), s, t, ti, k) for p, s, t, ti, k in EVENTS]

def moments(frames, world, memory):
    """[{i, score, kind, text, title}] for every notable moment of the day; memory: {'handled': [...]} across the life so far (updated here)"""
    out = []; lamp_first = True; handled = set(memory.setdefault('handled', [])); today_handled = set()
    words = set(memory.setdefault('words', [])); today_words = set(); first_sound = memory.get('firstSound')
    for i, f in enumerate(frames):
        l9 = f.get('life9') or {}; drv = f.get('driver')
        if f.get('said'):                                                          # (patch 2) its own sounds
            own = f.get('own')
            if not first_sound:
                first_sound = True; memory['firstSound'] = {'day': memory.get('dayNow', 0), 'i': i}
                out.append({'i': i, 'score': 9, 'kind': 'speech', 'text': 'it makes the first sound of its life' + (f', and it comes out close to the word "{own}"' if own else ', a mumble that is no word yet'), 'title': 'its first sound'})
            elif own and own not in words and own not in today_words:
                today_words.add(own); out.append({'i': i, 'score': 5, 'kind': 'speech', 'text': f'its sound comes out close to the word "{own}" for the first time in its life', 'title': f'first "{own}"'})
        for c in (l9.get('change') or []):
            k, by, t = c.get('kind'), c.get('by'), c.get('thing')
            sub = {'t': nice(t), 'into': nice(c.get('into')), 'on': nice(c.get('on')), 'of': nice(c.get('of'))}
            if by == 'self' and k in CHANGE:
                s, txt, ti = CHANGE[k]; txt, ti = txt.format(**sub), ti.format(**sub)
                if k in ('lift', 'open', 'in', 'stack', 'give', 'out', 'play', 'squeak') and t and t not in handled and t not in today_handled:
                    s += 6; txt += ', for the first time in its life'; today_handled.add(t)
                if k == 'give' and c.get('to') and c.get('to') != 'person': txt = txt.replace('to the person', 'to the ' + nice(c.get('to')))
                out.append({'i': i, 'score': s, 'kind': 'hand:' + k, 'text': txt, 'title': ti})
            elif by in ('person', 'carrier') and k in PERSON:
                s, txt = PERSON[k]; txt = txt.format(**sub)
                if k == 'give' and c.get('to') == 'self': txt = f"the person gives it the {sub['t']}"
                out.append({'i': i, 'score': s, 'kind': 'person:' + k, 'text': txt, 'title': txt.replace('the person ', 'person ')})
        lamp = l9.get('lamp')
        if lamp and lamp.get('by') == 'self':
            rn = room_name(world, lamp.get('room')); where = f' in the {rn}' if rn else ''
            out.append({'i': i, 'score': 8 if lamp_first else 4, 'kind': 'lamp', 'text': f"it presses the switch itself and the light{where} goes {'on' if lamp.get('on') else 'off'}" + (' - the first time today' if lamp_first else ''), 'title': 'the light, by itself'}); lamp_first = False
        for e in (f.get('events') or []):
            s_ = str(e)
            if s_.startswith('today:'): continue
            for rx, sc, txt, ti, kind in EVENTS:
                m = rx.search(s_)
                if not m: continue
                g = {str(j + 1): nice(v) for j, v in enumerate(m.groups())}
                def fmt(x): return re.sub(r'\{(\d)\}', lambda mm: g.get(mm.group(1), ''), x)
                out.append({'i': i, 'score': sc, 'kind': kind, 'text': fmt(txt) if txt else s_, 'title': fmt(ti)}); break
            else:
                if len(s_) < 70 and not re.match(r'^(need|ladder|approach)', s_): out.append({'i': i, 'score': 1.5, 'kind': 'event', 'text': s_, 'title': s_[:40]})
        th = f.get('think') or {}
        if th.get('steps'): out.append({'i': i, 'score': 5, 'kind': 'think', 'text': f"it stops and thinks: {th['steps']} step{'s' if th['steps'] != 1 else ''} ahead in its head before it acts", 'title': 'thinks before acting'})
        if f.get('said') and f.get('understood') and not any(o['i'] == i and o['kind'] == 'understood' for o in out):
            out.append({'i': i, 'score': 8, 'kind': 'understood', 'text': f'it says "{f["understood"]}" and is understood', 'title': f'says {f["understood"]}'})
    memory['handled'] = sorted(handled | today_handled); memory['words'] = sorted(words | today_words)
    return out

# ---------- 2. the segments ----------
def segments(ms, n, maxn):
    ms = sorted(ms, key=lambda m: m['i']); segs = []
    for m in ms:                                                   # segments grow from the notable moments (score 3 and up) ...
        if m['score'] < SEED: continue
        if segs and m['i'] - segs[-1]['last'] <= GAP: segs[-1]['ms'].append(m); segs[-1]['last'] = m['i']
        else: segs.append({'ms': [m], 'first': m['i'], 'last': m['i']})
    for m in ms:                                                   # ... the small ones only join a segment they fall into
        if m['score'] >= SEED: continue
        for s in segs:
            if s['first'] - PRE <= m['i'] <= s['last'] + POST: s['ms'].append(m); break
    for s in segs:
        by = collections.defaultdict(list)
        for m in s['ms']: by[m['kind']].append(m['score'])
        s['score'] = round(sum(max(v) + 0.3 * (len(v) - 1) for v in by.values()), 2)
        s['i0'] = max(0, s['ms'][0]['i'] - PRE); s['i1'] = min(n - 1, s['last'] + POST)
        if s['i1'] - s['i0'] > 60: s['i1'] = s['i0'] + 60           # at most 30 s of its day in one highlight
        seen = set(); facts = []; ONCE = {'think', 'call', 'lamp', 'need', 'ladder', 'cry', 'house', 'push'}   # one fact of these kinds per highlight
        for m in sorted(s['ms'], key=lambda m: (-m['score'], m['i'])):
            k_ = m['kind'] if m['kind'] in ONCE else m['text']
            if k_ in seen: continue
            seen.add(k_); facts.append(m)
            if len(facts) >= 4: break
        s['facts'] = sorted(facts, key=lambda m: m['i']); s['title'] = facts[0]['title']; s['kinds'] = sorted(by)
    best = sorted(segs, key=lambda s: -s['score'])[:maxn]
    return sorted(best, key=lambda s: s['i0'])

# ---------- 3. the words ----------
def template(ctx, segs):
    items = []
    for s in segs:
        txt = '. '.join(m['text'][0].upper() + m['text'][1:] for m in s['facts'][:2]) + '.'
        items.append({'title': s['title'][0].upper() + s['title'][1:], 'text': f"{ctx['clock'](s['facts'][0]['i'])}. " + txt})
    intro = f"Day {ctx['day']} of {ctx['life']}: {ctx['moments']} moments, about {ctx['minutes']} minutes of its life." + (f" Today: {ctx['today']}." if ctx['today'] else '')
    sp = ctx['summary'].get('speech') or {}
    if sp: intro += f" Listen for its own voice: it makes {sp['sounds']} sounds today" + (f", and the ones closest to a word sound like {', '.join(sp['closestToWords'][:3])}" if sp['closestToWords'] else ', none of them a word yet') + '.'
    sm = ctx['summary']; outro = f"By the end of the day it lifted things {sm['lifts']} time{'s' if sm['lifts'] != 1 else ''}, handled {sm['thingsHandled']} different things, went back to a thing from memory {sm['returnsFromMemory']} time{'s' if sm['returnsFromMemory'] != 1 else ''}, made {sm['said']} sounds, was understood {sm['understood']} time{'s' if sm['understood'] != 1 else ''}, and put the light on by itself {sm['lightsSelf']} time{'s' if sm['lightsSelf'] != 1 else ''}."
    return {'intro': intro, 'outro': outro, 'items': items, 'by': 'template', 'social': None}

SYS = ("You write the narration of a short documentary video about a baby robot: a neural network that lives day by day in a simulated family home, "
       "with eyes, ears, a mouth, a hand and wheels; on some days a person carries it. You get the facts of the special moments of one day, as the "
       "simulation recorded them. Write what the narrator says over each moment. Rules: present tense; warm, plain English for a general audience, no jargon; "
       "one or two sentences, at most 30 words each; say only what the facts say and never invent causes, feelings or events; when a fact is about memory, a "
       "first time, speaking and being understood, asking for help, a conflict of wants or thinking before acting, add a few words on why it matters for a baby. "
       "The baby's own language matters most to the watchers: 'summary.speech' says how many sounds it made, which words its sounds came closest to, "
       "which words the person understood, and whether today holds the first sound of its life; the purple bubble on the picture shows what its inner voice "
       "sounds like and whether it decides to say it out loud. In the intro, after the day, tell the watchers in one sentence what to listen for in its voice today; "
       "in the outro, say in words how its language went (sounds, closest words, understood). Speak slowly: short sentences, a full stop between thoughts. When an item says dark is true, say that it happens in the dark, without sight; when held_by_person is true, that it is in the person's arms. "
       "Also write an intro (what day of which life this is, what the day holds, what to listen for) and an outro (the day's numbers in words, its language), at most three sentences each. "
       "Also write 'social' for the video's upload page: 'title' (at most 70 characters, concrete and curious, true to the facts, no clickbait), "
       "'description' (two or three sentences: what this video shows, which life and day, what to watch and listen for; the facts only), and 'hashtags' "
       "(6 to 8, each starting with #, e.g. #ArtificialLife #BabyRobot #NeuralNetwork plus ones that fit the day). "
       "Answer with JSON only: {\"intro\": \"...\", \"outro\": \"...\", \"items\": [{\"title\": \"at most 6 words\", \"text\": \"...\"}], "
       "\"social\": {\"title\": \"...\", \"description\": \"...\", \"hashtags\": [\"#...\"]}} with exactly as many items as given, in the same order.")

def llm(ctx, segs, model):
    import urllib.request
    try: key = open(KEY_PATH).read().strip()
    except Exception: return None
    if not key: return None
    q = {'life': ctx['life'], 'day': ctx['day'], 'moments': ctx['moments'], 'minutes_of_its_life': ctx['minutes'], 'today': ctx['today'], 'summary': ctx['summary'],
         'items': [{'clock': ctx['clock'](s['facts'][0]['i']), 'facts': [m['text'] for m in s['facts']], 'held_by_person': ctx['held'](s), 'dark': ctx['dark'](s)} for s in segs]}
    body = {'model': model, 'max_tokens': 4000, 'temperature': 0.4, 'messages': [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': json.dumps(q)}],
            'chat_template_kwargs': {'thinking': False, 'enable_thinking': False}, 'reasoning': {'enabled': False}}   # no hidden reasoning: the answer itself, fast
    req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Authorization': 'Bearer ' + key, 'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: out = json.loads(r.read())
        try: json.dump(out, open('/app/local/checks/hl_llm_last.json', 'w'))                 # the last raw answer, for a look when the parse fails
        except Exception: pass
        msg = out['choices'][0]['message']; txt = msg.get('content') or msg.get('reasoning_content') or ''
        m = re.search(r'\{.*\}', txt, re.S)
        if not m: raise ValueError('no JSON in the answer: ' + txt[:120].replace('\n', ' '))
        j = json.loads(m.group(0))
        items = j.get('items') or []
        if len(items) != len(segs): return None
        for it in items: it['title'] = str(it.get('title', ''))[:60]; it['text'] = str(it.get('text', ''))[:400]
        so = j.get('social') if isinstance(j.get('social'), dict) else {}
        social = {'title': str(so.get('title', ''))[:120], 'description': str(so.get('description', ''))[:800],
                  'hashtags': [str(h)[:40] for h in (so.get('hashtags') or []) if str(h).startswith('#')][:10]}
        if not social['title']: social = None
        return {'intro': str(j.get('intro', ''))[:500], 'outro': str(j.get('outro', ''))[:500], 'items': items, 'by': model, 'usage': out.get('usage'), 'social': social}
    except Exception as e:
        print('  llm failed:', str(e)[:200]); return None

# ---------- 4. the voice ----------
_voice = None
def speak(text, path, speaker):
    global _voice
    import numpy as np
    if _voice is None:
        sys.path.insert(0, os.path.join(EV, 'pylib-tts')); sys.path.insert(0, os.path.join(EV, 'pylib'))
        import onnxruntime as ort
        from piper import PiperVoice, SynthesisConfig
        v = PiperVoice.load(VOICE_MODEL); so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
        try: v.session = ort.InferenceSession(VOICE_MODEL, sess_options=so, providers=['CPUExecutionProvider'])
        except Exception: pass
        _voice = (v, SynthesisConfig)
    v, SC = _voice
    chunks = list(v.synthesize(text, syn_config=SC(speaker_id=int(speaker), length_scale=1.22, sentence_silence=0.35)))
    a = np.concatenate([c.audio_float_array for c in chunks]).astype(np.float32); sr = chunks[0].sample_rate
    n16 = int(round(len(a) * 16000 / sr)); w = np.interp(np.linspace(0, len(a) - 1, n16), np.arange(len(a)), a)
    w = np.concatenate([np.zeros(1600, np.float32), w, np.zeros(4000, np.float32)])          # a tenth of a second before, a quarter after
    pcm = np.clip(w * 0.95 / max(1e-6, float(np.abs(w).max())) * 0.8, -1, 1); pcm = (pcm * 32767).astype('<i2')
    with wave.open(path, 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000); f.writeframes(pcm.tobytes())
    return round(len(pcm) / 16000, 2)

# ---------- the setup explainer, once per life ----------
SETUP = [
    ('What you are watching', "This is a baby robot. It is a neural network that is born knowing nothing, and lives day by day in a simulated family home: a kitchen, a bedroom, "
     "a living room and a bathroom. It has an eye, ears, a mouth, a hand and wheels. The family carries it, feeds it, talks to it, names things for it and plays games with it. "
     "Every night it learns from what happened in its day. Nobody writes its words or its moves: everything it does comes out of the network."),
    ('How to read the picture', "The purple bubble is its inner voice: the sound its mouth would make, and whether it decides to say it out loud or stay quiet. "
     "The yellow label is what the network would do next. Beside the room you see what its eye sees, what it believes, how it feels, its decision and its hand. "
     "The day and the clock are at the top. When a special moment happens, a card like this one appears, and the narrator tells you what you see."),
]

def make_setup(key, args):
    od = os.path.join(OUT, key); os.makedirs(od, exist_ok=True); p = os.path.join(od, 'setup.json')
    if os.path.exists(p) and not args.force: return
    life = re.sub(r'^(\d)-life$', r'life \1', key.replace('curriculum_', '')).replace('life', 'life ').replace('-s', ', seed ').replace('_cont', ' (continued)')
    parts = []
    for k, (title, text) in enumerate(SETUP):
        if k == 0: text = text.replace('This is a baby robot.', f'This is {life}: a baby robot.')
        part = {'title': title, 'text': text}
        if not args.no_voice: wp = 'setup-%d.wav' % (k + 1); part['wav'] = wp; part['dur'] = speak(text, os.path.join(od, wp), args.speaker)
        parts.append(part)
    json.dump({'key': key, 'life': life, 'parts': parts, 'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}, open(p, 'w'))
    print(f'{key}: setup explainer, {len(parts)} parts' + (f", {sum(x.get('dur', 0) for x in parts):.0f} s" if not args.no_voice else ''))

# ---------- one day ----------
def day_doc(key, day):
    p = os.path.join(LIVE, key, 'day-%03d.json' % day)
    if not os.path.exists(p): return None, p
    return json.load(open(p)), p

def make_day(key, day, args):
    d, p = day_doc(key, day)
    if d is None: print('no such day:', p); return False
    try: make_setup(key, args)
    except Exception as e: print('  setup explainer failed:', str(e)[:160])
    eps = d.get('episodes') or []; ep = next((e for e in eps if e.get('kind') == 'live'), eps[0] if eps else None)
    if not ep or not ep.get('frames'): print('no frames:', p); return False
    fr = ep['frames']; n = len(fr); world = d.get('world') or {}
    od = os.path.join(OUT, key); os.makedirs(od, exist_ok=True); mp = os.path.join(od, 'memory.json')
    memory = json.load(open(mp)) if os.path.exists(mp) else {}
    memory['dayNow'] = day
    if memory.get('day', 0) >= day and not args.force: memory = dict(memory)           # an older day made again: the memory stays as it is
    ms = moments(fr, world, memory); segs = segments(ms, n, args.max)
    today = next((str(e)[6:].strip() for f in fr[:40] for e in (f.get('events') or []) if str(e).startswith('today:')), '')
    lifts = sum(1 for m in ms if m['kind'] == 'hand:lift'); handled = len({m['title'].split('the ')[-1] for m in ms if m['kind'].startswith('hand:')})
    summary = {'lifts': lifts, 'thingsHandled': handled, 'returnsFromMemory': sum(1 for m in ms if m['kind'] == 'memory'), 'thoughtFirst': sum(1 for m in ms if m['kind'] == 'think'), 'said': sum(1 for f in fr if f.get('said')), 'understood': sum(1 for m in ms if m['kind'] == 'understood'), 'lightsSelf': sum(1 for m in ms if m['kind'] == 'lamp'),
               'carriedMoments': sum(1 for f in fr if f.get('driver') != 'self'), 'bumps': sum(1 for m in ms if m['kind'] == 'bump')}
    import collections
    owns = collections.Counter(f.get('own') for f in fr if f.get('said') and f.get('own')); und = collections.Counter(f.get('understood') for f in fr if f.get('understood'))
    speaks = sum(1 for f in fr if f.get('said')); quiet = sum(1 for f in fr if (f.get('think') or {}).get('line') and 'stays quiet' in f['think']['line'])
    summary['speech'] = {'sounds': speaks, 'closestToWords': [w for w, _ in owns.most_common(4)], 'understoodWords': [w for w, _ in und.most_common(4)], 'keptQuiet': quiet,
                         'firstSoundOfItsLife': bool(memory.get('firstSound') and memory['firstSound'].get('day') == day)}
    life = re.sub(r'^(\d)-life$', r'life \1', key.replace('curriculum_', '')).replace('life', 'life ').replace('-s', ', seed ').replace('_cont', ' (continued)')
    ctx = {'life': life, 'day': day, 'moments': n, 'minutes': round(n * MOMENT / 60), 'today': today, 'summary': summary, 'clock': lambda i: clock(fr[i].get('hour')),
           'held': lambda s: fr[s['facts'][0]['i']].get('driver') != 'self', 'dark': lambda s: not fr[s['facts'][0]['i']].get('lit', True)}
    words = None if args.no_llm else llm(ctx, segs, args.model)
    if words is None: words = template(ctx, segs)
    hl = []
    for k, (s, it) in enumerate(zip(segs, words['items'])):
        h = {'n': k + 1, 'i0': s['i0'], 'i1': s['i1'], 'at': ctx['clock'](s['facts'][0]['i']), 'score': s['score'], 'kinds': s['kinds'], 'facts': [m['text'] for m in s['facts']], 'title': it['title'], 'text': it['text']}
        if not args.no_voice:
            wp = 'day-%03d-h%02d.wav' % (day, k + 1); h['wav'] = wp; h['dur'] = speak(it['text'], os.path.join(od, wp), args.speaker)
        hl.append(h)
    social = words.get('social') or {   # the template version: from the day's own facts
        'title': f"{life[0].upper() + life[1:]}, day {day}: " + (hl[0]['title'] if hl else (today or 'a day in the home')),
        'description': f"A baby robot (a neural network) lives day {day} of {life} in a simulated family home. " + (f"Today: {today}. " if today else '') +
                       ('Watch for: ' + '; '.join(h['title'].lower() for h in hl[:4]) + '. ' if hl else '') + 'Explainer cards and a narrator tell you what you see; the purple bubble is its own voice.',
        'hashtags': ['#ArtificialLife', '#BabyRobot', '#NeuralNetwork', '#DevelopmentalRobotics', '#AI', '#LivingNet']}
    doc = {'key': key, 'day': day, 'life': life, 'moments': n, 'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'by': words['by'], 'today': today, 'summary': summary,
           'intro': {'text': words['intro']}, 'outro': {'text': words['outro']}, 'highlights': hl, 'candidates': len(ms), 'social': social}
    if not args.no_voice:
        for part in ('intro', 'outro'):
            wp = 'day-%03d-%s.wav' % (day, part); doc[part]['wav'] = wp; doc[part]['dur'] = speak(words[part], os.path.join(od, wp), args.speaker)
    tmp = os.path.join(od, 'day-%03d.json.tmp' % day); json.dump(doc, open(tmp, 'w')); os.replace(tmp, os.path.join(od, 'day-%03d.json' % day))
    memory['day'] = max(day, memory.get('day', 0)); json.dump(memory, open(mp, 'w'))
    print(f"{key} day {day}: {len(hl)} highlights of {len(ms)} moments ({words['by']}): " + ' | '.join(f"{h['at']} {h['title']}" for h in hl))
    return True

def days_of(key):
    return sorted(int(re.search(r'day-(\d+)', p).group(1)) for p in glob.glob(os.path.join(LIVE, key, 'day-*.json')))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('key', nargs='?'); ap.add_argument('days', nargs='*', type=int)
    ap.add_argument('--all', action='store_true'); ap.add_argument('--new', action='store_true'); ap.add_argument('--max', type=int, default=8); ap.add_argument('--force', action='store_true')
    ap.add_argument('--no-llm', action='store_true'); ap.add_argument('--no-voice', action='store_true'); ap.add_argument('--model', default=MODEL); ap.add_argument('--speaker', type=int, default=SPEAKER)
    ap.add_argument('--limit', type=int, default=0, help='at most this many days in one call (the hourly watch)')
    a = ap.parse_args(); todo = []
    if a.new:
        for kd in sorted(glob.glob(os.path.join(LIVE, 'curriculum_*'))):
            key = os.path.basename(kd)
            if 'smoke' in key or 'real' in key: continue
            for dd in days_of(key):
                if a.force or not os.path.exists(os.path.join(OUT, key, 'day-%03d.json' % dd)): todo.append((key, dd))
    elif a.key and a.all:
        for dd in days_of(a.key):
            if a.force or not os.path.exists(os.path.join(OUT, a.key, 'day-%03d.json' % dd)): todo.append((a.key, dd))
    elif a.key and a.days: todo = [(a.key, dd) for dd in a.days]
    else: ap.print_help(); return
    if a.limit: todo = todo[:a.limit]
    print(f'{len(todo)} day(s) to do'); ok = 0
    for key, dd in todo:
        try: ok += bool(make_day(key, dd, a))
        except Exception as e: print(f'{key} day {dd} failed: {e!r}')
    print('done', ok, 'of', len(todo))

if __name__ == '__main__': main()
