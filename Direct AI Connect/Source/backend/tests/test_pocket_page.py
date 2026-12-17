"""Offline tests for src/ui/pocket_page.py, the Pocket TTS box on the Text-to-Speech tab.
Run with a Python 3.11: test_pocket_page.py <repo Source/backend dir>"""
import importlib.util, os, sys, tempfile, types
from pathlib import Path

BACKEND = Path(sys.argv[1])
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

class RequestException(Exception): pass
class SetupError(Exception): pass
def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
kept = {}
program = types.SimpleNamespace(folder='F', now='ready', state=lambda: program.now, ready=lambda: program.now == 'ready')
program_file = types.SimpleNamespace(there=True, error='', open='ok')
def install(folder):
    if program_file.error: raise SetupError(program_file.error)
    program_file.there = True
started = []
pp = types.SimpleNamespace(SetupError=SetupError, home=lambda user: user, program_path=lambda f: 'exe' if program_file.there else None, install=install,
                           read_token=lambda f: kept.get('token', ''), save_token=lambda f, t: t and kept.update(token=t), cloning_state=lambda t, l: program_file.open if t else 'no_token', LANGUAGES={'en': 'english'})
class Failure(Exception): pass
def speak(text, voice):
    if program_file.error: raise Failure('no voice')
    return b'\1\0' * 5
src = stub('src'); src.__path__ = []; stub('src.tts', pocket_program=pp).__path__ = []
pt = stub('src.tts.pocket_tts', MEN=('george',), WOMEN=('anna',), speak=speak, TTSServiceFailure=Failure, write_wav=lambda p, s: Path(p).write_bytes(s),
          shared=lambda user: (program, None), start=lambda user, language: started.append((user, language)), copy_voices=lambda user, language: started.append((user, language)))
sys.modules['src.tts'].pocket_tts = pt
stub('requests', RequestException=RequestException)
spec = importlib.util.spec_from_file_location('pocket_page', BACKEND / 'src/ui/pocket_page.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)

class Part:
    def __init__(self, kind, args, kw): self.kind, self.args, self.kw, self.wired = kind, args, kw, []
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def click(self, fn, **kw): self.wired.append((fn, kw))
class Gr:
    def __init__(self): self.made = []
    def __getattr__(self, kind):
        def make(*args, **kw): self.made.append(Part(kind, args, kw)); return self.made[-1]
        return make
    def button(self, text): return next(c for c in self.made if c.kind == 'Button' and c.args[0] == text).wired[0][0]

with tempfile.TemporaryDirectory() as tmp:
    gr = Gr(); P.build(gr, types.SimpleNamespace(save_folder=tmp, language='en'))
    words = ' '.join(str(c.args[0]) for c in gr.made if c.args)
    check('what is downloaded, how much and from whom is told before the button', 'Downloads' in words and 'MB' in words and 'Kyutai' in words)
    check('the permission notice is always visible', P.PERMISSION in words)
    box = next(c for c in gr.made if c.kind == 'Textbox')
    check('the token is typed as a password and never filled in', box.kw.get('type') == 'password' and not box.kw.get('value'))
    check('no event shows up in the page\'s API list', all(kw.get('show_api') is False for c in gr.made for _, kw in c.wired))

    set_up, save, hear = gr.button(P.SET_UP), gr.button(P.SAVE), gr.button(P.HEAR)
    program_file.there = False; program.now = 'off'
    check('not set up is told', 'Not set up' in P.status(program, 'F'))
    check('set up: downloaded, started, what to do next', 'TTS Service' in set_up() and started == [(tmp, 'en')])
    program_file.error = 'Download failed: offline.'
    program_file.there = False
    check('a failed download is told in its own words', set_up() == 'Download failed: offline.' and len(started) == 1)
    program_file.error, program_file.there = '', True
    program.now = 'starting'; check('starting', 'few minutes' in P.status(program, 'F'))
    program.now = 'failed: port 8030'; check('a failure is told', 'port 8030' in P.status(program, 'F'))
    program.now = 'ready'; check('ready', 'ready' in P.status(program, 'F'))

    said = {state: (setattr(program_file, 'open', state), save('hf_secret'))[1] for state in ('ok', 'bad_token', 'terms', 'unknown')}
    check('the box is emptied and the token never shown', all(v[0] == '' and 'hf_secret' not in v[1] for v in said.values()), said)
    check('each problem has its own text', len({v[1] for v in said.values()}) == 4 and 'terms' in said['terms'][1].lower())
    check('a working token starts the copies', started[-1] == (tmp, 'en') and len(started) == 2)
    kept.clear(); check('an empty box', save('')[1] == P.CLONING['no_token'])

    path, text = hear('anna'); check('hear it', Path(path).read_bytes() and text == '')
    program.now = 'starting'; check('hear it while starting: told', hear('anna')[0] is None and 'few minutes' in hear('anna')[1])
    program.now = 'ready'; program_file.error = 'x'; check('hear it fails: told', hear('anna') == (None, 'no voice'))

print('RESULT:', 'ALL PASSED' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}')
sys.exit(1 if FAILS else 0)
