"""What Mantella Remake's program asks Living World, without the program: its other modules are replaced by small fakes."""
import asyncio
import logging
import sys
import types
from pathlib import Path
from types import SimpleNamespace as Fake

PROGRAM = Path(__file__).resolve().parents[1] / 'program'


def fake_module(name, **values):
    module = types.ModuleType(name)
    module.__dict__.update(values)
    sys.modules[name] = module
    return module


class ToolCalls(list):
    pass


src = fake_module('src', __path__=[str(PROGRAM / 'src')])
src.utils = fake_module('src.utils', resolve_path=lambda: str(PROGRAM / 'nowhere'))
for package in ('llm', 'logs'):
    fake_module(f'src.{package}', __path__=[])
fake_module('src.llm.client_base', ToolCalls=ToolCalls)
fake_module('src.logs.log_topic', LogTopic=Fake(ACTIONS='a', MEMORIES='m', STARTUP='s'))
fake_module('src.logs.topic_logger', get_topic_logger=lambda topic: logging.getLogger(topic))

from src import extension_hooks as hooks, extensions  # noqa: E402  (needs the fakes above)

failures = 0


def check(name, passed):
    global failures
    failures += not passed
    print('PASS' if passed else 'FAIL', name)


def use(**hook_functions):
    """A fresh registry with these hooks, as if an extension had registered them."""
    extensions._registry = extensions.Registry()
    api = extensions._registry.api_for('test')
    for hook, function in hook_functions.items():
        api.on(hook, function)


def person(name, ref_id, base_id='013BA3', player=False, race='Nord'):
    return Fake(name=name, ref_id=ref_id, base_id=base_id, race=race, is_player_character=player)


class People(list):
    def get_all_characters(self):
        return list(self)

    def get_player_character(self):
        return next((p for p in self if p.is_player_character), None)

    def get_player_name(self):
        return getattr(self.get_player_character(), 'name', '')


HERO = person('Hero', '14', player=True)
HULDA, GUARD = person('Hulda', '01A66E'), person('Guard', '01A670', 'AB0D6711')


def talk(*people, day=5, hour=12):
    context = Fake(npcs_in_conversation=People(people), world_id='w', ingame_day=day, ingame_time=hour)
    hooks.talk_started(context)
    return context


def tool(name):
    return {'type': 'function', 'function': {'name': name}}


# without an extension nothing changes
use()
talk(HERO, HULDA)
request = [{'role': 'system', 'content': 'You are Hulda.'}, {'role': 'user', 'content': 'Hello'}]
check('no extension: the request is sent as it is', hooks.finished_request(request, 'm', False) == request)
check('no extension: every action stays', hooks.allowed_actions([{'identifier': 'x'}], 'Hulda') == [{'identifier': 'x'}])
check('no extension: Mantella keeps its own memory', hooks.memory_of(None, HULDA, 'w') is None
      and hooks.saved_by_extension(None, [], [HULDA], People([HULDA]), 'w', False) is None)

# the request
use(system_parts=lambda parts, ctx: {'rules': 'Be kind.', 'mantella': parts['mantella'], 'late': 'Last.', '__order__': ['rules', 'mantella']},
    extra_user_text=lambda ctx: 'It rains.')
sent = hooks.finished_request(request, 'm', False)
check('the system prompt is put in order, what is not named in it comes last', sent[0]['content'] == 'Be kind.\n\nYou are Hulda.\n\nLast.')
check('extra text goes on the newest line of the player', sent[1]['content'] == 'Hello\nIt rains.')
check('the talk itself is not changed', request[1]['content'] == 'Hello')
picture = [{'role': 'user', 'content': [{'type': 'image_url'}]}]
check('extra text beside a picture', hooks.finished_request(picture, 'm', False)[0]['content'][-1] == {'type': 'text', 'text': 'It rains.'})
check('a request without a user line stays as it is', hooks.finished_request(request[:1], 'm', False)[0]['content'].startswith('Be kind.'))

# actions
use(filter_tools=lambda tools, ctx: [t for t in tools if t['function']['name'] != 'Scene'],
    check_actions=lambda actions, ctx: [a for a in actions if ctx['default_speaker'] != 'Child'],
    server_actions=lambda tools, ctx: [tool('Wish'), tool('NotOffered')])
check('an action someone may not use is not offered', hooks.offered_tools([tool('Scene'), tool('Trade')], request, False) == [tool('Trade')])
check('...nor as the word a line starts with', [a.name for a in hooks.offered_actions([Fake(name='Scene'), Fake(name='Trade')])] == ['Trade'])
check('an action is checked for the one who does it', hooks.allowed_actions([{'identifier': 'x'}], 'Child') == [])
check('an own action only when it was offered', asyncio.run(hooks.own_actions([tool('Wish')], request, False)) == [tool('Wish')])

# a separate model picks the actions: it gets notes of its own, and the one writing the line knows it picks nothing
seen = []
use(action_text=lambda ctx: 'The ale is 5 gold.', extra_user_text=lambda ctx: seen.append(ctx['can_act']) or '')
talk_so_far = [{'role': 'system', 'content': 'Pick.'}, {'role': 'user', 'content': 'An ale!'}]
check('the model that picks actions is told what it needs', hooks.action_request(talk_so_far, 'm')[-1]['content'] == 'An ale!\nThe ale is 5 gold.')
check('...for this reply only, so the talk stays cached', hooks.action_request(talk_so_far, 'm', keep_parts=True)[-1]['content'][-1]
      == {'type': 'text', 'text': 'The ale is 5 gold.', extensions.ONLY_NOW: True})
