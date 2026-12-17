"""Offline tests for the page's calls (server/living_world/web) on a made-up save: who may call, lists, people, memories,
facts, own versions, news, the player's facts, switches and limits; and that looking at a page changes no file.
Run with a Python 3.11: test_web_pages.py <repo server dir>"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / 'tests'))
import web_sample
web_sample.need_web()
web_sample.packages()
from fastapi import FastAPI
from fastapi.testclient import TestClient

START = os.getcwd()
API = '/living-world/api'
LYDIA, FAENDAL = '/people/lydia-0A2C94', '/people/faendal-01347D'
FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  -> {str(detail)[:600]}'))
    if not cond:
        FAILS.append(name)


class Value:
    def __init__(self, value):
        self.value = value


class Config:
    """What these pages use of Mantella's settings (the rest: test_web_mantella.py)."""

    def __init__(self, folder):
        self.save_folder = str(folder / 'user')
        self.definitions, self.values = self, {'player_character_description': Value(''), 'llm_api': Value('Claude (Anthropic)'), 'model': Value('claude-sonnet-5-5')}

    def get_config_value_definition(self, name):
        return self.values[name]


class Page:
    def __init__(self, app):
        self.client = TestClient(app, base_url='http://localhost:4999', raise_server_exceptions=False)

    def __call__(self, method, path, body=None, **headers):
        kind = {} if method == 'GET' else {'content-type': 'application/json'}
        content = None if method == 'GET' else json.dumps({} if body is None else body)
        answer = self.client.request(method, API + path, content=content, headers={**kind, **{k.replace('_', '-'): v for k, v in headers.items()}})
        return answer.status_code, answer.json()


def callers(page):
    check('a page of this PC', page('GET', '/limits', origin='http://127.0.0.1:5173')[0] == 200)
    for name, headers in [('another site', {'origin': 'https://evil.example'}), ('a site named like this PC', {'origin': 'http://localhost.evil.example'}),
                          ('no real origin', {'origin': 'null'}), ('another host name', {'host': 'evil.example'}), ('the PC in the network', {'host': '192.168.1.5:4999'})]:
        status, answer = page('GET', '/people', **headers)
        check(f'{name} is refused', status == 403 and 'error' in answer and 'items' not in answer, (status, answer))
    before = page('GET', '/limits')[1]
    status, answer = page('PUT', '/limits', {'close': 999}, content_type='text/plain')
    check('a change that is not JSON is refused', status == 415 and page('GET', '/limits')[1] == before, (status, answer))
    answer = page.client.put(API + '/limits', content='{broken', headers={'content-type': 'application/json'})
    check('broken JSON', answer.status_code == 400 and 'error' in answer.json(), answer.text)
    check('an unknown call', page('GET', '/nothing')[0] == 404 and page('POST', '/limits')[0] in (404, 405))
    check('another save that is not there', page('GET', '/people?world=..%2F..')[0] == 404)


def people(page):
    status, found = page('GET', '/people')
    check('people talked to, newest first', [p['name'] for p in found['items']][:2] == ['Faendal', 'Hulda'] and found['total'] == 6, found)
    lydia = next(p for p in found['items'] if p['name'] == 'Lydia')
    check('one of them', lydia == {'id': 'lydia-0A2C94', 'name': 'Lydia', 'who': 'Housecarl, Whiterun', 'last_day': 41, 'memories': 29, 'close': True,
                                   'companion': True}, lydia)
    status, second = page('GET', '/people?page=2&size=4')
    check('the second page', len(second['items']) == 2 and second['total'] == 6)
    check('a page past the end', page('GET', '/people?page=99')[1]['items'] == [])
    check('a page that is no number', page('GET', '/people?page=x')[0] == 400)
    hit = page('GET', '/people?q=frost troll')[1]['items']
    check('search finds a memory', [h['name'] for h in hit] == ['Lydia'] and 'frost troll' in hit[0]['hit'], hit)
    check('search finds people never met', [p['name'] for p in page('GET', '/people?q=farengar')[1]['items']] == ['Farengar Secret-Fire'])
    status, one = page('GET', LYDIA)
    check('one person', status == 200 and one['stand'] == 'Trusts you fully' and one['thought'] is None, one)
    check('nobody like that', page('GET', '/people/nobody-x')[0] == 404)
    older = page('GET', '/people?world=Prisoner2')[1]['items']
    check('an older save has its own people', [p['name'] for p in older] == ['Ralof'], older)
    check('and nothing of the running game', page('GET', '/deals?world=Prisoner2')[1]['debts'] == [])


