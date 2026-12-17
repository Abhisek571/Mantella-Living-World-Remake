"""Offline test for the backup voice in src/tts/backup.py.
Run with any Python 3: test_backup_voice.py <repo Source/backend dir>"""
import enum, importlib.util, sys, time, types
from pathlib import Path

BACKEND = Path(sys.argv[1])
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

class Logger:
    def __getattr__(self, name): return lambda *a, **k: None
def stub(name, **attrs):
    m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
class TTSEnum(enum.Enum):
    PIPER = 1; XTTS = 2
    @property
    def display_name(self): return self.name.title()
utils = stub('src.utils', get_logger=lambda: Logger())
stub('src', utils=utils); stub('src.config'); stub('src.config.definitions'); stub('src.tts')
stub('src.config.definitions.tts_definitions', TTSEnum=TTSEnum)
made = []
stub('src.tts.tts_factory', create_tts=lambda s, c, g: (made.append(s), s)[1],
     parse_tts_service=lambda v: {'Piper': TTSEnum.PIPER, 'XTTS': TTSEnum.XTTS}.get(v))
spec = importlib.util.spec_from_file_location('backup', BACKEND / 'src/tts/backup.py')
backup = importlib.util.module_from_spec(spec); spec.loader.exec_module(backup)

def config(value, service=TTSEnum.XTTS):
    def read(name):
        if value is KeyError: raise KeyError(name)
        return value
    return types.SimpleNamespace(tts_service=service, definitions=types.SimpleNamespace(get_string_value=read))
check('default: no backup, the plain service', backup.create(config('None'), None) == TTSEnum.XTTS and made == [TTSEnum.XTTS])
check('a config without the setting: no backup', backup.chosen(config(KeyError)) is None)
check('the same service twice: no backup', backup.chosen(config('XTTS')) is None)
check('Piper behind XTTS', backup.chosen(config('Piper')) == TTSEnum.PIPER)

clock = [1000.0]
backup.time = types.SimpleNamespace(monotonic=lambda: clock[0])
class Service:
    def __init__(self, name, unreachable=None):
        self.name, self.ok, self.voices = name, True, []
        if unreachable is not None: self.unreachable = unreachable
    def synthesize(self, text):
        if not self.ok: raise FileNotFoundError()
        return f'{self.name}:{text}'
    def change_voice(self, voice): self.voices.append(voice)
def settle(b):
    for _ in range(200):
        if not b._starting: return
        time.sleep(0.005)

main, spare, starts = Service('main'), Service('spare'), []
b = backup.WithBackup(lambda: (starts.append(1), main)[1], lambda: spare, 'Main', 'Spare')
check('the first service speaks', b.synthesize('a') == 'main:a')
b.change_voice('x')
check('voices are loaded on the one that speaks', main.voices == ['x'] and spare.voices == [])
main.ok = False
check('it fails: the same line comes from the backup', b.synthesize('b') == 'spare:b')
main.ok = True
check('within a minute the backup goes on', b.synthesize('c') == 'spare:c' and len(starts) == 1)
clock[0] += 61
b.synthesize('d'); settle(b)
check('after a minute the first one is back', b.synthesize('e') == 'main:e' and len(starts) == 2)

def broken(): starts.append(1); raise RuntimeError('down')
starts.clear(); clock[0] = 0.0
b = backup.WithBackup(broken, lambda: spare, 'Main', 'Spare')
check('down at the start: the first line already uses the backup', b.synthesize('a') == 'spare:a' and len(starts) == 1)
for clock[0] in (61, 120, 180, 182): b.synthesize('a'); settle(b)
check('each try waits longer than the last', len(starts) == 3, len(starts))

gate = __import__('threading').Event()
b = backup.WithBackup(lambda: (gate.wait(5), main)[1], lambda: spare, 'Main', 'Spare', wait=0.01)
check('a slow start does not hold the talk', b.synthesize('a') == 'spare:a')
gate.set(); settle(b)
check('and takes over when it is ready', b.synthesize('b') == 'main:b')

picky = Service('picky', unreachable=False); picky.ok = False
b = backup.WithBackup(lambda: picky, lambda: spare, 'Main', 'Spare')
first = b.synthesize('a'); picky.ok = True
check('a missing voice costs one line, not a minute', first == 'spare:a' and b.synthesize('b') == 'picky:b')

spare.ok = main.ok = False
b = backup.WithBackup(lambda: main, lambda: spare, 'Main', 'Spare')
try:
    b.synthesize('a'); check('both fail: the line fails as in stock Mantella', False)
except FileNotFoundError:
    check('both fail: the line fails as in stock Mantella', True)

print('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED')
sys.exit(1 if FAILS else 0)
