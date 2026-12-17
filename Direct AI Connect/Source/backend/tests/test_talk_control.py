"""Offline tests: what the player picks in Living World's talk box (src/conversation/talk_control.py) and how the running
talk uses it: interrupt, danger, whisper, shout, look, walked away.
Run with a Python 3.11: test_talk_control.py <repo Source/backend dir>"""
import ast, importlib.util, json, logging, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace as NS

BACKEND = Path(sys.argv[1]).resolve()
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

def load(name):
    spec = importlib.util.spec_from_file_location(name, BACKEND / f'src/conversation/{name}.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
control, earshot = load('talk_control'), load('earshot')

tmp = tempfile.mkdtemp()
path = os.path.join(tmp, 'talk_control.json')
rows = []
def pick(what, text=''):
    rows.append((str(len(rows)), what, text))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'stringList': {k: [r[i] for r in rows] for i, k in enumerate(('key', 'do', 'text'))}}, f)

PLAIN = {'voice': 'normal', 'to': '', 'look': False}
check('no file: nothing picked', control.TalkControl(path).take_line() == PLAIN)
pick('interrupt'); pick('whisper', 'Lydia')
talk = control.TalkControl(path); talk.poll()
check('picks of an older talk are ignored', talk.take_cut() == '' and talk.take_line() == PLAIN)
pick('interrupt'); talk.poll()
check('interrupt comes through', talk.take_cut() == 'interrupt')
talk.poll()
check('and only once', talk.take_cut() == '')
pick('whisper', 'Lydia'); pick('look')
check('whisper and look go with the next line', talk.take_line() == {'voice': 'whisper', 'to': 'Lydia', 'look': True})
check('and only with that line', talk.take_line() == PLAIN)
pick('look')
check('a look without a line, once', talk.take_look() and not talk.take_look())
pick('shout'); pick('normal')
check('taken back in the box: an ordinary line', talk.take_line() == PLAIN)
pick('danger'); talk.take_line(); talk.poll()
check('a cut that came after the reply is gone with the next line', talk.take_cut() == '')
pick('leave'); talk.poll()
check('walked away, once', talk.take_leave() and not talk.take_leave())
Path(path).write_text('{"stringList": {"key": ["x"', encoding='utf-8'); talk.poll()
check('a half-written file changes nothing', talk.take_line() == PLAIN)
pick('shout')
check('and is read once it is whole', talk.take_line()['voice'] == 'shout')
for bad in ('[]', '{"stringList": []}', '{"stringList": {"key": ["q"]}}', '\xff'):
    Path(path).write_text(bad, encoding='latin-1'); talk.poll()
check('a damaged file changes nothing', talk.take_line() == PLAIN)

# ---------- files for the game ----------
def told(name): return json.loads(Path(tmp, name).read_text(encoding='utf-8'))
control.TalkControl(path, vision=True)
check('the game hears that the box works here, with pictures', told('talk_box.json') == {'int': {'ready': 1, 'vision': 1}})
talk = control.TalkControl(path)
check('and without pictures', told('talk_box.json')['int']['vision'] == 0)
talk.shouted('Hulda!')
check('nobody near: nobody is called', not Path(tmp, 'shout_join.json').exists())
inn = ['Mikael', 'Hulda', 'Whiterun Guard', 'Whiterun Guard', 'Uthgerd the Unbroken', 'Saadia', 'Sinmir', 'Old Man']
Path(tmp, 'shout_near.json').write_text(json.dumps({'stringList': {'name': inn}}), encoding='utf-8')
talk.shouted('Quiet, everyone!')
check('a line that names nobody calls nobody', not Path(tmp, 'shout_join.json').exists())
talk.shouted('Uthgerd! Hulda, come here, and Mikael too!')
check('the first two named come', told('shout_join.json')['intList']['who'] == [4, 1], told('shout_join.json'))
check('"Guard!" calls a guard, the whole inn never comes', control.called('Guard! Guard!', inn) == [2, 3])
check('"the" and "and" are no names', control.called('The bread and the cheese!', inn) == [])
check('no Living World folder: nothing is written, nothing fails', control.TalkControl(os.path.join(tmp, 'none', 'x.json')).take_line() == PLAIN)

# ---------- who hears a shout ----------
far = {'lw_same_space': True, 'lw_distance_m': 25, 'lw_los': True, 'lw_asleep': False}
wall = {**far, 'lw_distance_m': 10, 'lw_los': False}
check('25 m: heard only when shouted', earshot.hears(far, shout=True) and not earshot.hears(far))
check('through a wall at 10 m: heard only when shouted', earshot.hears(wall, shout=True) and not earshot.hears(wall))
check('asleep: not even a shout', not earshot.hears({**far, 'lw_asleep': True}, shout=True))

# ---------- in the talk ----------
source = (BACKEND / 'src/conversation/conversation.py').read_text(encoding='utf-8')
tree = ast.parse(source)
whispered = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'whispered_line']
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Conversation')
NAMES = ('continue_conversation', '__cut_rest', '__note_sentence', 'retrieve_sentence_from_queue')
methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in NAMES]
for m in methods:
    m.decorator_list = []
check('methods present', len(methods) == len(NAMES) and len(whispered) == 1)
class AssistantMessage:
    def __init__(self, config=None): self.said = []
    def add_sentence(self, s): self.said.append(s.text)
