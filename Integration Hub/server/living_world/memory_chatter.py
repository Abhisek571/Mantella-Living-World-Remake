"""Normal-menu dialogue as Mantella hands it over, without the chatter: stock barks, greetings and lines heard day after day."""
import hashlib
import json
import logging
import os
import re

from . import lw_state
from .memory_store import MemoryStore, _int
from .memory_words import _norm

logger = logging.getLogger('Mantella')

COMPACTED = 'Remembered from ordinary talk:'  # starts an event that replaced normal-menu dialogue
CHATTER_REPEAT_DAYS = 3  # a normal-menu line heard on this many game days is chatter, not a memory
MAX_CHATTER_LINES = 3000  # lines counted per save character; the longest unheard go first


def vanilla_dialogue(thread, player: str, store: MemoryStore | None = None, day: int = -1, chatter: bool = True,
                     skip=()) -> list[str]:
    """Lines said in the normal dialogue menu that Mantella handed over for this talk. It sends them only once, as
    in-game events on its automatic greeting, a system-generated message that get_talk_only() leaves out. With a store
    and chatter on, stock barks and lines heard over and over are left out (filter_chatter). skip: ids of dialogue
    events already saved as their own memory (compacted_sources); None: the ids of every such event, nothing else."""
    try:
        messages = thread.get_talk_only(include_system_generated_messages=True)
    except TypeError:
        return []
    events = []
    for message in messages:
        if getattr(message, 'is_system_generated_message', False):
            # vanilla exchanges read "Player: line;\n NPC: reply"; other events (location, equipment) have no "Player:"
            events += [str(e) for e in getattr(message, '_UserMessage__ingame_events', None) or []
                       if f'{player}:' in str(e) and not str(e).startswith(COMPACTED)
                       and not (skip and _dialogue_source(_flat_dialogue(e)) in skip)]
    if skip is None:
        return [_dialogue_source(_flat_dialogue(e)) for e in events]
    if store is not None and chatter and events:
        events = filter_chatter(events, player, store, day)
    return [_flat_dialogue(e) for e in events if e]


# Stock lines every guard and townsperson says; never a memory of this player. Matched inside the NPC's reply.
BARKS = re.compile(
    r"used to be an adventurer like you|arrow in the knee|stole your sweetroll|cloud district very often|no lollygaggin|"
    r"watch the skies,? traveler|disrespect the law,? and you disrespect me|sworn to carry your burdens|"
    r"my cousin'?s out fighting dragons|fus\W+ro\W+dah|i'?ve got my eyes on you|everything'?s on fire|"
    r"by ysmir,? you|what'?s that,? a skeever|keep your nose clean|i mostly deal with petty thievery|"
    r"psst\W+hey,? i know who you are|only burden i bear is", re.I)
# A whole reply that is only a greeting or a brush-off.
GREETINGS = re.compile(
    r"(hail|greetings|hello|what is it|what do you want|what do you need|need something|hmm+|hmph|"
    r"can i help you|move along|citizen|traveler|outlander|stranger|well met|good day|leave me be)"
    r"[\s,.!?\-]*(\w+[.!?]*)?", re.I)


def _exchanges(text: str, player: str) -> list[str]:
    """One NPC's normal-menu dialogue cut into exchanges, each starting at "Player:" ("Player: line;\\n NPC: reply")."""
    parts = re.split(r'(?<!\S)(?=' + re.escape(player) + ':)', text)
    return [p for p in parts if p]


def _reply(exchange: str) -> str:
    """The NPC's words in one exchange, without their name."""
    _, separator, reply = exchange.partition(';\n')
    reply = reply if separator else ''
    return reply.split(':', 1)[1].strip() if ':' in reply else reply.strip()


def chatter_path(store: MemoryStore) -> str:
    """The save's count of everyday lines: {the NPC's words: {n: days heard, day: the last one}}."""
    return os.path.join(store.root, 'chatter.json')


def _load_chatter(store: MemoryStore) -> dict:
    """The save's count of everyday lines; {} when there is none yet or it cannot be read."""
    try:
        with open(chatter_path(store), encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:  # nothing counted yet in this save
        return {}
    except (OSError, ValueError, RecursionError) as e:
        lw_state.log_failed("the list of everyday lines could not be read; the count starts again", e)
        return {}
    return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def _save_chatter(store: MemoryStore, table: dict) -> None:
    """Saves the count; of too many lines the ones not heard for longest go."""
    if len(table) > MAX_CHATTER_LINES:
        table = dict(sorted(table.items(), key=lambda kv: -_int(kv[1].get('day'), -1))[:MAX_CHATTER_LINES])
    os.makedirs(store.root, exist_ok=True)
    lw_state.save_json(chatter_path(store), table, indent=None)


def filter_chatter(events: list[str], player: str, store: MemoryStore, day: int, count: bool = True) -> list[str]:
    """Normal-menu dialogue with the chatter left out: a stock bark, or a reply this save has heard on
    CHATTER_REPEAT_DAYS game days (any NPC), goes with the player's line that asked for it; so does the same exchange a
    second time in one talk. The count table (chatter.json in the save's living_world folder) counts each reply once per
    game day, so the start and the end of the same talk never count it twice. An event left with nothing is ''."""
    table = _load_chatter(store)
    changed, out = False, []
    for event in events:
        kept, seen = [], set()
        for exchange in _exchanges(str(event), player):
            reply = _reply(exchange)
            key = _norm(reply)[:200]
            if not key:
                kept.append(exchange)  # not an exchange (text before the first "Player:")
                continue
            heard = table.get(key) or {'n': 0, 'day': -1}
            if count and day >= 0 and _int(heard.get('day')) != day:
                heard = {'n': _int(heard.get('n'), 0) + 1, 'day': day}
                table[key] = heard
                changed = True
            stock = bool(BARKS.search(reply)) or bool(GREETINGS.fullmatch(reply.strip()))
            if stock or key in seen or _int(heard.get('n'), 0) >= CHATTER_REPEAT_DAYS:
                continue
            seen.add(key)
            kept.append(exchange)
        text = ''.join(kept).strip()
        out.append(text if any(_reply(k) for k in kept) else '')
    if changed:
        try:
            _save_chatter(store, table)
        except OSError as e:
            logger.warning(f"Living World: could not save the chatter count ({e})")
    return out


def _flat_dialogue(event) -> str:
    """A normal-menu dialogue event on one line."""
    return ' '.join(str(event).replace(';\n', ' ').split())


def _dialogue_source(text: str) -> str:
    """The id of one NPC's normal-menu dialogue event (its flattened text), kept as 'dialogue' on its memory."""
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]
