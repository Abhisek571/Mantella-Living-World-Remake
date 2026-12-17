"""Offline tests: vision on request (Mantella's on-demand vision, with the Look action enabled) still sends an image
with the first reply in a place and when the player asks the NPC to look (conversation.py image_reason and
Conversation.__request_image_when_useful). The helpers are taken out of conversation.py, so none of Mantella's
imports are needed.
Run with a Python 3.11: test_vision_request.py <repo Source/backend dir>"""
import ast, logging, re, sys
from enum import Enum
from pathlib import Path
from types import SimpleNamespace as NS

BACKEND = Path(sys.argv[1]).resolve()
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

log = logging.getLogger('vision-request-test')
REL = 'src/conversation/conversation.py'
source = (BACKEND / REL).read_text(encoding='utf-8')
tree = ast.parse(source)
pattern = [n for n in tree.body if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'LOOK_REQUEST' for t in n.targets)]
names = [n for n in tree.body if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) in ('LOOK_SETTING', '(LOOK_WHEN_ASKED, LOOK_EVERY_REPLY)')]
helper = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('image_reason', 'look_setting', 'reply_client', 'drop_image_requests')]
check('helpers present', len(pattern) == 1 and len(names) == 2 and len(helper) == 4)
space = {'re': re}
exec(compile(ast.Module(body=pattern + names + helper, type_ignores=[]), REL, 'exec'), space)
image_reason = space['image_reason']

check('first reply of a talk (no image yet): image', image_reason('Whiterun', None, '') == 'new place')
check('place changed: image', image_reason('Dragonsreach', 'Whiterun', 'Hello.') == 'new place')
check('same place, normal line: no image', image_reason('Whiterun', 'Whiterun', 'How much for a ride to Riften?') == '')
for line in ('Look at this sword.', 'Can you see this?', 'Check out my new armor!', 'What do you think of this helmet?',
             'look over here', 'Look around, what do you see?', 'Look over there.', 'See that?', 'Take a look at these flowers.', 'Watch this.'):
    check(f'asks to look: {line!r}', image_reason('Whiterun', 'Whiterun', line) == 'asked to look')
for line in ('See you later.', 'I will look for work.', 'Looking good.', 'What do you think?', ''):
    check(f'not a look request: {line!r}', image_reason('Whiterun', 'Whiterun', line) == '')

# ---------- the method: only in on-demand mode, remembers the place ----------
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Conversation')
method = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '__request_image_when_useful']
for m in method:
    m.decorator_list = []
node = ast.ClassDef(name='Conversation', bases=[], keywords=[], body=method, decorator_list=[])
ns = {**space, 'logger': log}
exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), REL, 'exec'), ns)
Conv = ns['Conversation']

class Mode(Enum):
    DISABLED, ALWAYS_ON, ON_DEMAND = 'disabled', 'always_on', 'on_demand'

class Client:
    def __init__(self, mode): self._vision_mode, self.asked = NS(value=mode), 0
    def enable_vision_for_next_call(self):
        self.asked += 1
        self._enable_vision_next_call = True

class ChatManager:
    """Picks the reply's client as Mantella 0.14 does: its own, or the NPC's own in a one-on-one talk."""
    def __init__(self, client, own=None):
        self.__client, self.__per_character_clients = client, dict(own or {})
    def _get_per_character_client(self, npc): return self.__per_character_clients.get(npc.name, self.__client)

lydia = NS(name='Lydia')
def people(group=False, npc=lydia): return NS(last_added_character=npc, contains_multiple_npcs=lambda: group)

def talk_with(mode, location='Whiterun', manager=None, group=False, when='Automatic'):
    talk = Conv.__new__(Conv)
    talk._Conversation__llm_client = Client(mode)
    talk._Conversation__output_manager = manager or ChatManager(talk._Conversation__llm_client)
    talk._Conversation__context = NS(location=location, npcs_in_conversation=people(group), config=NS(definitions=NS(get_string_value=lambda name: {'vision_when': when}[name])))
    talk._Conversation__image_location = None
    return talk

