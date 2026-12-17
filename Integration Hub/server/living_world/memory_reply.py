"""The summary call and what its reply holds: the memory, feelings, moods, rating, story and lasting changes, each kept
only when it is usable."""
import json
import logging
import math
import re
import time

from . import archive, arcs
from .memory_store import MAX_ENTRY_CHARS, MAX_FEELING_CHARS, MAX_MOOD_CHARS

logger = logging.getLogger('Mantella')

MAX_TAGS = 5
# also asked in the summary call: what this talk changed about one of them for good (characters.apply_lasting)
LASTING_SLOTS = ('religion', 'war_side', 'values', 'supports', 'standing', 'partner', 'wrong', 'met', 'likes', 'dislikes')
LASTING_CHARS = 150
SUMMARY_TRIES = 3  # a failed or empty summary call is tried again this many times in all...
SUMMARY_RETRY_SECONDS = 5  # ...this far apart


def _ask_summary(summaries, said: str, prompt: str, who: str) -> str:
    """Mantella's summary call; an empty reply or an error (an outage, a rate limit) is tried again a few times."""
    for attempt in range(1, SUMMARY_TRIES + 1):
        try:
            reply = summaries.summarize_conversation(said, prompt)
            if reply:
                return reply
            logger.warning(f"Living World: the summary of {who} came back empty (try {attempt} of {SUMMARY_TRIES})")
        except Exception as e:  # whatever the player's model service or Mantella's client raises
            logger.warning(f"Living World: could not summarize {who} ({e}) (try {attempt} of {SUMMARY_TRIES})")
        if attempt < SUMMARY_TRIES:
            time.sleep(SUMMARY_RETRY_SECONDS)
    return ''


def _importance(value) -> float | None:
    """The rating as a number from 0 to 1; None when it is not a number."""
    if isinstance(value, str):
        try:
            value = float(value.strip())
        except ValueError:
            return None
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        return None
    if 1 < value <= 10:  # rated from 0 to 10
        value = value / 10
    return round(min(1.0, max(0.0, float(value))), 2)


def parse_meta(reply: str) -> dict:
    """importance, emotion, type and tags from the summary reply, each only when it is usable: importance a number
    from 0 to 1 (a 0-10 rating is scaled down), emotion a word or two, type one of archive.TYPES, a few short tags."""
    data = _summary_data(reply)
    meta = {}
    importance = _importance(data.get('importance'))
    if importance is not None:
        meta['importance'] = importance
    emotion = data.get('emotion')
    if isinstance(emotion, str) and emotion.strip() and len(emotion.split()) <= 3:
        meta['emotion'] = emotion.strip().lower()[:30]
    kind = str(data.get('type') or '').strip().lower()
    if kind in archive.TYPES and kind != 'diary':
        meta['type'] = kind
    tags = data.get('tags')
    if isinstance(tags, list):
        clean_tags = []
        for tag in tags:
            tag = str(tag).strip().lower()[:30] if isinstance(tag, (str, int, float)) and not isinstance(tag, bool) else ''
            if tag and tag not in clean_tags:
                clean_tags.append(tag)
        if clean_tags:
            meta['tags'] = clean_tags[:MAX_TAGS]
    return meta


def _unfence(reply) -> str:
    """The reply without the ``` marks some models put around JSON."""
    text = str(reply or '').strip()
    if text.startswith('```'):
        text = text.strip('`').split('\n', 1)[-1].rsplit('```', 1)[0].strip()
    return text


def _cut_short(text: str) -> dict:
    """A JSON object cut off before its end (a reply that ran out of tokens stops inside a member): every top-level
    member that is complete, the rest dropped. {} when nothing whole is there."""
    start = text.find('{')
    if start < 0:
        return {}
    depth, inside, escaped, ends = 0, False, False, []
    for i in range(start, len(text)):
        ch = text[i]
        if inside:
            escaped, inside = (False, inside) if escaped else (ch == '\\', ch != '"')
            continue
        if ch == '"':
            inside = True
        elif ch in '{[':
            depth += 1
        elif ch in '}]':
            depth -= 1
            if depth == 0:
                break
        elif ch == ',' and depth == 1:
            ends.append(i)
    for end in reversed(ends):
        try:
            data = json.loads(text[start:end] + '}')
        except (ValueError, RecursionError):  # cut inside this member: try up to the one before
            continue
        if isinstance(data, dict):
            return data
    return {}


def _readings(text: str):
    """The JSON objects a reply (_unfence) can be read as, best first: all of it, the part between its outer braces, and
    the complete members of one cut off before its end ({} when there are none)."""
    start, end = text.find('{'), text.rfind('}')
    for candidate in (text, text[start:end + 1] if 0 <= start < end else ''):
        try:
            data = json.loads(candidate)
        except (ValueError, RecursionError):  # RecursionError: a reply nested too deep
            continue
        if isinstance(data, dict):
            yield data
    yield _cut_short(text)


def _summary_data(reply: str) -> dict:
    """The summary reply as a dict; {} when there is no JSON in it."""
    return next(_readings(_unfence(reply)))


