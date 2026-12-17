"""Claude straight from Anthropic: Remake's own program with our modules, against a stand-in for the API on this PC.
Nothing goes online, and the keys are made up.
usage: py -3.11 test_anthropic_api.py   (runs itself again in build/page-venv, which has the program's packages)"""
import asyncio
import contextlib
import http.server
import io
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

EDITION = Path(__file__).resolve().parent.parent
REPO = EDITION.parent
REMAKE = REPO / 'build' / 'remake-src' / 'prog'
PYTHON = REPO / 'build' / 'page-venv' / 'Scripts' / 'python.exe'
if not REMAKE.is_dir() or not PYTHON.is_file():
    print("SKIPPED: Mantella Remake's source or its packages are not in build")
    sys.exit(0)
if Path(sys.prefix).resolve() != PYTHON.parent.parent.resolve():
    sys.exit(subprocess.run([str(PYTHON), __file__]).returncode)

KEY, OTHER_KEY = 'sk-ant-made-up-SECRET-1', 'sk-or-made-up-SECRET-2'
folder = Path(tempfile.mkdtemp())
program = folder / 'mods' / 'mantella' / 'software' / 'program'  # Mantella also looks for keys three folders up
shutil.copytree(REMAKE / 'src', program / 'src')
shutil.copytree(EDITION / 'program' / 'src', program / 'src', dirs_exist_ok=True)
shutil.copytree(REMAKE / 'data', program / 'data', ignore=shutil.ignore_patterns('Skyrim', 'Fallout4', '*.wav', 'pocket_tts'))
os.chdir(program)
sys.path.insert(0, str(program))

from src import extensions, utils  # noqa: E402  (needs the folder above)
utils.play_error_sound = lambda: None
from src.llm import anthropic_api as api  # noqa: E402
from src.llm.anthropic_request import build_request, cache_points  # noqa: E402
from src.llm.client_base import ClientBase, FirstTokenTimeout, ProviderError, ToolCalls  # noqa: E402
from src.llm.key_file_resolver import key_file_resolver  # noqa: E402
from src.llm.llm_services import Answer, LLMService, llm_services  # noqa: E402
from src.llm.message_thread import message_thread  # noqa: E402
from src.llm.service_provider import llm_service_factory  # noqa: E402

failures = 0
logged = io.StringIO()
logging.getLogger().addHandler(logging.StreamHandler(logged))
logging.getLogger().setLevel(logging.DEBUG)


def check(name, passed, detail=''):
    global failures
    failures += not passed
    print(('PASS ' if passed else 'FAIL ') + name + ('' if passed else f'  -> {str(detail)[:700]}'))


# ---------------------------------------------------------------- a stand-in for the API

asked = []  # (path, headers, body)
answers = []  # what to say next: (status, headers, bytes) or a function that writes the answer itself


class Anthropic(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.reply(None)

    def do_POST(self):
        self.reply(json.loads(self.rfile.read(int(self.headers['content-length']))))

    def reply(self, body):
        asked.append((self.path, dict(self.headers), body))
        answer = answers.pop(0)
        if callable(answer):
            return answer(self)
        status, headers, content = answer
        self.send_response(status)
        for name, value in {'content-length': str(len(content)), **headers}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(content)


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Anthropic)
threading.Thread(target=server.serve_forever, daemon=True).start()
REAL_ADDRESS, api.ADDRESS = api.ADDRESS, f'http://127.0.0.1:{server.server_port}/v1'
api.FIRST_WAIT = 0.02

USAGE = {'input_tokens': 12, 'cache_read_input_tokens': 3400, 'cache_creation_input_tokens': 56}


def error(status, kind, message, headers=None, **more):
    return status, headers or {}, json.dumps({'type': 'error', 'error': {'type': kind, 'message': message, **more}}).encode()


def stream(*events, stop='end_turn'):
    events = [{'type': 'message_start', 'message': {'usage': USAGE}}, {'type': 'ping'}, *events,
              {'type': 'message_delta', 'delta': {'stop_reason': stop}, 'usage': {'output_tokens': 7}}, {'type': 'message_stop'}]
    return 200, {'content-type': 'text/event-stream'}, ''.join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


def said(*texts, index=0):
    return [{'type': 'content_block_start', 'index': index, 'content_block': {'type': 'text', 'text': ''}},
            *({'type': 'content_block_delta', 'index': index, 'delta': {'type': 'text_delta', 'text': text}} for text in texts),
            {'type': 'content_block_stop', 'index': index}]


