"""Finds the NPCs of installed mods who have their own recorded voice: voice types a mod adds, the NPCs that use them and
their voice files (loose or in the plugin's archive). Reads only; nothing is copied here.

A voice type one to MAX_OWN_NPCS people share is 'custom' (a follower), one more people share is 'shared' (guard packs,
open voice packs). Never listed: vanilla voice types, types with fewer than MIN_LINES lines, types nobody uses, and types
used by a child (the race's own Child flag, or "child" in a name)."""
import os
import re
import struct
import zlib
from typing import NamedTuple

from . import mod_facts_gen, voice_archive

MIN_LINES = 20
MAX_OWN_NPCS = 3
RACE_FLAGS_AT = 32      # in RACE's DATA: after 16 bytes of skills, two heights and two weights
RACE_CHILD = 0x4
COMPRESSED_RECORD = 0x40000
LOCAL_ID = 0xFFFFFF
SKYRIM = 'skyrim.esm'
VANILLA_CHILD_RACES = {(SKYRIM, form) for form in (0x02C659, 0x02C65A, 0x02C65B, 0x02C65C, 0x108272)}
VOICE_PREFIX = 'sound\\voice\\'
WANTED = (b'RACE', b'VTYP', b'NPC_')


class Line(NamedTuple):
    """One recorded line of a voice, loose or in an archive."""

    plugin: str                                   # the folder under Sound\Voice, lowercase
    file: str                                     # lowercase file name
    path: str                                     # the loose file, or the archive
    entry: voice_archive.Entry | None = None      # in an archive: which file of it


class Voice(NamedTuple):
    """A voice type a mod brings, who speaks with it and their recorded lines."""

    name: str                                     # the voice type's editor id
    mod: str
    npcs: tuple[str, ...]
    lines: tuple[Line, ...]
    kind: str                                     # 'custom' | 'shared'


def read_line(line: Line) -> bytes:
    """The bytes of a voice file."""
    if line.entry is not None:
        return voice_archive.read_entry(line.path, line.entry)
    with open(line.path, 'rb') as f:
        return f.read()


def read_people(path: str, plugin: str) -> dict:
    """{'races': {ref: is child}, 'voices': {ref: editor id}, 'npcs': {ref: (name, voice ref, race ref)}} of one plugin,
    voices only the ones it adds itself. A ref is (plugin that owns the record, lowercase, local id)."""
    with open(path, 'rb') as f:
        data = f.read()
    if data[:4] != b'TES4':
        raise ValueError('not a plugin')
    head_size, flags = struct.unpack_from('<II', data, 4)
    owners = [mod_facts_gen._z(v).lower() for t, v in mod_facts_gen._fields(data[24:24 + head_size]) if t == b'MAST']
    masters, localized = len(owners), bool(flags & 0x80)
    owners.append(plugin.lower())

    def ref(form: int) -> tuple[str, int]:
        return owners[min(form >> 24, masters)], form & LOCAL_ID

    out = {'races': {}, 'voices': {}, 'npcs': {}}
    at = 24 + head_size
    while at + 24 <= len(data):
        size = struct.unpack_from('<I', data, at + 4)[0]
        if data[at:at + 4] != b'GRUP' or size < 24 or at + size > len(data):
            raise ValueError('the plugin is damaged')
        if data[at + 8:at + 12] in WANTED:
            _read_group(data, at + 24, at + size, ref, masters, localized, out)
        at += size
    return out


def _read_group(data: bytes, at: int, end: int, ref, masters: int, localized: bool, out: dict) -> None:
    while at + 24 <= end:
        kind = data[at:at + 4]
        size, flags, form = struct.unpack_from('<III', data, at + 4)
        body = data[at + 24:at + 24 + size]
        at += 24 + size
        if flags & COMPRESSED_RECORD:
            try:
                body = zlib.decompress(body[4:])
            except zlib.error:
                continue  # one unreadable record: the rest of the plugin is still good
        fields = {}
        for tag, value in mod_facts_gen._fields(body):
            fields.setdefault(tag, value)
        editor_id = mod_facts_gen._z(fields.get(b'EDID', b''))
        if kind == b'RACE':
            stats = fields.get(b'DATA', b'')
            child = len(stats) >= RACE_FLAGS_AT + 4 and struct.unpack_from('<I', stats, RACE_FLAGS_AT)[0] & RACE_CHILD
            out['races'][ref(form)] = bool(child)
        elif kind == b'VTYP' and form >> 24 >= masters:
            out['voices'][ref(form)] = editor_id
        elif kind == b'NPC_' and len(fields.get(b'VTCK', b'')) == 4:
            name = '' if localized else mod_facts_gen._z(fields.get(b'FULL', b''))
            race = fields.get(b'RNAM', b'')
            out['npcs'][ref(form)] = (name.strip() or editor_id, ref(struct.unpack('<I', fields[b'VTCK'])[0]),
                                      ref(struct.unpack('<I', race)[0]) if len(race) == 4 else None)


