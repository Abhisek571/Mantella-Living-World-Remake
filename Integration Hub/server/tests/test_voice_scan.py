"""Offline tests for the voice scan (voice_scan.py, voice_archive.py) on small plugins and archives built here.
Run with a Python 3.11: test_voice_scan.py <repo server dir>"""
import os, struct, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from living_world import voice_archive as A, voice_scan as S

FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)[:500]) if not cond else ''))
    if not cond:
        FAILS.append(name)


def field(tag, value): return tag + struct.pack('<H', len(value)) + value
def text(tag, value): return field(tag, value.encode() + b'\0')
def record(kind, form, body, flags=0): return kind + struct.pack('<IIIII', len(body), flags, form, 0, 0) + body
def group(kind, rows): return b'GRUP' + struct.pack('<I4siII', 24 + sum(map(len, rows)), kind, 0, 0, 0) + b''.join(rows)
def vtyp(form, name): return record(b'VTYP', form, text(b'EDID', name))
def npc(form, name, voice, race=0x013746):
    return record(b'NPC_', form, text(b'EDID', 'ed' + name) + text(b'FULL', name) + field(b'VTCK', struct.pack('<I', voice))
                  + field(b'RNAM', struct.pack('<I', race)))
def race(form, child): return record(b'RACE', form, text(b'EDID', 'R') + field(b'DATA', bytes(32) + struct.pack('<I', 4 if child else 1)))


def plugin(folder, name, voices=(), npcs=(), races=(), masters=('Skyrim.esm',)):
    head = b''.join(text(b'MAST', m) + field(b'DATA', bytes(8)) for m in masters)
    groups = [group(k, rows) for k, rows in ((b'RACE', races), (b'VTYP', voices), (b'NPC_', npcs)) if rows]
    path = os.path.join(folder, name)
    os.makedirs(folder, exist_ok=True)
    Path(path).write_bytes(record(b'TES4', 0, head) + b''.join(groups))
    return (name, path, folder, name[:-4])


def loose(folder, plug, voice, count, start=0):
    base = Path(folder, 'Sound', 'Voice', plug, voice)
    base.mkdir(parents=True, exist_ok=True)
    for i in range(start, start + count):
        (base / f'Q_{i:08X}_1.fuz').write_bytes(b'FUZE')


def bsa(path, files, flags=3, folder_name=None):
    """files: {folder: {name: bytes}}; version 105."""
    folders = [(folder_name or f.encode(), list(v.items())) for f, v in files.items()]
    names = b''.join(n.encode() + b'\0' for _, v in folders for n, _ in v)
    count = sum(len(v) for _, v in folders)
    blocks = sum(1 + len(f) + 1 + 16 * len(v) for f, v in folders)
    at = 36 + 24 * len(folders) + blocks + len(names)
    records, lists, data = b'', b'', b''
    for f, v in folders:
        records += struct.pack('<QIIQ', 0, len(v), 0, 0)
        lists += bytes([len(f) + 1]) + f + b'\0'
        for _, content in v:
            lists += struct.pack('<QII', 0, len(content), at + len(data))
            data += content
    Path(path).write_bytes(struct.pack('<4s8I', b'BSA\0', 105, 36, flags, len(folders), count, 0, len(names), 0)
                           + records + lists + names + data)


def names(voices): return {v.name: v for v in voices}