def _lasting_value(slot: str, value, stances) -> object:
    """One lasting value as kept: supports a {faction: stance} dict with known stances only, any other slot one line of
    text cut to LASTING_CHARS; empty when it holds nothing usable."""
    if slot == 'supports':
        groups = value if isinstance(value, dict) else {}
        found = {' '.join(str(f).split())[:80]: str(s).strip().lower() for f, s in groups.items() if isinstance(s, str)}
        return {f: s for f, s in found.items() if f and s in stances}
    return ' '.join(value.split())[:LASTING_CHARS] if isinstance(value, str) else ''


def parse_lasting(data: dict, names: list[str]) -> dict[str, dict[str, object]]:
    """The summary's "lasting" part: {name: {slot: value}} for the NPCs in names only (in any letter case, given back as
    named there) and LASTING_SLOTS only; empty values are left out. A reply without it gives {}."""
    from . import characters
    lasting = data.get('lasting') if isinstance(data, dict) else None
    if not isinstance(lasting, dict):
        return {}
    by_low = {str(n).lower(): n for n in names or []}
    out = {}
    for who, slots in lasting.items():
        name = by_low.get(str(who).strip().lower())
        if not name or not isinstance(slots, dict):
            continue
        values = {slot: _lasting_value(slot, value, characters.STANCES) for slot, value in slots.items() if slot in LASTING_SLOTS}
        values = {slot: value for slot, value in values.items() if value}
        if values:
            out[name] = values
    return out


def parse_summary(reply: str, names: list[str]) -> tuple[str, dict[str, str]]:
    """(the memory, {name: feeling}) from the summary reply, for the NPCs in names; a reply that isn't JSON is the memory
    itself (_plain_summary)."""
    text = _unfence(reply)
    for data in _readings(text):
        if isinstance(data.get('memory'), str):
            return data['memory'].strip()[:MAX_ENTRY_CHARS], _feelings(data.get('feelings'), names)
    unwrapped = archive.unwrap_text(text)  # cut off even inside its first member: at least the memory, never the wrapper
    if unwrapped != text:
        return unwrapped[:MAX_ENTRY_CHARS], {}
    return _plain_summary(text, names)


def _feelings(feelings, names: list[str]) -> dict[str, str]:
    """The reply's "feelings" for the NPCs in names; with one NPC a single feeling is theirs, whatever label it has."""
    if len(names) == 1:
        only = next(iter(feelings.values()), '') if isinstance(feelings, dict) and len(feelings) == 1 else feelings
        if isinstance(only, str) and only.strip():
            feelings = {names[0]: only}
    if not isinstance(feelings, dict):
        return {}
    return {name: str(feeling).strip()[:MAX_FEELING_CHARS] for name, feeling in feelings.items() if name in names}


def _plain_summary(text: str, names: list[str]) -> tuple[str, dict[str, str]]:
    """A reply that isn't JSON, sometimes ending in a 'Feelings:' part: "Name: how they feel" or just how they feel."""
    match = re.search(r'(?:^|\n)\s*\**Feelings?\**\s*:\**\s*(.*)$', text, re.I | re.S)
    if not match:
        return text[:MAX_ENTRY_CHARS], {}
    feelings = {}
    for line in match.group(1).splitlines():
        name, separator, feeling = line.strip(' -*').partition(':')
        if separator and name.strip() in names and feeling.strip():
            feelings[name.strip()] = feeling.strip()[:MAX_FEELING_CHARS]
    if not feelings and len(names) == 1 and match.group(1).strip():
        feelings[names[0]] = match.group(1).strip()[:MAX_FEELING_CHARS]
    return text[:match.start()].strip()[:MAX_ENTRY_CHARS], feelings


def clean_mood(value) -> str:
    """A mood as one short line of text; '' for anything else."""
    return ' '.join(value.split())[:MAX_MOOD_CHARS].strip(' .') if isinstance(value, str) else ''


def parse_moods(reply: str, names: list[str]) -> dict[str, str]:
    """{name: mood} from the summary reply; with one NPC any single mood is theirs."""
    moods = _summary_data(reply).get('moods')
    if len(names) == 1:
        if isinstance(moods, str):
            moods = {names[0]: moods}
        elif isinstance(moods, dict) and len(moods) == 1:
            moods = {names[0]: next(iter(moods.values()))}
    if not isinstance(moods, dict):
        return {}
    return {k: clean_mood(v) for k, v in moods.items() if k in names and clean_mood(v)}


def parse_story(reply: str) -> dict:
    """{arc_label, arc_summary} from the summary reply's "story", or {} when this talk is no part of a story."""
    story = _summary_data(reply).get('story')
    if not isinstance(story, dict):
        return {}
    label = arcs.clean_label(story.get('label')) if isinstance(story.get('label'), str) else ''
    if not label:
        return {}
    so_far = arcs.clean_summary(story.get('so_far')) if isinstance(story.get('so_far'), str) else ''
    return {'arc_label': label, **({'arc_summary': so_far} if so_far else {})}