def did(index, name, *pieces):
    return [{'type': 'content_block_start', 'index': index, 'content_block': {'type': 'tool_use', 'id': f'toolu_{index}', 'name': name, 'input': {}}},
            *({'type': 'content_block_delta', 'index': index, 'delta': {'type': 'input_json_delta', 'partial_json': piece}} for piece in pieces)]


def whole(*blocks, stop='end_turn'):
    return 200, {}, json.dumps({'content': list(blocks), 'stop_reason': stop, 'usage': USAGE | {'output_tokens': 7}}).encode()


def hang_up(handler):
    handler.close_connection = True
    handler.connection.close()


# ---------------------------------------------------------------- Mantella's side

class Talk(message_thread):
    """A talk without the settings it is usually made from."""
    prompt_label, vision_capture = 'a test', None

    def __init__(self, messages, commitment=None):
        self.messages, self.commitment = messages, commitment

    def get_openai_messages(self):
        return [dict(message) for message in self.messages]

    def get_last_message(self):
        return None

    def append_decensor_commitment(self, messages):
        return messages + ([{'role': 'assistant', 'content': self.commitment}] if self.commitment else [])


def system(text):
    return {'role': 'system', 'content': text}


def user(text):
    return {'role': 'user', 'content': text}


def npc(text):
    return {'role': 'assistant', 'content': text}


def action(name, about='Does it.', target='Who. Available: Lydia, Belethor'):
    return {'type': 'function', 'function': {'name': name, 'description': about, 'parameters': {
        'type': 'object', 'properties': {'target': {'type': 'string', 'description': target}}, 'required': ['target']}}}


PARAMS = {'temperature': 1.0, 'top_p': 0.9, 'frequency_penalty': 0, 'max_tokens': 250, 'stop': ['#', '\n']}
TALK = Talk([system('You are Lydia.'), user('Hello.')])


def client(service=api.SERVICE, model='claude-sonnet-5-5', params=PARAMS, timeout=5, files=None):
    """Made for Anthropic's real address, so it gets its key as in Mantella; the stand-in is only where its requests go."""
    files = files or key_file_resolver.get_key_files_for_service(service, 'GPT_SECRET_KEY.txt')
    stand_in, api.ADDRESS = api.ADDRESS, REAL_ADDRESS
    try:
        return ClientBase(service, model, params, 8000, files, timeout)
    finally:
        api.ADDRESS = stand_in


async def _collect(one, talk, tools):
    return [piece async for piece in one.streaming_call(talk, False, tools=tools)]


def stream_reply(one, talk=TALK, tools=None):
    asked.clear()
    return asyncio.run(_collect(one, talk, tools))


def failure(function):
    try:
        function()
    except Exception as e:  # each test below looks at which one it was
        return e
    return None


def key_file(name, key):
    (program / name).write_text(key + '\n', encoding='utf-8')


@contextlib.contextmanager
def own_services(*services):
    """The player's own services, without a config.ini."""
    llm_services.all = lambda: list(services)
    try:
        yield
    finally:
        del llm_services.all


# ---------------------------------------------------------------- tests

def service_and_key():
    key_file('GPT_SECRET_KEY.txt', OTHER_KEY)
    key_file('IMAGE_SECRET_KEY.txt', OTHER_KEY)
    check('in every list of services', api.SERVICE in llm_services.options())
    check('its own key file only', key_file_resolver.get_key_files_for_service(api.SERVICE, 'GPT_SECRET_KEY.txt') == ['ANTHROPIC_SECRET_KEY.txt'])
    files = ['IMAGE_SECRET_KEY.txt', 'ANTHROPIC_SECRET_KEY.txt']
    check("another service's key is never sent", client(files=files).api_key not in (OTHER_KEY, KEY))
    key_file('ANTHROPIC_SECRET_KEY.txt', KEY)
    check('its key is read', client(files=files).api_key == KEY)
    check('the other services keep theirs', client('OpenRouter').api_key == OTHER_KEY and not client('OpenRouter').uses_anthropic)
    check('a character file can name it', all(llm_service_factory.get_provider(name).get_api_url() == api.SERVICE for name in ('claude', 'Anthropic', api.SERVICE)))
    check('the context of a known model', client().token_limit == 1_000_000)
    own_service()


