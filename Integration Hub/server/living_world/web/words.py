"""Facts are written for the person they are told to ("You joined Dova's party"). On the player's page "you" is the
player, so the same fact is said about the person instead."""
import re

# the simple forms the game's facts use; any other word after "You" is a past form and stays
ABOUT_THEM = {'are': 'is', 'have': 'has', 'were': 'was', 'do': 'does', 'stay': 'stays', 'eat': 'eats', 'feel': 'feels',
              'carry': 'carries', 'need': 'needs', 'want': 'wants', 'keep': 'keeps', 'know': 'knows'}
ABOUT_YOU = {**{theirs: yours for yours, theirs in ABOUT_THEM.items()}, 'owes': 'owe', 'wears': 'wear', 'looks': 'look',
             'follows': 'follow', 'drinks': 'drink'}
_START = re.compile(r'(^|[.;!?:]\s+)You (\w+)')


def _about(text: str, name: str) -> str:
    """"You" in a fact is the person it was written for: said about them."""
    text = _START.sub(lambda m: f"{m[1]}{name} {ABOUT_THEM.get(m[2], m[2])}", text)
    text = re.sub(r'\b[Yy]ourself\b', 'themselves', text)
    text = re.sub(r'\b([Yy])our\b', lambda m: 'Their' if m[1] == 'Y' else 'their', text)
    text = re.sub(r'\byou (?=(?:are|were|do|have|stay|eat|feel|keep|know|want|may|can|will)\b)', 'they ', text)
    return re.sub(r'\byou\b', 'them', text)


def to_player(text: str, player: str, name: str = '') -> str:
    """text for the player's eyes. name: the person it was written for ("You" in it); '' when it speaks to nobody."""
    text = _about(text, name) if name else text
    for word in {w for w in (player, 'the player', 'The player') if w}:
        own, plain = rf"(?<!\w){re.escape(word)}(?:'s|')(?!\w)", rf'(?<!\w){re.escape(word)}(?!\w)'
        text = re.sub(rf'(^|[.;!?:]\s+){own}', r'\1Your', text)
        text = re.sub(own, 'your', text)
        text = re.sub(rf'(^|[.;!?:]\s+){plain} (\w+)', lambda m: f"{m[1]}You {ABOUT_YOU.get(m[2], m[2])}", text)
        text = re.sub(rf'{plain} (is|has|was)\b', lambda m: f'you {ABOUT_YOU[m[1]]}', text)
        text = re.sub(plain, 'you', text)
    return text[:1].upper() + text[1:]
