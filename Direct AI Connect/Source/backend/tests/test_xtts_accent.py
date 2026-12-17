"""Offline test for the XTTS accent guard in src/tts/xtts.py.
Run with any Python 3: test_xtts_accent.py <repo Source/backend dir>"""
import importlib.util, logging, sys, types
from pathlib import Path

BACKEND = Path(sys.argv[1])
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

# stand-ins for the Mantella modules and third-party packages xtts.py imports
warnings = []
class Logger:
    def warning(self, msg): warnings.append(msg)
    def log(self, *a, **k): pass
    def error(self, *a, **k): pass
    def info(self, *a, **k): pass
def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
class TTSable:
    def __init__(self, config): self._language = config.language
    def synthesize(self, *a): return self._last_voice
    def _sanitize_voice_name(self, v): return v.replace(' ', '').lower() if isinstance(v, str) else ''
class GameEnum: FALLOUT4 = 'fo4'
utils = stub('src.utils', get_logger=lambda: Logger(), time_it=lambda f: f)
stub('src'); sys.modules['src'].utils = utils
stub('src.config'); stub('src.config.config_loader', ConfigLoader=object)
stub('src.config.definitions'); stub('src.config.definitions.game_definitions', GameEnum=GameEnum)
stub('src.tts'); stub('src.tts.ttsable', TTSable=TTSable)
stub('src.tts.synthesization_options', SynthesizationOptions=object)
class RequestException(Exception): pass
posts = []
def fake_post(url, json=None, timeout=None):
    posts.append(timeout)
    if fake_post.mode == 'raise':
        raise RequestException('timed out')
    return types.SimpleNamespace(status_code=fake_post.mode, content=b'', __bool__=lambda self: False)
fake_post.mode = 200
stub('requests', post=fake_post, RequestException=RequestException); stub('soundfile'); stub('numpy')