def own_service():
    own = LLMService('api.anthropic.com', REAL_ADDRESS, 'LLM_API_ANTHROPIC_COM_SECRET_KEY.txt')
    key_file(own.key_file, KEY + '-own')
    with own_services(own, LLMService('Claude', 'https://example.com/v1', 'LLM_CLAUDE_SECRET_KEY.txt')):
        one = client('api.anthropic.com')
        check("the player's own service with this address", one.uses_anthropic and one.api_key == KEY + '-own')
        check('an own service called Claude stays what it was', not client('Claude').uses_anthropic
              and llm_service_factory.get_provider('claude').get_secret_key_files('') == ['LLM_CLAUDE_SECRET_KEY.txt'])
        answers.append(stream(*said('Hi.')))
        check('it answers', stream_reply(one) == ['Hi.'] and asked[0][1]['x-api-key'] == KEY + '-own')
        answers.append((200, {}, json.dumps({'data': [{'id': 'claude-x', 'max_input_tokens': 5}]}).encode()))
        answer = own.ask_for_models()
        check('it lists its models', answer.answer == Answer.LISTED and answer.models[0].id == 'claude-x', answer)
        answers.append(error(401, 'authentication_error', 'invalid x-api-key'))
        check('it says when the key is wrong', own.ask_for_models().answer == Answer.KEY_REFUSED)


def streamed():
    answers.append(stream(*said('My ', 'Thane.'), *did(1, 'follow', '{"target":', ' "Lydia"}'), *did(2, 'wait')))
    reply = stream_reply(client(), tools=[action('wait'), action('follow')])
    path, headers, body = asked[0]
    check('text in pieces, then the actions', reply[:2] == ['My ', 'Thane.'] and isinstance(reply[2], ToolCalls), reply)
    check("the actions in Mantella's shape", reply[2] == [
        {'id': 'toolu_1', 'type': 'function', 'function': {'name': 'follow', 'arguments': '{"target": "Lydia"}'}},
        {'id': 'toolu_2', 'type': 'function', 'function': {'name': 'wait', 'arguments': '{}'}}], reply[2])
    check('the Messages API', path == '/v1/messages' and headers['anthropic-version'] == api.API_VERSION and headers['x-api-key'] == KEY and body['stream'])
    check('refused settings are left out', not {'temperature', 'top_p', 'frequency_penalty', 'stop'} & set(body), list(body))
    check('stop words, without the blank ones', body['stop_sequences'] == ['#'])
    check('little thinking, with room for it', body['output_config'] == {'effort': 'low'} and body['max_tokens'] == 1024, body)
    check('actions always in the same order', [tool['name'] for tool in body['tools']] == ['follow', 'wait'])
    check('the names in reach are not in the actions', 'Belethor' not in json.dumps(body['tools']) and 'Belethor' in body['messages'][-1]['content'][-1]['text'])
    check('one line about the tokens', '3400 tokens read from the cache, 56 written to it, 12 new, 7 in the reply' in logged.getvalue())
    answers.extend([stream(*did(0, 'follow', '{"tar'), stop='max_tokens'), stream(*said('Hm.'))])
    check('an action that was cut off is left out, and the NPC is asked for words instead', stream_reply(client(), tools=[action('follow')]) == ['Hm.'])
    answers.append(stream(stop='stop_sequence'))
    check('an empty reply says why in the log', stream_reply(client()) == [] and "Claude's reply was empty (stop reason stop_sequence)" in logged.getvalue())
    asked.clear()
    answers.extend([stream(stop='stop_sequence'), stream(*said('Here.'))])
    reply = stream_reply(client(), tools=[action('wait')])
    check('an empty reply after actions: asked once more without them, and that answer is spoken', reply == ['Here.'] and len(asked) == 2
          and 'tools' in asked[0][2] and 'tools' not in asked[1][2], (reply, [sorted(body) for _, _, body in asked]))
    asked.clear()
    answers.extend([stream(stop='stop_sequence'), stream(stop='stop_sequence')])
    check('...and only once', stream_reply(client(), tools=[action('wait')]) == [] and len(asked) == 2, len(asked))
    asked.clear()
    answers.append(stream(stop='refusal'))
    check('declined: the fallback model gets its turn', isinstance(failure(lambda: stream_reply(client())), ProviderError))