hooks.finished_request(talk_so_far, 'm', False)
hooks.finished_request(talk_so_far, 'm', False, can_act=False)
check('the model that writes the line knows whether it picks actions', seen == [True, False])
barter, bow = {'identifier': 'mantella_npc_barter'}, {'identifier': 'mantella_npc_emote'}
check('a shop menu waits until the line is said, a bow does not', hooks.without_menus([barter, bow]) == ([bow], [barter]))

check('a request marked by the game side is an answer turn', hooks.asks_for_answer({'mantella_extra_actions': ['mantella_event_turn']})
      and not hooks.asks_for_answer({'mantella_extra_actions': None}) and not hooks.asks_for_answer({}))

# who answers
use()
registry = extensions.registry()
hooks.reply_started(People([HERO, HULDA, GUARD]), GUARD, speaks_alone=True)
check('the people of the talk are named without the player', registry.speaking == 'Hulda, Guard' and registry.speaking_ids == ['013BA3', '0D6711'])
check('one person answers alone', registry.only_speaker() == '0D6711')
hooks.reply_started(People([HERO, HULDA, GUARD]), GUARD, speaks_alone=False)
check('several answer together', registry.only_speaker() == '')

# memory
asked = []


def remember(text, ctx):
    asked.append((tuple(c.name for c in ctx['characters']), ctx['peek']))
    for character in ctx['characters']:
        if character is not GUARD:
            ctx['pieces'][(character.name, character.ref_id)] = f'{character.name} remembers {len(asked)}'


use(memory_text=remember, summarize=lambda ctx: saved.append(ctx) or True)
saved = []
context = talk(HERO, HULDA, GUARD)
check('each person gets their own memory', hooks.memory_of(None, HULDA, 'w') == 'Hulda remembers 1')
check('nobody else is asked for again in the same talk', hooks.memory_of(None, HULDA, 'w') == 'Hulda remembers 1' and len(asked) == 1)
check('someone without memories: Mantella uses its own', hooks.memory_of(None, GUARD, 'w') is None and len(asked) == 1)
ULFRIC, SAADIA = person('Ulfric', '1414D'), person('Saadia', '1A670')
hooks.memory_of(None, ULFRIC, 'w')
check('someone who only stands nearby does not join the talk', asked[-1] == (('Ulfric',), True))
context.npcs_in_conversation.append(ULFRIC)
hooks.memory_of(None, ULFRIC, 'w')
check('someone who joins is asked for with everybody', asked[-1] == (('Hulda', 'Guard', 'Ulfric'), False))

hooks.note_shares([('Hulda', 'Saadia', '1A670')])
kept = hooks.saved_by_extension(None, ['line'], [HERO, HULDA, GUARD, SAADIA], People([HULDA, GUARD]), 'w', False)
check('who left before the end is saved too, the player is not', [c.name for c in saved[0]['npcs_to_summarize']] == ['Hulda', 'Guard', 'Saadia'])
check('the talk is saved with the game date and the player', round(saved[0]['end_timestamp'], 2) == 5.5 and saved[0]['npcs_in_conversation'].get_player_name() == 'Hero')
check('who tells whom goes along once', saved[0]['pending_shares'] == [('Hulda', 'Saadia', '1A670')] and hooks._talk.shares == [])
check('what each remembers now comes back', kept['Hulda'].startswith('Hulda remembers') and kept['Guard'] == '')
count = len(asked)
hooks.memory_of(None, HULDA, 'w')
check('after the talk memories are read again, as for a bystander', len(asked) == count + 1 and asked[-1] == (('Hulda',), True))
talk(HERO, HULDA)
hooks.memory_of(None, HULDA, 'w')
hooks.memory_of(None, HULDA, 'another save')
check("another save's memories are asked for", asked[-1] == (('Hulda',), True))

# a talk that could not be saved
answers, tried = [False, False, True, True], []


def unsteady(ctx):
    tried.append((ctx['messages'], [c.name for c in ctx['npcs_to_summarize']], ctx['departed']))
    if not answers.pop(0):
        ctx['failed'].append('Hulda')
    return True


use(memory_text=remember, summarize=unsteady)
save = lambda line: hooks.saved_by_extension(None, [line], [HULDA, GUARD], People([HULDA, GUARD]), 'w', False)
check('someone whose memory could not be saved is left out', 'Hulda' not in save('first'))
answers.insert(1, True)
save('second')
check('the old talk is tried first; while that fails it stays', tried[1] == (['first'], ['Hulda'], True) and len(hooks._talk.unsaved) == 1)
answers[:] = [True, True]
save('third')
check('it is saved with a later talk, once', tried[-2] == (['first'], ['Hulda'], True) and hooks._talk.unsaved == [])

# a limit far below what the model can take
use(conversation_limit=lambda limit: 8000)
check('the lines kept fit the limit, also with a large model', hooks.lines_kept(Fake(token_limit=128000), 0.1) == 8000 / 4 / 128000)
check('a small model keeps its own share', hooks.lines_kept(Fake(token_limit=8000), 0.1) == 0.1)

hooks.talk_started(Fake(npcs_in_conversation=People([HULDA]), world_id='w', ingame_day=None, ingame_time=12))
check('an unknown day stays unknown', hooks.game_days() is None)

# a bio changed on a page
hooks.reload_characters()  # before the game has connected: nothing to read again
read_again = []
hooks.ExtensionRoutes(None, lambda: Fake(game=Fake(reload_characters=lambda: read_again.append(True))))
hooks.reload_characters()
check("a changed bio makes Mantella read its list of people again", read_again == [True])

# a broken extension
use(memory_text=lambda text, ctx: 1 / 0, filter_tools=lambda tools, ctx: 1 / 0)
talk(HERO, HULDA)
check('an error in an extension leaves the talk going', hooks.memory_of(None, HULDA, 'w') is None
      and hooks.offered_tools([tool('Trade')], request, False) == [tool('Trade')])

sys.exit(bool(failures))
