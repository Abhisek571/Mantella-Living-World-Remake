"""Offline tests for the page's calls that work on Mantella Remake itself: its settings, keys, model lists and the two
tests. With Remake's own source in build/remake-src (left out without it), a user folder of its own, and the online
services replaced. Run with a Python 3.11: test_web_mantella.py <repo server dir>"""
import csv
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))
import web_sample
web_sample.need_web()
PROGRAM = web_sample.REPO / 'build' / 'remake-src' / 'prog'
if not PROGRAM.is_dir():
    print("SKIPPED: Mantella Remake's source is not in build/remake-src")
    sys.exit(0)
sys.path.insert(0, str(web_sample.REPO / 'Remake Edition' / 'tools'))
import dev_page
from fastapi.testclient import TestClient

START = os.getcwd()
API = '/living-world/api'
CHAT_KEY, CLAUDE_KEY, VOICE_KEY = 'sk-or-SECRET-1234567890', 'sk-ant-SECRET-1122334455', 'hf_SECRET_0987654321'
FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  -> {str(detail)[:600]}'))
    if not cond:
        FAILS.append(name)


class AuthenticationError(Exception):
    """Named as the client package's; its words hold a part of the key, as the real one's do."""


class NoCreditError(Exception):
    """Named as the one of Anthropic's client in the Remake Edition."""


class Page:
    def __init__(self, app):
        self.client, self.said = TestClient(app, base_url='http://localhost:4999', raise_server_exceptions=False), []

    def __call__(self, method, path, body=None):
        answer = self.client.request(method, API + path, content=None if method == 'GET' else json.dumps(body or {}),
                                     headers={} if method == 'GET' else {'content-type': 'application/json'})
        self.said.append(answer.text)
        return answer.status_code, answer.json()


def setting(page, wanted):
    return next(s for s in page('GET', '/settings')[1]['items'] if s['id'] == wanted)


def settings(page, config_file):
    items = page('GET', '/settings')[1]['items']
    by_id = {s['id']: s for s in items}
    pages = {'game', 'ai', 'voice', 'microphone', 'told', 'events', 'actions', 'vision', 'prompts', 'language', 'other'}
    check('every setting once, on a known page', len(by_id) == len(items) > 400 and {s['page'] for s in items} == pages, {s['page'] for s in items})
    check('each has a name and a value that fits its type', all(s['name'] and (s['value'] in s['options'] or s['free']) for s in items if s['type'] == 'choice'),
          [(s['id'], s['value']) for s in items if s['type'] == 'choice' and s['value'] not in s['options'] and not s['free']])
    check('numbers are numbers', all(isinstance(s['value'], (int, float)) for s in items if s['type'] in ('int', 'float')))
    check('one page', {s['page'] for s in page('GET', '/settings?page=voice')[1]['items']} == {'voice'})
    check('looked up', any(s['id'] == 'llm_api' for s in page('GET', '/settings?q=llm service')[1]['items']))
    with_hidden = {s['id']: s for s in page('GET', '/settings?hidden=true')[1]['items']}
    bio = with_hidden.get('bio_llm_api', {})
    check('hidden ones only when asked', 'bio_llm_api' not in by_id and bio.get('hidden') and bio.get('page') == 'other', bio)
    check('a hidden one can be saved', page('PUT', '/settings/bio_llm_model', {'value': 'claude-sonnet-5-5'})[0] == 200)
    number = next(s for s in items if s['type'] == 'int' and s['min'] is not None and s['max'] is not None and s['max'] > s['value'])
    status, saved = page('PUT', f"/settings/{number['id']}", {'value': number['value'] + 1})
    check('a number saved', status == 200 and saved['value'] == number['value'] + 1 and setting(page, number['id'])['value'] == number['value'] + 1, saved)
    check('it is in config.ini', f"{number['id']} = {number['value'] + 1}" in config_file.read_text(encoding='utf-8'), number['id'])
    before = config_file.read_bytes()
    switch = next(s for s in items if s['type'] == 'bool')
    for value in (number['max'] + 1, 'many', True, None, 1.5):
        check(f'refused: {value!r}', page('PUT', f"/settings/{number['id']}", {'value': value})[0] == 400)
    check('refused: a word for a switch', page('PUT', f"/settings/{switch['id']}", {'value': 'yes'})[0] == 400)
    check('an unknown setting', page('PUT', '/settings/nope', {'value': 1})[0] == 404)
    status, answer = page('PATCH', '/settings', {'values': {switch['id']: not switch['value'], number['id']: 'many'}})
    check('several: all or nothing', status == 400 and setting(page, switch['id'])['value'] == switch['value'] and config_file.read_bytes() == before, answer)
    status, answer = page('PATCH', '/settings', {'values': {switch['id']: not switch['value'], number['id']: number['value']}})
    check('several saved', status == 200 and [s['id'] for s in answer['items']] == [switch['id'], number['id']] and answer['items'][0]['value'] is not switch['value'])