def memories(page):
    found = page('GET', LYDIA + '/memories?size=5')[1]
    check('memories, newest first', len(found['items']) == 5 and found['total'] == 29 and found['items'][0]['day'] == 41 and 0 < found['used'] <= found['room'], found)
    status, added = page('POST', FAENDAL + '/memories', {'text': 'We found a cave behind the mill.'})
    texts = [m['text'] for m in page('GET', FAENDAL + '/memories')[1]['items']]
    check('a new memory', status == 200 and any('cave behind the mill' in t for t in texts), (added, texts))
    first = page('GET', FAENDAL + '/memories?q=cave')[1]['items'][0]
    status, changed = page('PATCH', f"{FAENDAL}/memories/{first['id']}", {'hidden': True})
    check('a hidden memory', status == 200 and page('GET', FAENDAL + '/memories?q=cave')[1]['items'][0]['hidden'] is True, changed)
    check('an empty memory', page('POST', FAENDAL + '/memories', {'text': '  '})[0] == 400)
    check('a memory that is a number', page('POST', FAENDAL + '/memories', {'text': 7})[0] == 400)
    check('a memory that is gone', page('PATCH', FAENDAL + '/memories/nope', {'hidden': True})[0] == 404)
    check('someone without a reference id', page('POST', '/people/nobody-x/memories', {'text': 'x'})[0] == 404)


def facts(page):
    found = page('GET', LYDIA + '/facts')[1]
    check('facts of the game cannot be changed', found['items'] and all(not f['can_change'] for f in found['items'] if f['id'].startswith('now-')), found)
    status, added = page('POST', LYDIA + '/facts', {'text': 'Lydia hates horker stew'})
    mine = next((f for f in page('GET', LYDIA + '/facts')[1]['items'] if 'horker stew' in f['text']), None)
    check('a fact of the player', status == 200 and mine and mine['known'] and mine['can_change'], added)
    page('PATCH', f"{LYDIA}/facts/{mine['id']}", {'known': False})
    check('they no longer know it', next(f for f in page('GET', LYDIA + '/facts')[1]['items'] if f['id'] == mine['id'])['known'] is False)
    check('known must be yes or no', page('PATCH', f"{LYDIA}/facts/{mine['id']}", {'known': 'no'})[0] == 400)


def own_versions(page, folder):
    table = folder / 'user/data/Skyrim/people.csv'
    before = table.read_bytes()
    status, saved = page('PUT', LYDIA + '/own', {'bio': 'Lydia, in my words.', 'always_true': ['Lydia lost a brother']})
    now = page('GET', LYDIA + '/own')[1]
    check('an own version', status == 200 and now['bio'] == 'Lydia, in my words.' and now['always_true'] == ['Lydia lost a brother'], now)
    check('the original stays', now['original']['bio'].startswith('Lydia is a housecarl') and table.read_bytes() == before, now)
    shown = page('GET', LYDIA + '/prompt')[1]
    check('it is what the AI model gets', any('in my words' in part['text'] for part in shown), shown)
    check('back to the original', page('DELETE', LYDIA + '/own')[0] == 200 and page('GET', LYDIA + '/own')[1]['bio'] == '')
    status, made = page('POST', '/people', {'name': 'Auri', 'race': 'Wood Elf', 'bio': 'Auri is a ranger.'})
    check('someone new', status == 200 and page('GET', f"/people/{made['id']}/own")[1]['bio'] == 'Auri is a ranger.', made)
    check('someone without a name', page('POST', '/people', {'name': ' ', 'bio': 'x'})[0] == 400)


