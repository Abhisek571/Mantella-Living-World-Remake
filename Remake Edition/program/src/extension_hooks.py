"""Where Mantella asks its extensions (src.extensions) during a talk.

Mantella's own files only call the functions here, so each of them changes by a few lines. Without an extension every
function gives Mantella's own value back.
"""
import asyncio
import threading
from typing import Any

from src import extensions
from src.llm.client_base import ToolCalls
from src.logs.log_topic import LogTopic
from src.logs.topic_logger import get_topic_logger

log = get_topic_logger(LogTopic.ACTIONS)
memories_log = get_topic_logger(LogTopic.MEMORIES)

EVENT_TURN = 'mantella_event_turn'  # the mark an extension's script puts on a request
MOST_UNSAVED = 5  # talks
SHARE_KEPT = 0.25  # of an extension's limit: the newest lines that stay when a long talk is saved and trimmed
KEY_FILES = ('GPT_SECRET_KEY.txt', 'IMAGE_SECRET_KEY.txt')  # as in Mantella's main.py
SERVER_ACTION_SECONDS = 20.0  # an extension's own action is waited for this long, then the reply goes on without it


class _Talk:
    """What the hooks must know about the talk going on. One talk runs at a time."""

    def __init__(self):
        self.lock = threading.RLock()
        self.context: Any = None
        self.memories: dict[tuple, str] = {}  # (name, ref id) -> their memory text, for as long as the same people talk
        self.memories_for: tuple = ()
        self.nearby: dict[tuple, str] = {}
        self.shares: list[tuple[str, str, str]] = []
        self.is_over = True
        self.unsaved: list[dict] = []  # what the extensions' summarize was asked for talks that could not be saved

    def runs_in(self, world_id: str) -> bool:
        return self.context is not None and not self.is_over and self.context.world_id == world_id


_talk = _Talk()


def talk_started(context) -> None:
    with _talk.lock:
        _talk.context = context
        _talk.is_over = False
        _forget_memories()
        _talk.shares = []


def _forget_memories() -> None:
    _talk.memories, _talk.memories_for, _talk.nearby = {}, (), {}


def game_days() -> float | None:
    """The game's calendar as one number: whole days passed plus the part of today that is over. None when unknown."""
    context = _talk.context
    day = getattr(context, 'ingame_day', None)
    if day is None:
        return None
    hour = getattr(context, 'ingame_time', None)
    return day + (float(hour) + 0.01 if isinstance(hour, (int, float)) else 0.0) / 24


# ---------------------------------------------------------------- one reply

def reply_started(characters, speaker, speaks_alone: bool) -> None:
    """Tells the extensions who is about to answer. speaks_alone: this reply is only this one person's."""
    registry = extensions.registry()
    npcs = [c for c in characters.get_all_characters() if not c.is_player_character]
    registry.speaking = ', '.join(npc.name for npc in npcs)
    registry.speaking_ids = [i for i in map(base_id, npcs) if i]
    registry.speaking_self_named = [npc.name for npc in npcs if 'khajiit' in str(npc.race).lower()]
    registry.answering = base_id(speaker) if speaks_alone else ''


def base_id(npc) -> str:
    """The last 6 hex digits of who this is in the game's files, upper case."""
    value = str(getattr(npc, 'hub_base_id', '') or npc.base_id or '').strip().upper().removeprefix('0X')
    if not value or any(c not in '0123456789ABCDEF' for c in value):
        return ''
    return value.rjust(6, '0')[-6:]


def reply_context(messages, is_multi_npc: bool, model: str = '') -> dict:
    return {'model': model, 'is_multi_npc': is_multi_npc, 'messages': _plain(messages)}


def _plain(messages) -> list[dict]:
    if isinstance(messages, list):
        return messages
    if hasattr(messages, 'get_openai_messages'):
        return messages.get_openai_messages()
    return [messages.get_openai_message()]


def offered_tools(tools: list[dict], messages, is_multi_npc: bool) -> list[dict]:
    """The actions the AI model may pick in this reply."""
    if not tools or not extensions.registry().has('filter_tools'):
        return tools
    return extensions.registry().filter('filter_tools', tools, reply_context(messages, is_multi_npc))


def offered_actions(actions: list) -> list:
    """The actions a line may start with ("Follow: ..."): the same people may do the same things as with tools."""
    if not actions or not extensions.registry().has('filter_tools'):
        return actions
    as_tools = [{'type': 'function', 'function': {'name': action.name}} for action in actions]
    kept = extensions.registry().filter('filter_tools', as_tools, {'keyword_actions': True}) or []
    names = {tool.get('function', {}).get('name') for tool in kept}
    return [action for action in actions if action.name in names]