def _archive_lines(path: str) -> list[tuple[str, Line]]:
    """(voice type folder, line) for each voice file of an archive."""
    out = []
    for entry in voice_archive.list_bsa(path):
        parts = entry.name.lower().split('\\')
        if entry.name.lower().startswith(VOICE_PREFIX) and len(parts) == 5 and parts[4].endswith('.fuz'):
            out.append((parts[3], Line(parts[2], parts[4], path, entry)))
    return out


def _loose_lines(folder: str) -> list[tuple[str, Line]]:
    out = []
    base = os.path.join(folder, 'Sound', 'Voice')
    for root, _, files in os.walk(base):
        parts = os.path.relpath(root, base).lower().split(os.sep)
        if len(parts) == 2:
            out += [(parts[1], Line(parts[0], name.lower(), os.path.join(root, name)))
                    for name in files if name.lower().endswith('.fuz')]
    return out


def _own_archives(path: str) -> list[str]:
    """The archives the game loads with this plugin: its own name, or its own name and " - something"."""
    folder, stem = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0].lower()
    return [os.path.join(folder, name) for name in sorted(os.listdir(folder)) if name.lower().endswith('.bsa')
            and (name.lower()[:-4] == stem or name.lower().startswith(stem + ' - '))]


def scan(sources, folders=(), step=None) -> tuple[list[Voice], list[str]]:
    """(voices, files that could not be read). sources: mod_facts_gen.sources_mo2 / sources_data, in load order. folders:
    every enabled mod folder, highest priority first (voice packs without a plugin are found there); loose files win over
    archives, as in the game. step(done, total, plugin) is told the progress."""
    unread, voices, npcs, races, lines = [], {}, {}, {}, {}
    total = len(sources)
    for done, (plugin, path, _, label) in enumerate(sources):
        if step:
            step(done, total, plugin)
        if not path:
            continue
        try:
            found = read_people(path, plugin)
        except (OSError, ValueError, struct.error) as e:
            unread.append(f"{plugin}: {e}")
            continue
        races.update(found['races'])
        npcs.update(found['npcs'])
        voices.update({ref: (editor_id, label) for ref, editor_id in found['voices'].items()})
        for archive in _own_archives(path):
            try:
                for voice, line in _archive_lines(archive):
                    lines.setdefault(voice, {})[line.plugin, line.file] = line  # a later plugin's archive wins
            except (OSError, ValueError, struct.error) as e:
                unread.append(f"{os.path.basename(archive)}: {e}")
    for folder in reversed(list(folders)):
        for voice, line in _loose_lines(folder):
            lines.setdefault(voice, {})[line.plugin, line.file] = line
    return _voices(voices, npcs, races, lines), unread


_FOLDER_NAME = re.compile(r'[\w\- ]+')  # the name becomes a folder; anything else (.., /) is no voice type


def _voices(voices: dict, npcs: dict, races: dict, lines: dict) -> list[Voice]:
    users, young = {}, set()
    for name, voice, race in npcs.values():
        users.setdefault(voice, {}).setdefault(name.lower(), name)
        if race in VANILLA_CHILD_RACES or races.get(race) or 'child' in name.lower():
            young.add(voice)
    merged = {}  # two mods can name their voice type alike (a follower and its voice pack): one folder name, one voice
    for ref, (editor_id, label) in voices.items():
        key = editor_id.lower()
        row = merged.setdefault(key, {'name': editor_id, 'mod': label, 'npcs': {}, 'young': 'child' in key})
        row['npcs'].update(users.get(ref, {}))
        row['young'] = row['young'] or ref in young
        if users.get(ref):
            row['mod'] = label  # the mod that has the person, not the one that only adds lines
    out = []
    for key, row in merged.items():
        found = lines.get(key, {})
        if _FOLDER_NAME.fullmatch(key) and not row['young'] and row['npcs'] and len(found) >= MIN_LINES:
            people = tuple(sorted(row['npcs'].values(), key=str.lower))
            out.append(Voice(row['name'], row['mod'], people, tuple(found[k] for k in sorted(found)),
                             'custom' if len(people) <= MAX_OWN_NPCS else 'shared'))
    return sorted(out, key=lambda v: (v.kind, v.npcs[0].lower(), v.name.lower()))
