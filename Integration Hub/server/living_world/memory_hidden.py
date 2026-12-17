"""Hidden memories: the NPC no longer has them in mind. A hidden memory is never shown to the model, never recalled, and never
folded or compressed into 'earlier'; it stays in the archive, so unhide() brings it back as it was."""
import logging
import re
import sqlite3

from . import archive, embed, lw_state, timeline
from .memory_older import _forget_in_earlier
from .memory_promises import _same_promise
from .memory_store import MAX_ENTRY_CHARS, MAX_FACT_CHARS, MemoryStore, _int

logger = logging.getLogger('Mantella')


def _strip_names(query: str, names) -> str:
    """The query without these names (and their possessive): every memory of an NPC is about them and the player, so
    the names alone would make an unrelated memory look close."""
    for name in sorted({str(n) for n in names or () if n and str(n).strip()}, key=len, reverse=True):
        query = re.sub(r"\b" + re.escape(name.strip()) + r"(?:'s)?\b", ' ', query, flags=re.I)
    return ' '.join(query.split()).strip(' ,;:')


def hide_matching(store: MemoryStore, name: str, ref_id: str, query: str, limit: int = 1, by: str = '', note: str = '',
                  day: int = -1, skip=(), strip=(), only=None, confirm=None) -> list[dict]:
    """Hides up to limit of this NPC's memories closest in meaning to query (shared words without the model), recent or
    archived, and returns them as [{id, day, hour, text}]. hidden = {day, by, note} is kept on each. A memory already
    folded into 'earlier' is also taken out of that text (_forget_in_earlier: its line, or 'earlier' made again without
    it when the line is no longer there word for word). Memories whose id is in
    skip are never picked; with only (ids) nothing else is; the NPC's own name and the names in strip are left out of
    the query. A close match is hidden at once; a looser one (archive.hide_candidates) only when confirm(texts) -> one
    True/False per text (the summary model) says it holds the thing, never without confirm. confirm runs without the
    file's lock held. The promises a hidden memory made are hidden with it (hidden_with on the fact), so they leave the
    prompt too. Never raises."""
    try:
        sure, unsure, branch = _closest(store, name, ref_id, query, limit, skip, strip, only)
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: could not hide {name}'s memories ({e})")
        return []
    if unsure and confirm is not None:
        try:
            answers = confirm([r.get('text') or '' for r in unsure])
        except Exception as e:  # the caller's check asks the summary model: whatever its client raises
            logger.warning(f"Living World: could not check which of {name}'s memories to hide ({e})")
            answers = None
        if isinstance(answers, list) and len(answers) == len(unsure):
            sure = sure + [r for r, yes in zip(unsure, answers) if yes is True]
    if not sure:
        return []
    mark = {'day': _int(day), 'by': str(by or ''), 'note': str(note or '')[:MAX_FACT_CHARS]}
    try:
        _hide(store, name, ref_id, sure, mark, branch)
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: could not hide {name}'s memories ({e})")
        return []
    return [{'id': r['id'], 'day': r.get('day', -1), 'hour': r.get('hour', -1), 'text': r.get('text', '')} for r in sure]


def _closest(store: MemoryStore, name: str, ref_id: str, query: str, limit: int, skip, strip, only) -> tuple:
    """The archive rows hide_matching may hide: (close matches, looser ones to confirm, the loaded save's branch)."""
    with store.lock(name, ref_id):
        memory = store.load(name, ref_id)
        store.sync_archive(name, ref_id, memory)  # every recent memory is searchable
        skip = set(skip or ())
        branch = timeline.current(store)  # a memory of a talk after the loaded save is not in mind to forget
        rows = [r for r in store.archive_for(name, ref_id).rows() if r.get('id') not in skip
                and (only is None or r.get('id') in only) and timeline.usable(branch, r)]
        query = _strip_names(str(query), [name, *strip]) or str(query)
        return *archive.hide_candidates(query, rows, embed.current(), max(0, limit)), branch


def _hide(store: MemoryStore, name: str, ref_id: str, picked: list[dict], mark: dict, branch) -> None:
    """Hides these archive rows in the archive and the memory file, with the promises they made. The file is read again:
    ranking can take a while (the model, a big archive), and whatever saved it meanwhile without the lock (an older
    caller) must not be lost by saving the copy read before it."""
    ids = [r['id'] for r in picked]
    with store.lock(name, ref_id):
        memory = store.load(name, ref_id)
        store.archive_for(name, ref_id).set_hidden(ids, mark)
        for entry in memory['recent']:
            if archive.entry_id(entry) in ids:
                entry['hidden'] = dict(mark)
        for row in picked:
            made = list(row.get('promises') or []) + next((list(e.get('promises') or []) for e in memory['recent']
                                                          if archive.entry_id(e) == row['id']), [])
            for fact in memory['facts']:
                if not fact.get('hidden_with') and any(_same_promise(fact['text'], p) for p in made if isinstance(p, str)):
                    fact['hidden_with'] = row['id']
        _forget_in_earlier(store, name, ref_id, memory, picked, branch)
        store.save(name, ref_id, memory)