with tempfile.TemporaryDirectory() as tmp:
    own = 0x01000800
    d = lambda n: os.path.join(tmp, n)

    ashe = plugin(d('Ashe'), 'Ashe.esp', [vtyp(own, 'AsheVoice')], [npc(own + 1, 'Ashe', own), npc(own + 2, 'Ashe', own)])
    loose(d('Ashe'), 'Ashe.esp', 'AsheVoice', 25)
    voices, unread = S.scan([ashe], [d('Ashe')])
    check('a follower with 25 lines is custom', [(v.name, v.kind, v.npcs, len(v.lines)) for v in voices]
          == [('AsheVoice', 'custom', ('Ashe',), 25)], voices)
    check('nothing unreadable', unread == [], unread)

    pack = plugin(d('AshePack'), 'AshePack.esp', [vtyp(own, 'ashevoice')])
    loose(d('AshePack'), 'AshePack.esp', 'AsheVoice', 5)
    voices, _ = S.scan([ashe, pack], [d('AshePack'), d('Ashe')])
    check('the same voice name in a second mod is one voice with all lines', len(voices) == 1 and len(voices[0].lines) == 30, voices)
    check('it is named after the mod with the person', voices[0].mod == 'Ashe', voices[0].mod)

    loose(d('Revoice'), 'Ashe.esp', 'AsheVoice', 3)
    voices, _ = S.scan([ashe], [d('Revoice'), d('Ashe')])
    from_pack = [l for l in voices[0].lines if 'Revoice' in l.path]
    check('a voice pack without a plugin wins over the original files', len(voices[0].lines) == 25 and len(from_pack) == 3, len(from_pack))

    four = plugin(d('Four'), 'Four.esp', [vtyp(own, 'GuardPack')], [npc(own + i, f'Guard {i}', own) for i in range(1, 5)])
    loose(d('Four'), 'Four.esp', 'GuardPack', 20)
    S_lines = {'..': {('odd.esp', f'q_{i:08x}_1.fuz'): S.Line('odd.esp', f'q_{i:08x}_1.fuz', '') for i in range(30)}}
    check('a voice type named like a folder path is left out', S._voices({1: ('..', 'Odd'), 2: ('Good Voice-1', 'Odd')}, {3: ('Odd', 1, None), 4: ('Good', 2, None)}, {}, {**S_lines, 'good voice-1': S_lines['..']})[0].name == 'Good Voice-1')
    few = plugin(d('Few'), 'Few.esp', [vtyp(own, 'FewVoice')], [npc(own + 1, 'Few', own)])
    loose(d('Few'), 'Few.esp', 'FewVoice', 19)
    vanilla = plugin(d('Van'), 'Van.esp', [], [npc(own + 1, 'Nord', 0x013AE5)])
    loose(d('Van'), 'Van.esp', 'FemaleNord', 40)
    kid = plugin(d('Kid'), 'Kid.esp', [vtyp(own, 'KidVoice')], [npc(own + 1, 'Pip', own, race=0x02C65B)])
    loose(d('Kid'), 'Kid.esp', 'KidVoice', 40)
    modkid = plugin(d('ModKid'), 'ModKid.esp', [vtyp(own, 'YoungVoice')], [npc(own + 1, 'Tam', own, race=own + 9)], [race(own + 9, True)])
    loose(d('ModKid'), 'ModKid.esp', 'YoungVoice', 40)
    nobody = plugin(d('Nobody'), 'Nobody.esp', [vtyp(own, 'NobodyVoice')])
    loose(d('Nobody'), 'Nobody.esp', 'NobodyVoice', 40)
    folders = [d(n) for n in ('Four', 'Few', 'Van', 'Kid', 'ModKid', 'Nobody')]
    got = names(S.scan([four, few, vanilla, kid, modkid, nobody], folders)[0])
    check('four people make it shared', 'GuardPack' in got and got['GuardPack'].kind == 'shared', got)
    check('19 lines, vanilla, children and unused voices are not listed', set(got) == {'GuardPack'}, set(got))

    # a patch that gives the person of another plugin its own voice
    patch = plugin(d('Patch'), 'Patch.esp', [vtyp(0x02000801, 'PatchVoice')], [npc(0x01000801, 'Ashe', 0x02000801)], masters=('Skyrim.esm', 'Ashe.esp'))
    loose(d('Patch'), 'Patch.esp', 'PatchVoice', 20)
    got = names(S.scan([ashe, patch], [d('Patch'), d('Ashe')])[0])
    check('a patch that changes who speaks is followed', 'PatchVoice' in got and got['PatchVoice'].npcs == ('Ashe',), got)

    # archives
    arch = plugin(d('Arch'), 'Arch.esp', [vtyp(own, 'ArchVoice')], [npc(own + 1, 'Archie', own)])
    sound = b'FUZE' + struct.pack('<II', 1, 3) + b'LIP' + b'RIFFsound'
    bsa(d('Arch/Arch.bsa'), {'sound\\voice\\arch.esp\\archvoice': {f'q_{i:08x}_1.fuz': sound for i in range(22)}})
    broken = plugin(d('Broken'), 'Broken.esp')
    Path(d('Broken/Broken.bsa')).write_bytes(Path(d('Arch/Arch.bsa')).read_bytes()[:300])
    junk = ('Junk.esp', d('Junk.esp'), tmp, 'Junk')
    Path(d('Junk.esp')).write_bytes(b'nothing here')
    gone = ('Gone.esp', None, None, 'Gone')
    steps = []
    voices, unread = S.scan([junk, broken, gone, arch], [], lambda *a: steps.append(a))
    check('lines inside an archive are found', len(voices) == 1 and len(voices[0].lines) == 22, voices)
    check('broken files are named and the rest is still found', len(unread) == 2 and unread[0].startswith('Junk.esp') and unread[1].startswith('Broken.bsa'), unread)
    check('progress is told', steps[-1] == (3, 4, 'Arch.esp'), steps)
    check('a line is read out of the archive', S.read_line(voices[0].lines[0]) == sound)
    check('the sound is taken out of the fuz', A.fuz_audio(sound) == b'RIFFsound')
    loose(d('Arch'), 'Arch.esp', 'ArchVoice', 1)
    voices, _ = S.scan([arch], [d('Arch')])
    check('a loose file wins over the archive', len(voices[0].lines) == 22 and sum(l.entry is None for l in voices[0].lines) == 1)

    bsa(d('Named.bsa'), {'sound': {'a.fuz': bytes([5]) + b'a.fuz' + sound}}, flags=0x103)
    check('a path stored before the data is skipped', A.read_entry(d('Named.bsa'), A.list_bsa(d('Named.bsa'))[0]) == sound)
    bsa(d('Packed.bsa'), {'sound': {'a.fuz': sound}}, flags=7)
    try:
        A.read_entry(d('Packed.bsa'), A.list_bsa(d('Packed.bsa'))[0]); check('a compressed entry is refused', False)
    except A.Compressed:
        check('a compressed entry is refused', True)
    bsa(d('Odd.bsa'), {'x': {'a.fuz': sound}}, folder_name=b'sound\\\x81\x8d')
    check('a folder name outside cp1252 is read', len(A.list_bsa(d('Odd.bsa'))) == 1)
    for bad in (b'FUZE', b'RIFFxxxxxxxxxxxx', sound[:15]):
        try:
            A.fuz_audio(bad); check(f'bad fuz {bad[:4]} refused', False)
        except ValueError:
            check(f'bad fuz {bad[:4]} refused', True)

print(f'\n{len(FAILS)} failure(s)')
sys.exit(1 if FAILS else 0)
