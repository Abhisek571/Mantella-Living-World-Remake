"""Offline tests for src/tts/pocket_tts.py (which voice speaks, the WAV) and for Pocket TTS in the settings.
Run with a Python 3.11: test_pocket_tts.py <repo Source/backend dir>"""
import importlib.util, os, struct, sys, tempfile, time, types, wave
from enum import Enum
from pathlib import Path

BACKEND = Path(sys.argv[1])
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

class Logger:
    def _no(self, *a, **k): pass
    log = info = warning = error = debug = _no
def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, BACKEND / path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m

class TTSable:
    def __init__(self, config): self._language, self._loglevel, self._last_voice = config.language, 29, ''
    def synthesize(self, voice, voiceline, in_game_voice, csv_in_game_voice, voice_accent, synth_options, advanced_voice_model=None):
        # as in Mantella: the voice is only changed when the last one is none of these names
        if self._last_voice == '' or self._last_voice not in {voice, in_game_voice, csv_in_game_voice, advanced_voice_model}:
            self.change_voice(voice, in_game_voice, csv_in_game_voice, advanced_voice_model, voice_accent)
        self.tts_synthesize(voiceline, out, synth_options)
class RequestException(Exception): pass
src = stub('src'); src.__path__ = []
installed, allowed = {}, []
src.utils = stub('src.utils', get_logger=lambda: Logger(), time_it=lambda f: f)
src.own_voices = load('src.own_voices', 'src/own_voices.py'); src.own_voices.installed = lambda folder: installed
src.extensions = stub('src.extensions', registry=lambda: types.SimpleNamespace(filter=lambda hook, value, ctx: ctx['voice'] not in allowed))
stub('src.config'); stub('src.config.config_loader', ConfigLoader=object); stub('src.tts').__path__ = []
stub('src.tts.ttsable', TTSable=TTSable); stub('src.tts.synthesization_options', SynthesizationOptions=object)

sent, reply = [], types.SimpleNamespace(status=200, down=False)
PCM = struct.pack('<4h', 1, -2, 3, 400)
STREAMED = b'RIFF' + struct.pack('<I', 2 ** 31) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 24000, 48000, 2, 16) + b'data' + struct.pack('<I', 2 ** 31) + PCM
def post(url, files=None, timeout=None):
    if reply.down: raise RequestException('refused')
    sent.append({k: v[1] for k, v in files.items()} | {'timeout': timeout})
    return types.SimpleNamespace(status_code=reply.status, content=STREAMED if reply.status == 200 else b'no')
stub('requests', post=post, get=None, head=None, RequestException=RequestException)
load('src.tts.pocket_program', 'src/tts/pocket_program.py')
T = load('src.tts.pocket_tts', 'src/tts/pocket_tts.py')

# which ready-made voice
check('a wide choice, each voice of one sex only', len(T.MEN) == 13 and len(T.WOMEN) == 11 and not set(T.MEN) & set(T.WOMEN))
check('voices for non-commercial use only are left out', not {'cosette', 'jean'} & {*T.MEN, *T.WOMEN})
vanilla = ['MaleNord', 'MaleGuard', 'MaleEvenToned', 'MaleCommoner', 'MaleOrc', 'MaleArgonian', 'MaleKhajiit', 'MaleDarkElf', 'MaleElfHaughty', 'MaleBrute', 'MaleOldKindly', 'MaleDrunk', 'MaleCommander', 'MaleCondescending', 'MaleSoldier', 'MaleYoungEager']
check('the game\'s voice types spread over many voices', len({T.built_in([v], 0) for v in vanilla}) >= 8, {v: T.built_in([v], 0) for v in vanilla})
check('the same one every time', T.built_in(['MaleNord'], 0) == T.built_in(['malenord', 'x'], 0) == T.built_in(['Male Nord'], 0))
check('a woman by her voice type', T.built_in(['FemaleNord'], None) in T.WOMEN)
check('a man by his voice type', T.built_in(['MaleNord'], None) in T.MEN)
check('the voice type wins over an old answer about sex', T.built_in(['FemaleNord'], 0) in T.WOMEN)
check('a mod\'s voice name says nothing: what the game told', T.built_in(['AnnaVoice'], 1) in T.WOMEN and T.built_in(['AnnaVoice'], 0) in T.MEN)
check('nothing known at all still gives a voice', T.built_in([], None) in T.MEN + T.WOMEN)

class Program:
    child, up = object(), True
    def start(self, language, when_ready): self.language = language
    def ready(self): return self.up
    def state(self): return 'starting'
class Cloned:
    have = {'annavoice': 'http://127.0.0.1:1/english/annavoice-1.safetensors'}
    def url(self, name, language): return self.have.get(name)
    def make_all(self, *a): pass
