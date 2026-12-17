"""Remarks without a setting of their own follow a group of the annoyances: topics brought up before and talk overheard
follow "Reminders and remarks", the mood left from the last talk follows "Grudges".
usage: py -3.11 test_quiet.py"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import living_world as LW
from living_world import annoyances, asked_before, lw_state, memory

FAILS = []
PERSON = ('Hulda', '01A66E')


def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f': {detail}'))
    if not ok:
        FAILS.append(name)


def brought_up_again(store, tracker, talk):
    lines = [{'role': 'user', 'content': 'Tell me more about Riverwood, will you?'}]
    return tracker.notes(lines, [PERSON], store, 'Dova', today=3, talk=talk)


def main():
    with tempfile.TemporaryDirectory() as folder:
        lw_state.DATA_DIR = str(Path(folder, 'channel'))
        Path(lw_state.DATA_DIR).mkdir()
        store, tracker = memory.MemoryStore(folder, 'Dova1'), asked_before.Tracker()
        moody = {'moods': [{'mood': 'annoyed', 'day': 3, 'hour': 12, 'importance': 5}]}
        lw_state.write_json('said_nearby.json', {'lines': [{'time': time.time(), 'speaker': 'Brenuin', 'text': 'A coin, sir?'}]})

        brought_up_again(store, tracker, 1)
        check('on: a topic brought up before is remarked on', 'Riverwood' in brought_up_again(store, tracker, 2))
        check('on: the mood of the last talk is there', 'annoyed' in memory.mood_text(moody, 3), memory.mood_text(moody, 3))
        heard = LW._overheard()
        check('on: talk overheard nearby is there', 'A coin, sir?' in heard, heard)

        annoyances.save_groups({'reminders': False, 'grudges': False})
        check('off: no remark on the topic', brought_up_again(store, tracker, 3) == '')
        check('off: no mood', memory.mood_text(moody, 3) == '')
        check('off: nothing overheard', LW._overheard() == '')

        annoyances.save_groups({'reminders': True, 'grudges': True})
        check('on again: what was counted meanwhile still counts', 'Riverwood' in brought_up_again(store, tracker, 4))
        check('on again: overheard as before', LW._overheard() == heard)
    print(f'{len(FAILS)} failed')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