def player_presets(page, folder):
    path = folder / 'user/data/Skyrim/living_world_player_presets.json'
    first = page('GET', '/player')[1]
    check('the built-in presets', [p['name'] for p in first['presets']] == ['Traveller', 'Sellsword', 'Quiet stranger', 'Scholar'], first)
    check('nothing is written yet', first['description'] == '' and first['active'] is None, first)
    sellsword = next(p for p in first['presets'] if p['name'] == 'Sellsword')
    now = page('PUT', '/player', {'description': sellsword['text']})[1]
    check('the preset in use', now['active'] == sellsword['id'] and now['description'] == sellsword['text'], now)
    now = page('PUT', '/player', {'description': 'A tired healer.'})[1]
    check('own words are no preset', now['active'] is None and now['description'] == 'A tired healer.', now)
    status, now = page('POST', '/player/presets', {'name': 'Healer', 'text': 'A tired healer.'})
    mine = now['presets'][-1]
    check('an own preset', status == 200 and mine['name'] == 'Healer' and mine['mine'] and now['active'] == mine['id'], now)
    page('POST', '/player/presets', {'name': 'Healer', 'text': 'A rested healer.'})
    check('the same name replaces it', [p['text'] for p in page('GET', '/player')[1]['presets'] if p['mine']] == ['A rested healer.'])
    for name, text in (('Sellsword', 'x'), ('', 'x'), ('New', ' ')):
        check(f'refused: {name!r}, {text!r}', page('POST', '/player/presets', {'name': name, 'text': text})[0] == 400)
    check('a built-in one stays', page('DELETE', '/player/presets/Sellsword')[0] == 404)
    gone = page('DELETE', f"/player/presets/{mine['id']}")
    check('an own one can go, the description stays', gone[0] == 200 and len(gone[1]['presets']) == 4 and gone[1]['description'] == 'A tired healer.', gone)
    check('and only once', page('DELETE', f"/player/presets/{mine['id']}")[0] == 404 and json.loads(path.read_text()) == {})
    check('too long', page('PUT', '/player', {'description': 'x' * 5000})[0] == 400)
    check('an empty description is fine', page('PUT', '/player', {'description': ''})[1]['active'] is None)


def npc_versions(page):
    at = LYDIA + '/versions'
    first = page('GET', at)[1]
    check('only the original', [v['name'] for v in first['items']] == ['Original'] and first['active'] == 'Default', first)
    page('PUT', LYDIA + '/own', {'bio': 'Lydia the pirate.', 'likes': 'rum', 'always_true': ['She can swim']})
    check('an own bio is no kept version', page('GET', at)[1]['active'] is None)
    status, kept = page('POST', at, {'name': 'Pirate'})
    check('kept under a name', status == 200 and kept['active'] == 'Pirate', kept)
    page('DELETE', LYDIA + '/own')
    back = page('GET', at)[1]
    pirate = back['items'][-1]['fields']
    check('it outlives going back', back['active'] == 'Default' and pirate['bio'] == 'Lydia the pirate.'
          and pirate['likes'] == 'rum' and pirate['always_true'] == ['She can swim'], back)
    page('PUT', LYDIA + '/own', pirate)
    now = page('GET', LYDIA + '/own')[1]
    check('its fields fit the form', now['likes'] == 'rum' and page('GET', at)[1]['active'] == 'Pirate', now)
    check('a name is needed', page('POST', at, {'name': ' '})[0] == 400 and page('POST', at, {'name': 'Default'})[0] == 400)
    check('nobody else has it', [v['name'] for v in page('GET', FAENDAL + '/versions')[1]['items']] == ['Original'])
    check('deleted', page('DELETE', at + '/Pirate')[1]['active'] is None and page('DELETE', at + '/Pirate')[0] == 404)
    check('the bio in use stays', page('GET', LYDIA + '/own')[1]['bio'] == 'Lydia the pirate.')
    page('DELETE', LYDIA + '/own')


