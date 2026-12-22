"""The words of a memory: its heading and line in a prompt, names and adult wording taken out, text cut to a length."""
import re

from . import archive, lw_state
from .memory_store import MemoryStore, clean, entry_text

SOURCE_WORDS = {'rumour': 'You heard a rumour: ', 'own': 'Your own thought: '}


def tokens(text: str) -> int:
    """About how many tokens the text takes (four characters each)."""
    return (len(text) + 3) // 4


def day_hour(game_days: float | None) -> tuple[int, int]:
    """The game's time in days as (day, hour); (-1, -1) when it is not known."""
    if game_days is None:
        return -1, -1
    days = int(game_days)
    return days, int((game_days - days) * 24)  # truncated like Mantella's own dates: 23:46 is still 11 at night


def time_group(hour: int) -> str:
    """The part of the day in Mantella's words; '' when the hour is not known."""
    if hour < 0:
        return ''
    if hour < 5:
        return 'at night'
    if hour < 12:
        return 'in the morning'
    if hour < 18:
        return 'in the afternoon'
    if hour < 22:
        return 'in the evening'
    return 'at night'


def header(day: int, hour: int) -> str:
    """"[Day 4, 8 in the evening]" in front of a memory; '' when its day is not known."""
    if day < 0:
        return ''
    twelve = hour - 12 if hour > 12 else (12 if hour == 0 else hour)
    return f"[Day {day}, {twelve} {time_group(hour)}]"


def sourced(entry: dict, text: str) -> str:
    """The text as the NPC knows it: plain for what they saw, "Lucan told you: ..." for what they were told, and so on."""
    source = archive.source_of(entry)
    if not text or source == 'seen':
        return text
    if source == 'told':
        by = ' '.join(str(entry.get('told_by') or '').split())[:80]
        return f"{by} told you: {text}" if by else f"You were told: {text}"
    return SOURCE_WORDS[source] + text


def spelled(entry: dict, text: str) -> str:
    """A memory made under an absolute command that was released with "remembers, and knows it was a spell" (the spell
    field, release.mark_spell): "(while under Inga's spell) " before the text."""
    spell = ' '.join(str(entry.get('spell') or '').split())[:80] if isinstance(entry, dict) else ''
    return f"({spell}) {text}" if spell and text else text


def _line(entry: dict, store: MemoryStore | None = None) -> str:
    """One memory as its line in the prompt."""
    return f"{header(entry.get('day', -1), entry.get('hour', -1))} {spelled(entry, sourced(entry, entry_text(entry, store)))}".strip()


def _norm(text) -> str:
    """Lower-case words with single spaces, to compare texts whatever their case and punctuation."""
    return ' '.join(re.sub(r'[^\w]+', ' ', str(text).lower()).split())


def _ago(days: int) -> str:
    """How long ago in words."""
    return 'today' if days <= 0 else ('yesterday' if days == 1 else f'{days} days ago')


HOODED = 'a hooded stranger'  # who the player is in the memory of a talk where the NPC did not recognise them
STRANGER = 'a stranger'  # ...and where the NPC never learned the player's name (npc_block.nameless)
MASK_WORDS = {HOODED: 'the hooded stranger', STRANGER: 'the stranger'}  # the name's place in such a memory
_STRANGER_WORDS = r'(?:hooded\s+)?(?:stranger|figure|man|woman|traveller|traveler|fellow|visitor|customer)'


def mask_player(text: str, player: str, word: str = 'the hooded stranger') -> str:
    """text with the player's name taken out, for an NPC who did not know who the player was: "A hooded stranger, Player,
    came in" -> "A hooded stranger came in", "gave Player the key" -> "gave the hooded stranger the key". Never raises."""
    try:
        name = ' '.join(str(player or '').split())
        if not text or not name or name.lower() == 'the player':
            return text
        p = re.escape(name)
        # "a hooded stranger, Player," / "a hooded stranger named Player" / "the stranger Player": the name goes, the words stay
        text = re.sub(rf"\b((?:an?|the)\s+{_STRANGER_WORDS})(?:\s*,\s*|\s+(?:named|called)\s+|\s+)(?:the\s+)?{p}\b\s*,?", r"\1 ", text,
                      flags=re.I)
        text = re.sub(rf",\s*{p}\b(?=\s*[!?.,])", '', text, flags=re.I)  # spoken to by name: "Well met, Player!"
        text = re.sub(rf"\b(?:the\s+)?{p}'s\b", f"{word}'s", text, flags=re.I)
        text = re.sub(rf"\b(?:the\s+)?{p}\b", word, text, flags=re.I)
        text = re.sub(r'\s+([,.;:!?])', r'\1', re.sub(r'[ \t]{2,}', ' ', text)).strip()
        return re.sub(rf'(^|[.!?]\s+){re.escape(word)}', lambda m: m.group(1) + word[:1].upper() + word[1:], text)
    except TypeError as e:  # no text (a number from a hand-edited file)
        lw_state.log_failed("the player's name could not be taken out of a memory", e)
        return text


