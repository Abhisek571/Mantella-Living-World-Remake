"""Gold the player hands over by talking ("here's the money") really changes hands.

Seen: a room haggled down to seven gold, "your price, here's the money", and Hulda answered "Seven gold, and you paid it
fair. (She takes the coins...)" without an action, so nothing was paid and no room was rented. When the player's words
clearly hand gold over, the server picks the action itself: the NPC's own numbered dialogue line when one with a price
fits (the game then rents out the room, too), else World's Trade ask_gold with the amount named or agreed on. The game
still asks the player Yes/No first. When it is not clear enough for that, a note says that nothing was paid yet."""
import re

from . import action_filter, trade
from .memory import spoken_words

SMALL = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen '
         'eighteen nineteen').split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
NUMBERS = {**{word: i for i, word in enumerate(SMALL)}, **{word: 20 + 10 * i for i, word in enumerate(TENS)}}
SCALES = {'hundred': 100, 'thousand': 1000}
_WORD = '(?:' + '|'.join([*NUMBERS, *SCALES]) + ')'
_NUMBER = rf"(?:\d[\d,]*|\b{_WORD}\b(?:[\s-]+(?:and\s+)?{_WORD}\b)*)"
# "gold" alone is money only at the end of a phrase: "a gold ring" and "the gold claw" are goods
_GOLD = r"gold(?=\s*(?:[^\w\s]|$)|\s+(?:coins?|pieces?|septims?|for|we|you|i|to|as|that|and|now|then|right|from|back|in|on|it|he|she|just)\b)"
_MONEY = rf"(?:{_GOLD}|coins?\b|money\b|septims?\b|payment\b)"
AMOUNT = re.compile(rf"({_NUMBER})\s+(?:{_GOLD}|coins?\b|septims?\b)", re.I)
HANDS_OVER = re.compile(
    rf"\b(?:here(?:'s| is| are)?|take),?\s+(?:(?:the|your|my|this|these|some|all)\s+){{0,2}}(?:\w+\s+)?(?:{_NUMBER}\s+)?{_MONEY}"
    rf"|(?:\bi\s+(?:give|hand|pay)|\*\s*(?:gives?|hands?|pays?))\s+(?:you|her|him|them)\s+(?:(?:the|your|my)\s+)?(?:{_NUMBER}\s+)?{_MONEY}", re.I)
HERE_YOU_GO = re.compile(r"\b(?:here|there) you (?:go|are)\b", re.I)
CONDITION = re.compile(r"\?|\b(?:if|when|once|unless|until)\b", re.I)
THOUGHTS = re.compile(r"<<[^\n]*")

LINES_HEAD = re.compile(r"Dialogue lines (?P<who>.+?) could say to the player now")
LINES_GONE = "has no dialogue lines to use now"
LINE = re.compile(r'(?:^|\s)(?P<number>\d+)\. Player: "(?P<prompt>[^"]*)"')
PRICE = re.compile(r"\((\d[\d,]*) gold\)")
COMMON_WORDS = {'like', 'would', 'want', 'need', 'have', 'gold', 'what', 'with', 'this', 'that', 'your', 'here', 'there', 'some', 'about',
                'from', 'take', 'please', 'much', 'price', 'money', 'then', 'will', 'just', 'coin', 'less'}
LINES_BACK = 3   # the player's lines a priced line or a ware may have been talked about in
AGREED_BACK = 4  # messages a price may have been agreed on in
ANSWERED = (trade.WORLD_TRADE, 'gold were handed over', 'Nothing happened')  # the game's answer to this very hand-over


def _value(words: str) -> int:
    """'1,500' -> 1500, 'a hundred and twenty' -> 120."""
    if words[0].isdigit():
        return int(words.replace(',', ''))
    total = part = 0
    for word in re.findall('[a-z]+', words.lower()):
        if word in SCALES:
            part = max(part, 1) * SCALES[word]
            if word == 'thousand':
                total, part = total + part, 0
        else:
            part += NUMBERS.get(word, 0)
    return total + part


def _amounts(text: str) -> set[int]:
    return {_value(m.group(1)) for m in AMOUNT.finditer(text)} - {0}


def handed_over(text: str) -> tuple[bool, int | None]:
    """(the player's words hand gold over now, how much when they name one amount)."""
    for sentence in re.split(r"(?<=[.!?;])\s+", (text or '').replace('’', "'")):
        if HANDS_OVER.search(sentence) and not CONDITION.search(sentence):
            named = _amounts(sentence)
            return True, named.pop() if len(named) == 1 else None
    return False, None