def not_streamed():
    answers.append(whole({'type': 'thinking', 'thinking': '', 'signature': 'x'}, {'type': 'text', 'text': 'A summary.'}))
    asked.clear()
    check('a reply in one piece', client().request_call(Talk([system('Sum this up.'), user('Long talk.')])) == 'A summary.')
    check('asked once, so nothing is cached', cache_points(asked[0][2]) == [])
    answers.append(whole({'type': 'tool_use', 'id': 't', 'name': 'follow', 'input': {'target': 'Lydia'}}, stop='tool_use'))
    picked = client().request_tool_calls(TALK, [action('follow')])
    check('a model that only picks actions', json.loads(picked[0]['function']['arguments']) == {'target': 'Lydia'}, picked)
    answers.append(whole({'type': 'text', 'text': 'Fine.'}))
    asked.clear()
    check('a prompt without a line', client().request_call(Talk([system('Say one word.')])) == 'Fine.' and asked[0][2]['messages'][0]['role'] == 'user')


def busy_service():
    busy, limit = error(529, 'overloaded_error', 'Overloaded'), error(429, 'rate_limit_error', 'Slow down', {'retry-after': '0'})
    answers.extend([busy, limit, stream(*said('At last.'))])
    check('a busy service is asked again', stream_reply(client()) == ['At last.'] and len(asked) == 3)
    answers.extend([busy, whole({'type': 'text', 'text': 'Yes.'})])
    check('also without streaming', client().request_call(TALK) == 'Yes.')
    answers.extend([busy] * 3)
    check('it gives up', isinstance(failure(lambda: stream_reply(client())), ProviderError) and len(asked) == 3, asked)
    answers.append(error(429, 'rate_limit_error', 'Wait', {'retry-after': '600'}))
    check('a long wait is left to the fallback model', isinstance(failure(lambda: stream_reply(client())), ProviderError) and len(asked) == 1)


def errors():
    no_credit = [error(402, 'billing_error', 'Pay'), error(400, 'invalid_request_error', 'Your credit balance is too low'),
                 error(429, 'rate_limit_error', 'Limit', details={'error_code': api.SPEND_LIMIT})]
    for answer in no_credit:
        answers.append(answer)
        problem = failure(lambda: stream_reply(client()))
        check(f'no credit, in plain words ({answer[0]})', 'no credit left' in str(problem) and len(asked) == 1, problem)
    answers.append(error(404, 'not_found_error', 'model: claude-old'))
    check('an unknown model', 'does not know this model' in str(failure(lambda: stream_reply(client()))))
    answers.append(stream({'type': 'error', 'error': {'type': 'overloaded_error', 'message': 'Overloaded'}}))
    check('an error inside the stream', 'Overloaded' in str(failure(lambda: stream_reply(client()))))
    release = threading.Event()
    answers.append(lambda handler: release.wait(10))
    check('no answer in time', isinstance(failure(lambda: stream_reply(client(timeout=0.5))), FirstTokenTimeout))
    release.set()
    address, api.ADDRESS = api.ADDRESS, 'http://127.0.0.1:1/v1'
    try:
        problem = failure(lambda: api.Client(KEY, 2).create(model='m', messages=[user('Hi')]))
        check('nobody there', isinstance(problem, api.APIConnectionError), problem)
    finally:
        api.ADDRESS = address


def key_stays_secret():
    logged.truncate(0)
    texts = []
    answers.append(error(401, 'authentication_error', f'invalid x-api-key: {KEY}'))
    texts.append(failure(lambda: stream_reply(client())))
    check('a wrong key, in plain words', 'refused the key' in str(texts[0]), texts[0])
    answers.append(error(401, 'authentication_error', f'invalid x-api-key: {KEY}'))
    texts.append(failure(lambda: client().request_call(TALK)))
    answers.extend([hang_up] * api.ATTEMPTS)
    texts.append(failure(lambda: stream_reply(client())))
    check('a connection that breaks off', 'could not be reached' in str(texts[-1]), texts[-1])
    asked.clear()
    for broken in (KEY + '\nx', KEY + ' x', KEY + 'é', ''):
        texts.append(failure(lambda: api.Client(broken, 2).create(model='m', messages=[user('Hi')])))
    check('a text that is no key is not sent', not asked and all('refused the key' in str(e) for e in texts[3:]), texts[3:])
    everything = logged.getvalue() + ''.join(f'{e!r} {e} {vars(e)} {e.__cause__!r} {vars(e.__cause__) if e.__cause__ else ""}' for e in texts)
    everything += ''.join(str(dict(e.request.headers)) for e in texts if hasattr(e, 'request')) + str(vars(api.Client(KEY, 2)))
    check('the key is in no error and no log line', None not in texts and 'SECRET-1' not in everything, everything[max(0, everything.find('SECRET-1') - 300):])


