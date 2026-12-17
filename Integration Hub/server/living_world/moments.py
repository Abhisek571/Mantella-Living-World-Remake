"""Things lived through together, brought up again at the right time. A moment is an ordinary memory with a flag (moment,
bond, gift, rescue); nothing is stored here except when one was last offered (keeps.note_used). At a talk's first reply an
NPC may get one line with a moment that fits the place, the day of the year or the weather: offered, not ordered, and at
most once in PAUSE_DAYS per NPC.

The game writes here.json at each talk start (MLW_TalkBox): {"string": {"weather"}, "int": {"outdoors", "dungeon", "inn",
"hour", "fight"}}."""
import json
import logging
import os
import re

from . import archive, game_names, keeps, lw_state, timeline

FLAGS = ('moment', 'bond', 'rescue', 'gift')
HERE_FILE = game_names.HERE
OFFER = 'offer'          # the id under which the day of the last offer is kept
STORY = 'story '         # ...before the id of a moment told as a story
LAST = 'offer_id'        # ...and which one it was
PAUSE_DAYS = 3
YOUNGEST_DAYS = 3        # a moment from yesterday needs no reminder
YEAR = 365               # days in a Tamrielic year
MARKED_WEATHER = ('rain', 'snow')
MOST_TOLD = 4            # things about themselves named as already told
SEEN_DAYS = 3            # "what did you make of that?": an adventure this recent
MAX_CHARS = 170
QUESTS_DIR = 'data/living_world/moment_quests'
QUEST_DONE = 2  # world.json quest_state
logger = logging.getLogger('Mantella')
_ENDED = re.compile(r"\b(?:is no longer|no longer|divorc\w+|broke (?:up|off)|ended|left (?:me|them))\b", re.I)
_ASKED_SIDE = re.compile(r"\bwhat (?:did|do) you (?:make|think) of (?:that|it|what happened|all (?:that|this)|the fight|our fight|today)\b"
                         r"|\bhow (?:was|did) (?:that|it) (?:for you|seem to you|look to you|feel)\b", re.I)

_ASKED_STORY = re.compile(r"\b(?:tell|have|got|know|share|hear)\b[^.?!]{0,30}\b(?:story|stories|tale|tales)\b", re.I)


def here() -> dict:
    """Where and when this talk is, as the game said at its start."""
    data = lw_state._read(HERE_FILE)
    return {**(data.get('string') or {}), **(data.get('int') or {})}


def _live(memory: dict, today: int, branch) -> list[dict]:
    return [e for e in memory.get('recent') or [] if not e.get('hidden') and isinstance(e.get('text'), str) and e.get('day', -1) <= today
            and timeline.usable(branch, e)]


def _fit(entry: dict, place: str, weather: str, today: int) -> int:
    """How well a moment fits now; 0 when nothing does."""
    age = today - entry['day'] if entry['day'] >= 0 else 0  # undated: a quest done before this was kept
    return (4 if age and age % YEAR == 0 else 0) + (3 if place and str(entry.get('place') or '').lower() == place.lower() else 0) \
        + (1 if weather in MARKED_WEATHER and entry.get('weather') == weather else 0)


def offer(memory: dict, days: dict, place: str, scene: dict, today: int, branch=None) -> dict | None:
    """The memory to offer this NPC now, or None. today is dated like the memories."""
    if scene.get('dungeon') == 1 or scene.get('fight') == 1:
        return None
    since = keeps.days_since(days, OFFER, today)
    if since is not None and since < PAUSE_DAYS:
        return None
    rows = _live(memory, today, branch)
    bonds = [e for e in rows if 'bond' in (e.get('flags') or [])]
    over = bool(bonds) and bool(_ENDED.search(bonds[-1]['text']))  # the latest word on the two of them is an ending
    best = []
    for entry in rows:
        flags = [f for f in entry.get('flags') or [] if f in FLAGS]
        if not flags or today - entry['day'] < YOUNGEST_DAYS or ('bond' in flags and over) or archive.entry_id(entry) == days.get(LAST):
            continue
        fit = _fit(entry, place, str(scene.get('weather') or ''), today)
        if fit:
            best.append((fit, entry['day'], entry))
    return max(best, key=lambda row: row[:2])[2] if best else None


