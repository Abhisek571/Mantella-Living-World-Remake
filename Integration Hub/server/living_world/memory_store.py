"""The files of the NPCs' memories: the shape of one memory, its file and archive, and the lock every change holds.

Memory = {recent: [Entry], long_term: {section: text}, feeling: str, facts: [promise], ...} (empty, clean); Entry = {day,
hour, text, witnesses} or a reference {day, hour, shared: id, witnesses} to a group talk stored once in shared/<id>.json.

Files: <conversations folder>/<world id>/living_world/<name> - <ref id>.json (+ .archive.sqlite, shared/, legacy_backup/,
upgrade_backup/)."""
import glob
import hashlib
import json
import logging
import os
import re
import shutil
import threading
import time
from pathlib import Path

from . import archive, embed, keeps, lw_state

logger = logging.getLogger('Mantella')

EARLIER_CHARS = 2400
MAX_ENTRY_CHARS = 1200  # one memory entry; a model reply that isn't clean JSON is cut to this
MAX_FACT_CHARS = 200
MAX_FEELING_CHARS = 300  # how one NPC feels: a few words, never a whole reply
MAX_MOODS = 6  # moods kept per NPC (newest last), so loading an earlier save finds the mood it had then
MAX_MOOD_CHARS = 80
MAX_KEYS = 500  # keys of memories added from outside a talk (add_memory), so the same news never comes twice
CHANNELS = ('talk', 'deeds', 'care', 'gifts', 'physical')
_npc_locks: dict = {}  # one per memory file: every load-modify-save of it holds this (see MemoryStore.lock)
_npc_locks_guard = threading.Lock()


def empty() -> dict:
    """The memory of an NPC who remembers nothing yet."""
    return {'recent': [], 'long_term': {}, 'feeling': '', 'asked': {}, 'facts': [], 'talks': 0, 'profile': {}}


def _int(value, default=-1) -> int:
    """value as a whole number, default when it is none (files may be edited by hand)."""
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):  # OverflowError: a hand-edited Infinity
        return default


def clean(data) -> dict:
    """A memory dict with the expected shapes, whatever the file held (hand edits, old versions)."""
    memory = empty()
    if not isinstance(data, dict):
        return memory
    memory['recent'] = _clean_recent(data.get('recent'))
    if isinstance(data.get('long_term'), dict):
        memory['long_term'] = {str(k): v for k, v in data['long_term'].items() if isinstance(v, str)}
    if isinstance(data.get('feeling'), str):
        memory['feeling'] = data['feeling']
    if isinstance(data.get('asked'), dict):
        memory['asked'] = data['asked']
    if isinstance(data.get('asked_day'), dict):
        memory['asked_day'] = data['asked_day']
    if isinstance(data.get('asked_talk'), dict):  # the talk each topic last came up in (asked_before)
        memory['asked_talk'] = {str(k): v for k, v in data['asked_talk'].items() if isinstance(v, dict)}
    for key in ('feeling_day', 'diary_day'):
        if key in data:
            memory[key] = _int(data.get(key))
    if isinstance(data.get('battles'), list):  # fights already remembered (battle.remember)
        memory['battles'] = [str(b) for b in data['battles'] if isinstance(b, (str, int))][-200:]
    memory['facts'] = _clean_facts(data.get('facts'))
    memory['talks'] = max(0, _int(data.get('talks'), 0))
    memory['profile'] = clean_profile(data.get('profile'))
    moods = _clean_moods(data.get('moods'))
    if moods:
        memory['moods'] = moods
    for key in ('feeling_talk', 'diary_talk'):
        if isinstance(data.get(key), str):
            memory[key] = data[key]
    for key in ('feeling_seq', 'diary_seq'):
        if isinstance(data.get(key), int) and not isinstance(data.get(key), bool):
            memory[key] = data[key]
    if isinstance(data.get('name_known'), list):  # where 'earlier' tells the player's name from (_note_name_known)
        memory['name_known'] = [item for item in data['name_known'] if isinstance(item, dict)]
    if isinstance(data.get('keys'), list):  # memories added from outside a talk (add_memory)
        memory['keys'] = [str(k) for k in data['keys'] if isinstance(k, (str, int))][-MAX_KEYS:]
    kept = keeps.clean(data.get('keeps'))  # small things said between them (keeps.py)
    if kept:
        memory['keeps'] = kept
    if data.get('earlier_redo') is True:  # 'earlier' was rebuilt after a forget and is shortened again after the talk
        memory['earlier_redo'] = True
    return memory


