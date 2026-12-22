"""Connect an accepted invitation to PlanOuting. The game still asks before the NPC sets out."""
import re

from . import action_filter, trade

PLAN = r"<<\s*action next turn {name}\s*>>\s*([^\n<]*)"
THOUGHTS = re.compile(r"<<[^\n]*")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
_SOMEWHERE = r"(?:upstairs|downstairs|outside|somewhere|elsewhere)"
_ROOM = r"(?:to|into|toward|towards)\s+(?:a|an|the|my|our|your|his|her|their)\b"
_LEAD = r"\b(?:lead|guide|bring|take|pull|walk|escort|steer|drag|draw)s?\s+(?:him|her|them|you|{player})\b(?!'s)[^.!?]*?"
GOES = (_LEAD + rf"(?:\b{_ROOM}|\b{_SOMEWHERE}\b|\b(?:up|down)\s+the\s+stairs\b|\baway\b|\bwith me\b)"
        rf"|\b(?:slip|sneak|steal|go|head|come|walk|move)\s+(?:\w+\s+)?(?:{_SOMEWHERE}\b|with me\b)"
        rf"|\b(?:slip|sneak|steal)\s+(?:away|off)\b"
        rf"|\btake (?:it|this) {_SOMEWHERE}\b"
        rf"|\bfollow me\b|\bshow you the way\b|\blead the way\b")
PLACE = re.compile(r"\b(?:to|into|towards?)\s+((?:a|an|the|my|our)\s+[\w' -]{3,40}?)(?=[.,;!?]|\s+(?:so|and|where|with|away|upstairs|in|at|of|to|before|then)\b|$)", re.I)
AGREES = re.compile(r"\blead the way\b|\bafter you\b|\blet's go\b|\bi(?:'ll| will)? follow(?: you)?\b|\bright behind you\b|\bi'm coming\b"
                    r"|\btake me (?:there|upstairs|with you|away)\b|\bshow me the way\b|\*\s*follows?\b", re.I)
PLAIN_YES = re.compile(r"^\W*(?:yes|yeah|aye|sure|gladly|of course|okay|ok|alright|all right|very well|with pleasure)\b", re.I)
REFUSES = re.compile(r"\b(?:not|no|never|later|but|wait|first)\b|n't\b", re.I)
LEFT = ('set out together now', 'no outing was planned', 'does this now: PlanOuting')
OUT_NOW = 'right now'  # Relationships' fact while they are out together
LETS_GO_AFTER = 2  # replies in a row that wanted to go

_wanted: dict[str, dict] = {}  # npc name -> {talk, turn, times}: how often in a row they wanted to go


def _last_reply(messages) -> str:
    return next((trade._content_text(m) for m in reversed(messages or []) if isinstance(m, dict) and m.get('role') == 'assistant'), '')


def _going(player: str) -> re.Pattern:
    return re.compile(GOES.replace('{player}', re.escape(player)), re.I)


def _spoken_wish(reply: str, player: str) -> str:
    """The sentence of the spoken reply that asks the player along."""
    going = _going(player)
    return next((s.strip() for s in SENTENCE.split(THOUGHTS.sub('', reply)) if going.search(s)), '')


def wish(messages, name: str, player: str) -> str:
    """Where the NPC wants to take the player, in the words of their last reply or of the plan they made with it; ''."""
    reply = _last_reply(messages).replace('’', "'")
    plan = re.search(PLAN.format(name=re.escape(name)), reply, re.I)
    if plan and _going(player).search(plan.group(1)):
        return plan.group(1).strip()
    return _spoken_wish(reply, player)


def _walks_along(npc: dict) -> bool:
    return action_filter._int(npc.get('follower'), 0) > 0 or OUT_NOW in str(npc.get('fact_maras_outing') or '')


def departure(messages, speakers: list[dict], player: str, offered) -> dict | None:
    """The action call that lets them walk off together, when the player's newest words go along with it."""
    if 'PlanOuting' not in offered or len(speakers) != 1 or _walks_along(speakers[0]):
        return None
    line = trade.player_line(messages).replace('’', "'")
    wanted = wish(messages, str(speakers[0].get('name')), player)
    if not wanted or REFUSES.search(line):
        return None
    if not AGREES.search(line) and not (PLAIN_YES.search(line) and _spoken_wish(_last_reply(messages).replace('’', "'"), player)):
        return None
    place = PLACE.search(wanted)
    return action_filter.call('PlanOuting', when='now', **({'place': place.group(1)} if place else {}))


def _times(name: str, talk, turn: int, wants: bool) -> int:
    """How many replies in a row this NPC wanted to go. Both requests of one reply count once."""
    seen = _wanted.get(name)
    if seen is None or seen['talk'] != talk:
        seen = _wanted[name] = {'talk': talk, 'turn': None, 'times': 0}
    if seen['turn'] != turn:
        seen.update(turn=turn, times=seen['times'] + 1 if wants else 0)
    return seen['times']


def note(messages, speakers: list[dict], player: str, offered, talk=None, can_act: bool = True) -> str:
    """What an NPC who wants to go somewhere must know. can_act: this request picks actions, too."""
    if any(mark in trade._newest_user_text(messages) for mark in LEFT):
        return ''
    player = player or 'the player'
    turn = sum(1 for m in messages or [] if isinstance(m, dict) and m.get('role') == 'user')
    lines = []
    for npc in speakers:
        name = str(npc.get('name') or '')
        wanted = wish(messages, name, player) if name else ''
        times = _times(name, talk, turn, bool(wanted))
        if not wanted:
            continue
        if _walks_along(npc):
            lines.append(f"({name} walks along with {player} already and goes where {player} goes.)")
        elif can_act and 'PlanOuting' in (offered or ()):
            lines.append(f"({name} wants to go somewhere with {player}: \"{wanted}\" If {player} goes along with it, they set out with "
                         f"PlanOuting, when: now; without it nobody leaves.)")
        elif times < LETS_GO_AFTER:
            lines.append(f"({name} and {player} are still where they were; nobody has gone anywhere.)")
        else:
            lines.append(f"({name} and {player} are still where they were, so {name} lets the idea of going elsewhere go and makes "
                         f"the best of it here.)")
    return ' '.join(lines)
