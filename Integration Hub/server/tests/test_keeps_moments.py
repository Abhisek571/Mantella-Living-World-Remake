"""Offline tests: small things kept from talks (keeps.py), moments brought up again (moments.py), quarrels and making up.
Run with a Python 3.11: test_keeps_moments.py <repo server dir>"""
import json, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import archive, keeps, lw_state, memory, moments, sheet  # noqa: E402

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

tmp = tempfile.mkdtemp()
lw_state.DATA_DIR = os.path.join(tmp, 'channel'); os.makedirs(lw_state.DATA_DIR)

# ---------- reading the summary reply ----------
SAID = ("Ana: How did you get that scar?\nHulda: A wolf bit my arm when I was nine, up in Ivarstead.\nAna: Be straight with me, "
        "no sweet talk.\nHulda: Fine, little sparrow. Some day I want to see the sea at Dawnstar.")
def row(kind, text, said, who='Hulda', **more): return {'who': who, 'kind': kind, 'text': text, 'said': said, **more}
def read(*rows, names=('Hulda',)): return keeps.read({'keeps': list(rows)}, SAID, list(names))
scar = row('about_self', 'A wolf bit her arm at nine near Ivarstead, which left the scar.', 'A wolf bit my arm when I was nine')
wish = row('wish', 'She longs to see the sea at Dawnstar.', 'I want to see the sea at Dawnstar', place='Dawnstar')
check('what was said is kept', [r['kind'] for r in read(scar, wish)] == ['about_self', 'wish'])
check('words that are not in the talk: made up, thrown away', read(row('joke', 'A joke about a horker.', 'the horker wore a hat')) == [])
check('too few words to prove it', read(row('joke', 'A joke.', 'a wolf')) == [])
check('at most two per talk', len(read(scar, wish, row('treat_me', 'To be straight with her.', 'Be straight with me'))) == 2)
check('a wish without a place', read(row('wish', 'Wants to travel.', 'I want to see the sea')) == [])
check('somebody who was not there', read(row('joke', 'x', 'A wolf bit my arm', who='Mikael'), names=('Hulda', 'Saadia')) == [])
check('rubbish from the model', [keeps.read(d, SAID, ['Hulda']) for d in ({}, {'keeps': 'x'}, {'keeps': [1, None, {}]})] == [[], [], []])
check('quarrel or made up, nothing else', [keeps.between({'between': b}) for b in ('quarrel', 'made_up', 'fine', None)] == ['quarrel', 'made_up', '', ''])

# ---------- keeping ----------
mem = {'recent': []}
keeps.add(mem, read(scar, wish), 10)
check('the same twice is one', keeps.add(mem, read(scar, wish), 12) == [] and len(mem['keeps']) == 2)
keeps.add(mem, [dict(who='Hulda', kind='nickname', text='calls Ana "little sparrow"', place='')], 12)
keeps.add(mem, [dict(who='Hulda', kind='nickname', text='calls Ana "hawk"', place='')], 13)
check('one nickname, the newest', [k['text'] for k in mem['keeps'] if k['kind'] == 'nickname'] == ['calls Ana "hawk"'])
for i in range(20): keeps.add(mem, [dict(who='Hulda', kind='wish', text=f'wish {i}', place=f'Place {i}')], 14 + i)
check('three wishes, the newest', [k['place'] for k in mem['keeps'] if k['kind'] == 'wish'] == ['Place 17', 'Place 18', 'Place 19'])
for i in range(20): keeps.add(mem, [dict(who='Hulda', kind='joke', text=f'joke number {i}', place='')], 40)
check('twelve in all', len(mem['keeps']) == 12)

# ---------- picking ----------
rows = [dict(id='s', kind='about_self', text='A wolf bit her arm at nine, which left the scar.', day=5), dict(id='j', kind='joke', text='The horker with a hat.', day=5),
        dict(id='n', kind='nickname', text='calls Ana hawk', day=5), dict(id='t', kind='treat_me', text='be straight with her', day=5)]
