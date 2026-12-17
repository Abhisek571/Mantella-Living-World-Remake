"""Offline tests for the file channel reader (server/living_world/lw_state.py).
Run with a Python 3.11: test_lw_state.py <repo server dir>"""
import json, sys, tempfile
from pathlib import Path

SERVER = Path(sys.argv[1])
sys.path.insert(0, str(SERVER))
from living_world import lw_state

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

with tempfile.TemporaryDirectory() as tmp:
    data = Path(tmp)
    lw_state.DATA_DIR = str(data)
    # test_missing_file_returns_empty
    check('missing npc file is empty', lw_state.load_npc('000A2C94') == {})
    check('missing world file is empty', lw_state.load_world() == {})
    check('missing said-nearby is empty', lw_state.load_said_nearby() == [])
    check('missing conversation is empty', lw_state.load_conversation() == [])
    # test_reads_npc_by_base_id (JsonUtil writes ints under "int" and strings under "string")
    (data / 'npc').mkdir()
    # a name in the game's codepage (not UTF-8) must not blank the whole file
    (data / 'npc' / '0BADC0.json').write_bytes('{"string": {"name": "Sóra"}, "int": {"close": 1}}'.encode('cp1252'))
    check('non-UTF-8 file still read', lw_state.load_npc('0BADC0').get('close') == 1, lw_state.load_npc('0BADC0'))
    (data / 'npc' / '0001A67B.json').write_text(json.dumps({'int': {'close': 1, 'follower': 0, 'guard': 0, 'rated': 0},
                                                            'string': {'name': 'Alvor', 'ref_id': '00013482'}}), encoding='utf-8')
    npc = lw_state.load_npc('0001A67B')
    check('reads npc by base id', npc == {'close': 1, 'follower': 0, 'guard': 0, 'rated': 0, 'name': 'Alvor', 'ref_id': '00013482', 'base_id': '0001A67B'}, npc)
    check('base id case does not matter', lw_state.load_npc('0001a67b').get('name') == 'Alvor')
    # test_half_written_json_returns_empty
    (data / 'npc' / '00000BAD.json').write_text('{"int": {"close": 1', encoding='utf-8')
    check('half-written npc file is empty', lw_state.load_npc('00000BAD') == {})
    (data / 'world.json').write_text('not json at all', encoding='utf-8')
    check('broken world file is empty', lw_state.load_world() == {})
    check('path tricks refused', lw_state.load_npc('../world') == {} and lw_state.load_npc('') == {})
    # conversation: the list of speakers by base id, each with its npc file
    (data / 'conversation.json').write_text(json.dumps({'stringList': {'speakers': ['0001A67B', '00000BAD', '0000DEAD', '../x']}}), encoding='utf-8')
    speakers = lw_state.load_conversation()
    check('conversation lists speakers with their state', speakers[0].get('name') == 'Alvor' and speakers[0]['close'] == 1, speakers)
    check('speakers without a readable file are kept with no state (strangers)',
          speakers[1:] == [{'base_id': '00000BAD'}, {'base_id': '0000DEAD'}], speakers)
    # world.json and said_nearby.json in the same JsonUtil shape
    (data / 'world.json').write_text(json.dumps({'int': {'mq_stage': 10}, 'string': {'war_side': 'none'}}), encoding='utf-8')
    check('world flattened', lw_state.load_world() == {'mq_stage': 10, 'war_side': 'none'}, lw_state.load_world())
    (data / 'world.json').write_text(json.dumps({'fame': {'Whiterun': 3}, 'hold': 'Whiterun', 'events': []}), encoding='utf-8')
    check('plain world file read as it is', lw_state.load_world() == {'fame': {'Whiterun': 3}, 'hold': 'Whiterun', 'events': []}, lw_state.load_world())
    (data / 'npc' / '00BEEF.json').write_text(json.dumps({'string': {'name': 'Brynjolf', 'hold': 'Rift'}, 'stringList': {'groups': ['Thieves Guild']}}), encoding='utf-8')
    check('npc groups list read', lw_state.load_npc('00BEEF').get('groups') == ['Thieves Guild'], lw_state.load_npc('00BEEF'))
    (data / 'said_nearby.json').write_text(json.dumps({'lines': [{'speaker': 'Serana', 'text': 'Nice night.'}]}), encoding='utf-8')
    check('said nearby lines', lw_state.load_said_nearby() == [{'speaker': 'Serana', 'text': 'Nice night.'}])
    check('missing banter file is empty', lw_state.load_banter() == {})
    (data / 'banter.json').write_text(json.dumps({'int': {'active': 1}, 'string': {'seed': 'The fight just ended.'}}), encoding='utf-8')
    check('banter flattened', lw_state.load_banter() == {'active': 1, 'seed': 'The fight just ended.'}, lw_state.load_banter())
    # test_jobs_text: Missives board jobs from each speaker's file, one line per speaker that has one
    speakers = [{'name': 'Alvor', 'job': 'You need Iron Ore brought to you; you posted a notice on the job board for it.'},
                {'name': 'Hilde', 'job': ''}, {'name': 'Sigrid'}]
    text = lw_state.jobs_text(speakers)
    check('jobs text for givers only', text == 'Job board work Alvor knows about:\n- You need Iron Ore brought to you; you posted a notice on the job board for it.', text)
    check('Followers facts have an owner', lw_state.fact_owner('fact_mlwf_orders') == 'Followers')
    check('Touch preferences have an owner', lw_state.fact_owner('fact_mlwt_prefs') == 'Touch')
    check('OStim Expansion favourites have an owner', lw_state.fact_owner('fact_mae_favourites') == 'OStim Expansion')
    check('OStim Expansion affection keeps its owner', lw_state.fact_owner('fact_affection_together') == 'OStim Expansion')
    check('a Touch preference is dropped without Touch',
          lw_state.game_facts({'fact_mlwt_prefs': '1|-1|2|Likes hugs.'}, 5, {'OStim Expansion'}) == [])
    check('no jobs, no text', lw_state.jobs_text([{'name': 'Hilde'}]) == '')