def own_service(page):
    """A service the player added can be picked where Mantella's own ones are."""
    from src.llm.llm_services import llm_services
    own, message = llm_services.add('My Service', 'https://example.com/v1')
    check('an own service added', own is not None, message)
    for wanted in ('llm_api', 'summary_llm_api', 'vision_llm_api'):
        check(f'the services of {wanted}', setting(page, wanted)['options'] == llm_services.options() and 'My Service' in setting(page, wanted)['options'])
    llm_services.remove('My Service', [])


def failed_save(page, config):
    """config.ini open in another program: nothing is half saved."""
    first, second = (config.definitions.get_config_value_definition(i) for i in ('llm_api', 'model'))
    old = first.value, second.value
    callback = second._on_value_change_callback

    def locked(*_):
        raise PermissionError('config.ini is in use')
    second.set_on_value_change_callback(locked)
    status, answer = page('PATCH', '/settings', {'values': {'llm_api': 'OpenAI', 'model': 'gpt-x'}})
    second.set_on_value_change_callback(callback)
    check('a save that fails puts the others back', status == 409 and first.value == old[0] and 'error' in answer, (status, answer, first.value))
    second.value = old[1]


def keys(page, folder):
    state = page('GET', '/state')[1]
    older = next(w['id'] for w in state['worlds'] if w['id'] != state['world'])
    pinned = page('GET', f'/state?world={older}')[1]
    check('the newest save is named whichever one is asked for', (pinned['world'], pinned['newest']) == (older, state['world']) and state['newest'] == state['world'], pinned)
    check('no key yet', state['ai']['key'] == 'missing' and state['voice']['copies'] == 'no', state['ai'])
    check('no test without a key', page('POST', '/test/ai')[1]['ok'] is False)
    check('a key saved', page('PUT', '/key', {'service': 'OpenRouter', 'key': CHAT_KEY}) == (200, {'key': 'saved'}))
    check('in the file Mantella reads', CHAT_KEY in (folder / web_sample.PROGRAM / 'GPT_SECRET_KEY.txt').read_text(encoding='utf-8'))
    check('a key for Claude', page('PUT', '/key', {'service': 'Claude (Anthropic)', 'key': CLAUDE_KEY}) == (200, {'key': 'saved'}))
    check('it has a file of its own', CLAUDE_KEY in (folder / web_sample.PROGRAM / 'ANTHROPIC_SECRET_KEY.txt').read_text(encoding='utf-8'))
    check('a voice key', page('PUT', '/key', {'service': 'Hugging Face', 'key': VOICE_KEY}) == (200, {'key': 'saved'}))
    state = page('GET', '/state')[1]
    check('saved', state['ai']['key'] == 'saved' and state['voice']['copies'] == 'yes', state)
    for key in ('', '   ', 'two words', 'two\nlines'):
        check(f'refused as a key: {key!r}', page('PUT', '/key', {'service': 'OpenRouter', 'key': key})[0] == 400)
    check('the saved key is still there', CHAT_KEY in (folder / web_sample.PROGRAM / 'GPT_SECRET_KEY.txt').read_text(encoding='utf-8'))
    check('a service nobody knows', page('PUT', '/key', {'service': '../x', 'key': 'abc'})[0] == 404)
    page('PUT', '/settings/llm_api', {'value': 'KoboldCpp'})
    check('a program on this PC needs none', page('GET', '/state')[1]['ai']['key'] == 'not needed')
    page('PUT', '/settings/llm_api', {'value': 'OpenRouter'})


def bio_editor_file(page, folder):
    """Own versions go into the file of Mantella's Bio Editor; its other cells and people stay."""
    path, camilla, alvor = folder / 'user/data/Skyrim/character_overrides/character_overrides.csv', '/people/camilla-valerius-01347B/own', '/people/alvor-013476/own'
    path.write_text('name,base_id,race,bio,tags\r\nCamilla Valerius,01347A,Imperial,"An older text, of mine",trader\r\n', encoding='utf-8', newline='')
    check('a text from the Bio Editor is read', page('GET', camilla)[1]['bio'] == 'An older text, of mine', page('GET', camilla))
    page('PUT', camilla, {'bio': 'A newer text.', 'voice': 'FemaleNord'})
    rows = {r['name']: r for r in csv.DictReader(path.read_text(encoding='utf-8-sig').splitlines())}
    check('changed in its file', rows['Camilla Valerius']['bio'] == 'A newer text.' and rows['Camilla Valerius']['tags'] == 'trader', rows)
    check('the voice too', page('GET', camilla)[1]['voice'] == 'FemaleNord', page('GET', camilla))
    page('PUT', alvor, {'bio': 'Alvor, of mine.'})
    check('someone else is added to it', page('GET', alvor)[1]['bio'] == 'Alvor, of mine.' and 'Alvor' in path.read_text(encoding='utf-8-sig'))
    status, made = page('POST', '/people', {'name': 'Auri', 'race': 'Wood Elf', 'bio': 'A ranger.', 'voice': ''})
    check('someone new goes into it and is in the list', status == 200 and made['name'] == 'Auri'
          and [p['name'] for p in page('GET', '/people?q=auri')[1]['items']] == ['Auri'], made)
    page('DELETE', camilla)
    check('back to the original, the other one stays', page('GET', camilla)[1]['bio'] == '' and page('GET', alvor)[1]['bio'] == 'Alvor, of mine.')


