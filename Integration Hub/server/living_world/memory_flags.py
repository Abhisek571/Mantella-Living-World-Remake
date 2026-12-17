"""Flags on memories that matter (archive.FLAG_FLOORS): found in a talk's own lines, and kept to a few per NPC."""
import re

from . import archive, timeline
from .memory_store import MAX_ENTRY_CHARS, _int

# these stay in the list; 'promise' is not one of them: it only lifts importance (open promises are in the facts list)
KEEP_FLAGS = ('intimacy', 'harmed', 'death_close', 'rescue', 'fought_beside', 'first_meeting', 'bond', 'follower', 'gift',
              'taken', 'recognised', 'broken_promise', 'moment', 'quarrel')
ALWAYS_CAP = 8      # flagged memories (archive.FLAG_FLOORS) kept in the list per NPC; the rest merge into one line per flag


def first_contact(memory: dict) -> bool:
    """No earlier memory of the player: no talk, no memory of the game's own dialogue with them or a scene with them
    (those are memories of the player too), only news, fights among others or memories of others."""
    return not memory.get('talks') and not any(
        e.get('witnesses') and not e.get('radiant') and not e.get('battle') and not e.get('key') and not e.get('hidden')
        for e in memory.get('recent') or [])


GIFT_GOLD = 500       # gold from the player that is a gift worth remembering, whatever their purse...
GIFT_SHARE = 0.25     # ...or this share of what they carried
TAKEN_DAYS = 30       # World tells the theft line for 30 days: one 'taken' memory for it
_HANDED_GOLD = r"(?<![\w']){p} handed {n} ([\d,]+) gold"
# OStim Expansion's line when a scene with the player ends during the talk ("Haelga and the player finished having sex
# in Riverwood ..."; with more partners "Mjoll, Haelga and the player ..."): her memory of the talk is an intimate one
_SCENE_WITH = r"(?<![\w']){n}(?:,[^.()]*?)? and the player finished having sex"
_CAUGHT = (r"(?<![\w']){p} was caught stealing from {n}(?![\w'])", r"(?<![\w']){n} caught {p} picking their pocket")
# the talk box's Remember this moment (MLW_TalkBox.RememberLine): "The player asks everyone here to remember this moment: Riverwood,
# at dusk, in the rain."
_MOMENT = re.compile(r"\bThe player asks everyone here to remember this moment: ([^()]{1,120}?)\.", re.I)


def talk_flags(texts: list[str], name: str, player: str, purse=None) -> dict:
    """Fixed flags from a talk's own lines (World's trade results and its line on what the player did to them): {'gift':
    gold given, 'taken': True}. gift needs GIFT_GOLD, or GIFT_SHARE of purse (their gold before the talk) when known."""
    joined = ' '.join(str(t) for t in texts or [])
    p, n = re.escape(player or 'the player'), re.escape(name or '')
    if not n:
        return {}
    lines = {m.group(0): m.group(1) for t in texts or [] for m in re.finditer(r"\(?[^()]*?" + _HANDED_GOLD.format(p=p, n=n) + r"[^()]*\)?", str(t), re.I)}
    gold = sum(int(v.replace(',', '')) for v in {(re.sub(r"\W+", ' ', k).strip().lower()): v for k, v in lines.items()}.values())
    out = {}
    if gold >= GIFT_GOLD or (isinstance(purse, int) and purse > 0 and gold >= purse * GIFT_SHARE):
        out['gift'] = gold
    if any(re.search(c.format(p=p, n=n), joined, re.I) for c in _CAUGHT):
        out['taken'] = True
    # a kept scene from before the talk ("Earlier (...), with no conversation going on: ...") is its own memory already
    live = ' '.join(str(t) for t in texts or [] if not re.match(r"\W*Earlier", str(t)))
    moment = _MOMENT.search(live)
    if moment:
        out['moment'] = moment.group(1).strip()
    if re.search(_SCENE_WITH.format(n=n), live, re.I):
        out['intimacy'] = True
    return out


def apply_talk_flags(memory: dict, entry: dict, found: dict, today: int, recognised: bool = False) -> None:
    """Puts talk_flags' findings and the recognition on this talk's memory entry (taken once per TAKEN_DAYS, recognised
    once ever), then keeps only the latest two gift memories flagged (the older ones merged into the newer's count and
    total)."""
    if found.get('taken') and not any('taken' in (e.get('flags') or []) and 0 <= today - _int(e.get('day', -1)) <= TAKEN_DAYS
                                      for e in memory['recent']):
        archive.add_flag(entry, 'taken')
    if found.get('gift'):
        archive.add_flag(entry, 'gift')
        entry['gift_gold'] = int(found['gift'])
        entry['importance'] = max(archive.importance_of(entry), archive.FLAG_FLOORS['gift'])
        if str(found['gift']) not in str(entry.get('text') or '') and isinstance(entry.get('text'), str):
            retext(entry, (entry['text'] + f" (A gift of {found['gift']} gold.)")[:MAX_ENTRY_CHARS])
    if found.get('moment'):
        archive.add_flag(entry, 'moment')
        entry['importance'] = max(archive.importance_of(entry), archive.FLAG_FLOORS['moment'])
        if isinstance(entry.get('text'), str):
            retext(entry, (entry['text'] + f" (A moment to remember: {found['moment']}.)")[:MAX_ENTRY_CHARS])
    if found.get('intimacy'):
        archive.add_flag(entry, 'intimacy')  # a scene with the player ended in this talk
        entry['importance'] = max(archive.importance_of(entry), archive.FLAG_FLOORS['intimacy'])
    if recognised and not any('recognised' in (e.get('flags') or []) for e in memory['recent']):
        archive.add_flag(entry, 'recognised')


