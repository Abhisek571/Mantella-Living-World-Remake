"""Claude straight from Anthropic, through its Messages API with prompt caching (see anthropic_request).

Client and AsyncClient stand in for the openai package's clients where ClientBase talks to Anthropic: the same
chat.completions.create with the same answers, pieces and error classes, so the rest of Mantella sees no difference.
The key is only ever in the headers of the request that is sent: not in an error, a log line or anything kept in one.
"""
import asyncio
import json
import time
from types import SimpleNamespace
from typing import Any, AsyncIterator
from urllib.parse import urlparse

import httpx
from openai import (APIConnectionError, APIError, APIStatusError, APITimeoutError, AuthenticationError, BadRequestError, InternalServerError,
                    NotFoundError, PermissionDeniedError, RateLimitError)

from src.llm.anthropic_request import build_request, by_model
from src.logs.log_topic import LogTopic
from src.logs.topic_logger import get_topic_logger

log = get_topic_logger(LogTopic.AI_REPLIES)

SERVICE = 'Claude (Anthropic)'
OTHER_NAMES = ('claude(anthropic)', 'anthropic', 'claude')  # as a character's file may call it
KEY_FILE = 'ANTHROPIC_SECRET_KEY.txt'
KEYS_PAGE = 'https://platform.claude.com/settings/keys'
ADDRESS = 'https://api.anthropic.com/v1'
API_VERSION = '2026-10-21'

ATTEMPTS = 3
FIRST_WAIT = 1.0  # seconds before the second try; the next wait is twice as long
LONGEST_WAIT = 8.0  # a service that asks for more is not waited for: the Fallback Model can answer by then
WORTH_A_RETRY = (408, 429)  # and every 5xx
SPEND_LIMIT = 'enforced_spend_limit_reached'

DEFAULT_MODEL = 'claude-sonnet-5-5'
CONTEXT = 1_000_000
# Offered when Anthropic's own list can not be asked for (no key yet, no internet): name -> context
KNOWN_MODELS = {DEFAULT_MODEL: CONTEXT, 'claude-opus-5-5': CONTEXT, 'claude-haiku-5-5': CONTEXT, 'claude-fable-5-2': CONTEXT,
                'claude-sonnet-5': CONTEXT, 'claude-opus-5': CONTEXT, 'claude-opus-4-8': CONTEXT, 'claude-sonnet-4-6': CONTEXT,
                'claude-haiku-4-5': 200_000}
# Dollars per million tokens: (new, written to the cache for 5 minutes, read from it, reply). For an hour, writing costs twice the new price
PRICES = {
    'claude-sonnet-5-5': (2.00, 2.50, 0.10, 10.00), 'claude-sonnet-5': (2.00, 2.50, 0.20, 10.00), 'claude-sonnet-4-6': (3.00, 3.75, 0.30, 15.00),
    'claude-opus-5-5': (4.00, 5.00, 0.20, 20.00), 'claude-opus-5': (5.00, 6.25, 0.50, 25.00), 'claude-opus-4-8': (5.00, 6.25, 0.50, 25.00),
    'claude-haiku-5-5': (0.10, 0.125, 0.01, 0.50), 'claude-haiku-4-5': (1.00, 1.25, 0.10, 5.00),
    'claude-fable-5-2': (8.00, 10.00, 0.20, 40.00), 'claude-fable-5-1': (10.00, 12.50, 0.25, 50.00),
}
LIST_SECONDS = 10
MOST_MODELS = 1000  # in one answer, the most the API allows
LIST_KEPT_SECONDS = 300  # the settings page asks once per model box


class NoCreditError(APIStatusError):
    """The key is right, but the account can not pay for the request."""


