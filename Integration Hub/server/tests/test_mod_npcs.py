"""Offline tests for the list of NPCs from the player's mods ("Set up an NPC"): the plugin reader on small plugins built
here, who is left out (children, creatures, presets, dummies, non-unique, edits of another plugin's NPC), two NPCs with
the same name kept apart, a mod NPC sharing a vanilla name, ids that Mantella's id-only match can never pick, override
files saved per NPC, the scan thread, and that only plugin files are opened (never a sound file).
Run with a Python 3.11: test_mod_npcs.py <repo server dir>"""
import builtins, os, struct, sys, tempfile, zlib
from pathlib import Path

SERVER = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(SERVER))
from living_world import mod_npcs as M, ui_overrides

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


def field(tag, data):
    return tag + struct.pack('<H', len(data)) + data


def record(tag, form_id, body, flags=0):
    if flags & 0x40000:
        body = struct.pack('<I', len(body)) + zlib.compress(body)
    return tag + struct.pack('<III', len(body), flags, form_id) + b'\0' * 8 + body


def group(label, content):
    return b'GRUP' + struct.pack('<I', 24 + len(content)) + label + struct.pack('<i', 0) + b'\0' * 8 + content


def z(text):
    return text.encode('utf-8') + b'\0'


def plugin(masters=(), flags=0, groups=b''):
    head = field(b'HEDR', struct.pack('<fII', 1.7, 0, 0)) + b''.join(field(b'MAST', z(m)) + field(b'DATA', b'\0' * 8) for m in masters)
    return record(b'TES4', 0, head, flags) + groups


def race(form_id, edid, person=True, child=False):
    data = b'\0' * 32 + struct.pack('<I', 0x4 if child else 0) + b'\0' * 100
    keywords = field(b'KSIZ', struct.pack('<I', 1)) + field(b'KWDA', struct.pack('<I', 0x013794 if person else 0x013795))
    return record(b'RACE', form_id, field(b'EDID', z(edid)) + keywords + field(b'DATA', data))


def npc(form_id, edid, name, race_id, unique=True, preset=False, flags=0):
    acbs = struct.pack('<I', (0x20 if unique else 0) | (0x4 if preset else 0)) + b'\0' * 20
    body = field(b'EDID', z(edid)) + (field(b'FULL', z(name)) if name else b'') + field(b'ACBS', acbs) + field(b'RNAM', struct.pack('<I', race_id))
    return record(b'NPC_', form_id, body, flags)


NORD, CHILD, WOLF = 0x013746, 0x013747, 0x013748


def skyrim():
    races = race(NORD, 'NordRace') + race(CHILD, 'NordChildRace', child=True) + race(WOLF, 'WolfRace', person=False)
    return plugin(groups=group(b'RACE', races) + group(b'NPC_', npc(0x0A2C8E, 'HousecarlWhiterun', 'Lydia', NORD)))


def lucia_mod():
    """A full plugin: Lucia (compressed), a child, a wolf, a preset, a dummy, a guard many share, an edit of Lydia,
    and a Lydia of its own."""
    npcs = (npc(0x01012345, 'LuciaFollower', 'Lucia', NORD, flags=0x40000) + npc(0x01012346, 'Kid', 'Little Sven', CHILD)
            + npc(0x01012347, 'Wolfie', 'Wolfie', WOLF) + npc(0x01012348, 'Preset', 'Nord Face', NORD, preset=True)
            + npc(0x01012349, 'TestDummy', 'Dummy', NORD) + npc(0x0101234A, 'GenericGuard', 'Guard', NORD, unique=False)
            + npc(0x000A2C8E, 'HousecarlWhiterun', 'Lydia', NORD) + npc(0x0101234B, 'OtherLydia', 'Lydia', NORD))
    return plugin(['Skyrim.esm'], groups=group(b'WEAP', record(b'WEAP', 0x01000900, b'')) + group(b'NPC_', npcs))


def light_lucia():
    return plugin(['Skyrim.esm'], flags=0x200, groups=group(b'NPC_', npc(0x01000801, 'LuciaTwin', 'Lucia', NORD)))


