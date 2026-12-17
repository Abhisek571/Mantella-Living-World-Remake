"""Offline tests: what the player means by "this" or "that" (living_world/pointing.py).
Run with a Python 3.11: test_pointing.py <repo server dir>"""
import json, os, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import lw_state, pointing  # noqa: E402

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)

sword = {'name': 'Iron Sword', 'kind': 'item', 'owner': '', 'dead': False}
body = {'name': 'Nazeem', 'kind': 'person', 'owner': '', 'dead': True}
hulda = {**body, 'name': 'Hulda', 'dead': False}
for line in ('What do you think of this?', 'How much for that?', 'Can I take it?', 'Whose is this?', "What's that?",
             'Is this one any good?', 'That is a fine blade.', 'Look at these.', 'That sword is mine.'):
    check(f'points at the sword: {line}', pointing.note(line, sword) == '(The player is looking at: Iron Sword.)')
for line in ('That was fun.', 'I think that you are right.', 'This morning I was tired.', 'How are you?', 'After that we left.',
             "It's cold.", 'He was angry.', 'This place is nice.', ''):
    check(f'points at nothing: {line}', pointing.note(line, sword) == '')
check('a body is dead', pointing.note('Did you know him?', body) == '(The player is looking at: the dead body of Nazeem.)')
check('a person by she/her', pointing.note('What do you think of her?', hulda) == '(The player is looking at: Hulda.)')
check('whose it is', 'Iron Sword, which belongs to Adrianne' in pointing.note('Can I take this?', {**sword, 'owner': 'Adrianne'}))
check('nothing aimed at', pointing.note('What is this?', None) == '')

folder = Path(tempfile.mkdtemp())
lw_state.DATA_DIR = str(folder)
def write(gone, age=0):
    file = folder / 'pointing.json'
    file.write_text(json.dumps({'string': {'name': 'Iron Sword', 'kind': 'item', 'owner': ''}, 'int': {'dead': 0, 'gone': gone}}), encoding='utf-8')
    os.utime(file, (time.time() - age,) * 2)
write(0, 600); check('still aimed at, however long ago it began', pointing.read() == sword, pointing.read())
write(1); check('just looked away', pointing.read() == sword)
write(1, 8); check('looked away 8 s ago: forgotten', pointing.read() is None)
(folder / 'pointing.json').write_text(json.dumps({'string': {'name': 'Hulda', 'kind': 'Person'}, 'int': {'dead': 0, 'gone': 0}}), encoding='utf-8')
check("the game's own spelling of person", pointing.note('What do you think of her?', pointing.read()) == '(The player is looking at: Hulda.)', pointing.read())
(folder / 'pointing.json').write_text('{"string": {"na', encoding='utf-8')
check('a half-written file: nothing', pointing.read() in (None, sword))
(folder / 'pointing.json').unlink(); check('no file: nothing', pointing.read() is None)

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