def note(entry: dict | None, name: str) -> str:
    if not entry:
        return ''
    from . import memory  # memory imports archive too, and is large
    return f"(On {name}'s mind here, to bring up only if it fits: {memory.clip(entry['text'], MAX_CHARS)})"


def quest_rows(folder: str = QUESTS_DIR) -> list[dict]:
    """[{quest, npc, place, text}] of every file there: quests of the game or of other mods that are a moment for an NPC."""
    rows = []
    for file in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        try:
            with open(os.path.join(folder, file), encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            logger.warning(f"Living World: {file} in {folder} could not be read ({e}); left out")
            continue
        rows += [r for r in data if isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k] for k in ('quest', 'npc', 'text'))] \
            if isinstance(data, list) else []
    return rows


def take_quests(store, people, world: dict, player: str, folder: str = QUESTS_DIR) -> int:
    """Finished quests from quest_rows become a moment of the NPC here, once; how many were new. Undated: the game does
    not say when."""
    from . import memory
    states = world.get('quest_state') if isinstance(world.get('quest_state'), dict) else {}
    added = 0
    for row in quest_rows(folder):
        for name, ref in people:
            if name == row['npc'] and states.get(row['quest']) == QUEST_DONE:
                added += bool(memory.add_memory(store, name, ref, row['text'].replace('{player}', player), day=-1, key=f"quest {row['quest']}",
                                                kind='experience', flags={'moment': True}, place=row.get('place') or ''))
    return added


def own_side(line: str, memories: dict[str, dict], today: int, branch=None) -> str:
    """The player asks what they made of it: what each NPC here really saw of the last adventure, and who was not there.
    '' when not asked or nothing happened lately."""
    if not _ASKED_SIDE.search(line or ''):
        return ''
    from . import memory
    saw = {}
    for name, mem in memories.items():
        rows = [e for e in _live(mem, today, branch) if today - e['day'] <= SEEN_DAYS
                and any(f in ('fought_beside', 'rescue', 'harmed', 'moment') for f in e.get('flags') or [])]
        saw[name] = rows[-1] if rows else None
    if not any(saw.values()):
        return ''
    parts = [f"{name} saw this: {memory.clip(e['text'], MAX_CHARS)}" if e else f"{name} was not there and says so." for name, e in saw.items()]
    return f"(Asked for their own side of it. {' '.join(parts)} They answer with what they felt, as themselves.)"


def story(line: str, name: str, memory: dict, days: dict, player: str, today: int, branch=None) -> tuple[str, str]:
    """(note, id of the moment in it) when the player asks for a story: one true moment this NPC has not told yet, else
    their own past, with what they have told already. ('', '') when not asked."""
    if not _ASKED_STORY.search(line or ''):
        return '', ''
    from . import memory as memories
    untold = [e for e in _live(memory, today, branch) if any(f in FLAGS for f in e.get('flags') or [])
              and keeps.days_since(days, STORY + archive.entry_id(e), today) is None]
    if untold:
        entry = max(untold, key=lambda e: (archive.importance_of(e), e['day']))
        return (f"(Asked for a story. A true one {name} has not told yet: {memories.clip(entry['text'], MAX_CHARS)} "
                f"They tell it their own way and change nothing that happened.)", STORY + archive.entry_id(entry))
    told = [r['text'].rstrip('.') for r in memory.get('keeps') or [] if r.get('kind') == 'about_self' and timeline.usable(branch, r)]
    already = f" {player} knows this already: {'; '.join(told[-MOST_TOLD:])}." if told else ''
    return f"(Asked for a story. {name} tells one from their own past as their background has it, never one they keep secret.{already})", ''
