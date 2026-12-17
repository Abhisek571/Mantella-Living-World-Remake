"""A lip tool that hangs (seen live: FaceFXWrapper.exe waited with a "Memory Error" window, and no NPC spoke for twelve
minutes) is stopped, and the NPC's line never goes through a command file.
usage: py -3.11 test_lip_tool.py"""
import ast
import ctypes
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

SOURCE = Path(__file__).resolve().parent.parent / 'program' / 'src' / 'tts' / 'ttsable.py'
LINE = 'Fish & bread, 100% fresh > yesterday\'s'
warnings, fails = [], 0


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f': {detail}'))
    fails += not ok


source = SOURCE.read_text(encoding='utf-8')
function = next(node for node in ast.parse(source).body if getattr(node, 'name', '') == 'run_lip_tool')
sys.path.insert(0, str(SOURCE.parent))
from unseen_program import DESKTOP_NAME, run_unseen  # noqa: E402  (needs the path above)

space = {'subprocess': subprocess, 'run_unseen': run_unseen, 'Path': Path, 'LIP_TOOL_SECONDS': 1,
         'log': SimpleNamespace(warning=warnings.append)}
exec(compile(ast.Module([function], []), str(SOURCE), 'exec'), space)
run = space['run_lip_tool']
def missing(folder):
    try:
        run([str(Path(folder, 'not there.exe'))], folder)
    except OSError:
        return True
    return False


WHICH_DESKTOP = """
import ctypes, sys
u, k = ctypes.WinDLL('user32'), ctypes.WinDLL('kernel32')
u.GetThreadDesktop.restype = ctypes.c_void_p
name = ctypes.create_unicode_buffer(256)
u.GetUserObjectInformationW(ctypes.c_void_p(u.GetThreadDesktop(k.GetCurrentThreadId())), 2, name, 512, None)
open('desktop.txt', 'w').write(name.value)
"""
TITLE = 'Lip tool test window'
# A plain window, never a message box: Windows plays the error sound for one of those even when nobody can see it
ERROR_WINDOW = f"import ctypes, time; ctypes.windll.user32.CreateWindowExW(0, 'STATIC', {TITLE!r}, 0x10CF0000, 0, 0, 300, 100, None, None, None, None); time.sleep(60)"


def windows(desktop=None):
    """The titles of the visible windows on the user's own desktop, or on the named one."""
    user32, titles = ctypes.WinDLL('user32'), []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def note(window, _):
        if user32.IsWindowVisible(ctypes.c_void_p(window)):
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(ctypes.c_void_p(window), title, 256)
            titles.append(title.value)
        return True

    if desktop is None:
        user32.EnumWindows(note, None)
        return titles
    user32.OpenDesktopW.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(user32.OpenDesktopW(desktop, 0, False, 0x0041))  # read its windows
    user32.EnumDesktopWindows(handle, note, None)
    user32.CloseDesktop(handle)
    return titles


with tempfile.TemporaryDirectory() as folder:
    run_unseen([sys.executable, '-c', WHICH_DESKTOP], folder, 20)
    where = Path(folder, 'desktop.txt').read_text()
    check("a tool runs on a desktop of its own, not the player's", where == DESKTOP_NAME, where)
    if where != DESKTOP_NAME:
        sys.exit(1)  # the next check opens an error window: never on the player's screen
    space['LIP_TOOL_SECONDS'] = 4
    crashed = threading.Thread(target=run, args=([sys.executable, '-c', ERROR_WINDOW], folder))
    crashed.start()
    seen, hidden = set(), set()
    while crashed.is_alive():
        seen.update(windows())
        hidden.update(windows(DESKTOP_NAME))
        time.sleep(0.05)
    check('its error window does open there', TITLE in hidden, hidden)
    check("...and never shows on the player's screen", TITLE not in seen, seen)
    check('...and the tool is stopped', TITLE not in windows(DESKTOP_NAME) and len(warnings) == 1, warnings)
    warnings.clear()
    space['LIP_TOOL_SECONDS'] = 1

with tempfile.TemporaryDirectory() as folder:
    began = time.monotonic()
    check('a tool that hangs is stopped', run([sys.executable, '-c', 'import time; time.sleep(60)'], folder) is None)
    check('...soon', time.monotonic() - began < 20, time.monotonic() - began)
    check('...and the player can read why', len(warnings) == 1 and 'without lip movement' in warnings[0], warnings)
    write = "import sys; open('line.txt', 'w', encoding='utf-8').write(sys.argv[1])"
    space['LIP_TOOL_SECONDS'] = 20
    check('a tool that works gives its exit code', run([sys.executable, '-c', write, LINE], folder) == 0)
    check('a tool that fails gives its exit code', run([sys.executable, '-c', 'raise SystemExit(3)'], folder) == 3)
    check('a tool that is missing is an error the caller logs', missing(folder))
    check('the line arrives as written', Path(folder, 'line.txt').read_text(encoding='utf-8') == LINE)
check('both lip tools are started this way', source.count(' run_lip_tool([') == 2 and 'join(commands)' not in source)
check('quotation marks never reach the lip tools', source.index("voiceline.replace('\"', \"\")") < source.index('if not skip_lip_generation:'))
print(f'{fails} failed')
sys.exit(1 if fails else 0)
