"""The 'earlier' text: the oldest memories of a full list folded into one text, shortened by the summary model, and made again
from the archive when one of them is forgotten."""
import logging
import sqlite3

from . import archive, lw_state, timeline
from .memory_flags import KEEP_FLAGS, cap_flagged
from .memory_prompts import COMPRESS_PROMPT
from .memory_store import EARLIER_CHARS, MemoryStore
from .memory_words import _line

logger = logging.getLogger('Mantella')

MAX_RECENT = 30
FOLD_COUNT = 10
REDO_CHARS = 4 * EARLIER_CHARS  # most text sent to be shortened when 'earlier' is made again after a forget


def fold_old(memory: dict, store: MemoryStore | None = None, compress=None, branch=None) -> dict:
    """Keeps at most MAX_RECENT visible entries: the oldest FOLD_COUNT move into the 'earlier' section (each stays whole
    in the archive). A hidden entry among them just leaves the list: it is never written into 'earlier', and stays hidden
    in the archive. When 'earlier' outgrows its limit, compress(text) -> shorter text rewrites it; without it, or if it
    fails, the oldest characters are cut. With branch, a memory of another timeline (timeline.py) is neither counted
    nor folded: it stays in recent as it is."""
    shown = lambda e: not e.get('hidden') and timeline.usable(branch, e)
    stays = lambda e: shown(e) and any(f in KEEP_FLAGS for f in e.get('flags') or [])
    kept = lambda e: shown(e) and not stays(e)
    cap_flagged(memory, branch)  # flagged memories stay in the list (bounded); they never fold into 'earlier'
    while len([e for e in memory['recent'] if shown(e)]) > MAX_RECENT and any(kept(e) for e in memory['recent']):
        count, cut = 0, 0
        for cut, entry in enumerate(memory['recent'], 1):
            count += kept(entry)
            if count == FOLD_COUNT:
                break
        old, rest = memory['recent'][:cut], memory['recent'][cut:]
        aside = [e for e in old if (not e.get('hidden') and not timeline.usable(branch, e)) or stays(e)]
        old = [e for e in old if not any(e is a for a in aside)]
        memory['recent'] = aside + rest
        moved = '\n'.join(_line(e, store) for e in old if not e.get('hidden'))
        _note_name_known(memory, [e for e in old if not e.get('hidden')], branch)
        earlier = (memory['long_term'].get('earlier', '') + '\n' + moved).strip()
        if compress is not None and len(earlier) > EARLIER_CHARS:
            earlier = _shortened(compress, earlier) or earlier
        memory['long_term']['earlier'] = earlier[-EARLIER_CHARS:]
    return memory


def _note_name_known(memory: dict, folded: list[dict], branch=None) -> None:
    """Keeps, next to 'earlier', the day and talk of the first folded memory that gives the player's name away, for each
    save line: the text itself cannot say which line it is from (npc_block.nameless, _peek). An 'earlier' from before
    this was kept has no list, and goes on counting as knowing the name."""
    from . import npc_block  # not at the top: npc_block reads memories too
    known = memory.get('name_known') if memory['long_term'].get('earlier') else []
    if not isinstance(known, list):
        return
    player = lw_state.load_player_name()
    teller = next((e for e in folded if not player or npc_block.tells_name(e, player)), None)
    if teller is not None and not any(timeline.usable(branch, item) for item in known):
        known = known + [{key: teller[key] for key in ('day', 'hour', 'talk', 'seq') if key in teller}]
    memory['name_known'] = known


def _compressor(summaries, name: str):
    """compress(text) -> the older memories of one NPC rewritten shorter by the summary model."""
    prompt = COMPRESS_PROMPT.format(name=name, game='Skyrim', chars=EARLIER_CHARS - 400)
    return lambda text: summaries.summarize_conversation(text, prompt)


def _shortened(compress, text: str) -> str:
    """compress(text), '' when it failed or gave nothing back."""
    try:
        return (compress(text) or '').strip()
    except Exception as e:  # whatever the summary model's client raises
        logger.warning(f"Living World: could not compress old memories ({e}); the oldest are cut instead")
        return ''


def earlier_from_archive(store: MemoryStore, name: str, ref_id: str, memory: dict, branch=None) -> str:
    """The 'earlier' text made again from the archive: every memory that has folded out of recent and is still in mind
    (not hidden, of the loaded save's timeline; diary entries never were in it), oldest first, one line each."""
    store_db = store.archive_for(name, ref_id)
    if not store_db.exists():
        return ''
    recent = {archive.entry_id(e) for e in memory.get('recent', [])}
    rows = [r for r in store_db.rows() if r.get('id') not in recent and r.get('type') != 'diary' and timeline.usable(branch, r)]
    return '\n'.join(line for line in (_line(r) for r in rows) if line)


