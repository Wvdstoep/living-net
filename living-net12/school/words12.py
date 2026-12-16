"""life 12 S1: the words a child hears in its first two years, beyond the home's 117 (lab/LIFE12-PLAN.md stage 1: a few hundred words).
The parents say them (school/parent12.py) in sentences about what is here; the family's ear knows them from recordings of many voices
(lab/build_words12.py -> /app/local/data/speech/words-12.npz; big files live under /app/local). The self's word list grows by them
(run_life.world_words for baby9 with the family), new ids after the old ones. Words already in the home's list are left out at import."""
W12_PATH = '/app/local/data/speech/words-12.npz'

WORDS12_RAW = [
    # the body
    'head', 'hand', 'foot', 'nose', 'eye', 'ear', 'mouth', 'tummy', 'hair', 'finger', 'toe', 'knee', 'arm', 'leg', 'face', 'teeth',
    # people and animals
    'grandma', 'grandpa', 'boy', 'girl', 'friend', 'man', 'woman', 'fish', 'cow', 'horse', 'pig', 'sheep', 'bear', 'bunny', 'mouse', 'chicken', 'frog', 'bee', 'butterfly',
    # food and drink
    'apple', 'banana', 'bread', 'cheese', 'egg', 'juice', 'cookie', 'cake', 'carrot', 'peas', 'rice', 'soup', 'yogurt', 'cereal', 'butter', 'jam', 'cracker', 'orange', 'pasta', 'toast', 'breakfast', 'lunch',
    # things in the home
    'chair', 'window', 'wall', 'floor', 'lamp', 'clock', 'plate', 'bowl', 'fork', 'knife', 'towel', 'soap', 'bath', 'toilet', 'brush', 'comb', 'blanket', 'pillow', 'bag', 'hat', 'coat', 'socks', 'shirt', 'dress', 'button',
    'car', 'bus', 'bike', 'train', 'boat', 'plane', 'balloon', 'doll', 'drum', 'crayon', 'paper', 'picture', 'pen', 'bottle', 'spoon', 'stairs', 'mirror', 'basket', 'radio', 'computer', 'camera', 'key', 'nappy', 'bib',
    # outside
    'sun', 'moon', 'star', 'rain', 'snow', 'wind', 'flower', 'grass', 'leaf', 'garden', 'street', 'park', 'road', 'sky', 'cloud', 'stone', 'sand', 'shop', 'home',
    # doing
    'hug', 'kiss', 'help', 'hold', 'carry', 'throw', 'catch', 'kick', 'jump', 'run', 'dance', 'sing', 'read', 'write', 'draw', 'cry', 'laugh', 'smile', 'clap', 'wave', 'hide', 'find', 'show', 'bring', 'take',
    'make', 'build', 'break', 'fix', 'clean', 'cook', 'pour', 'cut', 'bite', 'chew', 'blow', 'turn', 'pull', 'lift', 'stand', 'climb', 'ride', 'swing', 'splash', 'tickle', 'listen', 'see', 'hear', 'touch', 'feel', 'think', 'know', 'like', 'love', 'need', 'say', 'tell', 'ask', 'wait', 'try', 'stay', 'shake', 'squeak', 'bounce', 'roll',
    # how things are
    'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'brown', 'dirty', 'warm', 'fast', 'slow', 'new', 'old', 'high', 'low', 'long', 'short', 'nice', 'funny', 'sad', 'tired', 'hungry', 'thirsty', 'sleepy', 'sick', 'quiet', 'heavy', 'light', 'round', 'broken', 'ready', 'careful', 'gentle',
    # little words
    'me', 'my', 'mine', 'your', 'this', 'that', 'what', 'who', 'why', 'how', 'not', 'and', 'the', 'a', 'is', 'are', 'it', 'he', 'she', 'they', 'we', 'with', 'for', 'to', 'of', 'inside', 'outside', 'behind', 'next', 'by', 'very', 'too', 'much', 'many', 'some', 'other', 'same', 'different', 'another',
    # places and time
    'today', 'yesterday', 'soon', 'later', 'always', 'never', 'day', 'week', 'bedtime', 'bathtime', 'dinnertime', 'first', 'then', 'after', 'before', 'now',
    # sounds and feelings a parent says
    'oh', 'uh-oh', 'wow', 'shh', 'ouch', 'yum', 'peekaboo', 'bye-bye', 'night-night', 'okay', 'sorry', 'careful', 'gently',
]

def words12(base):
    """the new words in order, without the ones the home already has (base) and without repeats"""
    seen = set(base); out = []
    for w in WORDS12_RAW:
        if w not in seen: seen.add(w); out.append(w)
    return out

if __name__ == '__main__':
    import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    from school.run_life import world_words
    b = world_words('baby9', True); n = words12(b); print(len(b), 'home words +', len(n), 'new =', len(b) + len(n)); print(' '.join(n))
