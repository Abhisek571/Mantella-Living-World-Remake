"""Long normal-menu dialogue made into a memory of its own, on a background worker, while the talk it came with goes on."""
import json
import logging
import os
import threading
import time
from dataclasses import dataclass

from . import archive, timeline
from .memory_chatter import COMPACTED, _dialogue_source, _flat_dialogue, filter_chatter
from .memory_mood import _set_feeling, record_mood
from .memory_older import _fold_and_save, compress_after
from .memory_promises import _link_promises, open_promises
from .memory_prompts import SUMMARY_PROMPT
from .memory_reply import _ask_summary, parse_meta, parse_moods, parse_summary
from .memory_store import MemoryStore, entry_text, file_name
from .memory_timeline import _peek, _settle_timeline
from .memory_words import day_hour

logger = logging.getLogger('Mantella')

COMPACT_CHARS = 600  # normal-menu dialogue this long is summarized, not kept word for word
MAX_DIALOGUE_CHARS = 12000  # the newest part of that dialogue that goes to the summary model
COMPACT_WAIT_SECONDS = 60  # the longest wait_compactions waits by default
TALK_END_WAIT_SECONDS = 5  # the talk's end waits this long at most, once; then it takes the lines still running itself
IDLE_SECONDS = 30  # a worker with nothing to do for this long stops
MAX_SAVED_NOTES = 200  # saved dialogues remembered, so the talk's end leaves them out


class _Worker:
    """The background thread that summarizes normal-menu dialogue, one at a time and never on the request that starts the
    talk, and the notes on who saves which dialogue: this worker or the talk's end. A key is (memory folder, dialogue
    id); the fields change only with the condition's lock held."""

    def __init__(self):
        self._changed = threading.Condition()
        self._jobs: list = []  # (dialogue id, fn) waiting
        self._running: dict[str, int] = {}  # dialogue id -> jobs waiting or running
        self._claimed: set = set()  # keys whose summary came back: the worker saves them, never the talk's end
        self._taken: set = set()  # ids the talk's end put into its own summary: the worker drops them
        self._saved: list = []  # keys of the dialogue the worker saved, newest last
        self._thread = None

    def busy(self) -> bool:
        """A job is waiting or running (a glance, without the lock)."""
        return bool(self._running)

    def add(self, source: str, fn) -> None:
        """Runs fn() after the jobs before it; starts the thread when there is none."""
        with self._changed:
            self._running[source] = self._running.get(source, 0) + 1
            self._jobs.append((source, fn))
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._loop, name='Living World dialogue memory', daemon=True)
                self._thread.start()
            self._changed.notify_all()

    def _loop(self) -> None:
        while True:
            with self._changed:
                while not self._jobs:
                    if not self._changed.wait(IDLE_SECONDS) and not self._jobs:
                        self._thread = None  # idle: the next job starts a new thread
                        return
                source, fn = self._jobs.pop(0)
            try:
                fn()
            except Exception as e:  # the thread's outer edge: one failed job must not stop the ones after it
                logger.warning(f"Living World: earlier dialogue could not be remembered ({e}); the talk's end saves it")
            finally:
                self._finished(source)

    def _finished(self, source: str) -> None:
        with self._changed:
            left = self._running.get(source, 1) - 1
            if left > 0:
                self._running[source] = left
            else:
                self._running.pop(source, None)
                self._taken.discard(source)
            self._changed.notify_all()

    def wait(self, timeout: float) -> bool:
        """Waits until no job is waiting or running, at most timeout seconds; True when none is left."""
        deadline = time.monotonic() + timeout
        with self._changed:
            while self._running:
                left = deadline - time.monotonic()
                if left <= 0:
                    return False
                self._changed.wait(left)
        return True

    def claim(self, key: tuple[str, str]) -> bool:
        """The summary of this dialogue came back: True when the worker may save it, False when the talk's end stopped
        waiting and put these lines in its own summary."""
        with self._changed:
            if key[1] in self._taken:
                self._taken.discard(key[1])
                return False
            self._claimed.add(key)
            return True

    def release(self, key: tuple[str, str]) -> None:
        """The worker is done with a dialogue it claimed, saved or not."""
        with self._changed:
            self._claimed.discard(key)

    def note_saved(self, key: tuple[str, str]) -> None:
        """This dialogue is in its NPC's memory now."""
        with self._changed:
            self._saved.append(key)
            del self._saved[:-MAX_SAVED_NOTES]

    def sources(self, folder: str, take) -> set[str]:
        """The dialogue ids of this folder the worker saved or is saving; see compacted_sources for take."""
        with self._changed:
            claimed = {source for root, source in self._claimed if root == folder}
            self._taken.update(s for s in take if s in self._running and s not in claimed)
            return {source for root, source in self._saved if root == folder} | claimed


