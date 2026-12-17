"""The definite facts in an NPC's prompt: when they last talked with the player, promises, and what the game recorded."""
from . import timeline
from .memory_promises import _stands, is_debt
from .memory_store import CHANNELS, _int
from .memory_words import _ago, tokens

FACT_TOKENS = 200  # definite facts sit on top of the memory budget, up to this many tokens per conversation (memory_facts_tokens)
CHANNEL_WORDS = {'talk': 'good conversation', 'deeds': 'brave deeds done together', 'care': 'being looked after',
                 'gifts': 'gifts', 'physical': 'physical closeness'}


def _promise_line(fact: dict, player: str, name: str, today: int | None) -> str:
    """One promise as the NPC (name) reads it: who made it, what, and when it is due."""
    by = fact.get('by') or ''
    who = f"{player} promised" if by.lower() == player.lower() or by.lower() == 'the player' else (
        'You promised' if not by or by == name else f"{by} promised")
    due = fact.get('due_day', -1)
    line = f"{who}: {fact['text']}"
    if today is None or due < 0:
        return line
    if today > due:
        return f"{line} (overdue by {today - due} day{'s' if today - due != 1 else ''})"
    return f"{line} (due {'today' if due == today else ('tomorrow' if due == today + 1 else f'in {due - today} days')})"


def facts_text(memory: dict, game_facts: list[dict], today: int | None, player: str, name: str, budget_tokens: int = FACT_TOKENS,
               profile: dict | None = None, branch=None, companion: bool = False, talked_often: bool = True,
               debts: bool = True) -> str:
    """Definite facts, most important first, up to the budget: when you last talked, promises, then what the game
    recorded, then what wins them over. game_facts are lw_state.game_facts() rows, already checked for expiry, dated
    by the game side; today is dated like the memories (timeline.MANTELLA_DAY). companion: a current follower, who was with the
    player all along, so "last talked N days ago" would be wrong for them; it is left out. talked_often False (the MCM's
    Annoyances page, reminders off): no "you talked N times lately" line. debts False (Money and bounties off): an open
    debt ("... owes ...") is left out of the promises; it stays stored and comes back once the switch is on."""
    rows = []  # (priority, block, line); the budget goes to the highest priority first, ties keep this order
    last = next((e.get('day', -1) for e in reversed(memory.get('recent', [])) if e.get('day', -1) >= 0 and not e.get('radiant')
                 and not e.get('hidden') and timeline.usable(branch, e)), -1)
    if today is not None and last >= 0 and today > last and not companion:
        rows.append((3, 0, f"You last talked with {player} {_ago(today - last)}."))
    lately = _talks_lately(memory, today, branch)
    if talked_often and lately >= OFTEN_TALKS:
        rows.append((1, 0, f"You talked with {player} {lately} times in the last {OFTEN_DAYS} days."))
    # after loading an earlier save: a promise made on a later day is not shown, one settled on a later day is open again
    later = lambda day: today is not None and 0 <= today < _int(day)
    # the same for a promise made, or kept, in a talk after the loaded save (timeline.py)
    promises = [f for f in memory.get('facts', []) if not later(f.get('day', -1)) and not f.get('hidden_with') and timeline.usable(branch, f)
                and (_stands(f, branch) or (f.get('status') in ('kept', 'lapsed') and later(f.get('settled_day', -1))))
                and (debts or not is_debt(f.get('text', '')))]
    overdue = lambda f: today is not None and 0 <= f.get('due_day', -1) < today
    rows += [(3 if overdue(f) else 2, 1, _promise_line(f, player, name, today)) for f in sorted(promises, key=lambda f: not overdue(f))]
    for fact in game_facts:
        dated = '' if fact['day'] < 0 or today is None else f" ({_ago(today - timeline.MANTELLA_DAY - fact['day'])})"
        rows.append((fact.get('priority', 1), 0, fact['text'] + dated))
    top = [CHANNEL_WORDS[c] for c in CHANNELS if (profile or {}).get(c) == 3]
    if top:
        rows.append((1, 0, f"What wins you over most: {', '.join(top)}."))
    rows = [(block, row) for _, block, row in sorted(rows, key=lambda r: -r[0])]
    # promises are read from the talk, not recorded by the game, so they sit under their own heading
    headings = ('What you know for certain:', 'Promises as you remember them:')
    kept, used = ([], []), sum(tokens(h) for h in headings)
    for block, row in rows:
        if used + tokens(row) + 1 > budget_tokens:
            continue  # a long fact should not stop shorter, less important ones
        kept[block].append(f"- {row}")
        used += tokens(row) + 1
    return '\n'.join(f"{headings[b]}\n" + '\n'.join(kept[b]) for b in (0, 1) if kept[b])


OFTEN_TALKS = 5  # talks in OFTEN_DAYS that make 'you talked N times lately' worth saying
OFTEN_DAYS = 7


def _talks_lately(memory: dict, today: int | None, branch=None) -> int:
    """Talks with the player in the last OFTEN_DAYS days (memories of talks, not news, rumours or talks among NPCs)."""
    if today is None:
        return 0
    return sum(1 for e in memory.get('recent', []) if today - OFTEN_DAYS < e.get('day', -1) <= today and not e.get('radiant')
               and not e.get('hidden') and e.get('source', 'seen') == 'seen' and (e.get('text') or e.get('shared'))
               and timeline.usable(branch, e))


def _player_talks(memory: dict) -> int:
    """Remembered talks with the player in which the NPC knew who it was; radiant ones (NPCs among themselves), trims
    mid-talk, fights (World's battle accounts), memories added from outside a talk (news, things told: they carry a
    source) and talks with the player hooded and not recognised don't count."""
    return len([e for e in memory.get('recent', []) if is_player_talk(e)])


def is_player_talk(entry: dict) -> bool:
    """One memory that counts as a talk with the player (see _player_talks)."""
    return not entry.get('radiant') and not entry.get('reload') and not entry.get('battle') \
        and not entry.get('source') and not entry.get('unrecognised')
