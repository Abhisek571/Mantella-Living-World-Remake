"""Offline test of the helper scripts in Shared/Scripts: every module ships an exact copy of each one it uses, calls no other
module's copy, and has no copy of a helper in its own scripts again.

usage: py -3.11 tools/test_shared_scripts.py
"""
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shared_scripts as S

FUNCTION = re.compile(r'(?ims)^[ \t]*(?:[\w\[\]]+[ \t]+)?Function[ \t]+(\w+)\((.*?)\)([^\n]*)\n(.*?)^[ \t]*EndFunction')
NAME = re.compile(r'[A-Za-z_]\w*')
KEYWORDS = {'if', 'elseif', 'else', 'endif', 'while', 'endwhile', 'return', 'as', 'new', 'none', 'true', 'false', 'self',
            'int', 'float', 'bool', 'string', 'actor', 'form', 'race', 'faction', 'objectreference', 'cell', 'globalvariable'}
# Text only a shared helper needs, whatever the function around it looks like: (what it is, pattern, scripts that may have it)
FINGERPRINTS = [
    ('a check for the child race', r'GetRaceEditorID[^\n]*"Child"', ()),
    ('a number turned into hex', r'GetNthChar\([^\n]*RightShift|LogicalAnd\(\w+, (?:15|0xF)\)', ()),
    ('a look for a loaded plugin', r'GetLightModByName\([^\n]*65535', ()),
    ('an event line for Mantella', r'ModEvent\.Create\("MantellaAddEvent"\)', ()),
    ('an answer to a Mantella action', r'ModEvent\.Create\("Mantella_ActionResponseCompleted"\)', ()),
    ("a look at whose the NPC's file is", r'GetStringValue\([^\n]*"base_full"', ()),
    ("the Hub's main script fetched by its form", r'GetFormFromFile\(0x000820, (?!"Mantella Living World - OStim)', ()),
    ('a speed testing row', r'timing_game\.csv', ('MLW_Timing',)),  # the Hub's own, with a detail in the row
]
FAILS = []


def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  -> {detail}'))
    if not ok:
        FAILS.append(name)


def code_of(source):
    """A script without its comments and documentation text."""
    source = re.sub(r'(?s)^(Scriptname[^\n]*\n)\{.*?\}', r'\1', source.replace('\r', ''))
    return re.sub(r'(?m)^((?:"(?:\\.|[^"\\\n])*"|[^";\n])*);.*$', r'\1', source)


def shape(body):
    """A function body with its own names numbered, so a copy with other variable names is still seen as one."""
    numbers = {}

    def numbered(match):
        word = match[0].lower()
        return word if word in KEYWORDS else numbers.setdefault(word, f'name{len(numbers)}')
    parts = re.split(r'("(?:\\.|[^"\\\n])*")', body)
    parts[::2] = [re.sub(r'\s+', ' ', NAME.sub(numbered, part)) for part in parts[::2]]
    return ''.join(parts).strip()


def shared_shapes():
    """{shape: "<script>.<function>"} of every shared helper with more than one line of work."""
    found = {}
    for path in sorted(S.SOURCES.glob('*.psc')):
        for name, _, _, body in FUNCTION.findall(code_of(path.read_text(encoding='utf-8').replace(S.PLACEHOLDER, 'MODULE'))):
            if len(body.strip().splitlines()) > 1:
                found[shape(body)] = f'{path.stem}.{name}'
    return found


def copies_in(script, source, shapes):
    """What a module's own script holds that Shared/Scripts already has."""
    code = code_of(source)
    found = [f'{script}.{name} is {shapes[shape(body)]}' for name, _, _, body in FUNCTION.findall(code) if shape(body) in shapes]
    return found + [f'{script} has {what}' for what, pattern, allowed in FINGERPRINTS if script not in allowed and re.search(pattern, code)]


def scripts(module):
    return {path.stem: path.read_text(encoding='utf-8') for path in sorted((S.ROOT / module).glob('Source/Scripts*/*.psc'))}