ERRORS = {400: BadRequestError, 401: AuthenticationError, 402: NoCreditError, 403: PermissionDeniedError, 404: NotFoundError, 429: RateLimitError}
WHAT_TO_DO = {
    AuthenticationError: f'Anthropic refused the key. Make one at {KEYS_PAGE} and save it again on the settings page',
    NoCreditError: 'The Anthropic account has no credit left, or reached its spending limit. Add credit at https://platform.claude.com/settings/billing',
    PermissionDeniedError: 'The Anthropic account may not use this',
    NotFoundError: 'Anthropic does not know this model. Pick another one',
    RateLimitError: 'Anthropic says: too many requests at once',
    InternalServerError: 'Anthropic has a problem of its own right now',
}


def is_service(name: Any) -> bool:
    return str(name or '').strip().lower().replace(' ', '').replace('-', '') in OTHER_NAMES


def is_anthropic(address: Any) -> bool:
    """Any way of writing Anthropic's own address, also one typed in as an own service."""
    return urlparse(str(address or '').strip()).hostname == 'api.anthropic.com'


# ---------------------------------------------------------------- errors

def _request(path: str = '/messages') -> httpx.Request:
    """The request an error names: without headers, so without the key."""
    return httpx.Request('POST', ADDRESS + path)


def _headers(key: str, betas: list[str] = ()) -> dict[str, str]:
    """Refuses a key that can not be one before the HTTP package does: its error text would quote it."""
    if not key or not key.isascii() or not key.isprintable() or ' ' in key:
        raise _status_error(401, {'message': 'the saved text is not a key'})
    return {'x-api-key': key, 'anthropic-version': API_VERSION} | ({'anthropic-beta': ','.join(betas)} if betas else {})


def _error_in(answer: httpx.Response) -> dict:
    """What the API says went wrong, without the key should it be quoted, or {} for a page of something in between."""
    try:
        error = json.loads(answer.text.replace(answer.request.headers['x-api-key'], '(your key)')).get('error')
    except (ValueError, AttributeError):
        return {}
    return error if isinstance(error, dict) else {}


def _status_error(status: int, error: dict) -> APIStatusError:
    """The openai package's error for this status, in words the player can do something with."""
    said = str(error.get('message') or f'status {status}')
    kind = ERRORS.get(status, InternalServerError if status >= 500 else APIStatusError)
    if _is_about_money(error) or (status == 400 and 'credit balance' in said):  # an account without credit answers with a plain 400
        kind = NoCreditError
    words = WHAT_TO_DO.get(kind)
    return kind(f'{words} ({said})' if words else f'Anthropic did not take the request: {said}',
                response=httpx.Response(status, request=_request()), body={'type': error.get('type')})


def _is_about_money(error: dict) -> bool:
    return error.get('type') == 'billing_error' or (error.get('details') or {}).get('error_code') == SPEND_LIMIT


def _transport_error(error: httpx.TransportError) -> APIConnectionError:
    """The same without the original error, which holds the request with its headers."""
    if not isinstance(error, httpx.TimeoutException):
        return APIConnectionError(message=f'Anthropic could not be reached ({type(error).__name__}). Are you online?', request=_request())
    timeout = APITimeoutError(request=_request())
    timeout.__cause__ = type(error)('timed out', request=_request())  # ClientBase looks here whether it was the connection
    return timeout


def _wait_before_retry(attempt: int, answer: httpx.Response | None, error: APIError) -> float | None:
    """Seconds until the next try, None when it is not worth one."""
    took_all_the_time = isinstance(error, APITimeoutError) and not isinstance(error.__cause__, httpx.ConnectTimeout)
    if attempt >= ATTEMPTS - 1 or took_all_the_time or isinstance(error, NoCreditError):
        return None
    if answer is None:
        return FIRST_WAIT * 2 ** attempt
    if answer.status_code < 500 and answer.status_code not in WORTH_A_RETRY:
        return None
    try:
        asked_for = float(answer.headers.get('retry-after', 0))
    except ValueError:  # a date
        asked_for = 0
    return max(asked_for, FIRST_WAIT * 2 ** attempt) if asked_for <= LONGEST_WAIT else None