with tempfile.TemporaryDirectory() as tmp:
    lw_state.DATA_DIR = tmp
    check('no day when the file is missing', lw_state.load_today() is None)
    (Path(tmp) / 'conversation.json').write_text(json.dumps({'int': {'day': 44}}), encoding='utf-8')
    check('today read from the conversation file', lw_state.load_today() == 44)
    (Path(tmp) / 'conversation.json').write_text(json.dumps({'int': {'day': True}}), encoding='utf-8')
    check('a day that is not a number is ignored', lw_state.load_today() is None)
facts = lw_state.game_facts({'name': 'Lydia', 'fact_healed': '40|-1|3|You healed Lydia', 'fact_food': '41|42|1|Ate stew',
                             'fact_old': '10|20|2|Gone by now', 'fact_broken': 'nonsense', 'fact_bad': 'a|b|c|text',
                             'FACT_UPPER': '42|-1|2|Key case does not matter', 'other': '1|2|3|not a fact', 'fact_num': 5}, 42)
check('expired, broken and other keys left out', [f['text'] for f in facts] == ['You healed Lydia', 'Key case does not matter', 'Ate stew'], facts)
check('no expiry check without a day', len(lw_state.game_facts({'fact_old': '10|20|2|Gone by now'}, None)) == 1)
later = {'fact_a': '43|-1|2|after midnight', 'fact_b': '44|-1|2|from a later save', 'fact_c': '-1|-1|2|no date'}
check('a fact of a later save is left out, one from after midnight is kept',
      [f['text'] for f in lw_state.game_facts(later, 42)] == ['no date', 'after midnight'], lw_state.game_facts(later, 42))
check('no later-day check without a day', len(lw_state.game_facts(later, None)) == 3)
with tempfile.TemporaryDirectory() as tmp:
    lw_state.DATA_DIR = tmp
    (Path(tmp) / 'npc').mkdir()
    (Path(tmp) / 'conversation.json').write_text(json.dumps({'string': {'player': 'Vega'}}), encoding='utf-8')
    for base, owner in (('000901', 'Inga'), ('000902', 'vega'), ('000903', '')):
        (Path(tmp) / 'npc' / f'{base}.json').write_text(json.dumps({'int': {'minor': 0}, 'string': {
            'name': 'Hulda', 'player': owner, 'fact_mlwf_party': "-1|-1|2|In Inga's party."}}), encoding='utf-8')
    has_fact = {base: 'fact_mlwf_party' in lw_state.load_npc(base) for base in ('000901', '000902', '000903')}
    check("another character's module facts are left out, the current one's and unknown ones kept",
          has_fact == {'000901': False, '000902': True, '000903': True} and lw_state.load_npc('000901').get('minor') == 0, has_fact)
check('a text may hold the separator', lw_state.game_facts({'fact_x': '1|-1|1|a|b'}, 5)[0]['text'] == 'a|b')
check('no npc means no facts', lw_state.game_facts(None, 5) == [])

check('data dir is next to the exe folder', lw_state.default_data_dir().replace('\\', '/').endswith('StorageUtilData/MantellaLivingWorld'))