program = Program(); T.shared = lambda user_folder: (program, Cloned())

with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, 'out.wav')
    config = types.SimpleNamespace(language='en', save_folder=tmp)
    tts = T.PocketTTS(config, None)
    say = lambda voice='Female Nord', own='FemaleNord', text='Hello *waves* there.\nFriend', advanced=None: (tts.synthesize(voice, text, own, own, 'en', None, advanced), sent[-1])[1]
    line = say()
    check('a ready-made voice speaks', line['voice_url'] in T.WOMEN, line)
    check('stars and line breaks are not read aloud', line['text'] == 'Hello waves there. Friend', line)
    check('a time limit is set', line['timeout'])
    with wave.open(out) as w:
        check('a normal 16-bit WAV with a true length', (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes(), w.readframes(9)) == (1, 2, 24000, 4, PCM))

    installed['annavoice'] = {'allowed': True}
    check('her own voice wins', say(own='AnnaVoice')['voice_url'].endswith('annavoice-1.safetensors'))
    check('the next NPC with the same generic voice gets her own', say(own='FemaleNord')['voice_url'] in T.WOMEN)
    check('a voice the player chose for this NPC wins', say(own='AnnaVoice', advanced='MaleNord')['voice_url'] == T.built_in(['MaleNord'], None))
    tts.change_voice('Anna', 'BettyVoice', 'BettyVoice', None, 'en', voice_gender=1)
    tts.change_voice('Bob', 'BobVoice', 'BobVoice', None, 'en', voice_gender=0)
    check('in a group everybody keeps their sex', say('Anna', 'BettyVoice')['voice_url'] in T.WOMEN and say('Bob', 'BobVoice')['voice_url'] in T.MEN)

    allowed.append('annavoice'); n = len(sent)
    tts.synthesize('Female Nord', 'x' * 60, 'AnnaVoice', '', 'en', None)
    with wave.open(out) as w:
        check('a copied voice that may not speak now: silence, nothing sent', len(sent) == n and 3.9 < w.getnframes() / w.getframerate() < 4.1)
    Cloned.have = {}
    check('without her copy a ready-made voice may speak', say(own='AnnaVoice')['voice_url'] in T.MEN + T.WOMEN)

    def fails(**k):
        os.path.exists(out) and os.remove(out); started = time.monotonic()
        try: say(**k)
        except T.TTSServiceFailure: return time.monotonic() - started < 1 and not os.path.exists(out)
    reply.down = True; check('the program is gone: an error at once, for the backup voice', fails() and tts.unreachable)
    reply.down, reply.status = False, 500; check('one line that fails: the service counts as working', fails() and not tts.unreachable)
    reply.status = 200; program.up = False; n = len(sent)
    check('still starting: an error at once, nothing sent', fails() and tts.unreachable and len(sent) == n)

# in the settings: the real factory and the real list
for name in ('piper', 'xtts', 'xvasynth'):
    stub(f'src.tts.{name}', **{{'piper': 'Piper', 'xtts': 'XTTS', 'xvasynth': 'xVASynth'}[name]: lambda config, game=None, name=name: name})
stub('src.games').__path__ = []; stub('src.games.gameable', Gameable=object); stub('src.config.definitions').__path__ = []
for value in ('', '_bool', '_float', '_int', '_path', '_selection', '_string'):
    words = 'ConfigValue' + value.strip('_').title()
    stub(f'src.config.types.config_value{value}', **{words: lambda *a, **k: a, 'ConfigValueTag': object}) if value else stub('src.config.types.config_value', ConfigValue=object, ConfigValueTag=object)
import typing
X = typing.TypeVar('X')
stub('src.config.types').__path__ = []
stub('src.config.config_value_constraint', ConfigValueConstraint=typing.List, ConfigValueConstraintResult=object)
E_ = load('src.config.definitions.tts_definitions', 'src/config/definitions/tts_definitions.py').TTSEnum
F = load('src.tts.tts_factory', 'src/tts/tts_factory.py')
check('all four services are understood', [F.parse_tts_service(x) for x in ('Piper', 'XTTS', 'xVASynth', 'Pocket TTS', 'pocket')] == [E_.PIPER, E_.XTTS, E_.XVASYNTH, E_.POCKET, E_.POCKET])
check('the numbers of the old services did not move', [e.value for e in (E_.PIPER, E_.XTTS, E_.XVASYNTH)] == [1, 2, 3])
check('each starts its own service', [F.create_tts(e, None) for e in (E_.PIPER, E_.XTTS, E_.XVASYNTH)] == ['piper', 'xtts', 'xvasynth'] and isinstance(F.create_tts(E_.POCKET, config), T.PocketTTS))

print('RESULT:', 'ALL PASSED' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}')
sys.exit(1 if FAILS else 0)
