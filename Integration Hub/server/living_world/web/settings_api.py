"""All of Mantella Remake's settings, with its own names, help and checks. A change goes through the setting itself, as on
Mantella's page: checked first, then saved to config.ini and used from the next request of the game."""
import inspect
import logging
import os
import re

from fastapi import Body

from .http import bad, has_words, missing, not_possible

logger = logging.getLogger('Mantella')

EVENTS, TOLD, OTHER = 'events', 'told', 'other'
# Which page a group of Mantella's settings is on; a group not named here (a new one of a newer Mantella) is on OTHER
PAGE_OF = {'Game': 'game', 'Large Language Model': 'ai', 'Model Profiles': 'ai', 'Text-to-Speech': 'voice',
           'Speech-to-Text': 'microphone', 'Language': 'language', 'Vision': 'vision', 'Prompts': 'prompts', 'Actions': 'actions',
           'Other': OTHER, 'All Conversations': EVENTS, 'Conversation Event': EVENTS, 'Director Mode': EVENTS,
           'Group Conversation': EVENTS, 'NPC Initiative': EVENTS, 'Nearby Event': EVENTS, 'Random Event': EVENTS, 'Shout': EVENTS,
           'Vanilla Dialogues': EVENTS, 'Watched NPC Event': EVENTS, 'Hidden': OTHER}
CLAUDE = 'Claude (Anthropic)'  # the only AI service the page offers: direct, with Anthropic's prompt cache
_unknown_groups: set[str] = set()
MIXED_GROUPS = ('Other', 'All Conversations')  # in these, what is about memory is on the page "What people are told"
ABOUT_MEMORY = re.compile(r'summar|memor|thought|reflect|bio|lorebook|\btags?\b|date in', re.I)
LONG_TEXT = 120  # a text this long gets a big box
KINDS = {'ConfigValueBool': 'bool', 'ConfigValueInt': 'int', 'ConfigValueFloat': 'float', 'ConfigValueString': 'text',
         'ConfigValueSelection': 'choice', 'ConfigValueMultiSelection': 'many', 'ConfigValuePath': 'path'}
NEEDS = {'bool': 'on or off', 'int': 'a whole number', 'float': 'a number', 'text': 'a text', 'long': 'a text', 'choice': 'one of the choices',
         'many': 'a list of the choices', 'path': 'a folder'}


def page_of(group: str, name: str) -> str:
    if group in MIXED_GROUPS and ABOUT_MEMORY.search(name):
        return TOLD
    if group not in PAGE_OF and group not in _unknown_groups:
        _unknown_groups.add(group)
        logger.warning(f"Living World: Mantella's settings group '{group}' has no page of its own; it is shown under Other")
    return PAGE_OF.get(group, OTHER)


def every(config, hidden: bool = False):
    """(group name, setting) for each one Mantella shows, in its order. hidden: also those Mantella keeps off its page."""
    def inside(group):
        for value in group.value:
            if value.is_hidden and not hidden:
                continue
            if isinstance(getattr(value, 'value', None), list) and type(value).__name__ == 'ConfigValueGroup':
                yield from inside(value)
            else:
                yield value
    for group in config.definitions.base_groups:
        if hidden or not group.is_hidden:
            for value in inside(group):
                yield group.name, value


def kind_of(setting) -> str:
    kind = next((KINDS[c.__name__] for c in type(setting).__mro__ if c.__name__ in KINDS), 'text')
    return 'long' if kind == 'text' and ('\n' in str(setting.default_value) or len(str(setting.default_value)) > LONG_TEXT) else kind


def _shown(config, setting) -> bool:
    """Whether Mantella's page shows it with the settings as they are now."""
    from src.config.types.config_value import condition_holds, shown_when_conditions
    for condition in shown_when_conditions(setting.shown_when):
        try:
            other = config.definitions.get_config_value_definition(condition.partition('=')[0])
        except (KeyError, ValueError) as e:
            logger.warning(f"Living World: the setting {setting.identifier} depends on one that is not there ({e})")
            continue
        if not condition_holds(condition, other.value):
            return False
    return True


def folder_found(kind: str, value) -> bool | None:
    """For a folder setting: whether that folder is on this PC. None for any other setting, and for an empty one."""
    if kind != 'path' or not value:
        return None
    return os.path.isdir(str(value))


def _plain(value):
    return [str(v) for v in value] if isinstance(value, (list, tuple)) else getattr(value, 'value', value)