pick = lambda line, today, **days: (keeps.pick(rows, days, line, today) or {}).get('id')
check('the scar: the same story every time', pick('Where is that scar from?', 9, s=9) == 's')
check('the joke when it is touched, then five days of rest', [pick('Look, a horker!', 9, n=9), pick('Look, a horker!', 12, j=9, n=12), pick('Look, a horker!', 14, j=9, n=14)] == ['j', None, 'j'])
check('the nickname once a day', [pick('Hello.', 9), pick('Hello.', 9, n=9), pick('Hello.', 10, n=9)] == ['n', None, 'n'])
check('an older save: what was used later does not count', pick('Hello.', 8, n=20) == 'n')
check('the treat-me wish is in the fixed part, never picked', keeps.treat_lines({'keeps': rows}, 'Ana') == ['- Ana has asked them: be straight with her. They try to, in their own way.'])
check('"don\'t call me that"', all(keeps.stops_nickname(s) for s in ("Don't call me that.", 'Stop calling me sparrow!', 'Never call me that again')) and not keeps.stops_nickname('Call me Ana.'))

wishes = [dict(id='w', kind='wish', text='She longs to see the sea at Dawnstar.', place='Dawnstar', day=5)]
check('a wish comes true there, on a later day', [bool(keeps.wish_here(wishes, p, d)) for p, d in (('Dawnstar', 9), ('Dawnstar Sanctuary', 9), ('Dawnstar', 5), ('Riften', 9), ('', 9))] == [True, True, False, False, False])

# ---------- moments ----------
def moment(day, text='They danced.', flags=('moment',), **more): return dict(day=day, hour=12, text=text, flags=list(flags), **more)
def offer(entries, today=100, place='Riverwood', scene=None, **days):
    found = moments.offer({'recent': entries}, days, place, scene or {}, today)
    return found and found['text']
there = moment(50, 'At the mill.', place='Riverwood')
check('the same place', offer([there, moment(60, 'Elsewhere.', place='Riften')]) == 'At the mill.')
check('the same day a year later beats the place', offer([there, moment(500 - 365, 'Their wedding.', flags=('bond',))], today=500) == 'Their wedding.')
check('the same rain', offer([moment(50, 'In the rain.', weather='rain')], scene={'weather': 'rain'}) == 'In the rain.')
check('nothing fits: nothing', offer([moment(50, place='Riften')]) is None and offer([]) is None)
check('three days of rest', offer([there], offer=98) is None and offer([there], offer=97) == 'At the mill.')
check('never the same twice in a row', moments.offer({'recent': [there]}, {'offer_id': archive.entry_id(there)}, 'Riverwood', {}, 100) is None)
check('not in a dungeon or a fight', offer([there], scene={'dungeon': 1}) is None and offer([there], scene={'fight': 1}) is None)
check('an ordinary memory is not offered', offer([moment(50, flags=(), place='Riverwood')]) is None)
wedding = moment(50, 'Became the husband of Ana.', flags=('bond',), place='Riverwood')
check('divorced: no fond wedding', offer([wedding, moment(80, 'Is no longer the husband of Ana.', flags=('bond',))]) is None)
check('a hidden one stays hidden', offer([dict(there, hidden={'day': 1})]) is None)
check('after loading an older save', offer([moment(120, place='Riverwood')]) is None)

ask = "What did you make of that?"
fight = moment(99, 'Held the bridge with Ana against four bandits.', flags=('fought_beside',))
both = {'Lydia': {'recent': [fight]}, 'Hulda': {'recent': []}}
text = moments.own_side(ask, both, 100)
check('their own side: who was there and who was not', 'Lydia saw this: Held the bridge' in text and 'Hulda was not there and says so.' in text, text)
check('nothing recent, or another question: nothing', moments.own_side(ask, both, 110) == '' and moments.own_side('Nice weather.', both, 100) == '')

# ---------- stories ----------
saved = {'recent': [moment(50, 'Ana pulled me out of the river.', flags=('rescue',)), moment(60, 'Bought bread.', flags=())],
         'keeps': [dict(kind='about_self', text='A wolf bit her arm.', id='k1', day=5), dict(kind='joke', text='The horker.', id='k2', day=5)]}