def knowledge_levels(page):
    at = LYDIA + '/own'
    first = page('GET', at)[1]
    check('levels come from who she is', first['levels'] is None and first['levels_like'] == '' and set(first['levels_now'].values()) <= {1, 2, 3, 4, 5}, first)
    mage = first['choices']['levels_of']['mage']
    now = page('PUT', at, {'levels_like': 'mage'})[1]
    check('like a mage', now['levels'] == mage and now['levels_now'] == mage, now)
    own = dict(mage, underworld=5)
    now = page('PUT', at, {'levels_like': 'mage', 'levels': own})[1]
    check('one level of her own', now['levels'] == own and now['levels_like'] == 'mage', now)
    check('and it stays with another change', page('PUT', at, dict(now, likes='snow'))[1]['levels'] == own)
    for odd in ({'village': 3}, dict(own, village=6), dict(own, village=True), dict(own, village='3'), [1]):
        check(f'refused: {odd}'[:60], page('PUT', at, {'levels': odd})[0] == 400)
    now = page('PUT', at, {'levels_like': '', 'levels': None})[1]
    check('back to who she is', now['levels'] is None and now['levels_now'] == first['levels_now'], now)
    page('DELETE', at)


def told_to_others(page):
    at, text = LYDIA + '/own', 'Lydia is said to be engaged.'
    now = page('PUT', at, {'told_others': text, 'now': 'She waits at Breezehome.'})[1]
    check('what others are told', now['told_others'] == text and now['now'] == 'She waits at Breezehome.' and now['met'], now)
    check('only in this save', page('PUT', at, {'likes': 'mead'})[1]['told_others'] == text)
    farengar = '/people/' + page('GET', '/people?q=farengar')[1]['items'][0]['id'] + '/own'
    strange = page('GET', farengar)[1]
    check('someone never talked to can still be changed', page('PUT', farengar, dict(strange, likes='books'))[1]['likes'] == 'books')
    page('PUT', at, {'told_others': '', 'now': ''})
    page('DELETE', at)


def told_and_forgotten(page):
    tower = page('GET', '/news')[1]['items'][0]['id']
    heard = lambda who: {n['id']: n for n in page('GET', who + '/news')[1]['items']}
    check('her side of the news', heard(LYDIA)[tower]['knows'] and heard(FAENDAL)[tower]['text'] == 'Has not heard of it', heard(FAENDAL))
    at = f"/news/{tower}/who{FAENDAL.removeprefix('/people')}"
    status, now = page('PUT', at, {'knows': True})
    check('told', status == 200 and now['knows'] and heard(FAENDAL)[tower]['knows'], now)
    check('told twice is fine', page('PUT', at, {'knows': True})[0] == 200)
    status, now = page('PUT', at, {'knows': False})
    check('forgotten', status == 200 and not now['knows'] and not heard(FAENDAL)[tower]['knows'], now)
    check('told again', page('PUT', at, {'knows': True})[1].get('knows') is True)
    check('yes or no only', page('PUT', at, {'knows': 'yes'})[0] == 400 and page('PUT', at, {})[0] == 400)
    check('news or someone that is not there', page('PUT', '/news/nope/who/lydia-0A2C94', {'knows': True})[0] == 404
          and page('PUT', f'/news/{tower}/who/nobody-x', {'knows': True})[0] == 404)


def filled_by_the_model(page, web):
    from living_world import ui_overrides
    old, sent = (ui_overrides.model_asker, web.ask.keys.state), []
    reply = {'bio': 'Auri is a ranger of the Reach.', 'background': {'race': 'Wood Elf', 'values': 'the wilds'}, 'facts': ['Auri sings'],
             'knows_about': ['the Reach'], 'knowledge': {'template': 'hunter', 'topics': {'wilds': 5}}, 'assumed': 'her age'}

    def model(config, summary=False, max_tokens=0):
        def answer(system, text):
            sent.append(text)
            if isinstance(reply, Exception):
                raise reply
            return reply if isinstance(reply, str) else json.dumps(reply)
        return answer
    ui_overrides.model_asker, web.ask.keys.state = model, lambda service: 'saved'
    try:
        status, draft = page('POST', LYDIA + '/fill', {'notes': 'Auri sings and knows the Reach.'})
        fields = draft['fields']
        check('a draft for the form', status == 200 and fields['race'] == 'Wood Elf' and fields['levels']['wilds'] == 5 and fields['levels_like'] == 'hunter'
              and fields['always_true'] == ['Auri sings', 'Knows about: the Reach'] and draft['assumed'] == 'her age' and 'religion' not in fields, draft)
        check('nothing is saved, one request', page('GET', LYDIA + '/own')[1]['bio'] == '' and len(sent) == 1, sent)
        check('the draft fits the form', page('PUT', LYDIA + '/own', fields)[0] == 200)
        page('DELETE', LYDIA + '/own')
        reply = 'A weary soldier.'
        check('a description of the player', page('POST', '/player/write', {'notes': 'soldier, tired'})[1] == {'text': 'A weary soldier.'})
        check('no notes', page('POST', '/player/write', {'notes': ' '})[0] == 400)
        reply = ConnectionError('offline, key sk-secret')
        said = page('POST', '/player/write', {'notes': 'x'})[1]['error']
        check('the key is never in the answer', 'sk-secret' not in said and 'Claude' in said, said)
        check('a failed request is an error, not a draft', page('POST', '/player/write', {'notes': 'x'})[0] == 409
              and page('POST', LYDIA + '/fill', {'notes': 'x'})[0] == 409)
        web.ask.keys.state, count = lambda service: 'missing', len(sent)
        check('without a key nothing is asked', page('POST', '/player/write', {'notes': 'x'})[0] == 409 and len(sent) == count)
    finally:
        ui_overrides.model_asker, web.ask.keys.state = old