# game words in any letter case (Papyrus reuses a spelling it already holds): keys, sections and names
import json as _json, tempfile as _tempfile, os as _os
from living_world import console as _console
with _tempfile.TemporaryDirectory() as tmp:
    lw_state.DATA_DIR = tmp
    _os.makedirs(_os.path.join(tmp, 'npc'))
    with open(_os.path.join(tmp, 'conversation.json'), 'w', encoding='utf-8') as f:
        _json.dump({'Int': {'DAY': 12, 'talk_open': 1}, 'STRING': {'Player': 'Player', 'Talk_ID': 't1'},
                    'StringList': {'Speakers': ['013489']}}, f)
    with open(_os.path.join(tmp, 'npc', '013489.json'), 'w', encoding='utf-8') as f:
        _json.dump({'int': {'Minor': 0}, 'string': {'Name': 'Gerdur'}}, f)
    check('case: day, player, talk id and speakers read whatever the letter case',
          lw_state.load_today() == 12 and lw_state.load_player_name() == 'Player' and _console._talk_id() == 't1'
          and [s.get('name') for s in lw_state.load_conversation()] == ['Gerdur'] and lw_state.load_npc('013489').get('minor') == 0)
    with open(_os.path.join(tmp, 'battles.json'), 'w', encoding='utf-8') as f:
        _json.dump({'player': 'PLAYER', 'fights': [{'id': 1}]}, f)
    check('case: the same character in other letters keeps its fights', lw_state.load_battles() == [{'id': 1}])
    check('case: the same character in other letters keeps world.json', lw_state.world_current({'player': 'PLAYER'}, 'Player', None))
    rows = _console.read_queue({'STRINGLIST': {'Key': ['k1', ''], 'Text': ['give me gold', 'x'], 'Refs': ['', ''],
                                               'Names': ['', ''], 'Time': ['12', ''], 'Player': ['PLAYER', ''], 'Tool': ['1', '']}})
    check('case: Console wishes read with keys in any case; a row without a key is left out (and logged)', [r['key'] for r in rows] == ['k1'], rows)
    check('case: a wish by the same character in other letters is answered',
          _console._refused(rows[0], {'console_actions': True}, 'Player', 12) == '', _console._refused(rows[0], {'console_actions': True}, 'Player', 12))

# tools/build.py finds Git Bash explicitly (a bare "bash" is WSL's on many PCs and cannot run the Spriggit wrapper)
import importlib.util as _ilu, shutil as _shutil
_spec = _ilu.spec_from_file_location('mlw_build_test', _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), '..', 'tools', 'build.py'))
_os.environ.setdefault('MLW_MO2', _os.getcwd()); _os.environ.setdefault('MLW_GAME', _os.getcwd())
_build = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_build)
with _tempfile.TemporaryDirectory() as tmp:
    fake = _os.path.join(tmp, 'Git', 'bin', 'bash.exe'); _os.makedirs(_os.path.dirname(fake)); open(fake, 'w').close()
    old = dict(_os.environ)
    try:
        _os.environ.pop('MLW_BASH', None)
        _os.environ['ProgramFiles'] = tmp
        check('build: Git Bash under Program Files is used, not a bare "bash"', _build.git_bash() == fake, _build.git_bash())
        _os.environ['MLW_BASH'] = fake
        check('build: MLW_BASH wins', _build.git_bash() == fake)
    finally:
        _os.environ.clear(); _os.environ.update(old)

# two guards of one kind in a talk: the second has a file of their own ("<base id>-<reference id>"), so each keeps their own
# standing; the files of an older game side are read as before
import types


def guard(data, file_id, ref_id, close, name='Whiterun Guard', minor=0):
    (data / 'npc' / f'{file_id}.json').write_text(json.dumps(
        {'string': {'name': name, 'ref_id': ref_id, 'base_full': '000' + file_id[:5]}, 'int': {'close': close, 'minor': minor}}), encoding='utf-8')


def talk(data, speakers, ids=None, names='', only=None):
    """load_conversation with these file names in conversation.json and, from Mantella, these base ids and names."""
    (data / 'conversation.json').write_text(json.dumps({'stringList': {'speakers': speakers}}), encoding='utf-8')
    registry = types.SimpleNamespace(speaking_ids=ids, speaking=names)
    if only is not None:
        registry.only_speaker = only
    sys.modules['src.extensions'] = types.SimpleNamespace(_registry=registry)
    try:
        return lw_state.load_conversation()
    finally:
        del sys.modules['src.extensions']


