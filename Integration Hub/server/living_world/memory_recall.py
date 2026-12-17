"""What an NPC has in mind in a talk: the memories that go into the prompt, and older ones the talk brings back."""
import logging

from . import annoyances, archive, arcs, embed, settings, timeline
from .memory_facts import FACT_TOKENS, _player_talks, facts_text
from .memory_flags import KEEP_FLAGS
from .memory_mood import _feeling, mood_text
from .memory_promises import open_promises
from .memory_store import MAX_FEELING_CHARS, MemoryStore, _int, clean_profile, entry_text
from .memory_words import _line, _norm, tokens

logger = logging.getLogger('Mantella')

DEFAULT_BUDGET = 1500
MIN_GROUP_FACT_TOKENS = 90  # in a group each NPC still gets at least this many tokens of facts
LONG_KNOWN_TALKS = 20  # from this many talks a close NPC remembers more...
LONG_KNOWN_BONUS = 300  # ...by this many tokens...
HARD_CAP_TOKENS = 2000  # ...but the bonus and facts never take a close NPC's memory past this (memory_hard_cap)
NEWEST_ALWAYS = 5  # the newest memories always go first; the rest of recent compete by how strongly they are remembered
HERE_TAG = ' (happened here)'  # on a recalled memory made where the talk now is
RECALL_COUNT = 4  # older memories brought back by what the talk is about...
RECALL_SHARE = 0.3  # ...in at most this part of the memory budget


class _Budget:
    """Counts the tokens of the lines put in a prompt."""

    def __init__(self, limit: int, used: int):
        self.limit, self.used = limit, used

    def take(self, line: str, limit: int | None = None) -> bool:
        """True, and the line counted, when it fits; a shorter one may still fit after a long one did not."""
        if self.used + tokens(line) + 1 > (self.limit if limit is None else limit):
            return False
        self.used += tokens(line) + 1
        return True


def render(memory: dict, budget_tokens: int = DEFAULT_BUDGET, store: MemoryStore | None = None, today: int | None = None,
           recalled: list[dict] | None = None, branch=None) -> str:
    """What one NPC remembers, inside the budget, printed oldest to newest. In first: the NEWEST_ALWAYS newest memories;
    then older ones the talk brought back (recalled, from recall(), in at most RECALL_SHARE of the budget); then the
    other recent ones, the most strongly remembered first (importance and age, see archive.retention; with equal
    importance that is simply newest first); then the 'earlier' text. Hidden memories never show. With today (dated like
    the memories), entries and a feeling from a later day are left out: an earlier save was loaded, and loading forward
    again brings them back (the file is not changed). With branch (timeline.current), memories of talks made after the
    loaded save are left out the same way. A recalled row with an arc_line (recall) brings its story's line with it."""
    future = lambda day: today is not None and 0 <= today < _int(day)
    tail = _state_lines(memory, budget_tokens, today, branch)
    budget = _Budget(budget_tokens, tokens('\n'.join(tail)))
    visible = [e for e in memory.get('recent', []) if not e.get('hidden') and entry_text(e, store) and not future(e.get('day', -1))
               and timeline.usable(branch, e)]
    chosen = {}  # position in visible -> line

    def choose(positions) -> None:
        for pos in positions:
            line = _line(visible[pos], store)
            if budget.take(line):
                chosen[pos] = line

    split = max(0, len(visible) - NEWEST_ALWAYS)
    choose(range(len(visible) - 1, split - 1, -1))
    # then the flagged ones (always important), newest first
    choose(pos for pos in range(split - 1, -1, -1) if any(f in KEEP_FLAGS for f in visible[pos].get('flags') or []))
    recalled_lines = _recalled_lines(recalled or [], budget)
    strength = _strengths(visible[:split], memory, today, branch, newest_day=max((e.get('day', -1) for e in visible), default=-1))
    choose(sorted((p for p in range(split) if p not in chosen), key=lambda p: (-strength[p], -p)))
    head = []
    for text in memory.get('long_term', {}).values():
        if not text:
            continue
        if budget.used + tokens(text) + 1 > budget_tokens:
            left = budget_tokens - budget.used
            text = text[-max(0, (left - 1) * 4):] if left > 20 else ''
        if text:
            head.append(text)
            budget.used += tokens(text) + 1
    return '\n'.join(head + recalled_lines + [chosen[pos] for pos in sorted(chosen)] + tail)


def _state_lines(memory: dict, budget_tokens: int, today: int | None, branch) -> list[str]:
    """The mood and the feeling, each cut to the budget: a hand-edited essay of a feeling must not push every memory out,
    nor the text past the budget."""
    lines = []
    mood = mood_text(memory, today, branch)
    if mood:
        lines.append(mood[:max(0, budget_tokens) * 4])
    feeling = _feeling(memory, branch)
    felt_on = _int(memory.get('feeling_day', -1)) if feeling == memory.get('feeling') else -1
    if feeling and not (today is not None and 0 <= today < felt_on):
        lines.append(f"How you feel now: {feeling[:MAX_FEELING_CHARS]}"[:max(0, budget_tokens) * 4])
    return lines