def _said(message: dict) -> str:
    """What was spoken in a message: no event lines, no thoughts."""
    text = trade._content_text(message)
    return spoken_words(text) if message.get('role') == 'user' else THOUGHTS.sub('', text)


def _talk(messages) -> list[dict]:
    return [m for m in messages or [] if isinstance(m, dict) and m.get('role') in ('user', 'assistant')]


def _agreed(talk: list[dict]) -> int | None:
    """The gold last named before the newest line; None when that line named several amounts."""
    for message in reversed(talk[-1 - AGREED_BACK:-1]):
        if named := _amounts(_said(message)):
            return named.pop() if len(named) == 1 else None
    return None


def _hands_over(messages) -> tuple[bool, int | None]:
    """handed_over for the newest line; "here you go" counts right after the NPC named a price."""
    talk, line = _talk(messages), trade.player_line(messages)
    is_paying, amount = handed_over(line)
    if not is_paying and HERE_YOU_GO.search(line) and not CONDITION.search(line) and len(talk) > 1:
        is_paying = bool(_amounts(_said(talk[-2])))
    return is_paying, amount


def _recent(talk: list[dict]) -> str:
    """The player's last lines and the NPC's last one: what the money is for."""
    mine = [_said(m) for m in talk if m['role'] == 'user'][-LINES_BACK:]
    theirs = [_said(m) for m in talk if m['role'] == 'assistant'][-1:]
    return ' '.join(mine + theirs)


def _words(text: str) -> set[str]:
    return set(re.findall('[a-z]{4,}', text.lower())) - COMMON_WORDS


def _priced_line(talk: list[dict], name: str, amount: int | None) -> str | None:
    """The number of the one line of this NPC that costs gold and was talked about, or costs just what is paid."""
    for message in reversed(talk):
        text = trade._content_text(message) if message['role'] == 'user' else ''
        if f"{name} {LINES_GONE}" in text:
            return None
        head = next((m for m in LINES_HEAD.finditer(text) if m.group('who') == name), None)
        if head:
            break
    else:
        return None
    talked_about = _words(_recent(talk))
    listed = LINES_HEAD.split(text[head.end():])[0]  # up to the next NPC's list
    prices = {m.group('number'): (m.group('prompt'), PRICE.search(m.group('prompt'))) for m in LINE.finditer(listed)}
    fits = [number for number, (prompt, price) in prices.items()
            if price and (_words(prompt) & talked_about or _value(price.group(1)) == amount)]
    return fits[0] if len(fits) == 1 else None


def _collects_fines(npc: dict) -> bool:
    return action_filter._int(npc.get('guard'), 0) > 0 or action_filter._int(npc.get('authority'), 0) > 0


def _asks_first(npc: dict) -> bool:
    """The game asks Yes/No before gold goes to this NPC; friends and followers just get it."""
    return action_filter._int(npc.get('close'), 0) <= 0 and action_filter._int(npc.get('follower'), 0) <= 0


def payment(messages, speakers: list[dict], offered) -> dict | None:
    """The action call that takes the gold the player just handed over, or None when it is not clear what for."""
    is_paying, named = _hands_over(messages)
    if not is_paying or len(speakers) != 1 or _collects_fines(speakers[0]):
        return None
    npc, talk = speakers[0], _talk(messages)
    amount = named or _agreed(talk)
    if 'UseDialogueLine' in offered and (number := _priced_line(talk, str(npc.get('name')), amount)):
        return action_filter.call('UseDialogueLine', line=number)
    if 'Trade' not in offered or trade.names_ware(npc, _recent(talk)):
        return None
    if not _asks_first(npc):
        amount = named
    return action_filter.call('Trade', kind='ask_gold', amount=amount) if amount else None


def note(messages, speakers: list[dict], player: str, offered, can_act: bool = True) -> str:
    """Told with a line that hands gold over, until the game has answered. can_act: this request picks actions, too."""
    if 'Trade' not in (offered or ()) or not _hands_over(messages)[0] or any(_collects_fines(s) for s in speakers):
        return ''
    if any(answer in trade._newest_user_text(messages) for answer in ANSWERED):
        return ''
    player = player or 'the player'
    if not can_act:
        return f"(No gold has changed hands yet: the coins are still in {player}'s purse.)"
    wares = any(trade.names_ware(s, _recent(_talk(messages))) for s in speakers)
    how = 'Trade offer_trade, which hands over the ware with it' if wares else 'Trade ask_gold with the amount'
    return f"(No gold has changed hands yet: the coins leave {player}'s purse only with {how}.)"