def allowed_actions(actions: list[dict], speaker_name: str | None) -> list[dict]:
    """The actions about to go to the game that an extension lets through."""
    if not actions or not extensions.registry().has('check_actions'):
        return actions
    kept = extensions.registry().filter('check_actions', list(actions), {'default_speaker': speaker_name})
    return kept if isinstance(kept, list) else actions


async def own_actions(tools: list[dict], messages, is_multi_npc: bool) -> ToolCalls:
    """Actions an extension builds itself for this reply. Asked on a thread of its own, since it may ask an AI model."""
    registry = extensions.registry()
    if not tools or not registry.has('server_actions'):
        return ToolCalls()
    names = {tool['function']['name'] for tool in tools}
    ctx = reply_context(messages, is_multi_npc)
    try:
        answers = await asyncio.wait_for(asyncio.to_thread(registry.collect, 'server_actions', tools, ctx), SERVER_ACTION_SECONDS)
    except asyncio.TimeoutError:
        log.warning(f"An extension's own action took longer than {SERVER_ACTION_SECONDS:g} seconds. The reply goes on without it")
        return ToolCalls()
    calls = [call for answer in answers for call in (answer if isinstance(answer, list) else [answer])]
    return ToolCalls(call for call in calls if isinstance(call, dict) and call.get('function', {}).get('name') in names)


def finished_request(openai_messages: list[dict], model: str, is_multi_npc: bool, keep_parts: bool = False, can_act: bool = True) -> list[dict]:
    """The request as it is sent: the system prompt in the extensions' order, their extra text on the newest line.
    keep_parts: both stay in parts, marked with what can be cached (for Anthropic). can_act: actions go with it."""
    ctx = {'model': model, 'is_multi_npc': is_multi_npc, 'messages': openai_messages, 'can_act': can_act}
    return _with_system_parts(_with_texts_of('extra_user_text', openai_messages, ctx, keep_parts), ctx, keep_parts)


def action_request(openai_messages: list[dict], model: str, keep_parts: bool = False) -> list[dict]:
    """The request to the separate model that only picks actions, with what the extensions tell it on the newest line."""
    return _with_texts_of('action_text', openai_messages, {'model': model, 'messages': openai_messages}, keep_parts)


def _with_texts_of(hook: str, openai_messages: list[dict], ctx: dict, keep_parts: bool) -> list[dict]:
    texts = extensions.registry().collect(hook, ctx)
    return (_with_marked_extra_text if keep_parts else _with_extra_text)(openai_messages, texts)


MENU_ACTIONS = ('mantella_npc_barter',)  # they open a menu, which stops the game and with it the line being said


def without_menus(actions: list[dict]) -> tuple[list[dict], list[dict]]:
    """(the actions done at once, those that wait until the line is over)."""
    later = [action for action in actions if action.get('identifier') in MENU_ACTIONS]
    return [action for action in actions if action not in later], later


def _newest_line(openai_messages: list[dict]) -> int | None:
    return next((i for i in range(len(openai_messages) - 1, -1, -1) if openai_messages[i].get('role') == 'user'), None)


def _with_marked_extra_text(openai_messages: list[dict], texts: list[str]) -> list[dict]:
    newest = _newest_line(openai_messages)
    if newest is None:
        return openai_messages
    content = openai_messages[newest].get('content')
    if not isinstance(content, list):
        parts = [{'type': 'text', 'text': content or ''}]
    elif any(part.get('type') == 'image_url' for part in content):
        parts = content
    else:  # what a vision model said about a picture stands before the line, and is gone the next time
        parts = [dict(part, **{extensions.ONLY_NOW: True}) for part in content]
    parts = parts + [{'type': 'text', 'text': text, extensions.ONLY_NOW: True} for text in texts]
    return openai_messages[:newest] + [dict(openai_messages[newest], content=parts)] + openai_messages[newest + 1:]


def _with_extra_text(openai_messages: list[dict], texts: list[str]) -> list[dict]:
    newest = _newest_line(openai_messages)
    if not texts or newest is None:
        return openai_messages
    message = openai_messages[newest]
    content = message.get('content')
    if isinstance(content, list):
        content = content + [{'type': 'text', 'text': text} for text in texts]
    else:
        content = '\n'.join([content or ''] + texts).strip()
    return openai_messages[:newest] + [dict(message, content=content)] + openai_messages[newest + 1:]


