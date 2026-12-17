"""Memories from outside a talk (world news, rumours, things they were told): for an NPC who need not be in the talk."""
import hashlib
import logging
import sqlite3

from . import archive, lw_state, timeline
from .memory_reply import MAX_TAGS
from .memory_store import MAX_ENTRY_CHARS, MAX_KEYS, MemoryStore, _int, file_name
from .memory_timeline import _settle_timeline

logger = logging.getLogger('Mantella')


def deliver_shares(store: MemoryStore, shares, saved: dict[str, str], day: int, hour: int, adult=None,
                   intimate=frozenset()) -> int:
    """Mantella's ShareConversation action ("I'll tell Lydia"): the sharer's memory of the talk that just ended becomes a
    memory of the recipient, as told by the sharer (add_memory, source told). shares: Mantella's pending shares,
    (sharer name, recipient name, recipient ref id). A sharer with no memory of this talk shares nothing, as in Mantella.
    Only a recipient the game confirmed as an adult (adult(name, ref id), fail closed) is told, and an intimate talk is
    never passed on (intimate: lower-case names whose talk showed intimate menu lines, read at the talk end).
    Returns how many were delivered. Never raises."""
    from . import menu_dialogue, worldlog
    delivered = 0
    by_name = {name.lower(): text for name, text in saved.items() if text}
    for share in shares if isinstance(shares, (list, tuple)) else []:
        try:
            sharer, recipient, ref_id = (' '.join(str(part or '').split()) for part in share)
        except (TypeError, ValueError):  # not (sharer, recipient, ref id): nothing to pass on
            continue
        text = by_name.get(sharer.lower(), '')
        if not (text and recipient and ref_id) or recipient.lower() == sharer.lower():
            continue
        try:
            if adult is None or not adult(recipient, ref_id):
                logger.log(23, f"Living World: {sharer}'s account of this talk is not given to {recipient} (not known as an adult)")
                continue
            if (sharer.lower() in intimate or menu_dialogue.intimate(file_name(sharer))
                    or worldlog.INTIMATE_WORDS.search(text)):
                logger.log(23, f"Living World: {sharer}'s account of this talk is not given to {recipient} (an intimate talk)")
                continue
            if add_memory(store, recipient, ref_id, text, source='told', told_by=sharer, day=day, hour=hour,
                          key=f"share {sharer} {day} {hour} {hashlib.sha1(text.encode('utf-8')).hexdigest()[:10]}"):
                delivered += 1
                logger.log(23, f"Living World: {sharer} told {recipient} about this talk")
        except Exception as e:  # the caller's own check (adult) or a file; the other shares still go out
            logger.warning(f"Living World: {sharer}'s account of this talk could not be given to {recipient} ({e})")
    return delivered


def add_memory(store: MemoryStore, name: str, ref_id: str, text: str, source: str = 'seen', told_by: str = '',
               day: int | None = None, hour: int = -1, importance: float | None = None, key: str = '',
               kind: str = 'knowledge', tags=None, emotion: str = '', flags: dict | None = None, place: str = '') -> str:
    """Adds one memory to this NPC's memory (by name and ref id, as their memory file is named), in time order, and
    returns its id ('' when nothing was added). source: seen, told (told_by: who told them), rumour or own. day is dated
    like the memories (the game's day + 1); None takes today from conversation.json. key: an id of what it is about (a
    world event): a key this NPC already has is never added again; one they only have from a talk the loaded save never
    had (timeline.py) does not count. Stamped with the running talk of the save's timeline
    when there is one. No model call and no folding (the next talk's save folds). Never raises."""
    text = ' '.join(str(text or '').split())[:MAX_ENTRY_CHARS]
    if not text or not name:
        return ''
    source = source if source in archive.SOURCES else 'seen'
    if day is None:
        today = lw_state.load_today()
        day = today + timeline.MANTELLA_DAY if today is not None else -1
    with store.lock(name, ref_id):
        try:
            memory = store.load(name, ref_id)
        except OSError:  # locked: load logged it
            return ''
        key = str(key or '')[:120]
        branch = timeline.current(store)
        having = [e for e in memory['recent'] if key and e.get('key') == key]
        if any(timeline.usable(branch, e) for e in having) or (key and not having and key in memory.get('keys', [])):
            return ''
        entry = {'day': _int(day), 'hour': _int(hour), 'text': text, 'witnesses': [name], 'source': source,
                 **_details(kind, importance, emotion, tags, place, flags)}
        if source == 'told' and str(told_by or '').strip():
            entry['told_by'] = ' '.join(str(told_by).split())[:80]
        entry.update(branch.stamp() if branch is not None else {})
        if key:
            entry['key'] = key
            memory['keys'] = ([k for k in memory.get('keys', []) if k != key] + [key])[-MAX_KEYS:]
        _replace_aside(store, name, ref_id, memory, entry, having)
        at = len(memory['recent'])
        while at > 0 and (memory['recent'][at - 1].get('day', -1), memory['recent'][at - 1].get('hour', -1)) > (entry['day'], entry['hour']):
            at -= 1
        memory['recent'].insert(at, entry)
        try:
            if entry.get('talk'):
                _settle_timeline(store, name, ref_id, memory, branch)
            store.save(name, ref_id, memory)
        except OSError as e:
            logger.warning(f"Living World: could not add a memory for {name} ({e})")
            return ''
        return archive.entry_id(entry)


def _details(kind: str, importance: float | None, emotion: str, tags, place: str, flags: dict | None) -> dict:
    """add_memory's optional fields as a memory entry keeps them."""
    details = {'type': kind if kind in archive.TYPES and kind != 'diary' else 'knowledge'}
    if importance is not None:
        details['importance'] = archive.importance_of({'importance': importance})
    if emotion:
        details['emotion'] = str(emotion).strip().lower()[:30]
    if isinstance(tags, (list, tuple)):
        details['tags'] = [str(t).strip().lower()[:30] for t in tags if str(t).strip()][:MAX_TAGS]
    if place:
        details['place'] = place
    if flags and flags.get('unrecognised'):
        details['unrecognised'] = True  # names the player as a hooded stranger (connection_line)
    for flag in (f for f, on in (flags or {}).items() if on and f in archive.FLAG_FLOORS):
        archive.add_flag(details, flag)  # a fixed "always important" flag (a death they saw or were told by family)
    return details


def _replace_aside(store: MemoryStore, name: str, ref_id: str, memory: dict, entry: dict, aside: list[dict]) -> None:
    """entry takes the place of a set-aside memory that is the same word for word and from the same hour: two memories with
    one id would share one archive row, the set-aside one's, and the new one could never be recalled or forgotten."""
    memory_id = archive.entry_id(entry)
    copies = [e for e in aside if archive.entry_id(e) == memory_id]
    if not copies:
        return
    memory['recent'] = [e for e in memory['recent'] if not any(e is c for c in copies)]
    try:
        store_db = store.archive_for(name, ref_id)
        if store_db.exists():
            store_db.delete([memory_id])  # stored again, with the running talk, when the memory is saved
    except sqlite3.Error as e:
        logger.warning(f"Living World: could not renew a memory of {name} in the archive ({e})")
