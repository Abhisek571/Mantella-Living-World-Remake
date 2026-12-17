"""What the player means by "this" or "that": the thing or person under their crosshair when they said it. MLW_TalkBox
writes pointing.json during a talk whenever it changes: {"string": {"name", "kind", "owner"}, "int": {"dead", "gone"}};
gone = 1 once the player looked away. One short line with the player's newest line, and only when that line points at
something; nothing otherwise."""
import re
import time

from . import game_names, lw_state

FILE = game_names.POINTING
LOOKED_AWAY = 5.0  # seconds after looking away in which "this" still means it

# "this is a nice place" or "that was fun" point at nothing, so "that" needs a thing after it or the end of a question
_THING = re.compile(
    r"\b(?:this|these|those)\b(?!\s+(?:morning|evening|night|time|day|week|year|place|town|city|way))"
    r"|\b(?:what|who|whose|how much)(?:'s|\s+is|\s+are|\s+for)\s+(?:that|it)\b"
    r"|\b(?:at|of|about|with|for|see|take|open|read|buy|sell|touch|grab|use|want|like|drop|hand me|give me)\s+(?:that|it)\b"
    r"|\bthat(?:'s| is)\s+(?:a|an|my|your|his|her|their)\b"
    r"|\bthat\s+(?:one|thing|sword|axe|bow|book|chest|door|body|man|woman|guard|armor|plant|bottle|potion|ring)\b", re.I)
_PERSON = re.compile(r"\b(?:he|him|his|she|her|they|them|that (?:man|woman|guard|one|person)|who(?:'s| is) (?:this|that))\b", re.I)


def read() -> dict | None:
    """{'name', 'kind', 'owner', 'dead'} of what the player aims at or just looked away from, else None.
    The game keeps one spelling of every word for all mods, so 'person' can arrive as 'Person'."""
    data = lw_state._read(FILE)
    words, numbers = data.get('string') or {}, data.get('int') or {}
    name = str(words.get('name') or '').strip()
    if not name or (numbers.get('gone') == 1 and time.time() - (lw_state._file_time(FILE) or 0) > LOOKED_AWAY):
        return None
    return {'name': name, 'kind': str(words.get('kind') or '').lower(), 'owner': str(words.get('owner') or '').strip(),
            'dead': numbers.get('dead') == 1}


def note(line: str, target: dict | None) -> str:
    """The line that says what the player points at (never by name: not everyone knows it), or '' when nothing is aimed at or the words point at nothing."""
    if not target or not line:
        return ''
    person = target['kind'] == 'person'
    if not (_THING.search(line) or (person and _PERSON.search(line))):
        return ''
    what = target['name']
    if person and target['dead']:
        what = f"the dead body of {what}"
    elif not person and target['owner']:
        what += f", which belongs to {target['owner']}"
    return f"(The player is looking at: {what}.)"