Clock = NS(now=0.0)
def sleep(seconds): Clock.now += seconds
comm = NS(**{k: k for k in ('KEY_REPLYTYPE_ENDCONVERSATION', 'KEY_REQUESTTYPE_TTS', 'KEY_REPLYTYPE_NPCACTION', 'KEY_REPLYTYPE_NPCTALK',
                            'KEY_REPLYTYPE_PLAYERTALK', 'ACTION_REMOVECHARACTER')})
space = {'AssistantMessage': AssistantMessage, 'logger': logging.getLogger('t'), 'comm_consts': comm, 'time': NS(time=lambda: Clock.now, sleep=sleep),
         'trim_limits': lambda *a: None, '_conversation_limit': lambda: 0, '_system_tokens': lambda *a: 0, 'beyond_busy_cap': lambda *a: False,
         'checked_actions': lambda actions, name: actions, 'fill_action_speakers': lambda *a: None, 'radiant': type('radiant', (), {}),
         'FunctionManager': NS(any_action_requires_response=lambda a: False), 'Sentence': object}
exec(compile(ast.fix_missing_locations(ast.Module(body=whispered + [ast.ClassDef(name='Conversation', bases=[], keywords=[], body=methods, decorator_list=[])],
                                                  type_ignores=[])), 'conversation.py', 'exec'), space)

lydia = NS(name='Lydia', is_player_character=False)
def line(text, actions=(), system=False):
    return NS(text=text, actions=list(actions), speaker=lydia, is_system_generated_sentence=system, voice_line_duration=3.0)

def new_talk(*sentences):
    t = space['Conversation'].__new__(space['Conversation'])
    queue, messages, log = list(sentences), [], []
    values = dict(awaiting_player_input=False, llm_client=NS(is_too_long=lambda *a: False), messages=NS(
        get_last_message=lambda: messages[-1] if messages else None, add_message=messages.append), dual_input=True, stt=None, mic_input=False,
        allow_interruption=False, sentences=NS(get_next_sentence=lambda: queue.pop(0) if queue else None, clear=queue.clear),
        context=NS(npcs_in_conversation=NS(contains_multiple_npcs=lambda: False, get_non_player_characters=lambda: [lydia]),
                   config=NS(wait_time_buffer=0)),
        reply_sentence_counts={}, busy_cap_on=True, control=control.TalkControl(path), cut_off=None, first_reply_finished=False,
        stop_generation=lambda: log.append('stopped'), write_journal=lambda: log.append('journal'))
    for key, value in values.items():
        setattr(t, f'_Conversation__{key}', value)
    t.has_already_ended, t.TOKEN_LIMIT_PERCENT, t.last_sentence_audio_length, t.last_sentence_start_time = False, 1, 0, 0
    t.initiate_end_sequence = lambda: log.append('end')
    return t, queue, messages, log

rows.clear(); pick('shout')
t, queue, messages, log = new_talk(line('One.'), line('Two.'), line('Three.'))
check('the first line is said', t.continue_conversation()[1].text == 'One.')
started = Clock.now
pick('interrupt')
reply = t.continue_conversation()
check('interrupted: the player has the word', reply == ('KEY_REPLYTYPE_PLAYERTALK', None) and t._Conversation__awaiting_player_input)
check('at once, the running line plays on by itself', Clock.now - started < 0.1)
check('the rest is dropped', queue == [] and 'stopped' in log)
check('and never enters the history', [m.said for m in messages] == [['One.']])
check('the next line says who was cut off', t._Conversation__cut_off == 'Lydia')

t, queue, messages, log = new_talk(line('One.'), line('Two.'))
t.continue_conversation(); pick('danger'); t.continue_conversation()
check('a fight drops the rest too, without a cut-off note', queue == [] and t._Conversation__cut_off is None)

gold = {'identifier': 'give_gold'}
t, queue, messages, log = new_talk(line('One.'), line('', [gold]), line('Two.'))
t.continue_conversation(); pick('interrupt')
check('an action still runs', t.continue_conversation()[1].actions == [gold])
check('then the rest is dropped', t.continue_conversation()[0] == 'KEY_REPLYTYPE_PLAYERTALK' and queue == [])
t, queue, messages, log = new_talk(line('Here is the gold.', [gold]))
pick('interrupt')
check('a line with an action is said', t.continue_conversation()[1].text == 'Here is the gold.')

t, queue, messages, log = new_talk(line('Safe travels.', system=True))
pick('danger')
check('a fight never cuts the goodbye', t.continue_conversation()[1].text == 'Safe travels.')
t, queue, messages, log = new_talk(line('One.'))
pick('leave'); t.continue_conversation()
check('walked away: the talk ends the normal way', log == ['end'])

people = [lydia, NS(name='Hulda')]
pick_whisper = {'voice': 'whisper', 'to': 'Hulda', 'look': False}
check('the whisper button writes the whisper the talk knows', space['whispered_line']('Meet me.', pick_whisper, people) == 'whisper to Hulda: Meet me.')
check('which earshot understands', earshot.parse_whisper('whisper to Hulda: Meet me.', ['Lydia', 'Hulda']) == ('Hulda', 'Meet me.'))
check('alone with one NPC: an ordinary line', space['whispered_line']('Hi.', pick_whisper, people[1:]) == 'Hi.')
check('she left meanwhile: an ordinary line', space['whispered_line']('Hi.', pick_whisper, [lydia, NS(name='Saadia')]) == 'Hi.')

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