def load(name):
    spec = importlib.util.spec_from_file_location(f'src.{name}', BACKEND / f'src/{name}.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    sys.modules[f'src.{name}'] = module; setattr(sys.modules['src'], name, module)
    return module
extensions, own_voices = load('extensions'), load('own_voices')
extensions._registry = extensions.Registry()
spec = importlib.util.spec_from_file_location('xtts', BACKEND / 'src/tts/xtts.py')
xtts = importlib.util.module_from_spec(spec); spec.loader.exec_module(xtts)

def make(language='en', accent_on=True):
    obj = xtts.XTTS.__new__(xtts.XTTS)
    obj._language = language
    obj._XTTS__xtts_accent = accent_on
    obj._XTTS__voice_accent = language
    obj._XTTS__available_models = []
    obj._XTTS__last_model = 'main'
    obj._XTTS__official_model_list = ['main']
    obj._XTTS__available_speakers = ['femaleyoungeager']
    obj._XTTS__user_folder = ''
    obj._XTTS__speakers_read_at = 0.0
    obj._game = types.SimpleNamespace(base_game='skyrim')
    obj._loglevel = 20
    return obj

o4 = make('en', accent_on=False)
o4.change_voice('FemaleYoungEager', voice_accent='pt')
check('accent option off (default): English sent', o4._XTTS__voice_accent == 'en')
check('accent option off: no warning', len(warnings) == 0, warnings)
o = make('en')
o.change_voice('FemaleYoungEager', voice_accent='pt')
check('accent option on: player choice honoured (pt sent)', o._XTTS__voice_accent == 'pt', o._XTTS__voice_accent)
check('accent option on: one warning logged', len(warnings) == 1 and "'pt'" in warnings[0] and 'static' in warnings[0], warnings)
o.change_voice('FemaleYoungEager', voice_accent='fr')
check('second accent: fr sent, no second warning', o._XTTS__voice_accent == 'fr' and len(warnings) == 1, warnings)
o.change_voice('FemaleYoungEager', voice_accent='en')
check('matching accent kept', o._XTTS__voice_accent == 'en')
o.change_voice('FemaleYoungEager', voice_accent='')
check('empty accent -> language', o._XTTS__voice_accent == 'en')
o3 = make('zh-cn')
o3.change_voice('FemaleYoungEager', voice_accent='zh')
check('zh maps to zh-cn', o3._XTTS__voice_accent == 'zh-cn')
src = (BACKEND / 'src/config/definitions/tts_definitions.py').read_text(encoding='utf-8')
check('setting label warns', '"XTTS Accent (can cause static)"' in src)
check('setting description starts with WARNING', 'description = """WARNING:' in src)
check('setting still off by default', '"XTTS Accent (can cause static)", description, False' in src)

# the voice request has a time limit; a timeout, an HTTP error or no voice model fails the line cleanly
errors = []
Logger.error = lambda self, msg, *a, **k: errors.append(msg)
o5 = make('en')
o5._XTTS__xtts_synthesize_url = 'http://127.0.0.1:8020/tts_to_audio/'
saved = []
o5._convert_to_16bit = lambda data, path: saved.append(path)
o5._last_voice = 'FemaleYoungEager'
o5._synthesize_line_xtts('Hello.', 'out.wav')
check('voice request: sent with a time limit, and saved', posts and posts[-1] and saved == ['out.wav'], (posts, saved))
fake_post.mode = 'raise'
o5._synthesize_line_xtts('Hello.', 'out2.wav')
check('voice request: a stalled server fails the line with an error, no raise', saved == ['out.wav'] and errors and 'did not voice' in errors[-1], errors)
fake_post.mode = 500
o5._synthesize_line_xtts('Hello.', 'out3.wav')
check('voice request: an HTTP error is logged', errors and '500' in errors[-1], errors)
o5._last_voice = None
o5._synthesize_line_xtts('Hello.', 'out4.wav')
check('voice request: no voice model found: logged, no raise', errors and 'no voice model' in errors[-1], errors)

# own voices: a follower's installed voice goes before Mantella's generic one
import json, os, tempfile, wave
with tempfile.TemporaryDirectory() as tmp:
    clips = os.path.join(tmp, own_voices.FOLDER); os.makedirs(clips)
    listing = os.path.join(clips, own_voices.FILE)
    def allow(text):
        Path(listing).write_text(text, encoding='utf-8'); own_voices._memo.clear()
    o6 = make('en')
    o6._XTTS__user_folder = tmp
    o6._XTTS__available_speakers = ['femalenord', 'annavoice', 'chosen']
    select = lambda **k: o6._select_voice_type(k.get('voice', 'Female Nord'), k.get('game', 'AnnaVoice'), k.get('csv'), k.get('advanced'))
    check('own voice: without a list, as in stock Mantella', select() == 'femalenord')
    allow(json.dumps({'annavoice': {'allowed': True, 'scenes': False}, 'late': {'allowed': True}, 'no': {'allowed': False}}))
    check('own voice: an unknown follower gets it', select() == 'annavoice')
    check("own voice: the player's own choice for this NPC wins", select(advanced='Chosen') == 'chosen')
    check('own voice: a vanilla NPC is unchanged', select(game='FemaleNord') == 'femalenord')
    check('own voice: not allowed, not used', select(game='No') == 'femalenord')
    asked = []
    o6._get_available_speakers = lambda: (asked.append(1), ['Female Nord', 'AnnaVoice', 'Late'])[1]
    check('own voice: a new one is found without a restart', select(game='Late') == 'late' and len(asked) == 1, asked)
    o6._XTTS__available_speakers = ['femalenord']
    check('own voice: the server is asked at most once a minute', select(game='Late') == 'femalenord' and len(asked) == 1, asked)
    o6._XTTS__speakers_read_at = -1000.0
    o6._get_available_speakers = lambda: []
    check('own voice: a server that does not answer keeps the known ones', select(game='Late') == 'femalenord')
    o6._last_voice, speak = 'femalenord', lambda game: o6.synthesize('FemaleNord', 'Hi', game, '', '', None)
    check('own voice: the voice is changed although the generic one was just used', speak('AnnaVoice') == '' and speak('FemaleNord') == '')
    o6._last_voice = 'annavoice'
    check('own voice: kept while she goes on talking', speak('AnnaVoice') == 'annavoice')
    allow('{damaged')
    check('own voice: a damaged list changes nothing', select() == 'femalenord')

    silent = []
    extensions._registry.api_for('hub').on('voice_allowed', lambda allowed, ctx: ctx['voice'] not in silent)
    o6._convert_to_16bit = lambda data, path: None
    o6._XTTS__xtts_synthesize_url, fake_post.mode, o6._last_voice = 'x', 200, 'annavoice'
    before, out = len(posts), os.path.join(tmp, 'line.wav')
    o6._synthesize_line_xtts('Hello.', out)
    check('voice allowed: the server is asked', len(posts) == before + 1)
    silent.append('annavoice')
    o6._synthesize_line_xtts('x' * 60, out)
    with wave.open(out) as w:
        check('voice not allowed: silence as long as the line, no request', len(posts) == before + 1 and 3.9 < w.getnframes() / w.getframerate() < 4.1 and not any(w.readframes(9999)))

print('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED')
sys.exit(1 if FAILS else 0)