def _with_system_parts(openai_messages: list[dict], ctx: dict, keep_parts: bool) -> list[dict]:
    registry = extensions.registry()
    first = openai_messages[0] if openai_messages else {}
    if not registry.has('system_parts') or first.get('role') != 'system' or not isinstance(first.get('content'), str):
        return openai_messages
    parts = registry.filter('system_parts', {'mantella': first['content']}, ctx)
    order = [name for name in parts.get('__order__', []) if name in parts]
    order += [name for name in parts if name not in order and not name.startswith('__')]
    texts = {name: parts[name].strip() for name in order if isinstance(parts[name], str) and parts[name].strip()}
    if not texts:
        return openai_messages
    content = _marked_parts(texts, parts.get('__breakpoints_after__', [])) if keep_parts else '\n\n'.join(texts.values())
    return [dict(first, content=content)] + openai_messages[1:]


def _marked_parts(texts: dict[str, str], breakpoints: list) -> list[dict]:
    """breakpoints: a part's name, or several names of which the last one that is there counts."""
    names = list(texts)
    ends = set()
    for wanted in breakpoints:
        wanted = [wanted] if isinstance(wanted, str) else wanted
        ends.update([name for name in names if name in wanted][-1:])
    return [{'type': 'text', 'text': text} | ({extensions.CACHE_POINT: True} if name in ends else {}) for name, text in texts.items()]


def asks_for_answer(request: dict) -> bool:
    """The game side of an extension wants what just happened answered, without a line of the player."""
    return EVENT_TURN in (request.get('mantella_extra_actions') or [])


def new_events(events: list[str], rememberer, is_first: bool) -> list[str]:
    """What happened since the last line, before it goes on the next one. is_first: the talk's first line."""
    registry, context = extensions.registry(), _talk.context
    player = context.npcs_in_conversation.get_player_character() if context else None
    if not events or not player or not registry.has('dialogue_events'):
        return events
    return registry.filter('dialogue_events', events, {
        'player': player.name, 'characters': _npcs(context), 'world_id': context.world_id, 'game_days': game_days(),
        'summaries': SummariesView(rememberer), 'is_first': is_first})


def is_over_limit(client, messages) -> bool:
    """An extension can keep talks shorter than the AI model could take. The system prompt does not count."""
    limit = extensions.registry().filter('conversation_limit', 0)
    if not limit or len(messages) < 2:
        return False
    return client.get_count_tokens(messages) - client.get_count_tokens([messages[0]]) > limit


def lines_kept(client, share_of_context: float) -> float:
    """The share of the model's context that stays as whole lines when a long talk is trimmed. An extension's limit
    can be far below what a large model takes: the lines kept must fit it, or the talk stays too long for ever."""
    limit = extensions.registry().filter('conversation_limit', 0)
    return min(share_of_context, limit * SHARE_KEPT / client.token_limit) if limit else share_of_context


# ---------------------------------------------------------------- memory

class SummariesView:
    """Mantella's memory (src.remember.summaries) in the form the extensions know: threads are asked for with the people
    in the talk. Everything else is passed on."""

    def __init__(self, summaries):
        self.real = summaries

    def __getattr__(self, name: str) -> Any:
        return getattr(self.real, name)

    def get_threads_for_summarization(self, messages, npcs_in_conversation) -> dict:
        return self.real.get_threads_for_summarization(messages, self.real.get_character_lookup_dict(messages, npcs_in_conversation))


def saves_memory() -> bool:
    return extensions.registry().has('summarize')


def _npcs(context) -> list:
    return [c for c in context.npcs_in_conversation.get_all_characters() if not c.is_player_character]


def _person(character) -> tuple[str, str]:
    return character.name, character.ref_id


def memory_of(summaries, character, world_id: str, newest: bool = False) -> str | None:
    """What an extension remembers of this person, or None when it has nothing.
    newest: read again, with what was saved a moment ago."""
    if not extensions.registry().has('memory_text'):
        return None
    with _talk.lock:
        if not _talk.runs_in(world_id):  # NPC Initiative and NPC Events ask between talks, also in another save
            return _ask_memories(summaries, [character], world_id, peek=True).get(_person(character))
        people = _npcs(_talk.context)
        together = tuple(sorted(map(_person, people)))
        if newest or _person(character) not in together:
            return _memory_beside_talk(summaries, character, world_id, newest)
        if _talk.memories_for != together:
            _talk.memories = _ask_memories(summaries, people, world_id)
            _talk.memories_for = together
        return _talk.memories.get(_person(character))


def _memory_beside_talk(summaries, character, world_id: str, newest: bool) -> str | None:
    """For someone who only stands nearby, or just saved: the talk's own state is left alone (peek)."""
    key = _person(character)
    if newest or key not in _talk.nearby:
        _talk.nearby[key] = _ask_memories(summaries, [character], world_id, peek=True).get(key, '')
    return _talk.nearby[key] or None


def _ask_memories(summaries, people: list, world_id: str, peek: bool = False) -> dict[tuple, str]:
    pieces: dict[tuple, str] = {}
    extensions.registry().filter('memory_text', '', {
        'characters': people, 'world_id': world_id, 'summaries': SummariesView(summaries),
        'game_days': game_days() if _talk.context and _talk.context.world_id == world_id else None,
        'pieces': pieces, 'peek': peek})
    return pieces