_worker = _Worker()


def _folder(store: MemoryStore) -> str:
    """The memory folder as the worker's keys name it: the same for every store on it."""
    return os.path.normcase(os.path.abspath(store.root))


def _compact_later(source: str, fn) -> None:
    """Runs fn() on the background worker; source: the id of the dialogue it is about, or another text of its own."""
    _worker.add(source, fn)


def compactions_running() -> bool:
    """A dialogue summary is waiting or running."""
    return _worker.busy()


def wait_compactions(timeout: float = COMPACT_WAIT_SECONDS) -> bool:
    """Waits until no dialogue summary is waiting or running (at most timeout seconds); True when none is left."""
    return _worker.wait(timeout)


def compacted_sources(store: MemoryStore, take=()) -> set[str]:
    """The normal-menu dialogue the background worker saved (or is saving) as its own memory, by its id: the talk's
    end leaves those out of the talk summary, so nothing is said twice. take: ids the talk's end will summarize itself;
    of those, one still running whose summary has not come back is marked so the worker drops it. (summarize waits for
    the worker once, briefly, before this. Dialogue that was in a memory already when the talk started was replaced by
    its short version then, and is never read again.)"""
    return _worker.sources(_folder(store), take)


@dataclass
class _Dialogue:
    """One NPC's normal-menu dialogue to be made into a memory."""
    source: str  # its id (_dialogue_source)
    said: str  # its words, without the chatter
    npc: object
    player: str
    day: int
    hour: int
    ctx: dict  # the hook's ctx: summaries, language
    store: MemoryStore
    branch: timeline.Branch | None


def compact_dialogue(events: list, ctx: dict, store: MemoryStore) -> list:
    """The 'dialogue_events' hook, as a talk starts: Mantella hands over each NPC's normal-menu dialogue as one event. A
    long one already in that NPC's memory (a loaded save hands the same lines over again) is replaced by its short
    version. A new one goes to the model as it is: the request never waits on a summary call. It is summarized on a
    background worker and saved into the NPC's memory with how they feel, and the talk's end leaves it out of the talk
    summary once it is saved (compacted_sources); if that fails, the talk's end still saves it (vanilla_dialogue).
    Only the talk's first message (ctx is_first, from Direct AI Connect) carries that dialogue; a later event shaped
    like dialogue (a typed custom event) is left as it is and never becomes a memory."""
    player = ctx.get('player')
    if not player or not ctx.get('is_first'):
        return events
    result = []
    day, hour = day_hour(ctx.get('game_days'))
    branch = timeline.current(store, ctx.get('game_days'))
    for event in events:
        result.append(event)
        text = _flat_dialogue(event)
        # the longest name that speaks in it: "Captain Guard:" also holds " Guard:"
        npc = max((c for c in ctx.get('characters') or [] if f' {file_name(c.name)}:' in text),
                  key=lambda c: len(file_name(c.name)), default=None)
        if not npc or f'{player}:' not in text or len(text) < COMPACT_CHARS or str(event).startswith(COMPACTED):
            continue
        # chatter never becomes a memory; the event itself still goes to the model as it was
        said = _flat_dialogue(filter_chatter([str(event)], player, store, day)[0]) if ctx.get('chatter_filter', True) else text
        if len(said) < COMPACT_CHARS:
            continue
        dialogue = _Dialogue(_dialogue_source(text), said, npc, player, day, hour, dict(ctx), store, branch)
        try:
            with store.lock(npc.name, npc.ref_id):
                known = _already_remembered(dialogue)
        except OSError as e:
            logger.warning(f"Living World: {npc.name}'s memory is locked ({e}); the earlier dialogue is kept word for word")
            continue
        if known is not None:
            result[-1] = known
        else:
            _compact_later(dialogue.source, lambda d=dialogue: _remember_dialogue(d))
    return result