def model_list():
    listed = {'data': [{'id': 'claude-new-9', 'max_input_tokens': 2_000_000}, {'id': 'claude-sonnet-5-5', 'max_input_tokens': 1_000_000}]}
    answers.append((200, {}, json.dumps(listed).encode()))
    asked.clear()
    found = ClientBase.get_model_list(api.SERVICE, 'GPT_SECRET_KEY.txt')
    names = [name for name, _ in found.available_models]
    check("Anthropic's own list", [model for _, model in found.available_models] == ['claude-new-9', 'claude-sonnet-5-5'] and found.default_model == 'claude-sonnet-5-5', names)
    check('with context and price', names[1] == 'claude-sonnet-5-5 | Context: 1m | Cost per 1M tokens: Prompt: $2. Completion: $10 | Vision Available', names)
    check('asked once for all the boxes', ClientBase.get_model_list(api.SERVICE, '', is_vision=True).available_models == found.available_models and len(asked) == 1)
    check('a new model has its context', client(model='claude-new-9').token_limit == 2_000_000)
    api._listed.clear()
    answers.append(error(401, 'authentication_error', 'no'))
    check('the known ones when it can not be asked', 'claude-haiku-5-5' in api.models(KEY) and 'claude-haiku-5-5' in api.models(None))


def settings_per_model():
    def fields(model, **params):
        return build_request(model, [user('Hi')], params, True)[0]
    check('thinking off, as each model takes it', [fields(model, extra_body={'reasoning': {'enabled': False}}).get('thinking') for model in (
        'claude-sonnet-5-5', 'claude-opus-5', 'claude-opus-5-5')] == [{'type': 'between_tools'}, {'type': 'disabled'}, None])
    check('an older model gets no effort', 'output_config' not in fields('claude-haiku-4-5', reasoning_effort='low'))
    check('more effort when asked for', fields('claude-sonnet-5-5', reasoning_effort='high')['output_config'] == {'effort': 'high'})
    check('another Claude goes on after a refusal', fields('claude-sonnet-5-5')['fallbacks'] == 'default' and 'fallbacks' not in fields('claude-haiku-5-5'))


def prefix(body):
    """What the API reads up to the last cache point, and all it reads, as it compares them."""
    blocks = [('tools', tool) for tool in body.get('tools', [])] + [('system', block) for block in body.get('system', [])]
    blocks += [(message['role'], block) for message in body['messages'] for block in message['content']]
    plain = [json.dumps([place, {k: v for k, v in block.items() if k != 'cache_control'}]) for place, block in blocks]
    marked = [i for i, (_, block) in enumerate(blocks) if 'cache_control' in block]
    return plain[:marked[-1] + 1], plain


def is_read_by(earlier, later):
    """Whether the later request begins with all the earlier one cached."""
    cached = prefix(earlier)[0]
    return prefix(later)[1][:len(cached)] == cached


notes = iter(range(1000))


def living_world_parts(parts, ctx):
    return {'rules': 'Rules. ' * 900, 'bio': 'Bio. ' * 900, 'mantella': parts['mantella'],
            '__order__': ['rules', 'mantella', 'bio'], '__breakpoints_after__': ['rules', ['mantella', 'bio']]}


def turns(one, lines, thoughts_kept=None, commitment=None, described=False):
    """The requests of a talk that grows by a reply and a line each time, as Mantella sends them."""
    sent = []
    for count in range(1, len(lines) + 1, 2):
        talk = [dict(line) for line in lines[:count]]
        replies = [line for line in talk if line['role'] == 'assistant']
        for line in replies[:-thoughts_kept] if thoughts_kept else []:
            line['content'] = line['content'].partition('>>')[2].strip()
        if described:
            talk[-1]['content'] = [{'type': 'text', 'text': f'*A picture {count}*\n' + talk[-1]['content']}]
        people = ', '.join(['Lydia', 'Belethor', 'Nazeem'][:1 + count % 3])
        answers.append(stream(*said('Aye.')))
        stream_reply(one, Talk([system(f'You are Lydia.\nThe time is {count} in the evening.\nBe brave.'), *talk], commitment),
                     [action('wait', target=f'Who. Available: {people}')])
        sent.append(asked[0][2])
    return sent


LINES = [user('Hello.'), npc('My Thane.'), user('*Nazeem joined*\nWhat now?'), npc('We wait.'), user('Good.'), npc('Aye.'), user('Go.')]


