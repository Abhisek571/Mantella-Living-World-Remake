"""Every module asks "is this a child" through its own copy of one shared script (Shared/Scripts/Common.psc). This runs each
copy on the same people: also where a mod cleared the child flag, the race says it. That no module writes the check itself
again is tools/test_shared_scripts.py.
Run with a Python 3.11: test_child_checks.py <repo server dir>"""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / 'tools')]
import script_sim  # noqa: E402
import shared_scripts  # noqa: E402

Namespace = script_sim.papyrus_sim.Namespace
PEOPLE = {  # name: (child flag, race's editor id; None for no race, the answer)
    'an adult': (False, 'NordRace', False),
    'a child': (True, 'NordRaceChild', True),
    'a child whose flag a mod cleared': (False, 'NordRaceChild', True),
    "a mod's child race, written another way": (False, '0RKT_bretonracechildVampire', True),
    'a child flag on an adult race': (True, 'BretonRace', True),
    'an adult without a race': (False, None, False),
    'a child without a race': (True, None, True),
}


def answers(script, source):
    """What this copy says about each of PEOPLE, and about nobody at all."""
    game = script_sim.start({script: source}, {}, MiscUtil=Namespace(GetRaceEditorID=lambda race: race or ''))
    is_minor = getattr(game, script).IsMinor
    said = {who: bool(is_minor(Namespace(IsChild=lambda flag=flag: flag, GetRace=lambda race=race: race)))
            for who, (flag, race, _) in PEOPLE.items()}
    return {**said, 'nobody': is_minor(None)}


wanted = {**{who: answer for who, (_, _, answer) in PEOPLE.items()}, 'nobody': False}
fails = 0
for module, (prefix, _) in shared_scripts.MODULES.items():
    script = f'{prefix}_Common'
    said = answers(script, shared_scripts.copies(module)[script])
    print(('PASS ' if said == wanted else 'FAIL ') + f'{module}/{script}' + ('' if said == wanted else f'  -> {said}'))
    fails += said != wanted
print(f'\n{fails} failed')
sys.exit(1 if fails else 0)
