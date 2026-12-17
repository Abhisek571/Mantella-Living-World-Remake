"""A request of Mantella (OpenAI style) as Anthropic's Messages API takes it, with its cache points.

The order the model reads is: actions, system prompt, talk. Anthropic caches whole beginnings of that, at most four per
request, so what stays the same from line to line comes first and everything that is true for one line only comes after
the last cache point: the place and time, a picture, and the notes an extension adds to the newest line.

Text parts marked CACHE_POINT or ONLY_NOW (src.extensions) say where those places are.
"""
import json
import re
from typing import Any

from src.extensions import CACHE_POINT, ONLY_NOW

MAX_CACHE_POINTS = 4  # Anthropic's limit
CHARS_PER_TOKEN = 3  # counted high, so that a beginning is only called too short when it surely is
# The shortest beginning (tokens) each model caches. The longest matching start of a model's name wins; others: 1024
CACHE_MINIMUM = {
    'claude-opus-5': 512, 'claude-fable': 512, 'claude-mythos': 512, 'claude-sonnet-5-5': 512, 'claude-haiku-5-5': 512,
    'claude-sonnet-5': 1024, 'claude-opus-4-7': 2048, 'claude-opus-4-6': 4096, 'claude-opus-4-5': 4096, 'claude-haiku-4-5': 4096,
}
DEFAULT_CACHE_MINIMUM = 1024
SHORT, LONG = {'type': 'ephemeral'}, {'type': 'ephemeral', 'ttl': '1h'}  # 5 minutes, each use starts them again

DEFAULT_MAX_TOKENS = 5000  # as Mantella's own settings have it
ROOM_TO_THINK = 1024  # the least max_tokens for a model that thinks first: its thoughts count too
NATIVE_PARAMS = ('max_tokens', 'thinking', 'output_config', 'metadata', 'service_tier')
THINKS_BY_DEFAULT = ('claude-sonnet-5', 'claude-opus-5', 'claude-haiku-5', 'claude-fable', 'claude-mythos')
ALWAYS_THINKS = ('claude-opus-5-5', 'claude-fable', 'claude-mythos')
TAKES_NO_EFFORT = ('claude-haiku-4', 'claude-sonnet-4-5')
# Asked to let another Claude go on when a safety check stops the reply; the other models have no such thing
HAS_FALLBACK = ('claude-sonnet-5-5', 'claude-opus-5', 'claude-fable-5-1', 'claude-fable-5-2')
FALLBACK_BETA = 'server-side-fallback-2026-07-01'

THOUGHT = '<<thought '  # Mantella sends an NPC's thoughts with their last replies only, and takes them out later
# Lines of a system prompt with the hour, the weather or the place: they change during a talk
SCENE_LINE = re.compile(r'^[ \t]*(?:- )?((?:The time is |(?:Current )?(?:time|weather): |Current location: |The weather )[^\n]+)\n?', re.I | re.M)
NAMES_AT_HAND = ' Available: '  # Mantella ends an action's description with the people in reach
NOBODY_AT_HAND = ' No entities available.'
GO_ON = 'Go on.'


def by_model(table: dict[str, Any], model: str, default: Any = None) -> Any:
    """The value of the longest key the model's name starts with, so a dated name gets what its family has."""
    found = [start for start in table if model.startswith(start)]
    return table[max(found, key=len)] if found else default


def build_request(model: str, openai_messages: list[dict], params: dict[str, Any], stream: bool) -> tuple[dict, list[str]]:
    """(the request's body, the beta features it uses). params: Mantella's LLM parameters, "tools" among them. Only
    replies to the player and requests with actions are cached: the others are asked once, and writing costs extra."""
    fields = _fields(model, params)
    system, system_points = _system_blocks(openai_messages)
    messages, only_now = _talk(openai_messages)
    if not messages:  # everything stands in the system prompt: the API wants a line to answer
        messages, system, system_points = [{'role': 'user', 'content': system or [_text(GO_ON)]}], [], []
    tools, notes = _tools(params.get('tools'))
    body = {'model': model, 'max_tokens': fields.pop('max_tokens'), 'stream': stream}
    if stream or tools:
        if scene := _take_scene(system):
            notes = [scene] + notes
            system = [block for block in system if block['text']]
            system_points = [block for block in system_points if block['text']] or system[-1:]
        _place_cache_points(model, tools, system, system_points, messages, only_now)
    messages[-1]['content'] += [_text(note) for note in notes]
    if system:
        body['system'] = system
    if tools:
        body['tools'] = tools
        if params.get('tool_choice') == 'none':
            body['tool_choice'] = {'type': 'none'}
    betas = []
    if model.startswith(HAS_FALLBACK):
        body['fallbacks'] = 'default'
        betas.append(FALLBACK_BETA)
    return body | fields | {'messages': messages}, betas


# ---------------------------------------------------------------- settings