def mark_spell(store: MemoryStore, name: str, ref_id: str, command_id: str, label: str, ids=()) -> int:
    """Marks this NPC's memories made under an absolute command (their command field, or these ids) with label
    ("while under <player>'s spell", shown before the text, see spelled), in the memory file and in the archive, so a
    memory folded away keeps it when a talk brings it back. Returns how many were marked. Never raises."""
    ids = set(ids or ())
    try:
        with store.lock(name, ref_id):
            mem = store.load(name, ref_id)
            count, marked = 0, set()
            for entry in mem['recent']:
                mine = (command_id and entry.get('command') == command_id) or archive.entry_id(entry) in ids
                if mine:
                    marked.add(archive.entry_id(entry))
                    if entry.get('spell') != label:
                        entry['spell'] = label
                        count += 1
            if count:
                store.save(name, ref_id, mem)
            db = store.archive_for(name, ref_id)
            if db.exists():
                rows = set(db.ids_of_command(command_id)) | ids | marked
                count += db.set_spell(sorted(rows - marked), label)
                db.set_spell(sorted(marked), label)
        return count
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: could not mark {name}'s memories from under the spell ({e})")
        return 0


def _hide_shown_rewrite(store_db, memory: dict, marks: dict, memory_id: str) -> None:
    """unhide's last step: the rewrite of memory_id (or, when that was rewritten again, the newest one still shown) goes
    out of mind, so the original and its rewrite never show at once. marks: {id: hidden mark} from before the unhide."""
    replaced, seen = (marks.get(memory_id) or {}).get('replaced_by'), {memory_id}
    while isinstance(replaced, str) and replaced not in seen:
        seen.add(replaced)
        if not marks.get(replaced):
            mark = {'day': -1, 'by': (marks.get(memory_id) or {}).get('by', ''), 'note': 'the original memory is back'}
            store_db.set_hidden([replaced], mark)
            for entry in memory['recent']:
                if archive.entry_id(entry) == replaced:
                    entry['hidden'] = dict(mark)
            return
        replaced = (marks.get(replaced) or {}).get('replaced_by')


def unhide(store: MemoryStore, name: str, ref_id: str, memory_id: str) -> bool:
    """Brings one hidden memory back (by the id hide_matching or list_hidden gave), with the promises hidden with it.
    False when nothing was hidden. A memory that was rewritten in its place (add_rewrite: replaced_by on its mark) is
    hidden again, so the two never show at once."""
    with store.lock(name, ref_id):
        try:
            store_db = store.archive_for(name, ref_id)
            memory = store.load(name, ref_id)
            marks = {r['id']: r.get('hidden') for r in (store_db.rows(hidden=True) if store_db.exists() else [])}
            marks.update({archive.entry_id(e): e['hidden'] for e in memory['recent'] if e.get('hidden')})
            changed = store_db.set_hidden([memory_id], None) > 0
            for entry in memory['recent']:
                if entry.get('hidden') and archive.entry_id(entry) == memory_id:
                    entry.pop('hidden')
                    changed = True
            if changed:
                for fact in memory['facts']:
                    if fact.get('hidden_with') == memory_id:
                        fact.pop('hidden_with')
                _hide_shown_rewrite(store_db, memory, marks, memory_id)
                store.save(name, ref_id, memory)
            return changed
        except (sqlite3.Error, OSError) as e:
            logger.warning(f"Living World: could not unhide {name}'s memory ({e})")
            return False


REWRITE_KEYS = ('day', 'hour', 'importance', 'emotion', 'type', 'tags', 'witnesses', 'radiant', 'command', 'source', 'told_by',
                'talk', 'seq')


def add_rewrite(store: MemoryStore, name: str, ref_id: str, memory_id: str, text: str) -> str:
    """Puts text in place of the hidden memory memory_id: a new memory with its day, hour, importance and the rest,
    right after it in recent when it is still there, else in the archive. The original's mark gets replaced_by, so
    unhide() brings it back and hides the new one. Returns the new memory's id, '' when nothing was added. Never raises."""
    text = ' '.join(str(text or '').split())[:MAX_ENTRY_CHARS]
    if not text:
        return ''
    with store.lock(name, ref_id):
        return _add_rewrite(store, name, ref_id, memory_id, text)


def _add_rewrite(store: MemoryStore, name: str, ref_id: str, memory_id: str, text: str) -> str:
    """add_rewrite with the memory file's lock held."""
    try:
        store_db = store.archive_for(name, ref_id)
        memory = store.load(name, ref_id)
        spot = next((i for i, e in enumerate(memory['recent']) if archive.entry_id(e) == memory_id), None)
        if spot is not None:
            entry = memory['recent'][spot]
        else:
            entry = next((r for r in (store_db.rows(hidden=True) if store_db.exists() else []) if r['id'] == memory_id), None)
        if not entry or not entry.get('hidden'):
            return ''
        added = {k: entry.get(k) for k in REWRITE_KEYS if entry.get(k) is not None}
        added['text'] = text
        new_id = archive.entry_id(added)
        if new_id == memory_id:
            return ''
        mark = dict(entry['hidden'], replaced_by=new_id)
        store_db.set_hidden([memory_id], mark)
        if spot is not None:
            entry['hidden'] = mark
            memory['recent'].insert(spot + 1, added)
            store.save(name, ref_id, memory)
        else:
            store_db.add([(added, text)], embed.current())
        return new_id
    except (sqlite3.Error, OSError) as e:
        logger.warning(f"Living World: could not add {name}'s rewritten memory ({e})")
        return ''


def list_hidden(store: MemoryStore, name: str, ref_id: str) -> list[dict]:
    """[{id, day, hour, text, hidden: {day, by, note}}], oldest first."""
    try:
        store_db = store.archive_for(name, ref_id)
        rows = store_db.rows(hidden=True) if store_db.exists() else []
    except (sqlite3.Error, OSError) as e:
        lw_state.log_failed(f"{name}'s hidden memories could not be read", e)
        return []
    return [{'id': r['id'], 'day': r.get('day', -1), 'hour': r.get('hour', -1), 'text': r.get('text', ''), 'hidden': r.get('hidden')}
            for r in rows]