def clip(text: str, limit: int) -> str:
    """text cut to at most limit characters, never mid-word or mid-event: at the last sentence end that fits (or the last
    whole word, with "..."), and a bracketed event line the cut left open ("(Gerdur does not recognise CH") is dropped
    whole."""
    text = ' '.join(str(text or '').split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    ends = [m.end() for m in re.finditer(r'[.!?]["\')]*(?=\s|$)', cut)]
    if ends and ends[-1] >= limit // 3:
        cut = cut[:ends[-1]]
    else:
        cut = cut.rsplit(' ', 1)[0].rstrip(',;:') + '...' if ' ' in cut else cut
    opened = cut.rfind('(')
    if opened > cut.rfind(')'):  # an event line in brackets that the cut left open: drop it whole
        cut = cut[:opened].rstrip(' ,;:')
    return cut.strip()


# Adult wording a child's memory never keeps (a group talk's line "let's go somewhere and make love" was
# stored word for word in a child's memory, and the child spoke about it). Wide on purpose: a child loses a harmless
# sentence now and then ("went to bed") rather than keep an adult one.
MINOR_UNSAFE = re.compile(
    r"\b(?:mak(?:e|es|ing)|made) love\b|\blove-?making\b|\bsex\w*|\bkiss\w*|\bsl(?:ept|eep) with\b|\bbed(?:s|ded|ding)?\b"
    r"|\bnaked\b|\bnude\b|\bundress\w*|\bseduc\w*|\blovers?\b|\baroused?\b|\barousal\b|\bintima\w*|\btryst\b"
    r"|\bclimax\w*|\borgasm\w*|\bspend the night\b|\bDibella'?s? (?:rite|bless|embrace|art)\w*|\bcaress\w*|\bfondl\w*"
    r"|\bbreasts?\b|\bthighs?\b|\bthrust\w*|\bmoan\w*|\bflirt\w*|\bromp\w*",
    re.I)
MINOR_NEUTRAL = "Was there while the grown-ups talked about grown-up things, and paid it no mind."


def minor_unsafe(*texts) -> bool:
    """Any of the texts holds adult wording (MINOR_UNSAFE)."""
    return any(isinstance(t, str) and MINOR_UNSAFE.search(t) for t in texts)


def for_minor(text: str) -> str:
    """text as a child may keep it: every sentence with adult wording dropped (a quoted line counts with its sentence);
    MINOR_NEUTRAL when too little is left."""
    text = ' '.join(str(text or '').split())
    sentences = re.findall(r'[^.!?]*[.!?]+["\')]*|[^.!?]+$', text)
    kept = [s for s in sentences if s.strip() and not MINOR_UNSAFE.search(s)]
    clean = ' '.join(' '.join(kept).split())
    if len(clean.split()) < 4 or clean.count('"') % 2:
        return MINOR_NEUTRAL
    return clean


# what Mantella Remake writes above the events; a player who says "Just now: ..." has no bracket after it
_EVENTS_HEADING = re.compile(r"\b(?:Just now|Meanwhile, nearby):\s*(?=\()")


def spoken_words(text: str) -> str:
    """A player message without the bracketed event lines Mantella puts before the words ("(Sigrid's ties: ...)") and
    without their heading."""
    text = _EVENTS_HEADING.sub('', str(text or ''))
    for _ in range(3):  # nested brackets: "((Player handed Faendal 600 gold; it was handed over.))"
        text = re.sub(r"\([^()]*\)", ' ', text)
    return ' '.join(text.split())


# no stored relative time ("the last time less than an hour ago" would stay in a memory for good); the memory's
# day and hour are its data, and how long ago is worked out when it is shown
_RELATIVE = re.compile(r"(?:,\s*|\s+)?(?:\(\s*)?(?:the last time(?: was)?\s+|just\s+)?(?:less than an hour|about an hour|an hour|"
                       r"half an hour|a few minutes|a few hours|about \w+ hours?|\w+ hours?|\w+ minutes?|moments?)\s+ago"
                       r"(?:,? before we talked)?(?:\s*\))?", re.I)


def strip_relative(text: str) -> str:
    """text with "less than an hour ago" and the like taken out (the clause it closes kept)."""
    out = _RELATIVE.sub('', str(text or ''))
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*([.;:!?])", r"\1", out)
    return ' '.join(out.split())