def _clean_recent(entries) -> list[dict]:
    """The usable entries of a memory's recent list."""
    recent = []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not isinstance(entry.get('text', entry.get('shared')), str):
            continue
        kept = dict(entry, day=_int(entry.get('day')), hour=_int(entry.get('hour')))
        if isinstance(kept.get('text'), str):
            kept['text'] = archive.unwrap_text(kept['text'])[:MAX_ENTRY_CHARS]  # older versions stored a cut-off reply with its JSON
        if 'hidden' in kept and not isinstance(kept['hidden'], dict):
            kept.pop('hidden')  # only {day, by, note} hides a memory
        recent.append(kept)
    return recent


def _clean_facts(facts) -> list[dict]:
    """The usable promises of a memory's facts."""
    return [dict(fact, text=fact['text'][:MAX_FACT_CHARS], day=_int(fact.get('day')), due_day=_int(fact.get('due_day')),
                 status=str(fact.get('status', 'open')), by=str(fact.get('by') or ''))
            for fact in (facts if isinstance(facts, list) else [])
            if isinstance(fact, dict) and isinstance(fact.get('text'), str) and fact['text'].strip()]


def _clean_moods(moods) -> list[dict]:
    """The newest MAX_MOODS usable moods."""
    cleaned = [dict(m, day=_int(m.get('day')), hour=_int(m.get('hour')), mood=str(m.get('mood') or '')[:MAX_MOOD_CHARS],
                    feeling=str(m.get('feeling') or '')[:MAX_FEELING_CHARS])
               for m in (moods if isinstance(moods, list) else []) if isinstance(m, dict)]
    return [m for m in cleaned if m['mood'] or m['feeling']][-MAX_MOODS:]


def clean_profile(data) -> dict:
    """One rating from 1 to 3 per channel, or nothing: a partial or broken profile is asked for again."""
    if not isinstance(data, dict):
        return {}
    values = {channel: _whole(data.get(channel)) for channel in CHANNELS}
    if all(v is not None and 1 <= v <= 3 for v in values.values()):
        return values
    return {}


def _whole(value) -> int | None:
    """A whole number from what a model may send: 3, 3.0 or "3"; anything else (true, "soon", 2.5) is None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip()
        return int(value) if value.isdecimal() else None  # isdigit() also takes '²', which int() refuses
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None


_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}
MAX_NAME_CHARS = 80


def safe_part(text: str, fallback: str = 'unnamed') -> str:
    """One folder or file name part that Windows accepts and that cannot leave its folder. A name that had to change
    gets a short hash of the original, so two different odd names don't end up in the same file."""
    text = str(text)
    safe = _UNSAFE.sub('_', text).replace('..', '_').strip().rstrip('. ')[:MAX_NAME_CHARS].rstrip('. ')
    if not safe or safe.upper().split('.')[0] in _RESERVED:
        safe = fallback if not safe else f'_{safe}'
    if safe != text:
        safe += '~' + hashlib.sha1(text.encode('utf-8')).hexdigest()[:6]
    return safe


def file_name(name: str) -> str:
    """Like Mantella: a trailing number is dropped ("Whiterun Guard 2" is the same person as "Whiterun Guard")."""
    return re.sub(r'\s+\d+$', '', name.strip())