def _recalled_lines(recalled: list[dict], budget: _Budget) -> list[str]:
    """The lines of the memories the talk brought back, oldest first, in at most RECALL_SHARE of the budget."""
    share = min(budget.used + int(budget.limit * RECALL_SHARE), budget.limit)
    lines = []
    for row in recalled:
        line = _line(row)
        if row.get('here'):
            line += HERE_TAG  # made where this talk is (archive.rank)
        if row.get('arc_line'):
            line = f"{row['arc_line']}\n{line}"
        if budget.take(line, share):
            lines.append((row.get('day', -1), row.get('hour', -1), line))
    return [line for _, _, line in sorted(lines, key=lambda r: (r[0], r[1]))]


def _strengths(entries: list[dict], memory: dict, today: int | None, branch, newest_day: int) -> list[float]:
    """How strongly each of these memories is still remembered (archive.retention), on today or else the newest day."""
    now = today if today is not None else (newest_day if newest_day >= 0 else None)
    still_open = {_norm(p) for p in open_promises(memory, branch)}
    strengths = []
    for pos, entry in enumerate(entries):
        day = entry.get('day', -1)
        old = now - day if now is not None and day >= 0 else len(entries) - pos  # undated: by place in the list
        promised = any(_norm(p) in still_open for p in entry.get('promises') or [])
        strengths.append(archive.retention(archive.importance_of(entry), old, promised))
    return strengths


def long_known_bonus(memory: dict, budget_tokens: int, fact_tokens: int = FACT_TOKENS, hard_cap: int = HARD_CAP_TOKENS) -> int:
    """A close NPC you have talked to a lot remembers more, never past the hard cap (facts included)."""
    talks = max(memory.get('talks', 0), _player_talks(memory))
    if talks < LONG_KNOWN_TALKS:
        return 0
    return max(0, min(LONG_KNOWN_BONUS, hard_cap - fact_tokens - budget_tokens))


def connection_line(memory: dict, name: str, player: str, branch=None) -> str:
    """For an NPC who now knows who the player is: one line linking the hooded stranger of their earlier memories to
    the player; '' when they have no such memory."""
    if any(e.get('unrecognised') and not e.get('hidden') and timeline.usable(branch, e) for e in memory.get('recent', [])):
        return f"(The hooded stranger in these memories was {player}; {name} knows that now.)"
    return ''


