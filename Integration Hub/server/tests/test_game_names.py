"""Offline test: every name this program shares with the game's side (channel files, values, switches, facts, actions) is
spelled in a script or plugin source as it is here. A typo on either side raises no error in the game: the value is just
never found. Run with a Python 3.11: test_game_names.py <repo server dir>"""
import ast, re, sys
from pathlib import Path

SERVER = Path(sys.argv[1]).resolve()
REPO = SERVER.parents[1]
sys.path[:0] = [str(SERVER), str(REPO / 'Knowledge' / 'server'), str(REPO / 'Quests' / 'server')]
from living_world import action_filter, annoyances, characters, console, game_names, lw_state, module_switches
from lw_knowledge import hookup, world_knowledge
from lw_quests import quests

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


MODULES = ('Arousal', 'Followers', 'Integration Hub', 'Knowledge', 'Missives', 'OStim Expansion', 'Quests', 'Relationships',
           'Survival', 'Touch', 'World')
SOURCES = ('Source/**/*.psc', 'plugin/src/*.cpp', 'plugin/src/*.h')
MARAS = 'fact_maras_'  # Relationships puts this in front of the fact's own name when it writes one


def game_words() -> set:
    """Every text in quotes in the scripts and plugins, in lower case, whole and in its parts: a path's file name, the
    fields of a "group|kind|file|key|value" row."""
    words = set()
    for module in MODULES:
        for pattern in SOURCES:
            for path in (REPO / module).glob(pattern):
                for text in re.findall(r'"([^"\n]*)"', path.read_text(encoding='utf-8', errors='replace').lower()):
                    words.update([text, *re.split(r'[|/]', text)])
    return words


def known(name: str, words: set) -> bool:
    name = name.lower()
    if name in words:
        return True
    if name.startswith('fact_') and name.endswith('_'):  # what a module's keys start with
        return any(word.startswith(name) for word in words)
    return name.startswith(MARAS) and MARAS in words and name.removeprefix(MARAS) in words


def literal_facts() -> set:
    """Every fact key written as text anywhere in the Hub's program."""
    found = set()
    for path in (SERVER / 'living_world').rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r'fact_[a-z_]+', node.value):
                found.add(node.value)
    return found


WORDS = game_words()
check('the sources of the game side were found', len(WORDS) > 1000, len(WORDS))
check('a name nobody wrote is noticed', not known('conversations.json', WORDS) and not known('fact_surviv_', WORDS)
      and not known('fact_maras_weding', WORDS))

shared = [value for key, value in vars(game_names).items() if key.isupper()]
check('game_names holds each name once', len(shared) == len(set(shared)), [v for v in shared if shared.count(v) > 1])
groups = {
    'the names in game_names': shared,
    'the switches of the other modules': [switch for _, rows in module_switches.SWITCHES.values() for switch, *_ in rows],
    "the Annoyances page's groups and keys": [group[0] for group in annoyances.GROUPS] + list(annoyances.HUB_KEYS),
    "the Characters page's flags": characters.FLAG_KEYS,
    "the npc file's values about the player": lw_state.STANDING,
    'the fact keys written in the program': literal_facts() - {'fact_'},
    'the files Knowledge shares with the game': [hookup.TALK_FILE, hookup.WORLD_FILE, world_knowledge.CHECKS_FILE, world_knowledge.CHECKED_FILE],
    'the files Quests shares with the game': [quests.TALK_FILE, quests.LINES_FILE, quests.ROLES_FILE],
}
for what, names in groups.items():
    missing = sorted(name for name in names if not known(name, WORDS))
    check(f'{what} are spelled as in the scripts', len(names) > 0 and not missing, missing)

actions = {path.stem for module in MODULES for path in (REPO / module).glob('SKSE/Plugins/MantellaSoftware/data/actions/*.json')}
wanted = {action_filter.ORDER_ACTION, action_filter.JOIN_ACTION, console.IDENTIFIER}
check('the actions named in the program exist as action files', wanted <= actions, wanted - actions)

print('RESULT:' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