class MemoryStore:
    """The memory files of one save character: <conversations folder>/<world id>/living_world."""

    def __init__(self, conversations_dir: str, world_id: str):
        world = safe_part(world_id, 'world')
        self.root = os.path.join(conversations_dir, world, 'living_world')
        self.legacy_root = os.path.join(conversations_dir, world)

    def _path(self, name: str, ref_id: str) -> Path:
        """One NPC's memory file."""
        return Path(self.root) / f"{safe_part(file_name(name))} - {safe_part(ref_id, '0')}.json"

    def lock(self, name: str, ref_id: str) -> threading.RLock:
        """The lock of one NPC's memory file (the same object for every store on that folder). Whatever loads, changes
        and saves it back holds this, so a hide on a background thread never saves over a talk saved meanwhile."""
        key = os.path.normcase(os.path.abspath(str(self._path(name, ref_id))))
        with _npc_locks_guard:
            return _npc_locks.setdefault(key, threading.RLock())

    def archive_path(self, name: str, ref_id: str) -> Path:
        """The database next to the memory file, with every memory this NPC ever had (archive.py)."""
        path = self._path(name, ref_id)
        return path.with_name(path.name[:-len('.json')] + '.archive.sqlite')

    def archive_for(self, name: str, ref_id: str) -> archive.Archive:
        """One NPC's archive; nothing is created before something is stored."""
        return archive.Archive(self.archive_path(name, ref_id))

    def load(self, name: str, ref_id: str) -> dict:
        """One NPC's memory, with the text of group memories filled in. Broken content starts empty, after a copy of the
        file was put aside. A file that cannot be opened raises OSError (logged here)."""
        path = self._path(name, ref_id)
        if not path.exists():
            return self.convert_legacy(name, ref_id)
        try:
            memory = clean(json.loads(_read_text(path)))
            for entry in memory['recent']:
                if 'shared' in entry:  # + what was added to this NPC's copy (a gift note, a merge count): save()
                    entry['text'] = self.shared_text(entry['shared']) + str(entry.pop('extra', '') or '')
            self._from_archive(name, ref_id, memory, path)
            return memory
        except OSError as e:
            # locked (sync, antivirus), not broken: starting empty here would let the next save replace it
            logger.warning(f"Living World: memory file for {name} could not be opened ({e}); left as it is")
            raise
        except (ValueError, RecursionError):
            # kept aside, so the next save can't overwrite the only copy
            aside = path.with_name(f"{path.name}.unreadable-{time.strftime('%Y%m%d-%H%M%S')}")
            try:
                shutil.copy2(path, aside)
                kept = f"copied to {aside.name}"
            except OSError as e:
                kept = f"it could not be copied to {aside.name} ({e})"
            logger.warning(f"Living World: memory file for {name} could not be read; {kept}, starting empty")
            return empty()

    def save(self, name: str, ref_id: str, memory: dict) -> None:
        """Writes one NPC's memory file in one step, then brings the archive up to date. Raises OSError when the file
        cannot be written (the old one is left as it was)."""
        path = self._path(name, ref_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        lw_state.save_json(path, dict(memory, recent=[self._stored_entry(e) for e in memory['recent']]))
        self.sync_archive(name, ref_id, memory)

    def _stored_entry(self, entry: dict) -> dict:
        """A group memory's text lives in its shared file; only what this NPC's copy added to it is kept, as 'extra'."""
        if 'shared' not in entry:
            return entry
        stored = {k: v for k, v in entry.items() if k not in ('text', 'extra')}
        base, text = self.shared_text(entry['shared']), entry.get('text')
        if isinstance(text, str) and base and text.startswith(base) and text != base:
            stored['extra'] = text[len(base):]
        return stored

    def sync_archive(self, name: str, ref_id: str, memory: dict) -> None:
        """Every recent memory is also kept in the archive, so folding it later loses nothing. A memory hidden in the
        file is hidden there too; unhiding is done by unhide() on both, never here, so a save from a copy loaded before
        a memory was hidden cannot bring it back. Never raises: the memory file is already saved."""
        try:
            store = self.archive_for(name, ref_id)
            engine = embed.current()
            recent = memory.get('recent', [])
            store.add([(e, entry_text(e, self)) for e in recent], engine)
            stored = store.ids()
            current = {archive.entry_id(e) for e in recent}
            stale = {i for e in recent if archive.entry_id(e) in stored for i in e.get('replaces') or []
                     if isinstance(i, str) and i in stored and i not in current}
            if stale:  # rows under a text since changed in place (retext)
                store.delete(sorted(stale))
                stored = store.ids()
            for entry in recent:
                if entry.get('hidden') and not stored.get(archive.entry_id(entry)):
                    store.set_hidden([archive.entry_id(entry)], entry['hidden'])
            store.backfill(engine)
        except Exception as e:  # sqlite3.Error, OSError, or odd values from a hand-edited file
            logger.warning(f"Living World: could not update {name}'s memory archive ({e}); tried again on the next save")

    def _from_archive(self, name: str, ref_id: str, memory: dict, path) -> None:
        """On load: the first time (no archive yet) the memory file is copied to upgrade_backup and every memory in it
        goes into a new archive, at the default importance. After that the archive says which memories are hidden."""
        try:
            store = self.archive_for(name, ref_id)
            if not store.exists():
                backup = path.parent / 'upgrade_backup' / path.name
                if not backup.exists():
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, backup)
                self.sync_archive(name, ref_id, memory)
                logger.info(f"Living World: {name}'s {len(memory['recent'])} memory(s) copied into their new archive")
                return
            hidden = {i: h for i, h in store.ids().items() if h}
            for entry in memory['recent']:
                mark = hidden.get(archive.entry_id(entry))
                if mark and not entry.get('hidden'):
                    try:
                        entry['hidden'] = json.loads(mark)
                    except ValueError:
                        entry['hidden'] = {'day': -1, 'by': '', 'note': ''}
        except Exception as e:  # as in sync_archive; the memory itself is read
            logger.warning(f"Living World: could not read {name}'s memory archive ({e})")

    def save_shared(self, entry: dict) -> str:
        """Stores a group memory once for all its witnesses; returns the key their entries refer to it by."""
        key = hashlib.sha1(json.dumps(entry, sort_keys=True).encode('utf-8')).hexdigest()[:16]
        folder = os.path.join(self.root, 'shared')
        os.makedirs(folder, exist_ok=True)
        lw_state.save_json(os.path.join(folder, key + '.json'), entry, indent=None)
        return key

    def shared_text(self, key: str) -> str:
        """The text of a group memory (save_shared); '' when there is none under that key."""
        if not isinstance(key, str) or not re.fullmatch(r'[0-9a-f]{16}', key):  # save_shared's own keys only
            return ''
        try:
            with open(os.path.join(self.root, 'shared', key + '.json'), encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError, RecursionError) as e:
            lw_state.log_failed("the text of a group memory could not be read", e)
            return ''
        text = data.get('text') if isinstance(data, dict) else None
        return text if isinstance(text, str) else ''

    def convert_legacy(self, name: str, ref_id: str) -> dict:
        """Mantella's own summary files become the 'earlier' section; they are copied to legacy_backup first and
        never changed."""
        base = file_name(name)
        if _UNSAFE.search(base) or '..' in base:  # Mantella's folder for such a name is not one we should read
            return empty()
        files = []
        for folder in (f"{base} - {ref_id}", base):  # Mantella's folders: "<name> - <ref id>", older ones "<name>"
            files = glob.glob(os.path.join(glob.escape(self.legacy_root), glob.escape(folder), f"{glob.escape(base)}_summary_*.txt"))
            if files:
                break
        files.sort(key=lambda f: _int(''.join(re.findall(r'_summary_(\d+)', f)[-1:]), 0))  # _2 before _10
        if not files:
            return empty()
        backup = os.path.join(self.root, 'legacy_backup')
        texts = []
        for f in files:
            # a backup that cannot be made (a long path, a locked or read-only .bak) is skipped: Mantella's file is only
            # read, never changed, and an OSError here would read as "memory locked" to every caller, at every talk
            try:
                os.makedirs(backup, exist_ok=True)
                shutil.copy2(f, os.path.join(backup, os.path.basename(f) + '.bak'))
            except OSError as e:
                logger.warning(f"Living World: no backup copy of {os.path.basename(f)} ({e}); converted without it")
            try:
                with open(f, encoding='utf-8', errors='replace') as fh:  # one saved by hand in another encoding keeps its readable part
                    texts.append(fh.read().strip())
            except OSError as e:
                logger.warning(f"Living World: {os.path.basename(f)} could not be read ({e}); left out")
        memory = empty()
        memory['long_term']['earlier'] = '\n'.join(t for t in texts if t)[-EARLIER_CHARS:]
        self.save(name, ref_id, memory)
        logger.info(f"Living World: converted {len(files)} Mantella summary file(s) for {name}")
        return memory


def _read_text(path) -> str:
    """A memory file's text. On Windows a file being replaced cannot be opened for a moment; that is waited out, so a
    save going on elsewhere never makes a good memory look unreadable (and start empty)."""
    for attempt in range(lw_state.REPLACE_TRIES):
        try:
            return path.read_text(encoding='utf-8-sig')
        except PermissionError:
            if attempt == lw_state.REPLACE_TRIES - 1:
                raise
            time.sleep(0.02)


def entry_text(entry: dict, store: MemoryStore | None = None) -> str:
    """The words of one memory; with a store also those of a group memory not filled in yet."""
    if not entry.get('text') and 'shared' in entry and store is not None:
        return store.shared_text(entry['shared'])
    return entry.get('text', '')
