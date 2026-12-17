"""Mantella Remake's settings Living World cannot do without, set once. Whatever the player changes afterwards stays."""
import logging

from . import settings

logger = logging.getLogger('Mantella')

EVENTS_PER_LINE = 15  # Remake sends 5; the modules tell more than that in a busy moment, and the oldest would be lost
WANTED = {
    'advanced_actions_enabled': True,    # trading, orders and jobs need an AI model that picks actions
    'inner_monologue_enabled': True,     # private thoughts after a talk
    'personal_reflection_enabled': True,
}
OWN_ACTIONS = ('mantella_mlw', 'mantella_maras', 'mantella_relationships', 'mantella_osla', 'mantella_mae', 'mantella_npc_sex',
               'mantella_npc_undress', 'mantella_npc_redress')


def new_actions(config, known: list) -> list:
    """Our actions Mantella has not had switched on yet: all at the first start, a module's when it is added later."""
    return [a for a in config.all_actions if a.identifier.startswith(OWN_ACTIONS) and a.identifier not in known]


def values_for(config, actions: list, kinds, is_allowed, first: bool) -> dict:
    """The settings to change: {id: value}. kinds: Remake's kinds of talk, each with its own list of actions."""
    definitions = config.definitions
    values = dict(WANTED) if first else {}
    if first and definitions.get_int_value('max_count_events') < EVENTS_PER_LINE:
        values['max_count_events'] = EVENTS_PER_LINE
    for kind in kinds:
        on = definitions.get_string_list_value(f'actions_{kind}')
        missing = [a.name for a in actions if a.name not in on and is_allowed(a, kind)]
        if missing:
            values[f'actions_{kind}'] = on + missing
    return values


def run(config) -> None:
    """At every start; mostly there is nothing to do. A failure is logged and tried again at the next start."""
    kept = settings.load()
    known = kept['remake_actions']
    actions = new_actions(config, known)
    if not actions:
        return
    from src.config.definitions.action_definitions import ACTION_KINDS, is_allowed_in
    from .web import settings_api
    try:
        values = values_for(config, actions, ACTION_KINDS, is_allowed_in, first=not known)
        settings_api.save(config, values)
    except Exception as e:  # the player can still set them on the page
        logger.warning(f"Living World: Mantella's settings could not be prepared ({e})")
        return
    settings.save(settings.PATH, {**kept, 'remake_actions': known + [a.identifier for a in actions]})
    logger.info(f"Living World: switched on in Mantella: {', '.join(a.name for a in actions)}")