def _already_remembered(dialogue: _Dialogue) -> str | None:
    """The event to send in place of dialogue that is in the NPC's memory already; None when it is not. Raises OSError
    when the memory is locked."""
    npc, player, store = dialogue.npc, dialogue.player, dialogue.store
    memory = store.load(npc.name, npc.ref_id)
    known = next((e for e in memory['recent'] if e.get('dialogue') == dialogue.source and isinstance(e.get('text'), str)), None)
    if known is None:
        return None
    if not known.get('hidden'):
        return _compacted_event(npc.name, player, known['text'], memory['feeling'])
    # a hidden memory (forgotten, taken back) is never sent again: its rewrite if it has one, else only that they talked
    rewrite = known['hidden'].get('replaced_by')
    shown = next((e for e in memory['recent'] if rewrite and archive.entry_id(e) == rewrite and not e.get('hidden')), None)
    if shown is not None:
        return _compacted_event(npc.name, player, entry_text(shown, store), memory['feeling'])
    return f"{COMPACTED} {npc.name} talked with {player} earlier."


def _remember_dialogue(dialogue: _Dialogue) -> None:
    """The worker's job: the summary call is made with no lock held (it can take a minute in an outage), then the
    memory is read again under the lock and the dialogue saved unless it got there meanwhile; a long 'earlier' is
    shortened after the lock is let go (compress_after)."""
    npc, store, summaries = dialogue.npc, dialogue.store, dialogue.ctx['summaries']
    memory = _peek(store, npc.name, npc.ref_id)
    if any(e.get('dialogue') == dialogue.source for e in memory['recent']):
        return
    reply = _ask_summary(summaries, dialogue.said[-MAX_DIALOGUE_CHARS:], _summary_prompt(dialogue, memory),
                         f"the earlier dialogue of {npc.name}")
    if not reply or not parse_summary(reply, [npc.name])[0]:
        return  # the talk's end saves these lines with the talk
    key = (_folder(store), dialogue.source)
    if not _worker.claim(key):
        return
    later = []
    try:
        with store.lock(npc.name, npc.ref_id):
            _save_dialogue(dialogue, reply, later)
            written = _peek(store, npc.name, npc.ref_id)['long_term'].get('earlier', '') if later else ''
    finally:
        _worker.release(key)
    compress_after(store, npc.name, npc.ref_id, summaries, later, written)


def _save_dialogue(dialogue: _Dialogue, reply: str, compress_later: list) -> None:
    """Saves the summary of one dialogue as a memory, with the memory file's lock held (compress_later: _fold_and_save)."""
    npc, store, branch, day, hour = dialogue.npc, dialogue.store, dialogue.branch, dialogue.day, dialogue.hour
    try:
        memory = store.load(npc.name, npc.ref_id)
    except OSError as e:
        logger.warning(f"Living World: {npc.name}'s memory is locked ({e}); the earlier dialogue is kept word for word")
        return
    if any(e.get('dialogue') == dialogue.source and isinstance(e.get('text'), str) for e in memory['recent']):
        return
    text, feelings = parse_summary(reply, [npc.name])
    stamp = branch.stamp() if branch is not None else {}
    entry = {'day': day, 'hour': hour, 'text': text, 'witnesses': [npc.name], 'dialogue': dialogue.source, **parse_meta(reply), **stamp}
    memory['recent'].append(entry)
    _link_promises(entry, memory, reply, day, stamp, branch)
    feeling = feelings.get(npc.name, '')
    if feeling:
        _set_feeling(memory, feeling, day, stamp)
    record_mood(memory, parse_moods(reply, [npc.name]).get(npc.name, ''), feeling, day, hour, entry.get('importance'), stamp)
    if stamp:
        _settle_timeline(store, npc.name, npc.ref_id, memory, branch)
    _fold_and_save(store, npc.name, npc.ref_id, memory, dialogue.ctx['summaries'], branch, compress_later)
    _worker.note_saved((_folder(store), dialogue.source))


def _summary_prompt(dialogue: _Dialogue, memory: dict) -> str:
    """The talk summary's prompt for this one NPC and dialogue."""
    npc = dialogue.npc
    return SUMMARY_PROMPT.format(names=npc.name, game='Skyrim', player=dialogue.player, language=dialogue.ctx.get('language', 'English'),
                                 promises=json.dumps(open_promises(memory, dialogue.branch), ensure_ascii=False),
                                 bios=f"{npc.name}: {getattr(npc, 'bio', '')}")


def _compacted_event(name: str, player: str, memory_line: str, feeling: str) -> str:
    """What the model reads in place of the dialogue."""
    return f"{COMPACTED} {name} recalls this about {player}. {memory_line}" + (f" {name} now feels: {feeling}" if feeling else '')