def localized():
    return plugin(['Skyrim.esm'], flags=0x80, groups=group(b'NPC_', npc(0x01000801, 'Someone', '', NORD)))


def write(tmp, name, data):
    path = os.path.join(tmp, name)
    with open(path, 'wb') as f:
        f.write(data)
    return path


def read_all(tmp):
    files = [('Skyrim.esm', skyrim(), 'Skyrim'), ('Lucia.esp', lucia_mod(), 'Lucia Follower'), ('LuciaTwin.esp', light_lucia(), 'Lucia Twin'),
             ('Strings.esp', localized(), 'Strings Mod')]
    return [(name, mod, M.read_plugin(write(tmp, name, data))) for name, data, mod in files]


def part_reader(tmp):
    read = read_all(tmp)
    found = M.collect(read, known={('lydia', M.id_tail('000A2C8E'))})
    names = sorted((i['name'], i['plugin']) for i in found['items'])
    check('only named, unique people added by the plugin are listed',
          names == [('Lucia', 'Lucia.esp'), ('Lucia', 'LuciaTwin.esp'), ('Lydia', 'Lucia.esp')], names)
    lucias = [i for i in found['items'] if i['name'] == 'Lucia']
    check('two NPCs named Lucia stay two lines with their own keys and ids',
          len({i['key'] for i in lucias}) == 2 and len({i['base_id'] for i in lucias}) == 2, lucias)
    full = next(i for i in lucias if i['plugin'] == 'Lucia.esp')
    light = next(i for i in lucias if i['plugin'] == 'LuciaTwin.esp')
    check('a compressed NPC is read, with its race as Mantella names it', full['race'] == 'Nord' and full['race_label'] == 'Nord', full)
    check('full plugin id: its load order slot and its 6 digits', full['base_id'] == '05012345', full['base_id'])
    check('light plugin id: FE000 and its 3 digits', light['base_id'] == 'FE000801', light['base_id'])
    check('a mod NPC sharing a vanilla name is listed', any(i['name'] == 'Lydia' and i['edid'] == 'OtherLydia' for i in found['items']))
    check('a localized plugin is named, not guessed', found['unnamed_plugins'] == ['Strings.esp'], found['unnamed_plugins'])
    left = M.collect(read, known={('lucia', M.id_tail('05012345'))})['items']
    check('an NPC in Mantella\'s own list (same name and id) is left out, her twin is not',
          [(i['name'], i['plugin']) for i in left if i['name'] == 'Lucia'] == [('Lucia', 'LuciaTwin.esp')], left)
    check('race words: DarkElfRace -> Dark Elf', M.race_label(M.race_word('DarkElfRace')) == 'Dark Elf')


def mantella_id_only(df_id: str, runtime_id: str) -> bool:
    """Mantella Remake's last-resort match by id alone (gameable._get_matching_df_rows_matcher, 'ID')."""
    return df_id.lstrip('0').lower() == runtime_id[-6:].lstrip('0').lower()


def mantella_partial(df_id: str, runtime_id: str, length: int) -> bool:
    cut = lambda s: (s[-length:] if len(s) >= length else s).lstrip('0').lower()
    return cut(df_id) == runtime_id[-length:].lstrip('0').lower()


def part_ids():
    for saved, mine, others in (('FE000801', '801', ['801', '000801', '012801']), ('05012345', '012345', ['012345', '12345'])):
        check(f'{saved}: Mantella\'s id-only match never picks it', not any(mantella_id_only(saved, o) for o in others))
        check(f'{saved}: Mantella\'s name and partial id match finds it at its first try', mantella_partial(saved, mine, 5))
    check('ids the list makes are accepted', M.is_listed_id('FE000801') and M.is_listed_id('05012345'))
    check('other ids are refused', not any(M.is_listed_id(x) for x in ('801', '00012345', 'xyz', '')))