def _fields(model: str, params: dict[str, Any]) -> dict[str, Any]:
    """The LLM parameters the Messages API has. temperature, top_p and the like are left out: it refuses them."""
    extra = params.get('extra_body') if isinstance(params.get('extra_body'), dict) else {}
    fields = {name: value for source in (extra, params) for name, value in source.items() if name in NATIVE_PARAMS}
    fields['max_tokens'] = params.get('max_completion_tokens') or fields.get('max_tokens') or DEFAULT_MAX_TOKENS
    stop = params.get('stop') or params.get('stop_sequences') or []
    stop = [text for text in ([stop] if isinstance(stop, str) else stop) if text.strip()]  # blanks alone are refused
    if stop:
        fields['stop_sequences'] = stop
    _fit_thinking(model, fields, params.get('reasoning_effort'), extra.get('reasoning'))
    return fields


def _fit_thinking(model: str, fields: dict, effort: str | None, openrouter: Any) -> None:
    """Newer models think before they answer, which takes time and counts toward max_tokens. They think as little as
    possible unless the parameters ask for more, and not at all when those switch it off (also in OpenRouter's words)."""
    thinking, output = fields.get('thinking') or {}, dict(fields.get('output_config') or {})
    openrouter = openrouter if isinstance(openrouter, dict) else {}
    effort = output.get('effort') or effort or openrouter.get('effort')
    is_off = effort == 'none' or openrouter.get('enabled') is False or thinking.get('type') in ('disabled', 'between_tools')
    effort = 'low' if effort == 'minimal' else None if effort == 'none' else effort
    if is_off:
        fields.pop('thinking', None)
        if not model.startswith(ALWAYS_THINKS):
            fields['thinking'] = {'type': 'between_tools' if model.startswith('claude-sonnet-5-5') else 'disabled'}
            effort = 'high' if effort in ('xhigh', 'max') else effort  # more is refused without thinking
    if effort is None and model.startswith(THINKS_BY_DEFAULT):
        effort = 'low'
    if effort and not model.startswith(TAKES_NO_EFFORT):
        output['effort'] = effort
    fields.pop('output_config', None)
    if output:
        fields['output_config'] = output
    if model.startswith(THINKS_BY_DEFAULT) and (fields.get('thinking') or {}).get('type', 'adaptive') == 'adaptive':
        fields['max_tokens'] = max(fields['max_tokens'], ROOM_TO_THINK)


# ---------------------------------------------------------------- messages

def _text(text: str) -> dict:
    return {'type': 'text', 'text': text}


def _parts(content: Any) -> list[dict]:
    """A message's content as a list of OpenAI-style parts, without empty texts (the API refuses those)."""
    parts = content if isinstance(content, list) else [_text(str(content or ''))]
    parts = [part if isinstance(part, dict) else _text(str(part)) for part in parts]
    return [part for part in parts if part.get('type') != 'text' or part.get('text', '').strip()]


def _block(part: dict) -> dict:
    if part.get('type') != 'image_url':
        return _text(part.get('text', ''))
    url = part['image_url']['url']
    if not url.startswith('data:'):
        return {'type': 'image', 'source': {'type': 'url', 'url': url}}
    kind, data = url[len('data:'):].split(';base64,', 1)
    return {'type': 'image', 'source': {'type': 'base64', 'media_type': kind, 'data': data}}


def _is_system(message: dict) -> bool:
    return message.get('role') in ('system', 'developer')


def _opening(openai_messages: list[dict]) -> int:
    """How many messages at the start make up the system prompt."""
    return next((i for i, message in enumerate(openai_messages) if not _is_system(message)), len(openai_messages))


def _system_blocks(openai_messages: list[dict]) -> tuple[list[dict], list[dict]]:
    """(the system prompt in blocks, those of them a cache point can go after)"""
    parts = [part for message in openai_messages[:_opening(openai_messages)] for part in _parts(message.get('content'))]
    blocks = [_text(part['text']) for part in parts]
    return blocks, [block for block, part in zip(blocks, parts) if part.get(CACHE_POINT)] or blocks[-1:]


def _talk(openai_messages: list[dict]) -> tuple[list[dict], list[dict]]:
    """(the messages of the talk, the blocks in them that are there for this reply only). A system message in the middle
    (someone joined or left) stays where it is, as a line the player's side says: put into the system prompt it would
    change everything after it."""
    messages: list[dict] = []
    only_now: list[dict] = []

    def add(role: str, blocks: list[dict]) -> None:
        if messages and messages[-1]['role'] == role:
            messages[-1]['content'] += blocks
        elif blocks:
            messages.append({'role': role, 'content': blocks})

    newest_line = max((i for i, message in enumerate(openai_messages) if message.get('role') == 'user'), default=-1)
    for i, message in enumerate(openai_messages[_opening(openai_messages):], _opening(openai_messages)):
        parts = _parts(message.get('content'))
        blocks = [_block(part) for part in parts]
        # a picture goes with one reply, and so does what Mantella adds after the newest line (its decensor text)
        only_now += [block for block, part in zip(blocks, parts) if part.get(ONLY_NOW) or block['type'] == 'image' or i > newest_line]
        add('assistant' if message.get('role') == 'assistant' else 'user', blocks)
    if messages and messages[0]['role'] != 'user':
        messages.insert(0, {'role': 'user', 'content': [_text('...')]})
    if messages and messages[-1]['role'] == 'assistant':  # it can not be asked to finish a line it has begun
        only_now.append(_text(GO_ON))
        add('user', only_now[-1:])
    return messages, only_now