HURT_FLAGS = ('harmed', 'broken_promise', 'quarrel')


def settle_between(memory: dict, entry: dict, between: str, day: int, branch=None) -> None:
    """A talk that ended in a quarrel is flagged so. One in which they accepted an apology settles what was between them
    (settled_day on those memories, so it leaves the character sheet) and is a moment, when there was something to settle."""
    if between == 'quarrel':
        archive.add_flag(entry, 'quarrel')
    if between != 'made_up':
        return
    hurts = [e for e in memory['recent'] if e is not entry and any(f in HURT_FLAGS for f in e.get('flags') or [])
             and 'settled_day' not in e and timeline.usable(branch, e)]
    for hurt in hurts:
        hurt['settled_day'] = day
    if hurts:
        archive.add_flag(entry, 'moment')


REPLACES_MAX = 8  # old archive ids kept per memory (retext)


def retext(entry: dict, text: str) -> None:
    """Changes a memory's text in place. Its archive id comes from the text, so the id under the old text is kept in
    'replaces' and sync_archive deletes that row once the new one is stored: no stale copy is recalled, rebuilt into
    'earlier' or left behind when the memory is forgotten."""
    old = archive.entry_id(entry)
    entry['text'] = text
    replaces = [i for i in entry.get('replaces') or [] if isinstance(i, str)]
    if archive.entry_id(entry) != old and old not in replaces:
        entry['replaces'] = (replaces + [old])[-REPLACES_MAX:]


def thin_flag(memory: dict, flag: str, keep_first: bool = False, keep_last: int = 1, total_key: str = '', branch=None) -> None:
    """Only the first (keep_first) and the latest keep_last memories of a flag stay flagged; the ones between lose the
    flag (keeping its importance) and are counted, with total_key's sum, on the latest: "(and N earlier ...)". Only
    memories of the loaded save's line (branch, timeline.py) count: what is set aside stays as it is."""
    items = [e for e in memory['recent'] if flag in (e.get('flags') or []) and not e.get('hidden') and timeline.usable(branch, e)]
    middle = items[(1 if keep_first else 0):len(items) - keep_last]
    if not middle:
        return
    latest = items[-1]
    count = latest.get(f'{flag}_merged', 0) + len(middle)
    total = latest.get(total_key, 0) + sum(e.get(total_key, 0) for e in middle) if total_key else 0
    for e in middle:
        e['flags'] = [f for f in e['flags'] if f != flag]
        e['importance'] = max(archive.importance_of(e), archive.FLAG_FLOORS[flag])
        count += e.pop(f'{flag}_merged', 0)
    latest[f'{flag}_merged'] = count
    if total_key:
        latest[total_key] = total
    body = str(latest.get('text') or '').split(' (and ', 1)[0]
    extra = f", {total} gold in all" if total_key else ''
    retext(latest, (body + f" (and {count} earlier time{'s' if count > 1 else ''}{extra})")[:MAX_ENTRY_CHARS])


def cap_flagged(memory: dict, branch=None) -> None:
    """At most ALWAYS_CAP flagged memories in the list: past that, the oldest of the flag with the most entries merge
    into its newest older one, "(and N earlier times: day a, day b)", keeping the text of the newest of them. Only
    memories of the loaded save's line (branch, timeline.py) count and merge."""
    while True:
        flagged = [e for e in memory['recent'] if any(f in KEEP_FLAGS for f in e.get('flags') or []) and not e.get('hidden')
                   and timeline.usable(branch, e)]
        if len(flagged) <= ALWAYS_CAP:
            return
        by_flag = {}
        for e in flagged:
            by_flag.setdefault(next(f for f in e['flags'] if f in KEEP_FLAGS), []).append(e)
        flag, items = max(by_flag.items(), key=lambda kv: len(kv[1]))
        if len(items) < 2:
            return  # every flag has one memory: nothing to merge (the cap is soft then)
        oldest, into = items[0], items[1]
        days = [d for d in (oldest.get('merged_days') or [oldest.get('day', -1)]) + (into.get('merged_days') or [into.get('day', -1)]) if d is not None]
        into['merged_days'] = days
        count = len(days) - 1
        body = str(into.get('text') or '').split(' (and ', 1)[0]
        retext(into, (body + f" (and {count} earlier time{'s' if count > 1 else ''}: day {', day '.join(str(d) for d in days[:-1])})")[:MAX_ENTRY_CHARS])
        memory['recent'].remove(oldest)