# ---------------------------------------------------------------- answers

class _Reply:
    """Puts one streamed reply together."""

    def __init__(self, model: str):
        self.model = model
        self.usage: dict = {}
        self.stop_reason = None
        self.stop_sequence = None
        self.calls: dict[int, dict] = {}  # by block: the actions, whose arguments arrive in pieces
        self.has_text = False

    def take(self, event: dict) -> str:
        """The text to speak in this event, '' if none."""
        kind = event.get('type')
        if kind == 'error':
            error = event.get('error') or {}
            raise APIError(f"Anthropic broke off the reply: {error.get('message') or error.get('type')}", _request(), body={'type': error.get('type')})
        if kind == 'message_start':
            self.usage = dict(event['message'].get('usage') or {})
        elif kind == 'message_delta':
            self.stop_reason = event['delta'].get('stop_reason') or self.stop_reason
            self.stop_sequence = event['delta'].get('stop_sequence') or self.stop_sequence
            self.usage |= {name: value for name, value in (event.get('usage') or {}).items() if value is not None}
        elif kind == 'content_block_start':
            block = event['content_block']
            if block['type'] == 'tool_use':
                self.calls[event['index']] = {'id': block['id'], 'name': block['name'], 'arguments': ''}
            elif block['type'] == 'fallback':  # another Claude goes on: the actions of the one that stopped do not count
                self.calls.clear()
        elif kind == 'content_block_delta':
            delta = event['delta']
            if delta['type'] == 'input_json_delta' and event['index'] in self.calls:
                self.calls[event['index']]['arguments'] += delta['partial_json']
            elif delta['type'] == 'text_delta':
                self.has_text = self.has_text or bool(delta['text'].strip())
                return delta['text']
        return ''

    def tool_calls(self) -> list:
        """The actions picked, once the reply is over."""
        log_usage(self.model, self.usage)
        calls = [self.calls[index] for index in sorted(self.calls)]
        return _checked_calls(calls, self.stop_reason, self.has_text, self.stop_sequence)


def _checked_calls(calls: list[dict], stop_reason: str | None, has_text: bool, stop_sequence: str | None = None) -> list:
    """The actions in the openai package's form. One that was cut off is left out, and all of a reply Claude declined."""
    if stop_reason == 'refusal':
        if not has_text:  # the Fallback Model can still answer
            raise APIError('Claude declined to answer this', _request(), body={'type': 'refusal'})
        log.warning('Claude broke off this reply: it declined to go on')
        calls = []
    if not has_text and not calls and stop_reason != 'refusal':  # the NPC says nothing: why, for the next time it happens
        log.warning(f"Claude's reply was empty (stop reason {stop_reason}" + (f", at the stop sequence {stop_sequence!r}" if stop_sequence else '') + ')')
    if stop_reason == 'max_tokens':
        log.warning('The reply used up all of max_tokens' + ('' if has_text else ' before a word was said') + '. Raise max_tokens in the LLM parameters if this repeats')
        calls = calls[:-1]
    return [SimpleNamespace(index=i, id=call['id'], type='function', function=SimpleNamespace(name=call['name'], arguments=call['arguments'] or '{}'))
            for i, call in enumerate(calls)]


def _piece(text: str | None = None, tool_calls: list | None = None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text, tool_calls=tool_calls))])


def _whole(model: str, message: dict) -> SimpleNamespace:
    """A reply that was not streamed."""
    log_usage(model, message.get('usage') or {})
    blocks = message.get('content') or []
    text = ''.join(block['text'] for block in blocks if block['type'] == 'text')
    calls = [{'id': block['id'], 'name': block['name'], 'arguments': json.dumps(block['input'])} for block in blocks if block['type'] == 'tool_use']
    checked = _checked_calls(calls, message.get('stop_reason'), bool(text.strip()), message.get('stop_sequence'))
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text, tool_calls=checked))], usage=message.get('usage'))