def all_forget(page, folder):
    """Last: it empties the save."""
    status, done = page('DELETE', FAENDAL + '/memories')
    check('one NPC forgets', status == 200 and page('GET', FAENDAL + '/memories')[1]['total'] == 0 and page('GET', LYDIA + '/memories')[1]['total'] > 5, done)
    check('with a backup, and only once', list(Path(done['folder']).rglob('Faendal*.json')) and page('DELETE', FAENDAL + '/memories')[0] == 409)
    before = page('GET', '/memories/all')[1]
    check('how much there is', before['npcs'] == 5 and before['memories'] > 30, before)
    check('the save must be named', page('DELETE', '/memories/all')[0] == 400 and page('GET', '/memories/all')[1] == before)
    this = '/memories/all?world=Dova7'
    status, done = page('DELETE', this)
    check('all forgotten', status == 200 and done['memories'] == before['memories'] and page('GET', '/memories/all')[1] == {'npcs': 0, 'memories': 0}, done)
    kept = list(Path(done['folder']).rglob('Lydia*.json'))
    check('kept in a backup in the same folder', kept and str(folder / 'user') in done['folder'], done)
    check('a second time there is nothing', page('DELETE', this)[0] == 409 and page('GET', '/people')[0] == 200)
    check('the other save is whole', page('GET', '/memories/all?world=Prisoner2')[1]['memories'] == 1)
    check('a save that is not there', page('DELETE', '/memories/all?world=..%2F..')[0] == 404)


def skyrim(page):
    news = page('GET', '/news')[1]
    tower = news['items'][0]
    check('news, newest first', news['total'] == 3 and 'Valtheim' in tower['name'] and tower['text'] == 'Hulda, Belethor and 1 more know', news)
    who = {k['name']: k for k in page('GET', f"/news/{tower['id']}/who")[1]['items']}
    check('who knows', who['Lydia']['text'].startswith('Was there') and who['Hulda']['knows'] and not who['Faendal']['knows'], who)
    robbed = next(n for n in news['items'] if 'robbed' in n['name'])
    check('taken back', page('POST', f"/news/{robbed['id']}/retract")[0] == 200 and page('GET', '/news')[1]['total'] == 2)
    check('news that is gone', page('POST', '/news/nope/retract')[0] == 404)
    places = {p['name']: p for p in page('GET', '/you')[1]['places']}
    looks = [i['tone'] for i in page('GET', '/you')[1]['items'] if i['id'].startswith('seen-')]
    check('what others see on the player is a hint, not a fault', looks and set(looks) == {'soon'}, looks)
    rows = {r['id']: r for r in page('GET', '/today')[1]['items']}
    debts, weddings = [r for r in rows.values() if r['kind'] == 'debt'], [r for r in rows.values() if r['kind'] == 'wedding']
    check('today: only a debt past its day is late', [r['late'] for r in debts if '2 days late' in r['text']] == [True]
          and any(not r['late'] for r in debts), debts)
    check('today: a wedding that is near is urgent but not late', any(r['urgent'] for r in weddings) and not any(r['late'] for r in weddings), weddings)
    check('how known you are', places['Whiterun']['text'] == 'Thane. Famous. 80 gold bounty' and places['The Reach']['text'] == 'A stranger', places)


