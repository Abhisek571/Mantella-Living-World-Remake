"""Save-and-reload safety for memories (timeline.py): memories of talks after the loaded save are set aside, and once the new
timeline has a memory of its own they are marked as another timeline (the loaded save's own line always wins)."""
import logging
import sqlite3

from . import archive, lw_state, timeline
from .memory_store import MemoryStore, empty
from .memory_words import day_hour

logger = logging.getLogger('Mantella')


def _peek(store: MemoryStore, name: str, ref_id: str) -> dict:
    """A memory only read, never saved back: a locked file reads as empty here. Memories and promises of a talk the loaded
    save never had (timeline.py) are left out: from them the NPC would know the player's name, or the character sheet list
    a debt. name_known, when the file says where 'earlier' has the name from, is True or False here."""
    try:
        memory = store.load(name, ref_id)
    except OSError:
        return empty()
    branch = timeline.current(store)
    for key in ('facts', 'recent'):
        memory[key] = [item for item in memory[key] if timeline.usable(branch, item)]
    if isinstance(memory.get('name_known'), list):
        memory['name_known'] = bool(memory['long_term'].get('earlier')) and any(timeline.usable(branch, item) for item in memory['name_known'])
    return memory


def _settle_timeline(store: MemoryStore, name: str, ref_id: str, memory: dict, branch) -> None:
    """A memory was just made on this timeline: what is set aside now is marked as another timeline (never deleted), and
    a mark on a memory of the loaded save's own line is taken off. Never raises."""
    if branch is None or not branch.open:
        return
    try:
        timeline.abandon(store, branch)
        for entry in memory['recent']:
            if entry.get('timeline') != timeline.OTHER and timeline.state(branch, entry) != timeline.OK:
                entry['timeline'] = timeline.OTHER
            elif entry.get('timeline') == timeline.OTHER and branch.mine(entry.get('talk')):
                entry.pop('timeline')  # the loaded save's own line again (the newer save was loaded back)
        store_db = store.archive_for(name, ref_id)
        if store_db.exists():
            store_db.set_branch([r['id'] for r in store_db.rows(hidden=None)
                                 if r.get('branch') != timeline.OTHER and timeline.state(branch, r) != timeline.OK], timeline.OTHER)
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: could not mark {name}'s memories of another timeline ({e})")


def _stamp_pending(store: MemoryStore, name: str, ref_id: str, memory: dict, branch) -> None:
    """The earlier dialogue a talk starts with is saved before the game has written that talk's id (its first request
    goes out first). At the talk's end those memories get the talk's stamp: unstamped dialogue memories from the hour
    before the talk started, or later."""
    if branch is None or not branch.open or branch.time is None:
        return
    start = day_hour(branch.time + timeline.MANTELLA_DAY - 1 / 24)
    ids = []
    for entry in memory['recent']:
        if entry.get('dialogue') and not entry.get('talk') and (entry.get('day', -1), entry.get('hour', -1)) >= start:
            entry.update(branch.stamp())
            ids.append(archive.entry_id(entry))
    if ids:
        try:
            store.archive_for(name, ref_id).set_talk(ids, branch.id, branch.seq)
        except (sqlite3.Error, OSError) as e:
            logger.warning(f"Living World: could not stamp {name}'s earlier dialogue with its talk ({e})")


def list_other_timeline(store: MemoryStore, name: str, ref_id: str) -> list[dict]:
    """[{id, day, hour, text, talk, seq, state}] of this NPC's memories that are not of the loaded save's timeline,
    oldest first: state 'aside' (made after the loaded save; loading the newer save brings them back) or 'other'
    (another timeline, seen from the loaded save). Never raises."""
    try:
        store_db = store.archive_for(name, ref_id)
        rows = store_db.rows(hidden=None) if store_db.exists() else []
    except (sqlite3.Error, OSError) as e:
        lw_state.log_failed(f"the memories of another timeline of {name} could not be read", e)
        return []
    branch = timeline.current(store)
    out = []
    for r in rows:
        state = timeline.state(branch, r)
        if state != timeline.OK:
            out.append({'id': r['id'], 'day': r.get('day', -1), 'hour': r.get('hour', -1), 'text': r.get('text', ''),
                        'talk': r.get('talk'), 'seq': r.get('seq'), 'state': state})
    return out