def log_usage(model: str, usage: dict) -> None:
    read, written, new, reply = (usage.get(name) or 0 for name in (
        'cache_read_input_tokens', 'cache_creation_input_tokens', 'input_tokens', 'output_tokens'))
    log.info(f'{model}: {read} tokens read from the cache, {written} written to it, {new} new, {reply} in the reply')


def price_text(model: str) -> str:
    """For the model list, '' for a model without a known price."""
    prices = by_model(PRICES, model)
    return f' | Cost per 1M tokens: Prompt: ${prices[0]:g}. Completion: ${prices[3]:g}' if prices else ''


def cost(model: str, usage: dict) -> float | None:
    """Dollars for one reply, None for a model without a known price."""
    if (prices := by_model(PRICES, model)) is None:
        return None
    new, write, read, reply = prices
    written = usage.get('cache_creation_input_tokens') or 0
    for_an_hour = (usage.get('cache_creation') or {}).get('ephemeral_1h_input_tokens') or 0
    return ((usage.get('input_tokens') or 0) * new + (written - for_an_hour) * write + for_an_hour * 2 * new
            + (usage.get('cache_read_input_tokens') or 0) * read + (usage.get('output_tokens') or 0) * reply) / 1_000_000


# ---------------------------------------------------------------- clients

def _event(line: str) -> dict | None:
    return json.loads(line[len('data:'):]) if line.startswith('data:') else None


def _prepared(client: Any, model: str, messages: list[dict], stream: bool, params: dict) -> dict:
    """What httpx needs for one request."""
    body, betas = build_request(model, messages, params, stream)
    return {'method': 'POST', 'url': ADDRESS + '/messages', 'json': body, 'headers': _headers(client.key(), betas)}


class _Base:
    def __init__(self, key: str, timeout: httpx.Timeout, retries: bool = True):
        self.key = lambda: key  # not a field, so nothing that prints an object's fields shows it
        self.timeout, self.retries = timeout, retries
        self.chat = SimpleNamespace(completions=self)
        self.http = self._open()

    def with_options(self, max_retries: int = ATTEMPTS - 1, timeout: httpx.Timeout | None = None) -> '_Base':
        """As the openai client's: the same client with other settings, which shares the connection."""
        other = object.__new__(type(self))
        other.__dict__ |= self.__dict__ | {'timeout': timeout or self.timeout, 'retries': max_retries > 0}
        other.chat = SimpleNamespace(completions=other)
        return other

    def _wait(self, attempt: int, answer: httpx.Response | None, error: APIError) -> float:
        """Seconds to wait before another try. Raises the error when there is none."""
        wait = _wait_before_retry(attempt, answer, error) if self.retries else None
        if wait is None:
            raise error from error.__cause__
        log.info(f'{error.message}. Asking again in {wait:g} seconds')
        return wait


class Client(_Base):
    def _open(self) -> httpx.Client:
        return httpx.Client(timeout=self.timeout)

    def close(self) -> None:
        self.http.close()

    def create(self, *, model: str, messages: list[dict], timeout: httpx.Timeout | None = None, **params: Any) -> SimpleNamespace:
        request = _prepared(self, model, messages, False, params)
        for attempt in range(ATTEMPTS):
            answer = None
            try:
                answer = self.http.request(**request, timeout=timeout or self.timeout)
            except httpx.TransportError as e:
                error = _transport_error(e)
            else:
                if answer.status_code == 200:
                    return _whole(model, answer.json())
                error = _status_error(answer.status_code, _error_in(answer))
            time.sleep(self._wait(attempt, answer, error))
        raise AssertionError('the last try either answers or raises')


