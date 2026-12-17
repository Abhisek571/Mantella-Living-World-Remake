"""Mantella Remake counts the game's days without the original's + 1: memories and "yesterday" must follow it."""
import importlib
import sys
import types

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '.')
from living_world import timeline  # noqa: E402

failures = 0


def check(name, passed):
    global failures
    failures += not passed
    print('PASS' if passed else 'FAIL', name)


def on_remake():
    for name in ('src', 'src.extension_hooks'):
        module = types.ModuleType(name)
        module.__spec__ = importlib.machinery.ModuleSpec(name, None, is_package=name == 'src')
        sys.modules[name] = module


check('the original Mantella is a day ahead of the game', timeline._day_ahead() == 1)
on_remake()
check('Mantella Remake is not', timeline._day_ahead() == 0)
from living_world import memory  # noqa: E402
importlib.reload(timeline)
importlib.reload(memory)
check('memories use the same count', memory.MANTELLA_DAY == 0)
talk = {'recent': [{'day': 0, 'hour': 12, 'text': 'We met.'}]}
import living_world  # noqa: E402
today = living_world._today_at_start(0.52) + memory.MANTELLA_DAY
check('a talk earlier the same day is not "yesterday"', 'yesterday' not in memory.facts_text(talk, [], today, 'Prisoner', 'Hulda'))
sys.exit(bool(failures))