def test_detector(shapes):
    """The check itself: it must find a copy, also a renamed one."""
    child = S.copies('World')['MLWW_Common']
    check('a copied helper is found', any('Common.IsMinor' in row for row in copies_in('X', child, shapes)))
    renamed = child.replace('IsMinor', 'IsKid').replace('akActor', 'akWho').replace('actorRace', 'theirs')
    check('...also under other names', any('X.IsKid is Common.IsMinor' in row for row in copies_in('X', renamed, shapes)))
    one_line = 'bool Function Kid(Actor a)\n\tReturn a.IsChild() || StringUtil.Find(MiscUtil.GetRaceEditorID(a.GetRace()), "Child") >= 0\nEndFunction\n'
    check('...and one written another way', copies_in('X', one_line, shapes) == ['X has a check for the child race'])
    wrapper = 'bool Function IsMinor(Actor akActor)\n\tReturn MLWF_Common.IsMinor(akActor)\nEndFunction\n'
    check('a function that only asks the helper is no copy', copies_in('X', wrapper, shapes) == [])


def test_modules(shapes):
    prefixes = {prefix for prefix, _ in S.MODULES.values()}
    helpers = '|'.join(path.stem for path in S.SOURCES.glob('*.psc'))
    call = re.compile(rf'\b({"|".join(prefixes)})_({helpers})\.')
    found_modules = {path.parts[-3] for path in S.ROOT.glob('*/Source/Scripts') if path.is_dir()}
    check('every module is in the list', found_modules == set(S.MODULES), found_modules ^ set(S.MODULES))
    for module, (prefix, used) in S.MODULES.items():
        own, shipped = scripts(module), S.copies(module)
        check(f'{module}: no copy of a shared helper in its own scripts', not (rows := [row for name, text in own.items() for row in copies_in(name, text, shapes)]), rows)
        check(f'{module}: no script of its own under a shared name', not own.keys() & shipped.keys(), own.keys() & shipped.keys())
        called = {f'{a}_{b}' for text in [*own.values(), *shipped.values()] for a, b in call.findall(code_of(text))}
        check(f'{module}: calls only the copies it ships, and ships only those it calls', called == shipped.keys(), called ^ shipped.keys())
        check(f'{module}: each copy has its own name', all(text.startswith(f'Scriptname {name} Hidden\n') for name, text in shipped.items()))


def test_children():
    """Some mods clear the child flag, so every decision asks IsMinor, which also reads the race. MLW_Channel sends the bare flag
    as "child", next to "minor"."""
    reported = 'JsonUtil.SetIntValue(path, "child", akNpc.IsChild() as int)'
    bare = [name for module in S.MODULES for name, text in scripts(module).items() if 'IsChild()' in code_of(text.replace(reported, ''))]
    check('no script asks only for the child flag', not bare, bare)


def test_build():
    """What the build compiles and ships is the one source, with only the module's name filled in."""
    with tempfile.TemporaryDirectory() as folder:
        written = Path(folder, 'copies')
        S.write_copies(written)
        expected = {f'{module}/{prefix}_{helper}.psc': (S.SOURCES / f'{helper}.psc').read_text(encoding='utf-8').replace('{MODULE}', prefix)
                    for module, (prefix, used) in S.MODULES.items() for helper in used}
        built = {path.relative_to(written).as_posix(): path.read_text(encoding='utf-8') for path in written.glob('*/*')}
        check('the built copies are the one source', built == expected, sorted(built.keys() ^ expected.keys()))
        old = written / 'World' / 'MLWW_Old.psc'
        old.write_text('Scriptname MLWW_Old')
        S.write_copies(written)
        check('...written afresh each time', not old.exists())
    common = code_of((S.SOURCES / 'Common.psc').read_text(encoding='utf-8'))
    foreign = re.findall(r'\b(?:MLW|MAE|MRB|MLW\w|Mantella\w*|OActor|OThread|PO3_\w+)_?\w*(?=\.| \w+ = | Function)', common)
    check('the script with the child check names no script of another mod', not foreign, foreign)


def main():
    shapes = shared_shapes()
    test_detector(shapes)
    test_modules(shapes)
    test_children()
    test_build()
    print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED'))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