def player_facts(page):
    check('the Knowledge part is not there', page('GET', '/lore')[1] == {'items': [], 'total': 0} or 'lw_knowledge' in sys.modules)
    status, made = page('POST', '/lore', {'text': "The mill's saw broke", 'who': 'Riverwood'})
    check('a fact for a town', status == 200 and made['who'] == 'People in Riverwood', made)
    check('a hold', page('PATCH', f"/lore/{made['id']}", {'who': 'The Rift'})[1]['who'] == 'People in The Rift')
    kept = page('PATCH', f"/lore/{made['id']}", {'text': 'The saw is fixed'})[1]
    check('only the text', kept['text'] == 'The saw is fixed' and kept['who'] == 'People in The Rift', kept)
    check('the words it answers are taken back', page('PATCH', f"/lore/{made['id']}", {'who': kept['who']})[1]['who'] == kept['who'])
    check('people in a town, as it says itself', page('PATCH', f"/lore/{made['id']}", {'who': 'People in Riverwood'})[1]['who'] == 'People in Riverwood')
    check('for everyone', page('PATCH', f"/lore/{made['id']}", {'who': ''})[1]['who'] == 'Everyone')
    check('a place nobody knows', page('POST', '/lore', {'text': 'x', 'who': 'Narnia'})[0] == 400)
    check('no text', page('POST', '/lore', {'text': '', 'who': ''})[0] == 400)
    check('removed', page('DELETE', f"/lore/{made['id']}")[0] == 200 and page('GET', '/lore')[1]['total'] == 0)
    check('removed twice', page('DELETE', f"/lore/{made['id']}")[0] == 404)


def switches(page):
    found = page('GET', '/switches')[1]['items']
    pages = {'events', 'people', 'companions', 'love', 'deals', 'skyrim', 'memories', 'you'}
    check('every switch has a page and words', {s['page'] for s in found} == pages and all(s['name'] and s['help'] for s in found), found)
    for wanted in ('group.favour', 'hub.bio_changes', 'hub.clear_mantella_voices', 'survival.night_watch'):
        before = next(s['on'] for s in found if s['id'] == wanted)
        page('PATCH', f'/switches/{wanted}', {'on': not before})
        now = page('GET', '/switches')[1]['items']
        others = [(s['id'], s['on']) for s in found if s['id'] != wanted]
        check(f'{wanted} turned', next(s['on'] for s in now if s['id'] == wanted) is (not before))
        check(f'{wanted}: no other changed', others == [(s['id'], s['on']) for s in now if s['id'] != wanted])
        page('PATCH', f'/switches/{wanted}', {'on': before})
        check(f'{wanted}: already so is fine', page('PATCH', f'/switches/{wanted}', {'on': before})[0] == 200)
    check('a switch takes yes or no only', page('PATCH', '/switches/group.favour', {'on': 'yes'})[0] == 400 and page('PATCH', '/switches/group.favour', {})[0] == 400)
    check('no such switch', page('PATCH', '/switches/hub.memory_budget', {'on': True})[0] == 404)


def limits(page):
    check('the limits as they ship', page('GET', '/limits')[1] == {'close': 1500, 'others': 400, 'facts': 200, 'most': 2000})
    check('one changed', page('PUT', '/limits', {'others': 600})[1] == {'close': 1500, 'others': 600, 'facts': 200, 'most': 2000})
    for body in ({'close': -1}, {'close': '1500'}, {'close': True}, {'most': 1600}, {}):
        check(f'refused: {body}', page('PUT', '/limits', body)[0] == 400 and page('GET', '/limits')[1]['close'] == 1500)


