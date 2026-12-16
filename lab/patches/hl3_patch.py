# highlights.py patch 3 (16 Dec, the owner): the same model call also gives a title, a description and hashtags for social
# media; stored as 'social' in the day's json (a template version when the model is off).
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highlights.py')
s = open(P).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]; s = s.replace(old, new)

rep('''"Answer with JSON only: {\\"intro\\": \\"...\\", \\"outro\\": \\"...\\", \\"items\\": [{\\"title\\": \\"at most 6 words\\", \\"text\\": \\"...\\"}]} with exactly as many items as given, in the same order.")''',
'''"Also write 'social' for the video's upload page: 'title' (at most 70 characters, concrete and curious, true to the facts, no clickbait), "
       "'description' (two or three sentences: what this video shows, which life and day, what to watch and listen for; the facts only), and 'hashtags' "
       "(6 to 8, each starting with #, e.g. #ArtificialLife #BabyRobot #NeuralNetwork plus ones that fit the day). "
       "Answer with JSON only: {\\"intro\\": \\"...\\", \\"outro\\": \\"...\\", \\"items\\": [{\\"title\\": \\"at most 6 words\\", \\"text\\": \\"...\\"}], "
       "\\"social\\": {\\"title\\": \\"...\\", \\"description\\": \\"...\\", \\"hashtags\\": [\\"#...\\"]}} with exactly as many items as given, in the same order.")''')

rep('''        return {'intro': str(j.get('intro', ''))[:500], 'outro': str(j.get('outro', ''))[:500], 'items': items, 'by': model, 'usage': out.get('usage')}''',
'''        so = j.get('social') if isinstance(j.get('social'), dict) else {}
        social = {'title': str(so.get('title', ''))[:120], 'description': str(so.get('description', ''))[:800],
                  'hashtags': [str(h)[:40] for h in (so.get('hashtags') or []) if str(h).startswith('#')][:10]}
        if not social['title']: social = None
        return {'intro': str(j.get('intro', ''))[:500], 'outro': str(j.get('outro', ''))[:500], 'items': items, 'by': model, 'usage': out.get('usage'), 'social': social}''')

rep('''    return {'intro': intro, 'outro': outro, 'items': items, 'by': 'template'}''',
'''    return {'intro': intro, 'outro': outro, 'items': items, 'by': 'template', 'social': None}''')

rep('''    doc = {'key': key, 'day': day, 'life': life, 'moments': n, 'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'by': words['by'], 'today': today, 'summary': summary,
           'intro': {'text': words['intro']}, 'outro': {'text': words['outro']}, 'highlights': hl, 'candidates': len(ms)}''',
'''    social = words.get('social') or {   # the template version: from the day's own facts
        'title': f"{life[0].upper() + life[1:]}, day {day}: " + (hl[0]['title'] if hl else (today or 'a day in the home')),
        'description': f"A baby robot (a neural network) lives day {day} of {life} in a simulated family home. " + (f"Today: {today}. " if today else '') +
                       ('Watch for: ' + '; '.join(h['title'].lower() for h in hl[:4]) + '. ' if hl else '') + 'Explainer cards and a narrator tell you what you see; the purple bubble is its own voice.',
        'hashtags': ['#ArtificialLife', '#BabyRobot', '#NeuralNetwork', '#DevelopmentalRobotics', '#AI', '#LivingNet']}
    doc = {'key': key, 'day': day, 'life': life, 'moments': n, 'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'by': words['by'], 'today': today, 'summary': summary,
           'intro': {'text': words['intro']}, 'outro': {'text': words['outro']}, 'highlights': hl, 'candidates': len(ms), 'social': social}''')
open(P, 'w').write(s); print('patched', len(s))
