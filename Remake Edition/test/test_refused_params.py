"""A model that does not take a setting such as temperature (seen live: no memory of any talk was written) gets the
request again without it. Runs the parts of client_base.py that do this; the rest of that file needs Mantella Remake's program.
usage: py -3.11 test_refused_params.py"""
import ast
import sys
from pathlib import Path
from types import SimpleNamespace

SOURCE = Path(__file__).resolve().parent.parent / 'program' / 'src' / 'llm' / 'client_base.py'
WANTED = {'_refused_params', 'REFUSABLE_PARAMS', 'refused_params'}
METHODS = {'_completion_request_params', '_drop_refused', '_create_reply'}
fails = 0


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f': {detail}'))
    fails += not ok


class BadRequestError(Exception):
    """Stands in for openai's."""


def load():
    """A fresh copy of the code under test."""
    def name_of(node):
        target = node.target if isinstance(node, ast.AnnAssign) else node.targets[0] if isinstance(node, ast.Assign) else node
        return getattr(target, 'id', getattr(target, 'name', ''))

    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    parts = [node for node in tree.body if name_of(node) in WANTED]
    client = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'ClientBase')
    client.bases, client.body = [], [node for node in client.body if name_of(node) in METHODS]
    missing = METHODS - {node.name for node in client.body}
    assert not missing, missing
    space = {'re': __import__('re'), 'Any': object, 'BadRequestError': BadRequestError, 'OpenAI': object, 'httpx': SimpleNamespace(Timeout=object),
             'log': SimpleNamespace(info=lambda text: None)}
    exec(compile(ast.Module([*parts, client], []), str(SOURCE), 'exec'), space)
    return space


class Service:
    """Answers like a service that refuses the given settings, one at a time."""

    def __init__(self, *refuses, text='`{}` is deprecated for this model.'):
        self.refuses, self.text, self.requests = refuses, text, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model, messages, timeout, **params):
        self.requests.append(sorted(params))
        refused = next((name for name in self.refuses if name in params), None)
        if refused:
            raise BadRequestError(self.text.format(refused))
        return 'reply'


def client_of(space, model="new-model", address='https://one'):
    client = space['ClientBase']()
    client._base_url, client.model_name = address, model
    return client


def ask(client, service, settings):
    return client._create_reply(service, [], None, client._completion_request_params(settings))


def main():
    settings = {'max_tokens': 5000, 'temperature': 0.1, 'top_p': 0.9, 'timeout': 5}
    space = load()
    client, service = client_of(space), Service('temperature', 'top_p')
    check('sent again until it is taken', ask(client, service, settings) == 'reply' and service.requests[-1] == ['max_tokens'], service.requests)
    service.requests.clear()
    ask(client_of(space), service, settings)
    check('the next request leaves them out at once', service.requests == [['max_tokens']], service.requests)
    check("the player's own settings stay as they are", settings['temperature'] == 0.1, settings)
    other = Service()
    ask(client_of(space, model='other'), other, settings)
    check('another model still gets them', other.requests == [['max_tokens', 'temperature', 'top_p']], other.requests)

    for text in ('max_tokens is not supported', 'Your credit balance is too low', 'temperature must be between 0 and 1'):
        service = Service('temperature', text=text)
        try:
            ask(client_of(load()), service, settings)
            raised = False
        except BadRequestError:
            raised = True
        check(f'not sent again after {text!r}', raised and len(service.requests) == 1, service.requests)
    print(f'{fails} failed')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
