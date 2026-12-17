"""Offline tests: a file that is locked or a step that fails is written to Mantella's log with whom it was about, and the
talk goes on with the fallback value. These steps used to hide the error.
Run with a Python 3.11: test_errors_logged.py <repo server dir>"""
import logging, os, sys, tempfile
from pathlib import Path
from unittest import mock

SERVER = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(SERVER))
import living_world as LW
from living_world import bio_evolve, characters, command, console, contracts, events, facts_history, lw_state, memory, memory_ui, news, stage_timing, ui_overrides, worldlog

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


class Logs(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


logs = Logs()
logging.getLogger('Mantella').addHandler(logs)
LOCKED = PermissionError(13, 'locked by another program')


class LockedStore:
    """A memory store whose files another program holds open; the memory file itself was already read."""
    def archive_path(self, name, ref_id):
        return Path(__file__)  # any file that exists

    def archive_for(self, name, ref_id):
        raise LOCKED

    def lock(self, name, ref_id):
        raise LOCKED

    def load(self, name, ref_id):
        return {'recent': []}


def logged(name, step, expected_result, *words):
    """Runs step: it must return expected_result and leave one log line with the error and every word."""
    logs.lines.clear()
    result = step()
    check(f'{name}: goes on with the fallback', result == expected_result, result)
    line = logs.lines[0] if logs.lines else ''
    check(f'{name}: logged', len(logs.lines) == 1 and line.startswith('Living World: ') and 'locked' in line
          and all(word in line for word in words), logs.lines)


store = LockedStore()
lydia = {'name': 'Lydia', 'ref_id': '1', 'ref': '1'}

logged('deleted memories left in a locked archive', lambda: memory_ui.forget_in_archive(store, 'Lydia', '1', [{'text': 'x'}]), None, 'Lydia')
logged('memory looked up in a locked archive', lambda: events._memory_entry(store, 'Lydia', '1', 'id'), (None, '', False), 'Lydia')
logged('memory wipe of a locked NPC', lambda: news._hide_days(store, memory, [lydia], 1, 2, 'x', '', ''), [], 'Lydia')
with mock.patch.object(bio_evolve, 'load', side_effect=LOCKED):
    logged('note kept for after a command', lambda: command._bio_snapshot(store, [lydia]), [], 'Lydia')
with mock.patch.object(memory, '_peek', side_effect=LOCKED), mock.patch.object(command, 'active_for', return_value=None):
    logged('how well an NPC knows the player', lambda: bool(LW._knows_player('Lydia', '1', {}, store)), False, 'Lydia')
with mock.patch.object(LW, '_event_lines', side_effect=LOCKED):
    logged('who does not recognise the player', lambda: LW._hooded_in_thread(['message']), set())
with mock.patch.object(command, 'current_time', side_effect=LOCKED):
    logged("the news' clock", lambda: news._clock(5), (5.0, 5.999))
with mock.patch.object(characters, 'load', side_effect=LOCKED):
    logged('character flags for the game', characters.write_game_flags, None)
with tempfile.TemporaryDirectory() as tmp, mock.patch.object(lw_state, 'DATA_DIR', tmp), \
        mock.patch.object(contracts, 'load_ties', side_effect=LOCKED):
    logged('ties', worldlog.load_ties, {}, 'ties.json')
with mock.patch.object(stage_timing, '_patch_voice', side_effect=LOCKED):
    logged('speed test timers', lambda: stage_timing.apply(True), None)
stage_timing.apply(False)

# steps that run at every reply say it once a session, not once a reply
contracts._told.clear()
with mock.patch.object(characters, 'entry_for', side_effect=LOCKED):
    logged('a flag that cannot be read', lambda: characters.flag(lydia, 'no_gifts'), False, 'no_gifts')
    characters.flag(lydia, 'no_gifts')
    check('...the second time nothing more is logged', len(logs.lines) == 1, logs.lines)
    characters.flag(lydia, 'other_flag')
    check('...another one is', len(logs.lines) == 2 and 'other_flag' in logs.lines[1], logs.lines)
with mock.patch.object(lw_state, 'load_battles', side_effect=LOCKED):
    logged('the fights for the news', lambda: worldlog.from_battles(object(), player='Kai'), 0, 'battles.json')
with mock.patch.object(lw_state, 'load_conversation', side_effect=LOCKED):
    logged("the Console without knowing who is a child gives nobody's reference id",
           lambda: console._refs_text({'names': ['Lydia'], 'refs': ['000A2C94']}), '', 'children')

# half a character pair in a model's reply: the file is saved with "?" for it, as memory files always were
class Saved:
    """Only what the per-save files need of a memory store."""
    def __init__(self, root):
        self.root = root


with tempfile.TemporaryDirectory() as tmp:
    store = Saved(tmp)
    path = Path(facts_history.path(store))
    try:
        facts_history.save(store, {'version': 1, 'npcs': {'Lydia|1': {'lines': [{'text': 'owes \ud83d gold'}]}}, 'mismatches': []})
        saved = path.read_text(encoding='utf-8')
    except UnicodeEncodeError as e:
        saved = str(e)
    check('half a character pair does not stop a save', 'owes ? gold' in saved, saved)

# a file a reader holds open for a moment is replaced as soon as it is free, also an NPC's override file
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'presets.json'
    real_replace, refusals = os.replace, [LOCKED, LOCKED]

    def busy_at_first(source, target):
        if refusals:
            raise refusals.pop()
        real_replace(source, target)
    with mock.patch.object(os, 'replace', busy_at_first):
        try:
            ui_overrides._write_presets(str(path), {'Guard': {'bio': 'Gruff.'}})
            written = path.read_text(encoding='ascii')
        except PermissionError as e:
            written = str(e)
    check('an override file in use for a moment is still written', 'Gruff.' in written, written)
    check('...and no temp file stays', [p.name for p in Path(tmp).iterdir()] == ['presets.json'], list(Path(tmp).iterdir()))

# the same steps with nothing wrong log nothing
logs.lines.clear()
check('a wipe of nobody logs nothing', news._hide_days(store, memory, [], 1, 2, 'x', '', '') == [] and not logs.lines, logs.lines)
check('a clock that can be read logs nothing', news._clock(5)[1] == 5.999 and not logs.lines, logs.lines)

print('RESULT:' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
