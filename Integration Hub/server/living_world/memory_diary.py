"""The follower diary: one entry per game day, written from that day's memories and kept in the archive."""
import logging
import sqlite3

from . import embed, lw_state, timeline
from .memory_prompts import DIARY_PROMPT
from .memory_store import MAX_FACT_CHARS, MemoryStore, _int
from .memory_words import _line

logger = logging.getLogger('Mantella')


def _last_diary_day(store: MemoryStore, name: str, ref_id: str, memory: dict, branch=None) -> int:
    """The last day of the loaded save's line that had its turn in the diary: noted in the memory file, or in the archive
    (an entry whose talk could not be saved, or of a line the player came back to)."""
    noted = {'talk': memory.get('diary_talk'), 'seq': memory.get('diary_seq')}
    days = [_int(memory.get('diary_day'), -1) if timeline.usable(branch, noted) else -1]
    try:
        store_db = store.archive_for(name, ref_id)
        if store_db.exists():
            days += [_int(r.get('day')) for r in store_db.rows(hidden=None) if r.get('type') == 'diary' and timeline.usable(branch, r)]
    except (sqlite3.Error, OSError) as e:
        lw_state.log_failed(f"{name}'s diary days could not be read; the memory file's own note is used", e)
    return max(days)


def diary_due(store: MemoryStore, name: str, ref_id: str, memory: dict, day: int, stamp: dict | None = None,
              branch=None) -> tuple[int, list[str]] | None:
    """The day a follower's diary is due for and its memories, or None (follower diary setting, off by default): at most one
    entry per game day, for the latest earlier day that has memories and no entry yet. memory['diary_day'] is moved on here,
    so a day is never asked twice even if the call fails. With branch (timeline.current) only memories of the loaded save's
    line are written about, and a day another line's diary reached does not count."""
    if day < 0:
        return None
    last = _last_diary_day(store, name, ref_id, memory, branch)
    past = [e for e in memory.get('recent', []) if last < _int(e.get('day')) < day and not e.get('hidden') and not e.get('reload')
            and timeline.usable(branch, e)]
    if not past:
        return None
    target = max(e['day'] for e in past)
    lines = [_line(e, store) for e in past if e['day'] == target]
    memory['diary_day'] = target
    for key in ('talk', 'seq'):
        memory.pop(f'diary_{key}', None)
        if stamp and key in stamp:
            memory[f'diary_{key}'] = stamp[key]
    return target, lines


def write_diary(store: MemoryStore, name: str, ref_id: str, due: tuple[int, list[str]] | None, summaries,
                language: str = 'English', stamp: dict | None = None) -> str:
    """The diary entry of the day diary_due gave: one extra summary call, kept in the archive as a memory of its own (type
    diary). '' when nothing was written. Never called with the memory file's lock held (the call can take a while)."""
    if due is None:
        return ''
    target, lines = due
    try:
        reply = summaries.summarize_conversation('\n'.join(lines), DIARY_PROMPT.format(name=name, game='Skyrim', language=language))
    except Exception as e:  # whatever the summary model's client raises
        logger.warning(f"Living World: {name}'s diary entry could not be written ({e})")
        return ''
    text = ' '.join(str(reply or '').split())[:MAX_FACT_CHARS * 2]
    if not text:
        return ''
    entry = {'day': target, 'hour': 23, 'text': text, 'witnesses': [name], 'type': 'diary', 'importance': 0.4, 'source': 'own',
             **(stamp or {})}
    try:
        store.archive_for(name, ref_id).add([(entry, text)], embed.current())
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: {name}'s diary entry could not be kept ({e})")
        return ''
    return text
