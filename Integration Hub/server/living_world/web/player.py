"""The player's description: what every NPC is told about how the player looks and behaves, and presets for it. A preset
is only that text. What the player has done, their guilds and who likes them come from the game."""
import os

from fastapi import Body

from .. import ui_overrides
from . import ask
from .http import bad, missing, not_possible, text_of

FILE = 'living_world_player_presets.json'
MOST_CHARS = 4000


def _file(site) -> str:
    """The player's own presets, in their Mantella folder."""
    return os.path.join(site.data_folder, FILE)


def _preset(name: str, text: str) -> dict:
    mine = name.endswith(ui_overrides.MINE)
    shown = name.removesuffix(ui_overrides.MINE).removesuffix(' (default)')
    return {'id': name, 'name': shown, 'text': text, 'mine': mine, 'default': name == ui_overrides.DEFAULT_PRESET}


def view(site) -> dict:
    presets, text = ui_overrides.all_presets(_file(site)), ui_overrides.player_description(site.config)
    return {'description': text, 'active': ui_overrides.matching_preset(text, presets),
            'presets': [_preset(name, preset) for name, preset in presets.items()]}


def save_description(site, text: str) -> dict:
    """An empty text is fine: Mantella then uses the description from the game's menu."""
    text = text.strip()
    if len(text) > MOST_CHARS:
        raise bad(f'That is too long: {len(text):,} characters. At most {MOST_CHARS:,} fit.')
    ui_overrides.save_player_description(site.config, text)
    if ui_overrides.player_description(site.config) != text:
        raise not_possible("Mantella's settings could not be changed. Its log says why.")
    return view(site)


def save_preset(site, name: str, text: str) -> dict:
    problem = ui_overrides.save_my_preset(_file(site), name, text)
    if problem:
        raise bad(problem)
    return view(site)


def delete_preset(site, wanted: str) -> dict:
    """Only the player's own; the description in use stays as it is."""
    name, path = wanted.removesuffix(ui_overrides.MINE), _file(site)
    if not wanted.endswith(ui_overrides.MINE) or name not in ui_overrides._my_presets(path):
        raise missing('That is not one of your presets.')
    ui_overrides.delete_my_preset(path, name)
    return view(site)


def add(router, site) -> None:
    @router.get('/player')
    def player():
        return view(site)

    @router.put('/player')
    def new_description(body: dict = Body(...)):
        with site.writing:
            return save_description(site, text_of(body, 'description'))

    @router.post('/player/presets')
    def new_preset(body: dict = Body(...)):
        with site.writing:
            return save_preset(site, text_of(body, 'name'), text_of(body, 'text'))

    @router.delete('/player/presets/{preset}')
    def old_preset(preset: str):
        with site.writing:
            return delete_preset(site, preset)

    @router.post('/player/write')
    def write(body: dict = Body(...)):
        """A description made from notes by the AI model. Nothing is saved."""
        notes = text_of(body, 'notes').strip()
        if not notes:
            raise bad('Write a few words about your character first.')
        return {'text': ask.text_or_refuse(ui_overrides.optimize_player(ask.asker(site), notes))}
