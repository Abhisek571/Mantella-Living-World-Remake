"""What every page shows at its edge: the save, the game, the AI model, the voice, and which parts of Living World work."""
from .. import game_names, lw_state, ui_tab, update_check
from . import keys
from .services import setting

CAN = ['voices', 'memory_search']  # extras of this server; the page hides the button of one that is not named
ALL_IN_ONE = 'All in One'


def version() -> str:
    """The version of the whole, else of the core; '' when the version files are not there."""
    found = update_check.installed()
    return next((found[name]['version'] for name in found if ALL_IN_ONE.lower() in name.lower()), found.get('Integration Hub', {}).get('version', ''))


def game(site, world: str) -> dict:
    """The newest save's game: when and where the last thing was written down. Only what the game said."""
    live = site.live(world)
    here = lw_state._flatten(lw_state._read(game_names.HERE)) if live else {}
    hour, day = here.get('hour'), site.today(world)  # day 0: Mantella Remake calls the first day 1
    return {'connected': site.manager() is not None, 'player': site.player(world) if world or lw_state.load_player_name() else None,
            'day': 1 if day == 0 else day, 'hour': int(hour) if isinstance(hour, (int, float)) else None, 'place': place_now() if live else None}


def place_now() -> str | None:
    """Where the last talk was: the place of those who were in it."""
    places = [str(npc.get('location') or '').strip() for npc in lw_state.load_conversation()]
    return next((place for place in places if place), None)


def copies(config) -> str:
    """Whether the voice service copies the game's voices: yes, no (it needs a key first) or not needed."""
    from src.tts.registry import voice_services
    name = config.chosen_voice_service_name()
    info = voice_services.find(name)
    if info is None or not info.uses_clips:
        return keys.NOT_NEEDED
    return 'yes' if info.is_setup or keys.has_key(name) else 'no'


def microphone(site) -> bool | None:
    """Switched in the game, and told to Mantella when a talk starts; None until then."""
    return getattr(site.manager(), '_GameStateManager__mic_input', None)


def parts(site) -> list[dict]:
    """on: installed and what it uses is there. off: installed, but a mod it needs is not. missing: not installed."""
    installed = site.installed()
    rows = []
    for name, _, about, _ in ui_tab.MODULES:
        needs = ', '.join(mod for mod, _ in ui_tab.REQUIRED.get(name, []))
        lacks = ui_tab.missing_requirements(name) if name in installed else []
        rows.append({'id': name.lower().replace(' ', '-'), 'name': name, 'uses': f'Needs {needs}' if needs else None, 'about': about,
                     'state': 'missing' if name not in installed else 'off' if lacks else 'on'})
    return rows


def add(router, site) -> None:
    @router.get('/state')
    def state(world: str = ''):
        world, service = site.world(world), setting(site.config, 'llm_api')
        return {'version': version(), 'worlds': [{'id': w, 'name': w} for w in site.worlds()], 'world': world or None,
                'newest': site.newest() or None,  # the page goes along when another save is loaded in the game
                'game': game(site, world),
                'ai': {'service': service, 'model': setting(site.config, 'model').split(' |')[0], 'key': keys.state(service)},
                'voice': {'service': site.config.chosen_voice_service_name(), 'copies': copies(site.config)},
                'mic': {'on': microphone(site)}, 'parts': parts(site), 'can': CAN}
