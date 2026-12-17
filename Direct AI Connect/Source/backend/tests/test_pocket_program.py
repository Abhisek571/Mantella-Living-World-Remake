"""Offline tests for src/tts/pocket_program.py: download, start, stop, the Hugging Face token and cloned voices.
Run with a Python 3.11: test_pocket_program.py <repo Source/backend dir>"""
import hashlib, importlib.util, io, os, sys, tempfile, types, urllib.request, zipfile
from pathlib import Path

BACKEND = Path(sys.argv[1])
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

logged = []
class Logger:
    def _keep(self, *a, **k): logged.append(' '.join(map(str, a)))
    log = info = warning = error = debug = _keep
class RequestException(Exception): pass
def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
stub('src', utils=stub('src.utils', get_logger=lambda: Logger()), own_voices=stub('src.own_voices', FOLDER='voice_clips', installed=lambda folder: dict(clips_allowed)))
stub('requests', RequestException=RequestException, get=None, head=None, post=None)
clips_allowed = {}
spec = importlib.util.spec_from_file_location('pocket_program', BACKEND / 'src/tts/pocket_program.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
P.time.sleep = lambda s: None

def packed(*members):
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as z:
        for name in members: z.writestr(name, b'MZ program')
    return data.getvalue()

class Reply:
    def __init__(self, data=b'', status=200, breaks=False): self.data, self.status_code, self.breaks = data, status, breaks
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def iter_content(self, size):
        yield self.data[:len(self.data) // 2]
        if self.breaks: raise RequestException('connection lost')
        yield self.data[len(self.data) // 2:]

def getter(*replies):
    calls = []
    def get(url, **k): calls.append((url, k)); return replies[min(len(calls), len(replies)) - 1]
    get.calls = calls
    return get

def fails(call):
    try: call()
    except P.SetupError as e: return str(e)
    return ''

with tempfile.TemporaryDirectory() as tmp:
    d = lambda *p: os.path.join(tmp, *p)
    good = packed('pocket-tts-3/LICENSE', 'pocket-tts-3/pocket-tts.exe')
    P.ZIP_SHA256 = hashlib.sha256(good).hexdigest()
    left = lambda folder: sorted(f for _, _, files in os.walk(folder) for f in files)

    get = getter(Reply(good)); exe = P.install(d('a'), get)
    check('a good download gives the program', exe.endswith('pocket-tts.exe') and os.path.isfile(exe))
    check('a time limit is set', all(k.get('timeout') for _, k in get.calls))
    check('the second time nothing is downloaded', P.install(d('a'), get) == exe and len(get.calls) == 1)
    check('an altered file is refused, nothing is left', 'not the file' in fails(lambda: P.install(d('b'), getter(Reply(good[:-1] + b'x')))) and left(d('b')) == [], left(d('b')))
    check('a broken connection is told, no half file stays', fails(lambda: P.install(d('c'), getter(Reply(good, breaks=True)))) and left(d('c')) == [])
    check('a later try works', P.install(d('c'), getter(Reply(good))).endswith('.exe'))
    get = getter(Reply(status=503), Reply(status=429), Reply(good))
    check('a busy server is asked again', P.install(d('e'), get).endswith('.exe') and len(get.calls) == 3)
    get = getter(Reply(status=404))
    check('a missing file is not asked for again', '404' in fails(lambda: P.install(d('f'), get)) and len(get.calls) == 1)
    evil = packed('../evil.exe', 'pocket-tts.exe'); P.ZIP_SHA256 = hashlib.sha256(evil).hexdigest()
    check('a path that leaves the folder is refused', fails(lambda: P.install(d('g', 'in'), getter(Reply(evil)))) and not os.path.exists(d('g', 'evil.exe')) and left(d('g')) == [], left(d('g')))

    # the running program
    started = []
    class Child:
        def __init__(self, command, env=None, **k): started.append((command, env)); self.code, self.stopped, self.pid = None, 0, 77
        def poll(self): return self.code
        def terminate(self): self.stopped += 1; self.code = 1
        kill = terminate
        def wait(self, timeout=None): return self.code
    health = types.SimpleNamespace(status=0)
    def answers(url, timeout=None):
        if not health.status: raise RequestException('refused')
        return Reply(status=health.status)
    program = lambda folder='a', **k: P.PocketProgram(d(folder), popen=Child, get=answers, port_free=k.get('port_free', lambda: True), has_avx2=k.get('has_avx2', lambda: True), threaded=False)
    p = program()
    check('off before it is started', p.state() == 'off' and not p.ready())
    p.start('en')
    command, env = started[-1]
    check('only this PC can reach it', command[command.index('--host') + 1] == '127.0.0.1' and command[command.index('--language') + 1] == 'english', command)
    check('its files stay in our folder', env['HF_HOME'].startswith(tmp))
    check('starting until it answers', p.state() == 'starting')
    health.status = 200
    check('ready when it answers', p.ready() and p.state() == 'ready')
    p.start('en'); check('not started twice', len(started) == 1)
    p.start('fr'); check('another language: started again', len(started) == 2 and 'french' in started[-1][0])
    p.start('ja'); check('a language it has no model for: English', 'english' in started[-1][0] and any("'ja'" in l for l in logged))
    p.child.code = 3
    check('a crash is told with the log', p.state().startswith('failed:') and P.LOG in p.state(), p.state())
    p.start('en'); p.stop(); p.stop()
    check('stopped, twice is fine', p.state() == 'off')
    n = len(started); p = program(port_free=lambda: False); p.start('en')
    check('port in use: told, nothing started', str(P.PORT) in p.state() and p.state().startswith('failed:') and len(started) == n)
    p = program(has_avx2=lambda: False); p.start('en')
    check('an old processor: told, nothing started', 'AVX2' in p.state() and len(started) == n)
    p = program('nothing here'); p.start('en')
    check('not set up: told', 'Set up' in p.state() and len(started) == n)

    # the token
    states = {}
    for code in (200, 302, 307, 401, 403, 500):
        states[code] = P.cloning_state('hf_x', 'en', head=lambda url, code=code, **k: Reply(status=code))
    check('each answer of Hugging Face has its own meaning', states == {200: 'ok', 302: 'ok', 307: 'ok', 401: 'bad_token', 403: 'terms', 500: 'unknown'}, states)
    def offline(url, **k): raise RequestException('offline')
    check('no token is not asked about; offline is unknown', (P.cloning_state('', 'en', head=offline), P.cloning_state('hf_x', 'en', head=offline)) == ('no_token', 'unknown'))
    P.save_token(d('a'), '  hf_secret \n')
    check('the token is kept without spaces', P.read_token(d('a')) == 'hf_secret')
    P.save_token(d('a'), '')
    check('saving an empty box keeps the token', P.read_token(d('a')) == 'hf_secret')
    check('no token file: none', P.read_token(d('nowhere')) == '')

    # cloned voices
    clip = Path(d('user', 'voice_clips', 'annavoice', 'annavoice.wav')); clip.parent.mkdir(parents=True); clip.write_bytes(b'one')
    Path(d('user', 'voice_clips', 'other')).mkdir(); Path(d('user', 'voice_clips', 'other', 'other.wav')).write_bytes(b'x')
    clips_allowed['annavoice'] = {'allowed': True}
    runs = []
    def export(command, env=None, **k):
        runs.append((command, env)); Path(command[3]).write_bytes(b'voice'); return types.SimpleNamespace(returncode=0)
    voices = P.ClonedVoices(d('user'), d('a'), run=export)
    check('not ready before it is made', voices.url('annavoice', 'en') is None)
    voices.make_all('en', 'hf_secret')
    check('only voices with permission are made', [r[0][2] for r in runs] == [str(clip)], runs)
    check('the token is never on the command line or in the log', not any('hf_secret' in part for part in runs[0][0]) and runs[0][1]['HF_TOKEN'] == 'hf_secret' and not any('hf_secret' in l for l in logged))
    first = voices.url('annavoice', 'en')
    check('the program can fetch it from this PC', first.startswith('http://127.0.0.1:') and urllib.request.urlopen(first).read() == b'voice', first)
    voices.make_all('en', 'hf_secret'); check('made once', len(runs) == 1)
    clip.write_bytes(b'two'); voices.make_all('en', 'hf_secret')
    check('a changed clip makes a new voice and removes the old one', len(runs) == 2 and voices.url('annavoice', 'en') != first and len(left(voices.folder('en'))) == 1)
    def status(path):
        try: return urllib.request.urlopen(first.rsplit('/', 2)[0] + path).status
        except urllib.error.HTTPError as e: return e.code
    check('nothing else is served', [status(p) for p in ('/english/../../hf.txt', '/x', '/english/none.safetensors', '/../pocket-tts.exe')] == [404] * 4)
    del clips_allowed['annavoice']
    check('permission taken back: not used any more', voices.url('annavoice', 'en') is None)
    clips_allowed['annavoice'] = {}; clip.write_bytes(b'three')
    voices.run = lambda *a, **k: types.SimpleNamespace(returncode=1)
    voices.make_all('en', 'hf_secret'); check('a clip that does not work: no voice, told in the log', voices.url('annavoice', 'en') is None and 'annavoice' in logged[-1])
    n = len(runs); voices.run = export; voices.make_all('en', ''); check('no token: nothing is made', len(runs) == n)
    voices.close()

print('RESULT:', 'ALL PASSED' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}')
sys.exit(1 if FAILS else 0)
