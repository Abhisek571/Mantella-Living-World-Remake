"""Optional extensions: Python packages in the extensions/ folder next to Mantella.exe.

Each package's __init__.py defines register(api) and calls api.on(hook, fn) for the hooks it needs. A package that
fails to import or register is logged and skipped. With no packages, every hook leaves Mantella's own values as
they are, so requests stay exactly as without this module.

Hooks:
    filter_tools(tools, ctx) -> tools        the actions offered to the model
    system_parts(parts, ctx) -> parts        system prompt split into named parts; '__order__' sorts them and
                                             '__breakpoints_after__' names the cache points (Claude (Anthropic));
                                             other services get the parts joined in that order
    extra_user_text(ctx) -> str              text added to the newest message, after the cache point
    action_text(ctx) -> str                  the same for the separate model that only picks actions (Separate Model for
                                             Advanced Actions), which gets the talk but no other prompt; ctx['can_act'] of
                                             extra_user_text is then False: that request writes the line and picks nothing
    server_actions(tools, ctx) -> calls      action calls (OpenAI tool-call form) the extension builds itself for this
                                             reply; sent to the game before the model speaks, and the model calls none
                                             of its own on that reply; only actions in tools (all Mantella generated)
    summarize(ctx) -> bool                   True when the extension saved this conversation's memory itself;
                                             ctx['failed']: an empty list the extension adds the names of the NPCs to
                                             whose summary request failed (Mantella then keeps the talk and tries again)
    memory_text(text, ctx) -> str            the memory text put into the prompt
    dialogue_events(events, ctx) -> events   the in-game events about to go on a message, which can hold the dialogue
                                             Mantella stored from the normal menu; an extension can shorten them
    conversation_limit(tokens) -> tokens     save the memory and trim the talk once it is this long (0 = stock:
                                             90% of the model's context)
    check_actions(actions, ctx) -> actions   every talk: the actions about to go to the game, each naming the NPC who
                                             does it in its "speaker" key when known (ctx['default_speaker']: who does
                                             one that names nobody, or None); an extension can drop some
    http_routes(app, config, game_fn)        adds web pages to Mantella's own server (a FastAPI app); config is
                                             Mantella's ConfigLoader, game_fn() the GameStateManager or None
Filter hooks run in load order (folder names sorted); returning None keeps the value unchanged.
"""
# Marks on a text part of a request to Anthropic (src.llm.anthropic_request), set by src.extension_hooks:
CACHE_POINT = 'cache_point'  # what comes up to here stays the same for a while
ONLY_NOW = 'only_now'  # said for this reply only, it is not there the next time

import importlib.util
import os
import sys
import threading
import types
from collections import deque
from typing import Any, Callable

from src import utils
from src.logs.log_topic import LogTopic
from src.logs.topic_logger import get_topic_logger

logger = get_topic_logger(LogTopic.STARTUP)

EXTENSIONS_DIR = 'extensions'
HOOKS = ('filter_tools', 'system_parts', 'extra_user_text', 'action_text', 'server_actions', 'summarize', 'memory_text', 'dialogue_events', 'conversation_limit', 'check_actions', 'http_routes')
USAGE_LOG_SIZE = 200


class Api:
    """What an extension's register(api) receives."""

    def __init__(self, registry: 'Registry', name: str):
        self._registry = registry
        self.name = name

    def on(self, hook: str, fn: Callable) -> None:
        if hook not in HOOKS:
            raise ValueError(f"unknown hook '{hook}' (known: {', '.join(HOOKS)})")
        self._registry._hooks.setdefault(hook, []).append((self.name, fn))

    def usage_log(self) -> list[dict]:
        """Token use per reply, oldest first: {time, npc, cache_read, cache_write, uncached, output, model, cost}.
        npc holds every NPC in the talk, comma separated, since one reply can switch speakers in a group."""
        return list(self._registry._usage)