story = lambda line, days={}: moments.story(line, 'Hulda', saved, days, 'Ana', 100)
text, told = story('Tell me a story, will you?')
check('a true one of theirs first', 'pulled me out of the river' in text and told.startswith('story '), text)
text, again = story('Got any good tales?', {told: 90})
check('told once: then their own past, without what is known already', 'own past' in text and 'A wolf bit her arm' in text and 'horker' not in text and again == '', text)
check('not asked: nothing', all(story(line) == ('', '') for line in ('', 'That is the story of my life.', 'Nice weather.')))

# ---------- quests that are a moment ----------
folder = os.path.join(tmp, 'moment_quests'); os.makedirs(folder)
Path(folder, 'a.json').write_text(json.dumps([dict(quest='Date', npc='Serana', place='The Bannered Mare', text='{player} and I had a date.'), dict(quest='x')]))
Path(folder, 'broken.json').write_text('{')
quest_store = memory.MemoryStore(os.path.join(tmp, 'saves'), 'Ana_2')
take = lambda state, who='Serana': moments.take_quests(quest_store, [(who, '2B74')], {'quest_state': {'Date': state}} if state is not None else {}, 'Ana', folder)
check('only a finished quest, for its NPC, once', [take(None), take(1), take(2, 'Lydia'), take(2), take(2)] == [0, 0, 0, 1, 0])
kept = quest_store.load('Serana', '2B74')
check('brought up again at its place', moments.offer(kept, {}, 'The Bannered Mare', {}, 100)['text'] == 'Ana and I had a date.', kept['recent'])
check('the shipped files are readable', all({'quest', 'npc', 'text'} <= set(r) for r in moments.quest_rows(str(Path(sys.argv[1]).resolve().parents[1] / 'Knowledge/SKSE/Plugins/MantellaSoftware/data/living_world/moment_quests'))))

# ---------- in a talk's memory ----------
line = 'The player asks everyone here to remember this moment: Riverwood, at dusk, in the rain.'
found = memory.talk_flags([line], 'Hulda', 'Ana')
check('the button\'s line is a moment', found == {'moment': 'Riverwood, at dusk, in the rain'}, found)
entry = {'day': 5, 'hour': 18, 'text': 'We sat by the river.'}
memory.apply_talk_flags({'recent': []}, entry, found, 5)
check('flagged, with the place', entry['flags'] == ['moment'] and entry['text'].endswith('(A moment to remember: Riverwood, at dusk, in the rain.)'))
hurt, talk = moment(3, 'Ana struck me.', flags=('harmed',)), moment(5, flags=())
mem = {'recent': [hurt, talk]}
lw_state.write_json('conversation.json', {'int': {'day': 4}})
check('the wrong is on their sheet', sheet.wrong_parts(mem, {}, {}, 'Ana') != [])
memory.settle_between(mem, talk, 'made_up', 5)
check('made up: off the sheet, and a moment', hurt['settled_day'] == 5 and talk['flags'] == ['moment'] and sheet.wrong_parts(mem, {}, {}, 'Ana') == [])
plain = moment(6, flags=()); memory.settle_between({'recent': [plain]}, plain, 'made_up', 6)
check('an apology with nothing to settle is no moment', plain['flags'] == [])
quarrel = moment(5, 'We shouted at each other.', flags=()); memory.settle_between({'recent': [quarrel]}, quarrel, 'quarrel', 5)
seen = lambda day: (lw_state.write_json('conversation.json', {'int': {'day': day}}), sheet.wrong_parts({'recent': [quarrel]}, {}, {}, 'Ana'))[1] != []
check('a quarrel shows for a week, then is over', quarrel['flags'] == ['quarrel'] and seen(5) and seen(11) and not seen(12))