def looking_changes_nothing(page, folder):
    before = web_sample.tree(folder)
    for path in ('/today', '/people', '/people?q=troll', '/companions', '/love', '/deals', '/news', '/lore', '/moments', '/you', '/limits', '/switches',
                 LYDIA, LYDIA + '/facts', LYDIA + '/memories', LYDIA + '/memories?find=troll', LYDIA + '/own', LYDIA + '/prompt', '/people/alvor-013476/prompt',
                 '/player', LYDIA + '/versions', LYDIA + '/news', '/memories/all',
                 '/people?world=Prisoner2', '/people/ralof-02BFA0/memories?world=Prisoner2'):
        status, answer = page('GET', path)
        check(f'GET {path}', status == 200, answer)
    after = web_sample.tree(folder)
    check('no file was made or changed', before == after, sorted(k for k in {**before, **after} if before.get(k) != after.get(k)))


def no_voice_extractor(page, app):
    """The voice extractor was taken out on purpose: no route may find, cut or install voices from other mods."""
    import importlib.util
    paths = [route.path for route in app.routes if 'voice' in getattr(route, 'path', '')]
    check('no route of the mod voice extractor', not any('mod-voices' in path for path in paths), paths)
    check('asking for mod voices: not there', page('GET', '/mod-voices')[0] == 404 and page('POST', '/mod-voices/install', {'voice': 'x'})[0] in (404, 405))
    gone = ('voice_clips', 'voice_install', 'voice_archive', 'voice_scan', 'voice_page_ui', 'web.mod_voices')
    check('no extractor module in the package', all(importlib.util.find_spec(f'living_world.{name}') is None for name in gone))


def nothing_yet(web, folder):
    """A new player: no save, no game files."""
    from living_world import lw_state
    app, saved = FastAPI(), lw_state.DATA_DIR
    lw_state.DATA_DIR = str(folder / 'no-channel')
    web.register_routes(app, Config(folder / 'new'), lambda: None)
    page = Page(app)
    for path in ('/today', '/people', '/companions', '/news', '/switches'):
        status, answer = page('GET', path)
        check(f'without a save: {path}', status == 200 and (path in ('/switches', '/people') or answer['items'] == []), answer)
    check('without a save: love, deals, memories, you', page('GET', '/love')[1]['partners'] == [] and page('GET', '/deals')[1]['debts'] == []
          and page('GET', '/moments')[1]['moments'] == [] and page('GET', '/you')[1]['name'] is None)
    check('a memory needs a save', page('POST', LYDIA + '/memories', {'text': 'x'})[0] in (404, 409))
    lw_state.DATA_DIR = saved


def built_page(page, web, folder):
    files, old = web.files, web.files.STATIC
    files.STATIC = folder / 'static'
    check('a page that was not built says so', page.client.get('/living-world/').status_code == 404)
    (folder / 'static' / 'assets').mkdir(parents=True)
    (folder / 'static' / 'index.html').write_text('<p>the page</p>', encoding='utf-8')
    (folder / 'static' / 'assets' / 'a.js').write_text('let a;', encoding='utf-8')
    check('the page', page.client.get('/living-world/').text == '<p>the page</p>')
    check('a page inside it', page.client.get('/living-world/people/lydia').text == '<p>the page</p>')
    check('a script', 'javascript' in page.client.get('/living-world/assets/a.js').headers['content-type'])
    check('no file outside the folder', 'memory_budget' not in page.client.get('/living-world/..%2fsettings.json').text
          and 'memory_budget' not in page.client.get('/living-world/%2e%2e/settings.json').text)
    files.STATIC = old


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    folder = Path(tmp)
    web_sample.make(folder)
    import lw_knowledge  # noqa: F401 - the Knowledge part is installed
    from living_world import settings, web
    settings.save(settings.PATH, settings.load(settings.PATH))
    app = FastAPI()
    web.register_routes(app, Config(folder), lambda: None)
    page = Page(app)
    looking_changes_nothing(page, folder)
    callers(page)
    for part in (people, memories, facts, skyrim, player_facts, switches, limits):
        part(page)
    own_versions(page, folder)
    no_voice_extractor(page, app)
    player_presets(page, folder)
    for part in (npc_versions, knowledge_levels, told_to_others, told_and_forgotten):
        part(page)
    filled_by_the_model(page, web)
    all_forget(page, folder)
    built_page(page, web, folder)
    nothing_yet(web, folder)
    check('the page needs no Gradio', 'gradio' not in sys.modules)
    os.chdir(START)

sys.exit(1 if FAILS else 0)