def online(page, services):
    def refused(*_):
        raise AuthenticationError(f'Incorrect API key provided: {CHAT_KEY}')

    def without_credit(*_):
        raise NoCreditError(f'credit balance is too low {CHAT_KEY}')
    services.ask_ai = lambda config, text: ' Well  met. '
    answer = page('POST', '/test/ai')[1]
    check('the AI test', answer['ok'] and answer['text'] == 'Well met.' and isinstance(answer['seconds'], float), answer)
    services.ask_ai = refused
    answer = page('POST', '/test/ai')[1]
    check('a refused key, in plain words', answer['ok'] is False and 'refused the key' in answer['text'], answer)
    services.ask_ai = without_credit
    answer = page('POST', '/test/ai')[1]
    check('an account without credit, in plain words', 'no credit left' in answer['text'], answer)
    services.ask_ai = lambda config, text: None
    check('no answer', page('POST', '/test/ai')[1]['ok'] is False)
    played, services.play = [], lambda path: played.append(path)
    services.speak = lambda site, service, voice: __file__
    check('the voice test', page('POST', '/test/voice', {'voice': 'MaleNord'})[1]['ok'] is True and played == [__file__])
    services.speak = refused
    check('a voice that fails', page('POST', '/test/voice')[1]['ok'] is False)
    from src.llm.client_base import ClientBase
    listed = ClientBase.get_model_list
    ClientBase.get_model_list = staticmethod(lambda service, file: ClientBase.custom_model_list())
    check('a service without a list', page('GET', '/models?service=KoboldCpp')[1]['items'] == [])
    ClientBase.get_model_list = staticmethod(refused)
    check('a list that fails', page('GET', '/models?service=OpenRouter')[0] == 409)
    ClientBase.get_model_list = listed
    check('no key for that service', page('GET', '/models?service=Nope')[0] == 404)
    check('voices', page('GET', '/voices?q=nord')[1]['total'] > 0)


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    folder = Path(tmp)
    keys_there = sorted(PROGRAM.glob('*_SECRET_KEY.txt'))
    app, config = dev_page.make_app(folder, PROGRAM)
    from living_world import web
    page, user = Page(app), folder / 'user'
    state = page('GET', '/state')[1]
    check('the state', state['game'] == {'connected': True, 'player': 'Dova', 'day': 43, 'hour': 19, 'place': 'The Bannered Mare'} and state['world'] == 'Dova7'
          and state['version'] == '2.0.0' and state['mic'] == {'on': True}, state)
    check('the parts', {p['name']: p['state'] for p in state['parts']}['World'] == 'on' and len(state['parts']) == 11, state['parts'])
    before = web_sample.tree(folder)
    for path in ('/state', '/settings', '/voices', '/today', '/people/lydia-0A2C94/prompt'):
        check(f'GET {path}', page('GET', path)[0] == 200)
    changed = [k for k, v in web_sample.tree(folder).items() if before.get(k) != v and not k.endswith('logging.log')]
    check('looking changes nothing', changed == [], changed)
    settings(page, user / 'config.ini')
    own_service(page)
    failed_save(page, config)
    bio_editor_file(page, folder)
    keys(page, folder)
    online(page, web.services)
    said = '\n'.join(page.said) + (user / 'logging.log').read_text(encoding='utf-8', errors='replace')
    check('no key ever comes out', 'SECRET' not in said.replace('SECRET_KEY', ''), said[max(0, said.replace('SECRET_KEY', 'xxxxxxxxxx').find('SECRET') - 100):][:300])
    check('no key file next to the source', sorted(PROGRAM.glob('*_SECRET_KEY.txt')) == keys_there)
    check('the page needs no Gradio', 'gradio' not in sys.modules)
    os.chdir(START)

sys.exit(1 if FAILS else 0)
