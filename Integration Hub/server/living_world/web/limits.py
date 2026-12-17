"""How much people may remember in one talk, in tokens: close people and companions, everyone else, the facts, and the most
of it all together."""
from fastapi import Body

from .. import settings
from .http import bad, not_possible

NAMES = {'close': 'memory_budget', 'others': 'memory_budget_stranger', 'facts': 'memory_facts_tokens', 'most': 'memory_hard_cap'}
LOWEST = {'close': 100, 'others': 50, 'facts': 50, 'most': 200}
HIGHEST = 32000


def view() -> dict:
    values = settings.load(settings.PATH)
    return {name: values[key] for name, key in NAMES.items()}


def save(body: dict) -> dict:
    wanted = {name: body[name] for name in NAMES if name in body}
    if not wanted:
        raise bad('Send at least one of: ' + ', '.join(NAMES) + '.')
    for name, value in wanted.items():
        if isinstance(value, bool) or not isinstance(value, int) or not LOWEST[name] <= value <= HIGHEST:
            raise bad(f'{name} must be a whole number from {LOWEST[name]} to {HIGHEST}.')
    found = dict(view(), **wanted)
    if found['most'] < max(found['close'], found['others']) + found['facts']:
        raise bad('The most of all must have room for the memories and the facts together.')
    values = settings.load(settings.PATH)
    try:
        settings.save(settings.PATH, dict(values, **{NAMES[name]: value for name, value in wanted.items()}))
    except OSError as e:
        raise not_possible('That could not be saved. Another program may be using the settings file.') from e
    return view()


def add(router, site) -> None:
    @router.get('/limits')
    def limits():
        return view()

    @router.put('/limits')
    def save_limits(body: dict = Body(...)):
        with site.writing:
            return save(body)