def part_same_name_overrides(tmp):
    folder = os.path.join(tmp, 'overrides')
    a = {'name': 'Lucia', 'race': 'Nord', 'base_id': '05012345'}
    b = {'name': 'Lucia', 'race': 'Nord', 'base_id': 'FE000801'}
    check('two Lucias of one race with different ids are two NPCs', not ui_overrides._same(a, b))
    check('a row without an id still matches by name and race', ui_overrides._same(a, {'name': 'lucia', 'race': 'Nord'}))
    csv = os.path.join(tmp, 'none.csv')
    ui_overrides.save_override(folder, dict(a, bio='', voice_model=''), {'bio': 'The one from Lucia Follower.'}, csv, exact_id=True)
    ui_overrides.save_override(folder, dict(b, bio='', voice_model=''), {'bio': 'The light twin.'}, csv, exact_id=True)
    rows = ui_overrides._override_rows(folder)
    check('each Lucia gets her own file with her id', sorted(r.get('base_id') for r in rows) == ['05012345', 'FE000801'], rows)
    items = [dict(a, key='Lucia.esp|012345'), dict(b, key='LuciaTwin.esp|000801'), {'name': 'Lydia', 'race': 'Nord', 'base_id': '0501234B', 'key': 'x'}]
    marked = M.mark_overrides(items, rows + [{'name': 'Lydia', 'bio': 'Vanilla Lydia, saved by name.'}], {'lydia'}, lambda name: 'page-' + name)
    check('each Lucia shows her own override and no shared page', [m['override'] for m in marked[:2]] == [True, True]
          and [m.get('bio') for m in marked[:2]] == ['The one from Lucia Follower.', 'The light twin.']
          and all(m['person_id'] is None for m in marked[:2]), marked[:2])
    check('a mod Lydia does not take vanilla Lydia\'s override', marked[2]['override'] is False and marked[2]['shared_name'], marked[2])
    alone = M.mark_overrides([{'name': 'Serine', 'base_id': '05000900'}], [{'name': 'Serine', 'bio': 'Typed by name.'}], set(), lambda name: 'page-1')
    check('an NPC nobody shares a name with opens their page', alone[0]['override'] and alone[0]['person_id'] == 'page-1', alone)


def part_scan_and_files(tmp):
    data = os.path.join(tmp, 'Data')
    os.makedirs(data)
    write(data, 'Skyrim.esm', skyrim())
    write(data, 'Lucia.esp', lucia_mod())
    write(data, 'voice.wav', b'RIFF')
    where = {'folders': lambda: [data], 'game_data': data,
             'sources': lambda: [('Lucia.esp', os.path.join(data, 'Lucia.esp'), None, 'Lucia Follower'), ('Gone.esp', None, None, 'Gone')]}
    opened, real_open = [], builtins.open
    builtins.open = lambda path, *a, **k: (opened.append(str(path)), real_open(path, *a, **k))[1]
    try:
        scan = M.Scan()
        scan._run(where, set())  # the thread's work, run here so the test waits for nothing
    finally:
        builtins.open = real_open
    state = scan.status()
    check('the scan finishes with the NPCs', state['searched'] and not state['error'] and len(state['result']['items']) == 2, state)
    busy = M.Scan()
    busy._state['running'] = True
    check('a second scan does not start while one runs', busy.start(where, set()) is False)
    check('only plugin files are opened, never a sound file', opened and all(p.lower().endswith(('.esp', '.esm', '.esl')) for p in opened), opened)
    with open(os.path.join(tmp, 'broken.esp'), 'wb') as f:
        f.write(b'NOPE' + b'\0' * 30)
    try:
        M.read_plugin(os.path.join(tmp, 'broken.esp'))
        check('not a plugin: refused', False)
    except ValueError:
        check('not a plugin: refused', True)
    with open(os.path.join(tmp, 'cut.esp'), 'wb') as f:
        f.write(lucia_mod()[:-30])
    try:
        M.read_plugin(os.path.join(tmp, 'cut.esp'))
        check('a cut-off plugin does not crash the reader', True)
    except struct.error as e:
        check('a cut-off plugin does not crash the reader', False, e)


with tempfile.TemporaryDirectory() as tmp:
    part_reader(tmp)
    part_ids()
    part_same_name_overrides(tmp)
    part_scan_and_files(tmp)
print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