class AsyncClient(_Base):
    def _open(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=self.timeout)

    async def close(self) -> None:
        await self.http.aclose()

    async def create(self, *, model: str, messages: list[dict], timeout: httpx.Timeout | None = None, stream: bool = True,
                     **params: Any) -> AsyncIterator[SimpleNamespace]:
        """Opens a streamed reply. The caller gives up when its own time is over, also while this waits for another try."""
        request = self.http.build_request(**_prepared(self, model, messages, True, params), timeout=timeout or self.timeout)
        for attempt in range(ATTEMPTS):
            answer = None
            try:
                answer = await self.http.send(request, stream=True)
                if answer.status_code == 200:
                    return self._answered(model, answer, self._without_actions(model, messages, timeout, stream, params))
                await answer.aread()
            except httpx.TransportError as e:
                answer, error = None, _transport_error(e)
            else:
                error = _status_error(answer.status_code, _error_in(answer))
            await asyncio.sleep(self._wait(attempt, answer, error))
        raise AssertionError('the last try either answers or raises')

    def _without_actions(self, model: str, messages: list[dict], timeout: Any, stream: bool, params: dict) -> Any:
        """The same request without its actions, to ask again after an empty reply. None when it had no actions."""
        if not params.get('tools'):
            return None
        rest = {name: value for name, value in params.items() if name not in ('tools', 'tool_choice')}
        return lambda: self.create(model=model, messages=messages, timeout=timeout, stream=stream, **rest)

    async def _answered(self, model: str, answer: httpx.Response, again: Any) -> AsyncIterator[SimpleNamespace]:
        """The reply. When it is empty, it was seen in the game after an action: the NPC then stood silent. Asked once more
        without the actions, Claude can only answer in words."""
        said = False
        async for piece in self._pieces(model, answer):
            said = True
            yield piece
        if not said and again:
            log.warning('Claude said nothing, so it is asked once more without the actions')
            async for piece in await again():
                yield piece

    @staticmethod
    async def _pieces(model: str, answer: httpx.Response) -> AsyncIterator[SimpleNamespace]:
        reply = _Reply(model)
        try:
            async for line in answer.aiter_lines():
                event = _event(line)
                if event and (text := reply.take(event)):
                    yield _piece(text)
        except httpx.TransportError as e:
            raise _transport_error(e) from None
        finally:
            await answer.aclose()
        if calls := reply.tool_calls():
            yield _piece(tool_calls=calls)


# ---------------------------------------------------------------- models

_listed: dict[int, tuple[float, dict[str, int]]] = {}  # by the key's hash: when it was asked, {model: context}


def models(key: str | None) -> dict[str, int]:
    """{model: its context} of every Claude this key can use, newest first; the known ones when Anthropic can not be asked."""
    if not key:
        return dict(KNOWN_MODELS)
    asked_at, found = _listed.get(hash(key), (None, None))
    if asked_at is None or time.monotonic() - asked_at > LIST_KEPT_SECONDS:
        found = _listed_or_known(key)
        _listed.clear()
        _listed[hash(key)] = time.monotonic(), found
    return dict(found)


def _listed_or_known(key: str) -> dict[str, int]:
    try:
        return list_models(key)
    except APIError as e:
        log.warning(f"Anthropic's list of models could not be read, so the known ones are shown: {e.message}")
        return dict(KNOWN_MODELS)


def list_models(key: str) -> dict[str, int]:
    """Asks Anthropic now. Raises an APIError when there is no list."""
    try:
        answer = httpx.get(ADDRESS + '/models', params={'limit': MOST_MODELS}, headers=_headers(key), timeout=LIST_SECONDS)
    except httpx.TransportError as e:
        raise _transport_error(e) from None
    if answer.status_code != 200:
        raise _status_error(answer.status_code, _error_in(answer))
    try:
        found = {model['id']: model.get('max_input_tokens') or CONTEXT for model in answer.json()['data']}
    except (ValueError, KeyError, TypeError):
        found = {}
    if not found:
        raise APIError('The list of models is empty', _request(), body=None)
    return found
