# highlights.py patch 2 (16 Dec, the owner: the narration was too fast, said nothing about its language, and every video
# needs an explainer of the setup): slower voice with pauses; speech moments (first sound of its life, first time a sound
# comes close to a word, what the person hears back, calls answered, cries answered); a speech summary in the intro/outro;
# a setup explainer (two parts) made once per life into data/hl/<key>/setup.json + wavs.
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highlights.py')
s = open(P).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]; s = s.replace(old, new)

# 1. the voice: slower, with a pause between sentences
rep("length_scale=1.05)))", "length_scale=1.22, sentence_silence=0.35)))")

# 2. speech events the person reacts to, with the word
rep("""    (r'^did you say', 4, 'the person asks: did you say that?', 'did you say', 'talk'),""",
"""    (r'^did you say "(.+?)"', 5, 'the person hears something like "{1}" in its sound and asks back: did you say {1}?', 'did you say {1}?', 'talk'),
    (r'^did you say', 4, 'the person asks: did you say that?', 'did you say', 'talk'),
    (r'^word lesson:.*answers its sound with the name - "(.+?)"', 5, 'the word lesson: the person answers its sound with the word "{1}"', 'answered with "{1}"', 'lesson'),
    (r'^it called out at the light - "(.+?)"', 3, 'it calls out at the light: "{1}"', 'calls "{1}" at the light', 'call'),
    (r'^called: "(.+?)" \\(they are coming\\)', 5, 'it calls "{1}", and they are coming', 'calls "{1}": they come', 'call'),
    (r'^called: "(.+?)" \\(acknowledged\\)', 4, 'it calls "{1}" and the person answers it', 'calls "{1}": answered', 'call'),
    (r'^it cried hungry: "(.+?)" \\(the milk is coming\\)', 7, 'it cries from hunger, a sound like "{1}", and the milk is coming', 'cries "{1}": the milk comes', 'cry'),""")

# 3. speech moments from the frames: the first sound of its life, the first time a sound comes close to a word
rep("""    out = []; lamp_first = True; handled = set(memory.setdefault('handled', [])); today_handled = set()
    for i, f in enumerate(frames):
        l9 = f.get('life9') or {}; drv = f.get('driver')
""", """    out = []; lamp_first = True; handled = set(memory.setdefault('handled', [])); today_handled = set()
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
""")
rep("""    memory['handled'] = sorted(handled | today_handled)
    return out""", """    memory['handled'] = sorted(handled | today_handled); memory['words'] = sorted(words | today_words)
    return out""")

# 4. the speech summary of the day, for the intro / outro and the model
rep("""    life = re.sub(r'^(\\d)-life$', r'life \\1', key.replace('curriculum_', ''))""", """    import collections
    owns = collections.Counter(f.get('own') for f in fr if f.get('said') and f.get('own')); und = collections.Counter(f.get('understood') for f in fr if f.get('understood'))
    speaks = sum(1 for f in fr if f.get('said')); quiet = sum(1 for f in fr if (f.get('think') or {}).get('line') and 'stays quiet' in f['think']['line'])
    summary['speech'] = {'sounds': speaks, 'closestToWords': [w for w, _ in owns.most_common(4)], 'understoodWords': [w for w, _ in und.most_common(4)], 'keptQuiet': quiet,
                         'firstSoundOfItsLife': bool(memory.get('firstSound') and memory['firstSound'].get('day') == day)}
    life = re.sub(r'^(\\d)-life$', r'life \\1', key.replace('curriculum_', ''))""")
rep("""    memory = json.load(open(mp)) if os.path.exists(mp) else {}
""", """    memory = json.load(open(mp)) if os.path.exists(mp) else {}
    memory['dayNow'] = day
""")

# 5. the template intro / outro say something about its language too
rep("""    intro = f"Day {ctx['day']} of {ctx['life']}: {ctx['moments']} moments, about {ctx['minutes']} minutes of its life." + (f" Today: {ctx['today']}." if ctx['today'] else '')""",
"""    intro = f"Day {ctx['day']} of {ctx['life']}: {ctx['moments']} moments, about {ctx['minutes']} minutes of its life." + (f" Today: {ctx['today']}." if ctx['today'] else '')
    sp = ctx['summary'].get('speech') or {}
    if sp: intro += f" Listen for its own voice: it makes {sp['sounds']} sounds today" + (f", and the ones closest to a word sound like {', '.join(sp['closestToWords'][:3])}" if sp['closestToWords'] else ', none of them a word yet') + '.'""")

# 6. the model gets the rules about its language
rep(""""Also write an intro (what day of which life this is, what the day holds) and an outro (the day's numbers in words), at most two sentences each. """,
""""The baby's own language matters most to the watchers: 'summary.speech' says how many sounds it made, which words its sounds came closest to, "
       "which words the person understood, and whether today holds the first sound of its life; the purple bubble on the picture shows what its inner voice "
       "sounds like and whether it decides to say it out loud. In the intro, after the day, tell the watchers in one sentence what to listen for in its voice today; "
       "in the outro, say in words how its language went (sounds, closest words, understood). Speak slowly: short sentences, a full stop between thoughts. When an item says dark is true, say that it happens in the dark, without sight; when held_by_person is true, that it is in the person's arms. "
       "Also write an intro (what day of which life this is, what the day holds, what to listen for) and an outro (the day's numbers in words, its language), at most three sentences each. """)

# 7. the setup explainer, once per life (two parts), and the CLI runs it before the days
rep("""# ---------- one day ----------""", """# ---------- the setup explainer, once per life ----------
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
    life = re.sub(r'^(\\d)-life$', r'life \\1', key.replace('curriculum_', '')).replace('life', 'life ').replace('-s', ', seed ').replace('_cont', ' (continued)')
    parts = []
    for k, (title, text) in enumerate(SETUP):
        if k == 0: text = text.replace('This is a baby robot.', f'This is {life}: a baby robot.')
        part = {'title': title, 'text': text}
        if not args.no_voice: wp = 'setup-%d.wav' % (k + 1); part['wav'] = wp; part['dur'] = speak(text, os.path.join(od, wp), args.speaker)
        parts.append(part)
    json.dump({'key': key, 'life': life, 'parts': parts, 'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}, open(p, 'w'))
    print(f'{key}: setup explainer, {len(parts)} parts' + (f", {sum(x.get('dur', 0) for x in parts):.0f} s" if not args.no_voice else ''))

# ---------- one day ----------""")
rep("""def make_day(key, day, args):
    d, p = day_doc(key, day)
    if d is None: print('no such day:', p); return False
""", """def make_day(key, day, args):
    d, p = day_doc(key, day)
    if d is None: print('no such day:', p); return False
    try: make_setup(key, args)
    except Exception as e: print('  setup explainer failed:', str(e)[:160])
""")
open(P, 'w').write(s); print('patched', len(s))