def _forget_in_earlier(store: MemoryStore, name: str, ref_id: str, memory: dict, picked: list[dict], branch=None) -> None:
    """A hidden memory must leave 'earlier' too. Its own line is taken out while it is there word for word; when it is
    not (the text was compressed by the summary model, or the line was written differently), 'earlier' is made again
    from the archive without it (earlier_from_archive). Too long for the limit: the newest part is kept now and the
    whole is shortened by the summary model after the next talk (earlier_redo), never with the forgotten memory."""
    earlier = memory['long_term'].get('earlier', '')
    if not earlier:
        return
    recent = {archive.entry_id(e) for e in memory['recent']}
    whole = True  # every folded one was found word for word
    for row in picked:
        line = _line(row)
        if line and line in earlier:
            earlier = '\n'.join(part for part in earlier.split('\n') if part != line)
        elif row.get('id') not in recent:
            whole = False
    memory['long_term']['earlier'] = earlier
    if whole or not earlier:
        return
    rebuilt = earlier_from_archive(store, name, ref_id, memory, branch)
    if len(rebuilt) > EARLIER_CHARS:
        memory['earlier_redo'] = True
    memory['long_term']['earlier'] = rebuilt[-EARLIER_CHARS:]
    logger.log(23, f"Living World: {name}'s older memories were written again without what was forgotten")


def _fold_and_save(store: MemoryStore, name: str, ref_id: str, memory: dict, summaries, branch=None,
                   compress_later: list | None = None) -> None:
    """Saves after a new memory; whatever folds out of recent is put in the archive first, so it is kept whole even if
    an earlier save could not reach the archive. 'earlier' rebuilt after a forget (earlier_redo) is shortened here by
    the summary model, from the archive, once. A file that cannot be written (locked) raises, with nothing of this
    memory left behind: the talk is saved again later. With compress_later (a list) no model call is made here: 'earlier' is
    cut to its limit for now and the text to shorten is put in the list, for compress_after once the lock is let go."""
    added = set()  # archive rows this save put there; none known when the archive could not be read
    if len([e for e in memory['recent'] if not e.get('hidden')]) > MAX_RECENT:
        before = _archived_ids(store, name, ref_id)
        store.sync_archive(name, ref_id, memory)
        after = _archived_ids(store, name, ref_id)
        if before is not None and after is not None:
            added = after - before
    compress = _compressor(summaries, name)
    if compress_later is not None:
        compress = lambda text: compress_later.append(text) or ''
    if memory.pop('earlier_redo', False):
        try:
            full = earlier_from_archive(store, name, ref_id, memory, branch)
            if len(full) > REDO_CHARS:  # a big archive: only the newest part goes to the summary model, cut at a line
                full = full[-REDO_CHARS:].split('\n', 1)[-1]
            shorter = (compress(full) or '').strip() if len(full) > EARLIER_CHARS else full
            if shorter:
                memory['long_term']['earlier'] = shorter[-EARLIER_CHARS:]
        except Exception as e:  # the archive, or whatever the summary model's client raises
            logger.warning(f"Living World: could not shorten {name}'s older memories ({e}); the newest part is kept")
    try:
        store.save(name, ref_id, fold_old(memory, store, compress, branch))
    except Exception:
        if added:  # else the archive would recall a memory the file never got
            store.archive_for(name, ref_id).delete(sorted(added))
        raise


def _archived_ids(store: MemoryStore, name: str, ref_id: str) -> set[str] | None:
    """The ids in this NPC's archive; None when it cannot be read (locked), which is not the same as empty."""
    try:
        store_db = store.archive_for(name, ref_id)
        return set(store_db.ids()) if store_db.exists() else set()
    except (sqlite3.Error, OSError) as e:
        lw_state.log_failed(f"{name}'s memory archive could not be read before older memories were folded", e)
        return None


def compress_after(store: MemoryStore, name: str, ref_id: str, summaries, later: list, written: str) -> None:
    """The model call _fold_and_save left (compress_later), made with no lock held. The shorter 'earlier' is saved only
    while the file still holds the cut text that save wrote (written); a save in between keeps its own, and the next fold
    shortens it. Never raises."""
    if not later:
        return
    shorter = _shortened(_compressor(summaries, name), later[-1])
    if not shorter:
        return
    try:
        with store.lock(name, ref_id):
            memory = store.load(name, ref_id)
            if memory['long_term'].get('earlier', '') != written:
                return
            memory['long_term']['earlier'] = shorter[-EARLIER_CHARS:]
            store.save(name, ref_id, memory)
    except OSError as e:
        logger.warning(f"Living World: {name}'s shortened older memories could not be saved ({e}); the cut text stays")
