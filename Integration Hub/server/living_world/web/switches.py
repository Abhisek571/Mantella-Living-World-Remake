"""Living World's own on and off switches, each on the page it is about. Three kinds, each saved by the function the Living
World tab saves it with: the Hub's settings, the settings files of the parts, and the groups the MCM shows too."""
import logging

from fastapi import Body

from .. import annoyances, events_ui, game_names, module_switches, settings, ui_tab, voices
from .http import bad, flag_of, missing, not_possible

logger = logging.getLogger('Mantella')

HUB, GROUP = 'hub', 'group'  # the first part of a switch's id; a part's own switch has its file there
# the Hub's settings, by page. What is not here is for testing, or not an on and off switch.
HUB_PAGES = {'basic_bios': 'people', 'bio_optimise': 'people', 'bio_changes': 'people', 'action_filter': 'people', 'stranger_names': 'you',
             'claim_check': 'you', 'world_note': 'skyrim', 'knowledge_levels': 'skyrim', 'dragonborn_secret': 'skyrim',
             'story_control': 'skyrim', 'custom_events_silent': 'skyrim', 'memory_recall': 'memories', 'chatter_filter': 'memories',
             'memory_model_download': 'memories', 'follower_diary': 'companions', 'clear_mantella_voices': 'people'}
FILE_PAGES = {game_names.MISSIVES_SETTINGS: 'deals', game_names.FOLLOWERS_SETTINGS: 'companions',
              game_names.SURVIVAL_SETTINGS: 'companions', game_names.WORLD_SETTINGS: 'deals'}
OTHER_PAGES = {(game_names.SURVIVAL_SETTINGS, game_names.OFFER_FOOD): 'you',
               (game_names.WORLD_SETTINGS, game_names.UNDRESS_LINE): 'you',
               (game_names.MISSIVES_SETTINGS, game_names.FOLLOWER_JOBS): 'companions'}
GROUP_PAGES = {'walkups': 'events', 'reminders': 'events', 'followers': 'companions', 'favour': 'love', 'scenes': 'love', 'money': 'deals',
               'gossip': 'skyrim', 'grudges': 'memories', 'hearing': 'you'}


def _row(key: str, page: str, name: str, about: str, on: bool) -> dict:
    return {'id': key, 'page': page, 'name': name, 'help': about, 'on': bool(on)}


def _hub() -> list[dict]:
    words, values = {**ui_tab.SETTING_HELP, **events_ui.SETTING_HELP}, settings.load(settings.PATH)
    return [_row(f'{HUB}.{key}', page, *words[key], values[key]) for key, page in HUB_PAGES.items()]


def _files(installed: set) -> list[dict]:
    rows = []
    for file, (part, switches) in module_switches.SWITCHES.items():
        values = module_switches.current(file) if part in installed else {}
        rows += [_row(f"{file.partition('_')[0]}.{key}", OTHER_PAGES.get((file, key), FILE_PAGES[file]), name, about, values[key])
                 for key, name, about, _, most in switches if values and most is module_switches.ON_OFF]
    return rows


def _groups() -> list[dict]:
    values = annoyances.group_values()
    return [_row(f'{GROUP}.{key}', GROUP_PAGES[key], name, about, values[key]) for key, name, _, about in annoyances.displayed_groups()]


def every(installed: set) -> list[dict]:
    return _groups() + _files(installed) + _hub()


def save(kind: str, key: str, on: bool) -> bool:
    """True when it is stored."""
    if kind == GROUP:
        return annoyances.save_groups({key: on})
    if kind != HUB:
        return module_switches.save(f'{kind}_settings.json', {key: on})
    if key == voices.SETTING:
        voices.save_setting(on, settings.PATH)
    else:
        settings.save(settings.PATH, dict(settings.load(settings.PATH), **{key: on}))
    return settings.load(settings.PATH)[key] is on


def change(installed: set, wanted: str, on: bool) -> dict:
    row = next((r for r in every(installed) if r['id'] == wanted), None)
    if row is None:
        raise missing('There is no such switch.')
    kind, _, key = wanted.partition('.')
    try:
        saved = save(kind, key, on) or any(r['id'] == wanted and r['on'] is on for r in every(installed))  # already so
    except OSError as e:
        logger.warning(f"Living World: the switch {wanted} could not be saved ({e})")
        saved = False
    if not saved:
        raise not_possible('That could not be saved. Another program may be using the file.')
    return dict(row, on=on)


def add(router, site) -> None:
    @router.get('/switches')
    def switches(page: str = ''):
        return {'items': [r for r in every(site.installed()) if page in ('', r['page'])]}

    @router.patch('/switches/{wanted}')
    def flip(wanted: str, body: dict = Body(...)):
        if 'on' not in body:
            raise bad('Send on as true or false.')
        with site.writing:
            return change(site.installed(), wanted, flag_of(body, 'on'))
