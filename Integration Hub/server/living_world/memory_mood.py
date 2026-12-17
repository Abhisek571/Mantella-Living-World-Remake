"""Mood and feeling: how an NPC feels right now, from the end of their last talk (the summary call's "moods"), fading back to
neutral over a few game days. Kept as a short history (moods), so loading an earlier save finds the mood it had then."""
from . import annoyances, archive, lw_state, timeline
from .memory_reply import clean_mood
from .memory_store import MAX_FEELING_CHARS, MAX_MOODS, MemoryStore, _int
from .memory_timeline import _peek

MOOD_MIN_DAYS = 1  # a mood fades back to neutral over this many game days...
MOOD_EXTRA_DAYS = 4  # ...plus this many times the talk's importance (a life-changing talk: about 5 days)


def _set_feeling(memory: dict, feeling: str, day: int, stamp: dict) -> None:
    """How they feel about the player from now on, with the day and talk (stamp) it comes from."""
    memory['feeling'] = feeling
    memory['feeling_day'] = day
    memory.pop('feeling_talk', None)
    memory.pop('feeling_seq', None)
    if stamp:
        memory['feeling_talk'], memory['feeling_seq'] = stamp['talk'], stamp['seq']


def record_mood(memory: dict, mood: str, feeling: str, day: int, hour: int, importance, stamp: dict | None = None) -> None:
    """Puts the mood and feeling a talk left in the short history (MAX_MOODS); nothing when it left neither."""
    mood = clean_mood(mood)
    if not mood and not feeling:
        return
    memory.setdefault('moods', []).append({'day': _int(day), 'hour': _int(hour), 'mood': mood, 'feeling': str(feeling or '')[:MAX_FEELING_CHARS],
                                           'importance': archive.importance_of({'importance': importance}), **(stamp or {})})
    memory['moods'] = memory['moods'][-MAX_MOODS:]


def _feeling(memory: dict, branch=None) -> str:
    """How they feel about the player. Without a counter, the stored feeling as before. With one, a feeling from a talk
    after the loaded save gives way to the newest one from before it."""
    feeling = memory.get('feeling') or ''
    if branch is None or not feeling:
        return feeling
    if timeline.usable(branch, {'talk': memory.get('feeling_talk'), 'seq': memory.get('feeling_seq')}):
        return feeling
    return next((m['feeling'] for m in reversed(memory.get('moods') or []) if m.get('feeling') and timeline.usable(branch, m)), '')


def mood_text(memory: dict, today: int | None = None, branch=None) -> str:
    """The mood line for the prompt (today dated like the memories), '' once it has faded or when there is none."""
    if not annoyances.group_on('grudges'):
        return ''
    chosen = None
    for m in reversed(memory.get('moods') or []):
        if not m.get('mood') or not timeline.usable(branch, m) or (today is not None and 0 <= today < _int(m.get('day'))):
            continue
        chosen = m
        break
    if chosen is None:
        return ''
    day = _int(chosen.get('day'))
    old = today - day if today is not None and day >= 0 else 0
    if old >= MOOD_MIN_DAYS + MOOD_EXTRA_DAYS * archive.importance_of(chosen):
        return ''  # back to their usual self
    if old < 1:
        return f"Your mood since your last talk: {chosen['mood']}."
    return f"Your mood lately, slowly fading: {chosen['mood']}."


def _who(npc) -> tuple[str, str]:
    """(name, ref id) of an NPC in any of the forms mood_line takes."""
    if isinstance(npc, (tuple, list)) and len(npc) == 2:
        return str(npc[0]), str(npc[1])
    if isinstance(npc, dict):
        return str(npc.get('name') or ''), str(npc.get('ref_id') or '')
    return str(getattr(npc, 'name', '') or ''), str(getattr(npc, 'ref_id', '') or '')


def mood_line(npc, store: MemoryStore, today: int | None = None) -> str:
    """One short line on how this NPC feels right now (a Mantella character, a {name, ref_id} dict or a (name, ref_id)
    pair). today is the game side's day (GameDaysPassed); None reads it from conversation.json. '' when neutral."""
    name, ref_id = _who(npc)
    if not name or store is None:
        return ''
    if today is None:
        today = lw_state.load_today()
    return mood_text(_peek(store, name, ref_id), None if today is None else today + timeline.MANTELLA_DAY, timeline.current(store))