def note_shares(pending_shares: list[tuple[str, str, str]]) -> None:
    """Who tells whom about this talk: the extension that saves the talk passes it on too."""
    _talk.shares = list(pending_shares)


def saved_by_extension(summaries, messages, people: list, npcs_in_conversation, world_id: str, is_reload: bool) -> dict[str, str] | None:
    """Lets an extension save this talk into its own memory. Returns what each person remembers now, or None when
    Mantella has to save it. people: everyone who heard some of it, also who left. is_reload: the talk goes on afterwards."""
    if not saves_memory():
        return None
    _save_kept_talks(summaries)
    npcs = [c for c in people if not c.is_player_character]
    failed: list[str] = []
    shares, _talk.shares = _talk.shares, []
    ctx = {'messages': messages, 'npcs_to_summarize': npcs, 'npcs_in_conversation': _WithPlayer(npcs_in_conversation, _player_name()),
           'world_id': world_id, 'is_reload': is_reload, 'departed': False, 'pending_shares': shares,
           'end_timestamp': game_days(), 'is_radiant': not _player_name(), 'client': getattr(summaries, '_Summaries__client', None),
           'summaries': SummariesView(summaries), 'failed': failed}
    if not any(extensions.registry().collect('summarize', ctx)):
        return None
    if failed:
        _keep_talk(ctx)
    with _talk.lock:
        _forget_memories()
        _talk.is_over = not is_reload
    return {npc.name: memory_of(summaries, npc, world_id, newest=True) or '' for npc in npcs if npc.name not in failed}


def _keep_talk(ctx: dict) -> None:
    """A talk the AI model or a locked file kept from being saved: tried again when the next one is saved."""
    memories_log.error(f"This talk could not be saved for {', '.join(ctx['failed'])} yet. The AI model did not answer, or their "
                       "file is locked. It is saved with the next talk, while Mantella stays open")
    still = [npc for npc in ctx['npcs_to_summarize'] if npc.name in ctx['failed']]
    # 'departed': saved as a talk that ended for them, without touching the talk that runs now
    _talk.unsaved = (_talk.unsaved + [dict(ctx, npcs_to_summarize=still, is_reload=True, departed=True, pending_shares=[])])[-MOST_UNSAVED:]


def _save_kept_talks(summaries) -> None:
    while _talk.unsaved:
        ctx = dict(_talk.unsaved[0], failed=[], summaries=SummariesView(summaries))
        extensions.registry().collect('summarize', ctx)
        if ctx['failed']:
            return  # still no answer: the rest would only wait as long again
        del _talk.unsaved[0]
        memories_log.info(f"Saved an earlier talk for {', '.join(npc.name for npc in ctx['npcs_to_summarize'])}")


def _player_name() -> str:
    player = _talk.context.npcs_in_conversation.get_player_character() if _talk.context else None
    return player.name if player else ''


class _WithPlayer:
    """The people a talk is saved for, plus the player's name: Mantella leaves the player out of that list."""

    def __init__(self, characters, player_name: str):
        self.real = characters
        self.player_name = player_name

    def __getattr__(self, name: str) -> Any:
        return getattr(self.real, name)

    def get_player_name(self) -> str:
        return self.real.get_player_name() or self.player_name

    def get_all_characters(self) -> list:
        return self.real.get_all_characters()


def ai_client(config, summary: bool = False):
    """A client of its own for an extension's questions: the model that talks, or the one that writes memories."""
    from src.llm.llm_client import LLMClient  # here: both need this package's client_base first
    from src.llm.summary_client import SummaryLLMCLient
    return (SummaryLLMCLient if summary else LLMClient)(config, *KEY_FILES)


# ---------------------------------------------------------------- web pages

_game_fn = lambda: None  # answers Mantella's GameStateManager, or None before the game has connected


def reload_characters() -> None:
    """An extension changed someone's bio or voice: it counts from the next talk on. Before the game has connected there
    is nothing to do, the list is read then."""
    manager = _game_fn()
    if manager is not None:
        manager.game.reload_characters()


class ExtensionRoutes:
    """The web pages extensions add to Mantella's own server."""

    def __init__(self, config, game_fn):
        global _game_fn
        self.config = config
        self.game_fn = _game_fn = game_fn

    def add_route_to_server(self, app) -> None:
        for name, add_routes in extensions.registry().hook_fns('http_routes'):
            try:
                add_routes(app, self.config, self.game_fn)
            except Exception as e:  # a broken extension page must not stop Mantella from starting
                log.error(f"Extension '{name}' could not add its web page: {e}", exc_info=True)