def memory_text(text: str, ctx: dict, store: MemoryStore, budget_tokens: int = DEFAULT_BUDGET, budget_for=None) -> str:
    """The 'memory_text' hook: our memories in the prompt; Mantella's text for anyone we have nothing for.
    budget_for(character) -> tokens, when each NPC has their own limit (strangers remember less of the player).
    ctx may also hold today (the game side's day, GameDaysPassed), player, facts_for(character) -> rows from
    lw_state.game_facts(), and profile_seen(character, profile), told each NPC's profile: the player's override if there
    is one, else the rated one. Older memories the talk is about come back (recall) unless ctx recall is False;
    pieces (a dict): filled with {(name, ref id): that NPC's memories}, each with the whole budget.
    recall_query(character) -> extra text for what the talk is about (who is near, what was just said)."""
    characters = ctx.get('characters') or []
    blocks = []
    today = None if ctx.get('today') is None else ctx['today'] + timeline.MANTELLA_DAY
    pieces = ctx.get('pieces')  # each NPC's own part, for a caller that sends every NPC a prompt of their own
    share = 1 if isinstance(pieces, dict) else max(1, len(characters))
    player = ctx.get('player') or 'the player'
    facts_for = ctx.get('facts_for') or (lambda character: [])
    overrides = ctx.get('profile_overrides') or {}
    is_minor = ctx.get('is_minor') or (lambda character: False)
    limits = settings.load(settings.PATH)
    fact_tokens, hard_cap = limits['memory_facts_tokens'], limits['memory_hard_cap']
    # memories made after the loaded save are left out (None: older game side); game_days, when the caller has it, lets
    # a counter still holding a newer save be told apart
    branch = timeline.current(store, ctx.get('game_days'))
    talked_often = annoyances.allowed('talked_often')
    debts = annoyances.allowed('debt_lines')
    for character in characters:
        try:
            memory = store.load(character.name, character.ref_id)
        except OSError:  # locked: this NPC goes without memories for this reply (load logged it)
            continue
        budget = budget_for(character) if budget_for else budget_tokens
        budget = min(budget, budget_tokens)
        if budget >= budget_tokens:
            budget += long_known_bonus(memory, budget_tokens, fact_tokens, hard_cap)
        profile = clean_profile(overrides.get(character.name)) or memory.get('profile') or {}
        if is_minor(character):
            profile = {}  # no "what wins you over" line for a child
        if profile and ctx.get('profile_seen'):
            ctx['profile_seen'](character, profile)
        known = facts_text(memory, facts_for(character), today, player, character.name, max(fact_tokens // share, MIN_GROUP_FACT_TOKENS), profile,
                           branch, companion=bool(ctx.get('companion') and ctx['companion'](character)), talked_often=talked_often,
                           debts=debts)
        if ctx.get('log_facts'):
            ctx['log_facts'](character, known)  # the debug log: what of the facts went into this prompt
        recalled = _recalled_for(character, memory, ctx, store, today, branch) if ctx.get('recall', True) else []
        extra = ctx['extra_for'](character) if ctx.get('extra_for') else ''  # menu dialogue since her last talk, as said
        body = '\n'.join(part for part in (known, render(memory, budget // share, store, today, recalled, branch), extra) if part)
        if body and ctx.get('knows_player') and ctx['knows_player'](character):  # the hooded stranger was the player
            body = '\n'.join(part for part in (body, connection_line(memory, character.name, player, branch)) if part)
        if not body:
            continue
        if isinstance(pieces, dict):
            pieces[(character.name, character.ref_id)] = body
        if len(characters) > 1:
            body = (f"[This is the beginning of {character.name}'s memory. Only {character.name} knows what is in this block; "
                    f"the others here learn it only if {character.name} says it aloud.]\n{body}\n[This is the end of {character.name}'s memory]")
        blocks.append(body)
    if not blocks:
        return text
    return "Below is a summary of past events:\n" + '\n\n'.join(blocks)


def _recalled_for(character, memory: dict, ctx: dict, store: MemoryStore, today: int | None, branch) -> list[dict]:
    """The older memories this talk (memory_text's ctx) brings back to one NPC."""
    extra = ctx['recall_query'](character) if ctx.get('recall_query') else ''
    others = [c.name for c in ctx.get('characters') or [] if c is not character] + [ctx.get('player') or 'the player']
    query = recall_query(memory, others, extra, store, branch)
    return recall(store, character.name, character.ref_id, memory, query, today, branch=branch, here=ctx.get('place') or '')


def recall_query(memory: dict, people: list[str], extra: str = '', store: MemoryStore | None = None, branch=None) -> str:
    """What the coming talk is likely about: who is there, the newest few memories, and anything the caller adds."""
    newest = [entry_text(e, store) for e in memory.get('recent', []) if not e.get('hidden') and timeline.usable(branch, e)][-3:]
    return '\n'.join(part for part in (', '.join(p for p in people if p), *newest, extra) if part and part.strip())


def recall(store: MemoryStore, name: str, ref_id: str, memory: dict, query: str, today: int | None = None,
           limit: int = RECALL_COUNT, branch=None, here: str = '') -> list[dict]:
    """Older memories (in the archive, no longer in recent) that fit the query, by meaning when the model is ready,
    else by shared words, times how strongly each is still remembered (archive.rank). Hidden ones, ones from a later
    day and ones from talks after the loaded save (branch, timeline.py) never come back. Of several that belong to one
    story arc only the best one comes, with the arc's line (arc_line), so the rest of the limit goes to other things.
    Each one recalled counts as remembered again today. Never raises."""
    if store is None or not str(query).strip():
        return []
    try:
        store_db = store.archive_for(name, ref_id)
        if not store_db.exists():
            return []
        in_recent = {archive.entry_id(e) for e in memory.get('recent', [])}
        later = lambda day: today is not None and 0 <= today < _int(day)
        rows = [r for r in store_db.rows() if r['id'] not in in_recent and not later(r.get('day', -1)) and r.get('text')
                and timeline.usable(branch, r)]
        rows = archive.search_rows(rows)  # on the request thread: a huge archive must not hold up the reply
        ranked = archive.rank(query, rows, today, open_promises(memory, branch), embed.current(), limit * 3, here=here)
        store_db.store_vectors(rows)
        lines = arcs.lines_for(store_db, [row for _, row in ranked], lambda r: timeline.usable(branch, r)) if any(
            row.get('arc') for _, row in ranked) else {}
        picked, told = [], set()
        for _, row in ranked:
            line = lines.get(row.get('arc')) if row.get('arc') else ''
            if line:
                if row['arc'] in told:
                    continue  # the story's line already covers it
                told.add(row['arc'])
                row['arc_line'] = line
            picked.append(row)
            if len(picked) >= limit:
                break
        store_db.mark_recalled([r['id'] for r in picked], today)
        return picked
    except Exception as e:  # the meaning model or the archive; the memory still works without old memories
        logger.warning(f"Living World: could not recall {name}'s older memories ({e})")
        return []
