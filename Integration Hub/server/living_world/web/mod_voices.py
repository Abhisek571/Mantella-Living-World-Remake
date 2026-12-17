"""Voices from the player's own mods, for the NPC page: finds the NPCs whose mod brings a recorded voice, makes a short
clip of it to listen to, and gives it to XTTS once the player says they may use it. The work is done by the parts of the
Follower voices page (voice_scan, voice_clips, voice_install); this only answers the page. Reads the mods, writes only
the clip (a temporary folder) and an installed voice; nothing leaves this PC. Children's voices are never listed."""
import logging
import os

from fastapi import Body
from fastapi.responses import FileResponse

from .. import ui_overrides, voice_install, voice_page_ui
from . import keys, state
from .http import bad, flag_of, missing, not_possible, text_of

logger = logging.getLogger('Mantella')

FINDER = voice_page_ui.FINDER
WHERE = ui_overrides.mod_facts_where  # replaced in the tests
NOT_FOUND = 'Search your mods first, then pick a voice.'
NO_SOUND_TOOLS = 'This copy of Mantella cannot read voice files, so no clip can be made.'


def use_of(config) -> str:
    """What the chosen voice service does with a voice from a mod: 'install' (XTTS reads a clip under the voice's
    name), 'copies' (it copies the voice from the game by itself) or 'none' (Piper, xVASynth: fixed voices)."""
    if 'xtts' in config.chosen_voice_service_name().lower():
        return 'install'
    return 'none' if state.copies(config) == keys.NOT_NEEDED else 'copies'


def own_bios(overrides_dir: str) -> set:
    """Lowercase names of the NPCs with a bio of the player's own in an override file (CSV or JSON)."""
    return {str(r['name']).lower() for r in ui_overrides._all_override_rows(overrides_dir) if str(r.get('bio') or '').strip()}


def _row(voice, installed: dict, known: dict, folder: str, speakers: str | None, bios: set) -> dict:
    """pick_as: the name to pick for an NPC once XTTS has it. file: where it went. taken: XTTS has its own voice of that name.
    override, per NPC: the player wrote a bio of their own for them."""
    name = voice_install.installed_as(installed, voice.name) or voice_install.clean(voice.name)
    row = installed.get(name)
    return {'id': voice.name, 'npcs': [{'name': npc, 'person_id': known.get(npc.lower()), 'override': npc.lower() in bios} for npc in voice.npcs],
            'mod': voice.mod, 'lines': len(voice.lines), 'own': voice.kind == 'custom', 'installed': row is not None,
            'pick_as': name, 'file': voice_install.installed_file(row, folder, name) if row else None,
            'taken': bool(voice_install.not_ours(speakers, name, row or {}, folder))}


def found(site, world: str, finder=None) -> dict:
    """The last search: still running, what went wrong, and the voices found, own voices first."""
    finder = finder or FINDER
    kept, speakers = folder(site), speakers_of(site.config)
    try:
        installed = voice_install.permissions(kept)
    except voice_install.Damaged as e:
        logger.warning(f"Living World: {e}")
        installed = {}
    known = {p['name'].lower(): p['id'] for p in site.people(world)} if finder.voices else {}
    bios = own_bios(site.overrides) if finder.voices else set()
    return {'running': finder.running, 'progress': finder.progress or None, 'error': finder.error or None,
            'searched': bool(finder.voices) or bool(finder.unread), 'unread': len(finder.unread),
            'service': site.config.chosen_voice_service_name(), 'use': use_of(site.config),
            'items': [_row(v, installed, known, kept, speakers, bios) for v in finder.voices.values()]}


def folder(site) -> str:
    return voice_install.root(getattr(site.config, 'save_folder', None))


def speakers_of(config) -> str | None:
    """XTTS's speakers folder when it runs on this PC and its folder is set, else None."""
    return voice_install.speakers_folder(getattr(config, 'xtts_url', ''), getattr(config, 'xtts_server_path', ''),
                                         getattr(config, 'language', 'en'))


def search(finder=None) -> None:
    finder = finder or FINDER
    where = WHERE()
    if where.get('error'):
        raise not_possible(f"Your mods could not be found: {where['error']}")
    finder.start(where)


def clip(name: str, finder=None) -> dict:
    """Makes the clip of a voice (once; it takes a few seconds) and says how good it is."""
    finder = finder or FINDER
    if name not in finder.voices:
        raise missing(NOT_FOUND)
    try:
        built = voice_page_ui.build_clip(finder, name)
    except ImportError as e:  # the sound reader or the voice detector is not in this Mantella
        logger.warning(f"Living World: no voice clip, {e}")
        raise not_possible(NO_SOUND_TOOLS) from e
    return {'id': name, 'ready': bool(built.clip.path), 'seconds': round(built.clip.seconds, 1),
            'text': voice_page_ui.verdict_text(built.clip)}


def clip_file(name: str, finder=None) -> str:
    finder = finder or FINDER
    built = finder.built.get(name)
    if built is None or not built.clip.path or not os.path.isfile(built.clip.path):
        raise missing('Make the clip first.')
    return built.clip.path


def install(site, body: dict, finder=None) -> dict:
    """Gives XTTS the clip under the voice's name, or under 'name', one the player chose. Only with the player's word that
    they may use it."""
    finder = finder or FINDER
    name = text_of(body, 'voice')
    own_name = text_of(body, 'name', '').strip()
    if not flag_of(body, 'allowed'):
        raise bad('Tick that you may use this voice first. Without that it is not installed.')
    if own_name and (problem := voice_install.name_problem(own_name)):
        raise bad(problem)
    path = clip_file(name, finder)
    speakers = speakers_of(site.config)
    replace = body.get('replace') is True
    # scenes=False: Mantella Remake has no hook that can keep a voice silent in a scene, so nothing is promised there
    result = voice_install.install(name, path, finder.voices[name].mod, False, folder(site), speakers, replace, own_name)
    if not result.ok:
        raise not_possible(result.text)
    return {'ok': True, 'text': result.text}


def remove(site, name: str) -> dict:
    result = voice_install.remove(name, folder(site))
    if not result.ok:
        raise not_possible(result.text)
    return {'ok': True, 'text': result.text}


def add(router, site) -> None:
    @router.get('/mod-voices')
    def list_found(world: str = ''):
        return found(site, site.world(world))

    @router.post('/mod-voices/search')
    def start_search(world: str = '', body: dict = Body(default={})):
        search()
        return found(site, site.world(world))

    @router.post('/mod-voices/clip')
    def make_clip(body: dict = Body(...)):
        return clip(text_of(body, 'voice'))

    @router.get('/mod-voices/clip.wav')
    def play_clip(voice: str = ''):
        return FileResponse(clip_file(voice), media_type='audio/wav')

    @router.post('/mod-voices/install')
    def install_voice(body: dict = Body(...)):
        with site.writing:
            return install(site, body)

    @router.delete('/mod-voices/install')
    def remove_voice(voice: str = ''):
        with site.writing:
            return remove(site, voice)