def caching():
    sent = turns(client(), LINES)
    check('the points: shared part, character, last reply, newest line', cache_points(sent[1]) == ['system 1', 'system 3', 'message 2', 'message 3'],
          cache_points(sent[1]))
    check('an action list long enough is cached by itself', cache_points(build_request(
        'claude-sonnet-5-5', [system('S ' * 900), user('Hi')], {'tools': [action('wait', 'Wait. ' * 900)]}, True)[0]) == ['tools', 'system 1', 'message 1'])
    check('what all share stays an hour, the rest five minutes', [b['cache_control'].get('ttl') for b in (sent[1]['system'][0], sent[1]['system'][2])] == ['1h', None])
    check('the next request begins with all that was cached', all(is_read_by(a, b) for a, b in zip(sent, sent[1:])))
    newest = [block['text'] for block in sent[1]['messages'][-1]['content']]
    check('time, names and notes come after the point', newest[0].endswith('What now?') and len(newest) == 4 and not any(
        'Note' in text or 'evening' in text or 'Belethor' in text for text in prefix(sent[1])[0]), newest)
    sent = turns(client(), LINES, commitment='I will answer.')
    check("Mantella's last word is not cached, and Claude gets a line to answer",
          all(is_read_by(a, b) for a, b in zip(sent, sent[1:])) and sent[0]['messages'][-1]['role'] == 'user')
    sent = turns(client(), LINES, described=True)
    check('a described picture is not cached', not any('A picture' in text for body in sent for text in prefix(body)[0]), cache_points(sent[1]))
    check('never more than four points', all(len(cache_points(body)) <= 4 for body in sent))


def caching_thoughts():
    thoughtful = [npc(f'<<thought Lydia>> Hm {i}. >> ' + line['content']) if line['role'] == 'assistant' else line for i, line in enumerate(LINES)]
    sent = turns(client(), thoughtful, thoughts_kept=1)
    check('thoughts that are taken out later stay behind the point', all(is_read_by(a, b) for a, b in zip(sent[2:], sent[3:]))
          and 'message 3' in cache_points(sent[2]), [cache_points(body) for body in sent])
    sent = turns(client(), thoughtful)
    check('thoughts that stay do not stop the cache', 'message 1' in cache_points(sent[1]) and 'message 3' in cache_points(sent[1]))


def caching_after_an_action():
    one = client()
    answers.extend([stream(*said('Aye.')), stream(*said('Done.'))])
    stream_reply(one, tools=[action('wait')])
    first = asked[0][2]
    stream_reply(one)
    check('the request after an action still reads the cache', asked[0][2]['tools'] == first['tools'] and asked[0][2]['tool_choice'] == {'type': 'none'})


def pictures_and_people():
    look = {'role': 'user', 'content': [{'type': 'text', 'text': 'Look.'}, {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,QUJD', 'detail': 'low'}}]}
    body, _ = build_request('claude-sonnet-5-5', [system('S'), npc('First.'), system('Nazeem left.'), look], {}, True)
    blocks = body['messages'][-1]['content']
    check('a picture', blocks[-1] == {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': 'QUJD'}}, blocks)
    check('the point is before it', 'cache_control' in blocks[-2] and 'cache_control' not in blocks[-1])
    check('someone left: said where it happened', blocks[0]['text'] == 'Nazeem left.' and len(body['system']) == 1)
    check('the player speaks first, then in turns', [message['role'] for message in body['messages']] == ['user', 'assistant', 'user'])


def prices():
    usage = {'input_tokens': 1_000_000, 'cache_creation_input_tokens': 2_000_000, 'cache_creation': {'ephemeral_1h_input_tokens': 1_000_000},
             'cache_read_input_tokens': 1_000_000, 'output_tokens': 1_000_000}
    check('the cost of a reply', round(api.cost('claude-sonnet-5-5', usage), 6) == 18.6 and api.cost('gpt', usage) is None)


WITHOUT_LIVING_WORLD = (service_and_key, streamed, not_streamed, busy_service, errors, key_stays_secret, model_list, settings_per_model,
                        pictures_and_people, prices)
WITH_LIVING_WORLD = (caching, caching_thoughts, caching_after_an_action)
try:
    for test in WITHOUT_LIVING_WORLD + WITH_LIVING_WORLD:
        answers.clear()
        extensions._registry = extensions.Registry()
        if test in WITH_LIVING_WORLD:
            hooks = extensions._registry.api_for('test')
            hooks.on('system_parts', living_world_parts)
            hooks.on('extra_user_text', lambda ctx: f'Note {next(notes)}.')
        test()
finally:
    server.shutdown()
    os.chdir(REPO)
    shutil.rmtree(folder, ignore_errors=True)
print(f'{failures} failed')
sys.exit(bool(failures))