# ---------- the whole way through a summary ----------
store = memory.MemoryStore(os.path.join(tmp, 'saves'), 'Ana_1')
cleaned = memory.clean({'recent': [], 'keeps': [rows[0], {'kind': 'x'}, 'y']})
check('stored and read back, rubbish dropped', cleaned['keeps'] == [rows[0]])
with store.lock('Hulda', '1A670'):
    store.save('Hulda', '1A670', dict(memory.empty(), keeps=rows))
check('don\'t call me that: gone from the file', keeps.drop_nickname(store, 'Hulda', '1A670') and [k['id'] for k in store.load('Hulda', '1A670')['keeps']] == ['s', 'j', 't'])
check('deleted on the page', keeps.remove(store, 'Hulda', '1A670', 'j') and not keeps.remove(store, 'Hulda', '1A670', 'j'))
keeps.note_used(store, 'Hulda', '1A670', 's', 9)
check('what was brought up is remembered', keeps.used(store) == {'Hulda|1A670': {'s': 9}})

# ---------- a wish comes true (live test: the greeting still saw the place of the talk before) ----------
import living_world as hub  # noqa: E402
from living_world import npc_block  # noqa: E402
with store.lock('Lydia', '0A2C94'):
    store.save('Lydia', '0A2C94', dict(memory.empty(), keeps=[dict(id='w', kind='wish', text='Lydia longs to see Solitude.', place='Solitude', day=1)]))
hub._last_store.update(store=store, people=[('Lydia', '0A2C94')])
hub._recognises_now = lambda name, ref: True
def talk_file(is_open, day, location, town):
    lw_state.write_json('conversation.json', {'int': {'talk_seq': 7, 'talk_open': is_open, 'day': day}, 'string': {'player': 'Ana', 'talk_id': '7-a' if is_open else ''}, 'stringList': {'speakers': ['0A2C8E']}})
    hub.worldlog.talk_place = lambda speakers: {'location': location, 'town': town, 'hold': ''}
def said(*lines): return hub._between_us([{'role': 'user', 'content': line} for line in lines])
npc_block._talk['gen'] = 'wish-talk'
talk_file(0, 1, 'Whiterun', 'Whiterun')
check('the greeting: the game has not written this talk yet, so nothing', said('(greeting)') == '')
talk_file(1, 4, 'The Winking Skeever', 'Solitude')
check('the next reply, in an inn of that town: the wish is done', 'as they once wished aloud' in said('(greeting)', 'Here we are.'), hub._between_talk)
done = store.load('Lydia', '0A2C94')
check('kept as a moment, the wish is done', done['keeps'][0]['done']['talk'] == '7-a' and any('as I had once wished' in e['text'] and 'moment' in e['flags'] for e in done['recent']), done['recent'])
check('said once', said('(greeting)', 'Here we are.', 'Nice town.') == '')
npc_block._talk['gen'] = 'next-talk'  # the first talk's Ended never arrived: still open under the old id
check('still the talk before: nothing yet', said('(greeting)') == '' and hub._between_talk['talk'][0] == 'wish-talk', hub._between_talk)
there = dict(wishes[0], place='Solitude', done={'day': 4, 'talk': 'x', 'seq': 9})
keep_usable, keeps.timeline.usable = keeps.timeline.usable, lambda branch, item: item.get('talk') != 'x'
check('an older save: the wish can come true again', keeps.wish_here([there], 'Solitude', 9) is there)
keeps.timeline.usable = keep_usable
check('done in this save: never again, nor brought up', keeps.wish_here([there], 'Solitude', 9) is None and keeps.pick([there], {}, 'Tell me of Solitude', 9) is None)
tools = [{'function': {'name': 'PlanOuting', 'parameters': {'properties': {'kind': {'enum': ['friends', 'date']}}}}}]
kinds = lambda *people: hub.action_filter.without_dates(tools, list(people))[0]['function']['parameters']['properties']['kind']['enum']
check('a date is offered among adults only', [kinds({'minor': 0}), kinds({'minor': 0}, {'minor': 1}), kinds({}), kinds()] == [['friends', 'date'], ['friends'], ['friends'], ['friends']])

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