with tempfile.TemporaryDirectory() as tmp:
    data = Path(tmp)
    lw_state.DATA_DIR = str(data)
    (data / 'npc').mkdir()
    guard(data, '01A2B3', '000AAAAA', 1)
    guard(data, '01A2B3-000BBBBB', '000BBBBB', 0)
    guard(data, '0A2C94', '000A2C94', 1, 'Lydia')
    both = ['01A2B3', '01A2B3-000BBBBB']
    for name, ids, names in (('from the game only', None, ''), ('with the ids and names from Mantella', ['01A2B3', '01A2B3'], 'Whiterun Guard, Whiterun Guard 2')):
        found = talk(data, both, ids, names)
        check(f'two guards, {name}: each with their own standing', [(s.get('ref_id'), s.get('close'), s['base_id']) for s in found]
              == [('000AAAAA', 1, '01A2B3'), ('000BBBBB', 0, '01A2B3')], found)
    found = talk(data, ['01A2B3'], ['01A2B3', '01A2B3'], 'Whiterun Guard, Whiterun Guard 2')
    check('an older game side (one file for both) is read as before', len(found) == 1 and found[0]['close'] == 1, found)
    check('a file of their own by its name', lw_state.load_npc('01A2B3-000BBBBB')['ref_id'] == '000BBBBB')
    check('path tricks in it refused', lw_state.load_npc('01A2B3-../world') == {} and lw_state.load_npc('01A2B3-') == {})
    guard(data, '01A2B3-0C0D0D0D', '0C0D0D0D', 0, 'Little Ina', minor=1)
    found = talk(data, ['01A2B3', '01A2B3-0C0D0D0D'], ['01A2B3', '01A2B3'], 'Little Ina, Whiterun Guard')
    check("two mods' NPCs whose base ids end alike: each reads their own file", {s.get('name'): s.get('minor') for s in found} == {'Whiterun Guard': 0, 'Little Ina': 1}, found)
    found = talk(data, ['01A2B3'], ['01A2B3', '01A2B3'], 'Little Ina, Whiterun Guard')
    check('...and the one the game has not written yet is there with no state', [s.get('minor') for s in found] == [0, None], found)

    # Mantella Remake lets one person answer at a time
    everyone = ['01A2B3', '0A2C94']
    names = lambda found: [s.get('name') for s in found]
    check('only the one who answers', names(talk(data, everyone, everyone, 'Whiterun Guard, Lydia', lambda: '0a2c94')) == ['Lydia'])
    check('...also before the game wrote the speakers', names(talk(data, [], everyone, 'Whiterun Guard, Lydia', lambda: '0A2C94')) == ['Lydia'])
    check('...both guards of one kind when one of them answers', len(talk(data, both + ['0A2C94'], only=lambda: '01A2B3')) == 2)
    def broken(): raise RuntimeError('no talk')
    for name, only in (('nobody named', lambda: ''), ('somebody who is not in the talk', lambda: '0FFFFF'), ('no id at all', lambda: 'Lydia'), ('None', lambda: None), ('an error', broken)):
        check(f'everyone with {name}', names(talk(data, everyone, only=only)) == ['Whiterun Guard', 'Lydia'])

    # a file that stays locked is not an empty one: what is added to it is written once it can be read
    real_tries, lw_state.REPLACE_TRIES = lw_state.REPLACE_TRIES, 2
    locked = set()
    def locked_open(path, *args, **kw):
        if Path(str(path)).name in locked:
            raise PermissionError(13, 'locked', str(path))
        return open(path, *args, **kw)
    lw_state.open = locked_open
    try:
        lw_state.write_profile('0A2C94', {'talk': 3})
        lw_state.ack_scenes(['Lydia|1.5'])
        locked.update([lw_state.PROFILES, lw_state.SCENE_ACK])
        lw_state._memo.clear()
        try:
            lw_state.write_profile('01A2B3', {'talk': 1})
            refused = False
        except OSError:
            refused = True
        check('a locked profiles file is not written over', refused and json.loads((data / lw_state.PROFILES).read_text(encoding='utf-8')) == {'int': {'0a2c94_talk': 3}})
        check('a locked list of kept scenes is not written over', lw_state.ack_scenes(['Hod|2.5']) is False
              and json.loads((data / lw_state.SCENE_ACK).read_text(encoding='utf-8'))['stringList']['stored'] == ['Lydia|1.5'])
        lw_state.write_json(lw_state.PROFILES, {'int': {}}, whole=True)
        check('a file written as a whole is', json.loads((data / lw_state.PROFILES).read_text(encoding='utf-8')) == {'int': {}})
        locked.clear()
        check('once it can be read, both are in it', lw_state.ack_scenes(['Hod|2.5']) is True
              and json.loads((data / lw_state.SCENE_ACK).read_text(encoding='utf-8'))['stringList']['stored'] == ['Lydia|1.5', 'Hod|2.5'])
    finally:
        del lw_state.open
        lw_state.REPLACE_TRIES = real_tries

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