def _take_scene(system: list[dict]) -> str:
    """Takes the lines with the hour, weather and place out of the system prompt, for the newest line. Left inside, the
    whole prompt would have to be written to the cache again with every hour of the game."""
    found: list[str] = []
    for block in system:
        found += SCENE_LINE.findall(block['text'])
        block['text'] = SCENE_LINE.sub('', block['text']).strip()
    return f"(The scene now. {' '.join(line.strip() for line in found)})" if found else ''


def _tools(tools: list[dict] | None) -> tuple[list[dict], list[str]]:
    """(the actions in the API's form, always in the same order; a line with the names that can be used in them now).
    Those names change whenever someone walks by, and the actions are the very first thing the model reads."""
    converted, names = [], []
    for tool in json.loads(json.dumps(tools or [])):
        function = tool['function']
        schema = function.get('parameters') or {'type': 'object', 'properties': {}}
        for parameter, about in (schema.get('properties') or {}).items():
            about_text, has_names, at_hand = f" {about.get('description') or ''}".rpartition(NAMES_AT_HAND)
            if has_names:
                about['description'] = about_text.strip()
                names.append(f"{function['name']}.{parameter}: {at_hand}")
            elif about.get('description'):
                about['description'] = about['description'].removesuffix(NOBODY_AT_HAND)
        converted.append({'name': function['name'], 'description': function.get('description') or '', 'input_schema': schema})
    converted.sort(key=lambda tool: tool['name'])
    return converted, [f"(Names you can use in actions now: {'; '.join(names)}.)"] if names else []


# ---------------------------------------------------------------- cache points

def _place_cache_points(model: str, tools: list[dict], system: list[dict], system_points: list[dict], messages: list[dict],
                        only_now: list[dict]) -> None:
    """Marks up to four blocks, the most useful first: the talk so far, the parts of the system prompt, the actions, the
    last reply. A beginning too short for the model's cache only gets a mark nothing else needs."""
    minimum = by_model(CACHE_MINIMUM, model, DEFAULT_CACHE_MINIMUM) * CHARS_PER_TOKEN
    read = len(json.dumps(tools, ensure_ascii=False)) if tools else 0
    wanted, too_short = [], []
    if tools:
        (wanted if read >= minimum else too_short).append(tools[-1])
    in_system = []
    for block in system:
        read += len(block['text'])
        if any(block is point for point in system_points):
            (in_system if read >= minimum else too_short).append(block)
    talk, spare = _talk_points(messages, only_now)
    # what every NPC shares, the actions and the first of several parts, stays for an hour: the next NPC reads it too.
    # The longer ones have to come first, and these do
    shared = tools[-1:] + (system_points[:1] if len(system_points) > 1 else [])
    for block in (talk + in_system + wanted + spare + too_short)[:MAX_CACHE_POINTS]:
        block['cache_control'] = dict(LONG if any(block is one for one in shared) else SHORT)


def _talk_points(messages: list[dict], only_now: list[dict]) -> tuple[list[dict], list[dict]]:
    """(the blocks the next request of this talk will find again, one to fall back on). Mantella takes an NPC's thoughts
    out of older replies, so a reply with thoughts and all after it will read differently: the point goes before it."""
    stays: list[tuple[str, dict]] = []
    for role, block in ((message['role'], block) for message in messages for block in message['content']):
        if any(block is one for one in only_now):
            break
        stays.append((role, block))
    replies = [i for i, (role, _) in enumerate(stays) if role == 'assistant']
    with_thoughts = [i for i in replies if THOUGHT in stays[i][1]['text']]
    newest = [stays[-1][1]] if stays else []
    if not with_thoughts:
        return newest, [stays[replies[-1]][1]] if replies and stays[replies[-1]][1] is not newest[0] else []
    before = [stays[with_thoughts[0] - 1][1]]  # a talk starts with the player's side, so there is one
    were_taken_out = with_thoughts[0] > replies[0]
    return before if were_taken_out else newest + before, []


def cache_points(body: dict) -> list[str]:
    """Where the cache points are, in reading order, for tests and the log: 'tools', 'system 1', 'message 3'."""
    found = ['tools'] if any('cache_control' in tool for tool in body.get('tools', [])) else []
    found += [f'system {i}' for i, block in enumerate(body.get('system', []), 1) if 'cache_control' in block]
    return found + [f'message {i}' for i, message in enumerate(body['messages'], 1) for block in message['content'] if 'cache_control' in block]
