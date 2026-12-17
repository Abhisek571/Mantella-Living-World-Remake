"""Offline tests for the voices from the player's mods on the NPC page (server/living_world/web/mod_voices.py): the list,
the search, the clip, installing with and without permission, and that the calls answer through the page's own routes.
The search and the clip builder are replaced. Run with a Python 3.11: test_web_mod_voices.py <repo server dir>"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))
import web_sample
web_sample.need_web()
web_sample.packages()
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from living_world import voice_clips, voice_page_ui, voice_scan
from living_world.web import http, keys, mod_voices, state

FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  -> {str(detail)[:600]}'))
    if not cond:
        FAILS.append(name)


class Config:
    def __init__(self, folder, service='XTTS'):
        self.save_folder, self.service = folder, service
        self.xtts_url, self.xtts_server_path, self.language = 'http://127.0.0.1:8020', '', 'en'

    def chosen_voice_service_name(self):
        return self.service


class Site:
    def __init__(self, folder, service='XTTS'):
        self.config = Config(folder, service)
        self.overrides = str(Path(folder) / 'character_overrides')
        import threading
        self.writing = threading.RLock()

    def people(self, world):
        return [{'name': 'Inigo', 'id': 'inigo-000801'}]

    def world(self, wanted=''):
        return 'Dova7'


def voice(name, npcs, kind='custom'):
    lines = tuple(voice_scan.Line('inigo.esp', f'{n}.fuz', 'x') for n in range(25))
    return voice_scan.Voice(name, 'Inigo', tuple(npcs), lines, kind)


def finder_with(*voices):
    finder = voice_page_ui.Finder()
    finder.voices = {v.name: v for v in voices}
    return finder


def fake_clip(folder):
    path = Path(folder) / 'clip.wav'
    path.write_bytes(b'RIFF0000WAVE')
    return voice_page_ui.Built(voice_clips.Clip(str(path), 22.0, (), (), ''), ())


with tempfile.TemporaryDirectory() as tmp:
    site, real_copies = Site(tmp), state.copies
    state.copies = lambda config: keys.NOT_NEEDED if config.service == 'Piper' else 'yes'

    # what the voice service does with a voice from a mod
    check('XTTS installs', mod_voices.use_of(Config(tmp, 'XTTS')) == 'install')
    check('a service that copies voices copies', mod_voices.use_of(Config(tmp, 'Pocket TTS')) == 'copies')
    check('Piper cannot use it', mod_voices.use_of(Config(tmp, 'Piper')) == 'none')

    # the list: before any search, then with a voice of an NPC already talked to
    empty = mod_voices.found(site, 'Dova7', voice_page_ui.Finder())
    check('nothing searched yet', not empty['searched'] and empty['items'] == [], empty)
    finder = finder_with(voice('InigoVoice', ['Inigo']), voice('GuardPack', ['A', 'B', 'C', 'D'], 'shared'))
    listed = mod_voices.found(site, 'Dova7', finder)
    inigo = listed['items'][0]
    check('an own voice is listed with its NPC', inigo['own'] and inigo['npcs'] == [{'name': 'Inigo', 'person_id': 'inigo-000801', 'override': False}], inigo)
    check('a shared voice is marked as such', listed['items'][1]['own'] is False)
    check('an NPC not talked to has no page yet', listed['items'][1]['npcs'][0]['person_id'] is None)

    # an override: a bio of the player's own, in a JSON file or in the Bio Editor's CSV; an empty bio is none
    overrides = Path(site.overrides)
    overrides.mkdir()
    (overrides / 'inigo.json').write_text('{"name": "Inigo", "bio": "A Khajiit with a past."}', encoding='utf-8')
    (overrides / 'character_overrides.csv').write_text('name,bio\nb,A guard who likes cheese.\nC,\n', encoding='utf-8')
    npcs = {npc['name']: npc['override'] for item in mod_voices.found(site, 'Dova7', finder)['items'] for npc in item['npcs']}
    check('override from a JSON file', npcs['Inigo'] is True, npcs)
    check('override from the CSV, any case of the name', npcs['B'] is True, npcs)
    check('an empty bio is no override', npcs['C'] is False and npcs['A'] is False, npcs)

    # the search: a missing mod list is said in words
    mod_voices.WHERE = lambda: {'error': 'No ModOrganizer.ini in X.'}
    try:
        mod_voices.search(finder)
        check('no mods: refused', False)
    except http.ApiError as e:
        check('no mods: refused with the reason', e.status == 409 and 'ModOrganizer' in e.text, e.text)

    # the clip
    try:
        mod_voices.clip('Nobody', finder)
        check('unknown voice: refused', False)
    except http.ApiError as e:
        check('unknown voice: refused', e.status == 404)
    real_build = voice_page_ui.build_clip
    voice_page_ui.build_clip = lambda f, name: (_ for _ in ()).throw(ImportError('no module named av'))
    try:
        mod_voices.clip('InigoVoice', finder)
        check('no sound reader: refused', False)
    except http.ApiError as e:
        check('no sound reader: said plainly', e.text == mod_voices.NO_SOUND_TOOLS, e.text)
    finder.built['InigoVoice'] = fake_clip(tmp)
    voice_page_ui.build_clip = real_build
    made = mod_voices.clip('InigoVoice', finder)
    check('a clip is ready', made['ready'] and made['seconds'] == 22.0 and made['text'].startswith('Good clip'), made)

    # installing: only with permission, then it is listed as installed and can go again
    try:
        mod_voices.install(site, {'voice': 'InigoVoice', 'allowed': False}, finder)
        check('without permission: refused', False)
    except http.ApiError as e:
        check('without permission: refused', e.status == 400)
    done = mod_voices.install(site, {'voice': 'InigoVoice', 'allowed': True}, finder)
    check('installed (XTTS not on this PC: saved for copying)', done['ok'] and 'Saved' in done['text'], done)
    listed = mod_voices.found(site, 'Dova7', finder)['items'][0]
    check('listed as installed, with where it went and the name to pick',
          listed['installed'] and listed['file'].endswith(str(Path('voice_clips', 'inigovoice', 'inigovoice.wav'))) and listed['pick_as'] == 'inigovoice', listed)
    gone = mod_voices.remove(site, 'InigoVoice')
    check('removed again', gone['ok'] and not mod_voices.found(site, 'Dova7', finder)['items'][0]['installed'])
    try:
        mod_voices.remove(site, 'InigoVoice')
        check('removing twice: refused', False)
    except http.ApiError as e:
        check('removing twice: refused', e.status == 409)

    # XTTS on this PC with its own voice of that name: the list says so before anyone presses install
    speakers = Path(tmp, 'XTTS', 'speakers', 'en', 'inigovoice')
    speakers.mkdir(parents=True)
    (speakers / 'inigovoice.wav').write_bytes(b'their own')
    site.config.xtts_server_path = str(Path(tmp, 'XTTS'))
    check('a voice XTTS already has is marked', mod_voices.found(site, 'Dova7', finder)['items'][0]['taken'])
    check('a free name is not', not mod_voices.found(site, 'Dova7', finder)['items'][1]['taken'])
    site.config.xtts_server_path = ''

    # a name the player chose: checked, used, and what the list then tells to pick
    try:
        mod_voices.install(site, {'voice': 'InigoVoice', 'allowed': True, 'name': '../outside'}, finder)
        check('a name that could leave the folder: refused', False)
    except http.ApiError as e:
        check('a name that could leave the folder: refused', e.status == 400 and 'letters' in e.text, e.text)
    done = mod_voices.install(site, {'voice': 'InigoVoice', 'allowed': True, 'name': 'Raspy elf'}, finder)
    listed = mod_voices.found(site, 'Dova7', finder)['items'][0]
    check('installed under the chosen name', done['ok'] and listed['installed'] and listed['pick_as'] == 'raspyelf', listed)
    check('taken out again by that name', mod_voices.remove(site, 'raspyelf')['ok'] and not mod_voices.found(site, 'Dova7', finder)['items'][0]['installed'])

    # through the page's own routes: the clip is served as sound
    mod_voices.FINDER = finder
    app, router = FastAPI(), APIRouter(prefix=http.API, route_class=http.ApiRoute)
    mod_voices.add(router, site)
    app.include_router(router)
    client = TestClient(app, base_url='http://localhost')
    answer = client.get(f'{http.API}/mod-voices/clip.wav', params={'voice': 'InigoVoice'})
    check('the clip is served as sound', answer.status_code == 200 and answer.headers['content-type'] == 'audio/wav', answer.text)
    answer = client.get(f'{http.API}/mod-voices/clip.wav', params={'voice': 'GuardPack'})
    check('no clip yet: an error in words', answer.status_code == 404 and 'error' in answer.json())
    answer = client.post(f'{http.API}/mod-voices/install', content='{}', headers={'content-type': 'text/plain'})
    check('a change must be JSON', answer.status_code == 415)
    state.copies = real_copies

print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED: ' + ', '.join(FAILS)}")
sys.exit(1 if FAILS else 0)