talk = talk_with('on_demand')
talk._Conversation__request_image_when_useful('')
check('on demand: greeting gets an image', talk._Conversation__llm_client.asked == 1 and talk._Conversation__image_location == 'Whiterun')
talk._Conversation__request_image_when_useful('How are you?')
check('on demand: a normal line gets none', talk._Conversation__llm_client.asked == 1)
talk._Conversation__request_image_when_useful('Look at this.')
check('on demand: "look at this" gets one', talk._Conversation__llm_client.asked == 2)
talk._Conversation__context.location = 'Dragonsreach'
talk._Conversation__request_image_when_useful('Hello.')
check('on demand: new place gets one', talk._Conversation__llm_client.asked == 3)
for mode in ('always_on', 'disabled'):
    other = talk_with(mode)
    other._Conversation__request_image_when_useful('Look at this.')
    check(f'{mode}: left alone', other._Conversation__llm_client.asked == 0)
def asked(mode, when, *lines):
    talk = talk_with(mode, when=when)
    talk._Conversation__llm_client._vision_mode = Mode(mode)
    for line in lines:
        talk._Conversation__request_image_when_useful(*line)
    return talk._Conversation__llm_client.asked, talk._Conversation__llm_client._vision_mode.value
for mode in ('on_demand', 'always_on'):
    check(f'only when asked ({mode}): not at the start, not for a plain line', asked(mode, 'Only when I ask', ('',), ('Hello.',)) == (0, 'on_demand'))
    check(f'only when asked ({mode}): when asked, in words or in the box', asked(mode, 'Only when I ask', ('Look at this.',), ('Hello.', True)) == (2, 'on_demand'))
check('every reply: each one', asked('on_demand', 'Every reply', ('',), ('Hello.',), ('Bye.',)) == (3, 'on_demand'))
check('automatic: Look around in the box', asked('on_demand', 'Automatic', ('',), ('Hello.', True)) == (2, 'on_demand'))
check('no vision: the setting changes nothing', asked('disabled', 'Every reply', ('Look at this.', True)) == (0, 'disabled'))
broken = talk_with('on_demand'); broken._Conversation__context = None
broken._Conversation__request_image_when_useful('Look at this.')
check('an error never stops the talk', True)

# the image goes with the next reply whichever client answers it
main, own = Client('on_demand'), Client('on_demand')
talk = talk_with('on_demand', manager=ChatManager(main, {'Lydia': own}))
talk._Conversation__request_image_when_useful('Look at this.')
check('an NPC with a model of their own: their client gets the request', (own.asked, main.asked, talk._Conversation__llm_client.asked) == (1, 0, 0))
talk = talk_with('on_demand', manager=ChatManager(main, {'Lydia': own}), group=True)
talk._Conversation__request_image_when_useful('Look at this.')
check('a group, or a model from the random pool: the chat manager\'s own client', (own.asked, main.asked, talk._Conversation__llm_client.asked) == (1, 1, 0))
manager, talk_client = ChatManager(main, {'Lydia': own}), Client('on_demand')
talk_client.enable_vision_for_next_call()
space['drop_image_requests'](manager, talk_client)
check('a request no reply took ends with the talk', not (main._enable_vision_next_call or own._enable_vision_next_call or talk_client._enable_vision_next_call))
space['drop_image_requests'](NS(), None)
check('nothing to take back: no error', True)
end = source[source.index('    def end(self'):source.index('def __note_speaking_npcs')]
check('taken back at the talk\'s end, once its reply has stopped',
      end.index('self.__stop_generation()') < end.index('drop_image_requests(self.__output_manager, self.__llm_client)'))
game_manager = (BACKEND / 'src/game_manager.py').read_text(encoding='utf-8')
check('the Look keyword asks the same client', 'reply_client(self.__chat_manager, npcs_in_conversation, self.__client).enable_vision_for_next_call()' in game_manager)

start = source[source.index('def start_conversation'):source.index('def continue_conversation')]
player = source[source.index('def process_player_input'):source.index('def __request_image_when_useful')]
check('asked before the greeting is generated', start.index("self.__request_image_when_useful('')") < start.index('self.__start_generating_npc_sentences()'))
check('asked before the reply to the player is generated', player.index("self.__request_image_when_useful(text, line['look'])") < player.rindex('self.__start_generating_npc_sentences()'))

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