def _options(setting) -> list[str]:
    """What can be picked. An AI service is always Claude; the one set now stays in the list, so the page shows it."""
    from src.llm.llm_services import SERVICE_SETTINGS, llm_services
    if setting.identifier not in SERVICE_SETTINGS:
        return [str(option) for option in setting.options]
    services = [str(option) for option in llm_services.options()]
    if CLAUDE not in services:  # a Mantella without Living World's Claude service: its own list
        return services
    now = str(_plain(setting.value) or '')
    return [CLAUDE] + ([now] if now and now != CLAUDE else [])


def item(config, group: str, setting) -> dict:
    kind = kind_of(setting)
    options = _options(setting) if kind in ('choice', 'many') else None
    labels, about = getattr(setting, 'option_labels', None), getattr(setting, 'option_descriptions', None)
    return {'id': setting.identifier, 'name': setting.name, 'help': inspect.cleandoc(setting.description or ''), 'page': page_of(group, setting.name), 'group': group,
            'part': setting.shown_in, 'type': kind, 'value': _plain(setting.value), 'default': _plain(setting.default_value),
            'options': options, 'option_names': {str(k): v for k, v in labels.items()} if labels else None,
            'option_help': {str(k): v for k, v in about.items()} if about else None,
            'min': getattr(setting, 'min_value', None), 'max': getattr(setting, 'max_value', None),
            'advanced': 'advanced' in [str(getattr(t, 'value', t)) for t in setting.tags],
            'free': bool(getattr(setting, 'allows_custom_value', False) or getattr(setting, 'allows_values_not_in_options', False)),
            'shown': _shown(config, setting), 'hidden': bool(setting.is_hidden) or group in _hidden_groups(config),
            'found': folder_found(kind, _plain(setting.value))}


def _hidden_groups(config) -> set[str]:
    """The groups Mantella keeps off its own page, settings and all."""
    return {group.name for group in config.definitions.base_groups if group.is_hidden}


def _find(config, wanted: str):
    found = next(((g, s) for g, s in every(config, hidden=True) if s.identifier == wanted), None)
    if found is None:
        raise missing(f'There is no setting called {wanted}.')
    return found


def _fits(kind: str, value) -> bool:
    if kind == 'bool':
        return isinstance(value, bool)
    if kind in ('int', 'float'):
        whole = isinstance(value, int) or (isinstance(value, float) and value.is_integer())
        return not isinstance(value, bool) and (whole if kind == 'int' else isinstance(value, (int, float)) and value == value)
    if kind == 'many':
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    return isinstance(value, str)


def checked(config, wanted: str, value):
    """(group, setting, value as Mantella keeps it). Refused in words when it does not fit."""
    group, setting = _find(config, wanted)
    kind = kind_of(setting)
    if not _fits(kind, value):
        raise bad(f'{setting.name} needs {NEEDS[kind]}.')
    value = int(value) if kind == 'int' else float(value) if kind == 'float' else value
    if kind == 'many':
        value = setting.resolve_ticks(list(setting.value), value)
    result = setting.does_value_cause_error(value)
    if not result.is_success:
        raise bad(result.error_message or f'{setting.name} cannot be set to this.')
    return group, setting, value


def save(config, values: dict) -> list[dict]:
    """All or nothing: every value is checked before the first one is saved, and a failed save puts the others back."""
    changes = [checked(config, wanted, value) for wanted, value in values.items()]
    before = [(setting, setting.value) for _, setting, _ in changes]
    try:
        for _, setting, value in changes:
            if setting.value != value:
                setting.value = value  # its callback writes config.ini
    except OSError as e:
        for setting, old in before:
            _put_back(setting, old)
        logger.warning(f"Living World: Mantella's settings could not be saved ({e})")
        raise not_possible("Mantella's settings file could not be written. Is it open in another program?") from e
    return [item(config, group, setting) for group, setting, _ in changes]


def _put_back(setting, old) -> None:
    try:
        setting.value = old
    except OSError:
        pass  # the file still cannot be written; what Mantella uses now is already the old value


def add(router, site) -> None:
    @router.get('/settings')
    def settings(page: str = '', q: str = '', hidden: bool = False):
        items = [item(site.config, group, setting) for group, setting in every(site.config, hidden)]
        items = [i for i in items if page in ('', i['page']) and has_words(q, i['name'], i['help'], i['group'], i['id'])]
        return {'items': items, 'total': len(items)}

    @router.patch('/settings')
    def save_several(body: dict = Body(...)):
        values = body.get('values')
        if not isinstance(values, dict) or not values:
            raise bad('Send the settings to change as values.')
        with site.writing:
            return {'items': save(site.config, values)}

    @router.put('/settings/{wanted}')
    def save_one(wanted: str, body: dict = Body(...)):
        if 'value' not in body:
            raise bad('Send the new value as value.')
        with site.writing:
            return save(site.config, {wanted: body['value']})[0]
