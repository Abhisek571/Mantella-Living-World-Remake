"""Remake Edition's equipment text: what an NPC wears or uses, and never "naked" on missing data."""
import re
import sys
import types
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'program'
REMAKE = Path(__file__).resolve().parents[2] / 'build' / 'remake-src' / 'prog'
sys.path[:0] = [str(SOURCE), str(REMAKE)]
# Remake's utils needs packages that only the program carries; the two helpers used here are simple
utils = types.ModuleType('src.utils')
utils.time_it = lambda function: function
utils.remove_extra_whitespace = lambda text: re.sub(r'\s+', ' ', text).strip()
sys.modules['src.utils'] = utils
import src  # noqa: E402
src.utils = utils
from src.games.equipment import Equipment, EquipmentItem  # noqa: E402  (needs the paths above)

failed = 0


def check(name, passed, detail=''):
    global failed
    print(('PASS ' if passed else 'FAIL ') + name + ('' if passed else f'  {detail}'))
    failed += not passed


def described(**slots):
    return Equipment({slot: EquipmentItem(name) for slot, name in slots.items()}).get_equipment_description('Hulda')


check('nothing reported: nothing said, never "naked"', described() == '', described())
check('clothes only', described(body='Clothes', feet='Boots') == 'Hulda wears Clothes and Boots.', described(body='Clothes', feet='Boots'))
check('a weapon but no armor reported: the weapon only', described(righthand='Iron Dagger') == 'Hulda uses Iron Dagger.', described(righthand='Iron Dagger'))
check('both', described(body='Clothes', righthand='Iron Dagger') == 'Hulda wears Clothes. Hulda uses Iron Dagger.')
print(f'{failed} failed')
sys.exit(1 if failed else 0)