class Registry:
    """The loaded extensions: their hooks, and what they may know about the reply being made."""

    def __init__(self):
        self.names: list[str] = []
        self._hooks: dict[str, list[tuple[str, Callable]]] = {}
        self._usage: deque = deque(maxlen=USAGE_LOG_SIZE)
        self.speaking: str = ''  # the NPCs in the talk being answered, for the usage log
        # their base ids as the Hub names npc/<id>.json (6 hex digits, upper case, no 0x), e.g. ['013489'];
        # set before each reply's request, so an extension has the speakers before the game writes its speaker file
        self.speaking_ids: list[str] = []
        self.speaking_self_named: list[str] = []  # those of them who speak of themselves by name ("J'zargo is tired")
        self._answering = threading.local()
        # group talks: who heard the player's last line, set when it arrives (src.conversation.earshot.hearing):
        # {'addressee': name or None, 'whisper': bool, 'heard_by': [names], 'not_heard': [names]}; None outside them
        self.hearing: dict | None = None

    @property
    def answering(self) -> str:
        return getattr(self._answering, 'base_id', '')

    @answering.setter
    def answering(self, base_id: str) -> None:
        self._answering.base_id = base_id

    def only_speaker(self) -> str:
        """The base id of the one person this reply is for, '' when several may speak. Kept per thread: a reply is
        built on a thread of its own, and work beside it sees everybody."""
        return self.answering

    def api_for(self, name: str) -> Api:
        return Api(self, name)

    def has(self, hook: str) -> bool:
        return bool(self._hooks.get(hook))

    def hook_fns(self, hook: str) -> list[tuple[str, Callable]]:
        """(extension name, fn) pairs in load order, for callers that need their own error handling."""
        return list(self._hooks.get(hook, []))

    def _call(self, name: str, hook: str, fn: Callable, *args) -> Any:
        try:
            return fn(*args)
        except Exception as e:
            logger.warning(f"Extension '{name}' failed in {hook}: {e}")
            return None

    def filter(self, hook: str, value: Any, *args) -> Any:
        """Passes value through every registered fn(value, *args) in load order; None keeps it."""
        for name, fn in self._hooks.get(hook, []):
            result = self._call(name, hook, fn, value, *args)
            if result is not None:
                value = result
        return value

    def collect(self, hook: str, *args) -> list:
        """Calls every registered fn(*args); returns the non-empty results in load order."""
        results = []
        for name, fn in self._hooks.get(hook, []):
            result = self._call(name, hook, fn, *args)
            if result:
                results.append(result)
        return results

    def record_usage(self, entry: dict) -> None:
        self._usage.append({'npc': self.speaking, **entry})


def load_all(root: str) -> Registry:
    """Imports each root/<name>/__init__.py that defines register(api), in name order."""
    registry = Registry()
    if not os.path.isdir(root):
        return registry
    # parent package, so an extension can import its own modules relatively (from . import helper)
    parent = types.ModuleType('mantella_extensions')
    parent.__path__ = [os.path.abspath(root)]
    sys.modules['mantella_extensions'] = parent
    for name in sorted(os.listdir(root)):
        init = os.path.join(root, name, '__init__.py')
        if not os.path.isfile(init):
            continue
        module_name = f'mantella_extensions.{name}'
        try:
            spec = importlib.util.spec_from_file_location(module_name, init, submodule_search_locations=[os.path.join(root, name)])
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
            register = getattr(module, 'register', None)
            if not callable(register):
                sys.modules.pop(module_name, None)
                logger.warning(f"Extension '{name}' has no register(api); skipped")
                continue
            before = {hook: len(fns) for hook, fns in registry._hooks.items()}
            try:
                register(registry.api_for(name))
            except Exception:
                # drop whatever it registered before failing
                for hook, fns in registry._hooks.items():
                    del fns[before.get(hook, 0):]
                raise
            registry.names.append(name)
            logger.info(f"Extension loaded: {name}")
        except Exception as e:
            sys.modules.pop(module_name, None)
            logger.warning(f"Extension '{name}' could not be loaded and was skipped: {e}")
    return registry


_registry: Registry | None = None
_loading = threading.RLock()


def registry() -> Registry:
    """The extensions next to Mantella.exe, loaded on first use."""
    global _registry
    if _registry is None:
        with _loading:  # the game's first request and the web page can ask at the same time
            if _registry is None:
                _registry = load_all(os.path.join(utils.resolve_path(), EXTENSIONS_DIR))
    return _registry
