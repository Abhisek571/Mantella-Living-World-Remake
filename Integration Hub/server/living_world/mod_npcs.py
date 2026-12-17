"""NPCs from the player's mods, for the page's "Set up an NPC" list: the name, race and plugin of every NPC a mod adds.

Only the enabled plugins are read, and only their NPC_ and RACE records (other record groups are skipped unread);
nothing is written and no sound file is opened. An NPC is listed when its plugin adds it (not an edit of another
plugin's NPC), it has a name, it is one of a kind (the Unique flag: no "Bandit" or "Adventurer" that many NPCs share), its race is one of people (the game's ActorTypeNPC keyword: no creatures), and it is
not a child, a character-creation preset or a test dummy. Two NPCs with the
same name stay two lines: each is told apart by its plugin and form id.

base_id: the id Living World saves with an override for one of them, so the override is for that exact NPC. Mantella
Remake compares the last 6 digits of an id (the last 3 for a light plugin), and when no name matches it falls back to
the id alone. These ids keep 8 digits with a first digit that is never 0, so that fallback can never pick them for
another NPC, while the name-and-id match still finds them:
    full plugin:  <load order slot><6 digit form id>, such as 0A012345
    light plugin: FE000<3 digit form id>, such as FE000801 (the slot digits stay 0: Mantella drops them)"""
import collections
import logging
import os
import re
import struct
import threading
import time

from . import mod_facts_gen

logger = logging.getLogger('Mantella')

HEADER = 24                   # bytes of a record or group header
LIGHT_FLAG, LOCALIZED_FLAG = 0x200, 0x80
DELETED_FLAG = 0x20
CHILD_RACE_FLAG = 0x4         # RACE DATA flags
PRESET_FLAG, UNIQUE_FLAG = 0x4, 0x20  # NPC_ ACBS flags: a character-creation face preset; one of a kind
RACE_FLAGS_AT = 32            # where the flags are in a RACE's DATA
ACTOR_TYPE_NPC = ('skyrim.esm', 0x013794)  # the keyword the game gives races of people (not creatures)
DUMMY = re.compile(r'dummy|test', re.I)
WANTED_GROUPS = {b'NPC_', b'RACE'}
FIRST_SLOT = len(mod_facts_gen.BASE_GAME)  # the game's own masters load first


def _read_group(f, size: int, out: dict, typ: bytes) -> None:
    """Every record of one top group (NPC_ or RACE) into out; a record that cannot be unpacked is counted."""
    data = f.read(size - HEADER)
    at = 0
    while at + HEADER <= len(data):
        tag = data[at:at + 4]
        rsize, rflags, fid = struct.unpack_from('<III', data, at + 4)
        body = data[at + HEADER:at + HEADER + rsize]
        at += HEADER + (rsize if tag != b'GRUP' else 0)
        if tag == b'GRUP' or rflags & DELETED_FLAG:
            continue
        fields = mod_facts_gen._record_fields(rflags, body)
        if fields is None:
            out['unreadable'] += 1
            continue
        edid = mod_facts_gen._first(fields, b'EDID', mod_facts_gen._z, '')
        if typ == b'RACE':
            data_field = mod_facts_gen._first(fields, b'DATA', bytes, b'')
            flags = struct.unpack_from('<I', data_field, RACE_FLAGS_AT)[0] if len(data_field) >= RACE_FLAGS_AT + 4 else 0
            keywords = mod_facts_gen._first(fields, b'KWDA', lambda v: struct.unpack_from(f'<{len(v) // 4}I', v), ())
            out['races'][fid] = {'edid': edid, 'child': bool(flags & CHILD_RACE_FLAG), 'keywords': keywords}
            continue
        name = '' if out['localized'] else mod_facts_gen._first(fields, b'FULL', mod_facts_gen._z, '')
        race = mod_facts_gen._first(fields, b'RNAM', lambda v: struct.unpack_from('<I', v)[0] if len(v) >= 4 else 0, 0)
        acbs = mod_facts_gen._first(fields, b'ACBS', lambda v: struct.unpack_from('<I', v)[0] if len(v) >= 4 else 0, 0)
        out['npcs'].append({'fid': fid, 'edid': edid, 'name': name.strip(), 'race': race, 'preset': bool(acbs & PRESET_FLAG),
                            'unique': bool(acbs & UNIQUE_FLAG)})


def read_plugin(path: str) -> dict:
    """{masters, light, localized, npcs: [{fid, edid, name, race, preset, unique}], races: {fid: {edid, child, keywords}}, unreadable}
    of one plugin. Raises OSError when it cannot be read, ValueError when it is not a plugin."""
    out = {'masters': [], 'light': path.lower().endswith('.esl'), 'localized': False, 'npcs': [], 'races': {}, 'unreadable': 0}
    with open(path, 'rb') as f:
        head = f.read(HEADER)
        if head[:4] != b'TES4' or len(head) < HEADER:
            raise ValueError(f'{path} is not a plugin')
        hsize, flags = struct.unpack_from('<II', head, 4)
        out['masters'] = [mod_facts_gen._z(v) for t, v in mod_facts_gen._fields(f.read(hsize)) if t == b'MAST']
        out['light'] = out['light'] or bool(flags & LIGHT_FLAG)
        out['localized'] = bool(flags & LOCALIZED_FLAG)
        while True:
            group = f.read(HEADER)
            if len(group) < HEADER or group[:4] != b'GRUP':
                break
            size, label = struct.unpack_from('<I4s', group, 4)
            if label in WANTED_GROUPS:
                _read_group(f, size, out, label)
            else:
                f.seek(size - HEADER, os.SEEK_CUR)
    return out


def race_word(edid: str) -> str:
    """The race as Mantella Remake names it ("NordRace" -> "Nord")."""
    return edid[:-4] if edid.endswith('Race') and len(edid) > 4 else edid


def race_label(word: str) -> str:
    """For people to read: "DarkElf" -> "Dark Elf"."""
    return re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', word)


def base_id_of(local: int, light: bool, slot: int) -> str:
    """The id an override of this NPC is saved with (see the top of this file)."""
    return f'FE000{local & 0xFFF:03X}' if light else f'{slot:02X}{local & 0xFFFFFF:06X}'


def is_listed_id(base_id: str) -> bool:
    """Whether an id has the form base_id_of gives (checked where the page sends one in)."""
    return bool(re.fullmatch(r'FE000[0-9A-F]{3}|(?!00)[0-9A-F]{2}[0-9A-F]{6}', str(base_id or '').upper()))


def id_tail(base_id: str) -> str:
    """The part of an id Mantella Remake compares first (its last 5 digits, without leading zeros)."""
    return str(base_id or '').strip()[-5:].lstrip('0').lower()


def _owner(plugin: str, masters: list, fid: int) -> str:
    index = fid >> 24
    return (masters[index] if index < len(masters) else plugin).lower()


def collect(read: list, known: set) -> dict:
    """read: [(plugin, mod name, read_plugin result)] in load order, the game's masters first.
    known: {(name in lower case, id_tail)} of the NPCs in Mantella's own list, left out.
    Returns {items, plugins, unnamed_plugins (localized: names not readable), unreadable}."""
    races = {}
    for plugin, _, found in read:
        for fid, race in found['races'].items():
            person = any((_owner(plugin, found['masters'], k), k & 0xFFFFFF) == ACTOR_TYPE_NPC for k in race['keywords'])
            races[(_owner(plugin, found['masters'], fid), fid & 0xFFFFFF)] = (race['edid'], race['child'], person)
    items, slot, unnamed, unreadable = [], FIRST_SLOT, [], 0
    for plugin, mod, found in read:
        if plugin.lower() in mod_facts_gen.BASE_GAME:
            continue
        unreadable += found['unreadable']
        own = len(found['masters'])
        new = [n for n in found['npcs'] if n['fid'] >> 24 == own]  # added by this plugin, not an edit of another's NPC
        if found['localized'] and new:
            unnamed.append(plugin)
        for npc in new:
            race_edid, child, person = races.get((_owner(plugin, found['masters'], npc['race']), npc['race'] & 0xFFFFFF), ('', False, False))
            if not npc['name'] or not npc['unique'] or child or not person or npc['preset'] or DUMMY.search(npc['edid']):
                continue
            base_id = base_id_of(npc['fid'] & 0xFFFFFF, found['light'], slot)
            if (npc['name'].lower(), id_tail(base_id)) in known:
                continue
            word = race_word(race_edid)
            items.append({'key': f"{plugin}|{npc['fid'] & 0xFFFFFF:06X}", 'name': npc['name'], 'race': word,
                          'race_label': race_label(word), 'edid': npc['edid'], 'plugin': plugin, 'mod': mod, 'base_id': base_id})
        if not found['light']:
            slot += 1
    return {'items': items, 'plugins': len(read), 'unnamed_plugins': unnamed, 'unreadable': unreadable}


def _own_row(item: dict, rows: list[dict], by_name_only: bool) -> dict | None:
    """The override row of this exact NPC: one saved with its id, or (when by_name_only: nobody else has the name)
    one saved by name alone."""
    name, tail = item['name'].lower(), id_tail(item['base_id'])
    for row in rows:
        if str(row.get('name') or '').strip().lower() != name or not str(row.get('bio') or '').strip():
            continue
        row_id = str(row.get('base_id') or '').strip()
        if (row_id and id_tail(row_id) == tail) or (not row_id and by_name_only):
            return row
    return None


def mark_overrides(items: list[dict], rows: list[dict], known_names: set, page_of) -> list[dict]:
    """items with override (yes/no), shared_name (another NPC, here or in Mantella's list, has the name), person_id
    (page_of(name): their page, asked only when that page is theirs alone) and, for an override with no page of its
    own, its bio and voice to change it in the form. rows: the player's override rows; known_names: Mantella's, in
    lower case."""
    counts = collections.Counter(i['name'].lower() for i in items)
    out = []
    for item in items:
        shared = counts[item['name'].lower()] > 1 or item['name'].lower() in known_names
        row = _own_row(item, rows, not shared)
        person = page_of(item['name']) if row is not None and not shared else None
        extra = {'bio': str(row.get('bio') or ''), 'voice': str(row.get('custom_voice') or row.get('voice_model') or '')} \
            if row is not None and person is None else {}
        out.append(dict(item, override=row is not None, shared_name=shared, person_id=person, **extra))
    return out


def plugins_to_read(where: dict) -> list[tuple[str, str, str]]:
    """[(plugin, path, mod name)] in load order: the game's own masters (for their races), then every enabled plugin
    that was found. where: mod_facts_scan.target()."""
    folders = where['folders']() + [where.get('game_data') or '']
    base = []
    for name in sorted(mod_facts_gen.BASE_GAME, key=['skyrim.esm', 'update.esm', 'dawnguard.esm', 'hearthfires.esm', 'dragonborn.esm'].index):
        path = next((os.path.join(d, name) for d in folders if d and os.path.isfile(os.path.join(d, name))), None)
        if path:
            base.append((name, path, 'Skyrim'))
    return base + [(plugin, path, label) for plugin, path, _, label in where['sources']() if path]


class Scan:
    """One look through the mods at a time, in its own thread; the page asks status() while it runs. The last result
    is kept until the next look."""

    def __init__(self):
        self._lock = threading.Lock()
        self._state = {'running': False, 'searched': False, 'done': 0, 'total': 0, 'plugin': '', 'error': '', 'seconds': None,
                       'result': None}

    def status(self) -> dict:
        with self._lock:
            return dict(self._state)

    def start(self, where: dict, known: set) -> bool:
        """Starts looking through where (mod_facts_scan.target()); False when a look is already running."""
        with self._lock:
            if self._state['running']:
                return False
            self._state.update(running=True, done=0, total=0, plugin='', error='')
        threading.Thread(target=self._run, args=(where, known), daemon=True, name='lw-mod-npcs').start()
        return True

    def _run(self, where: dict, known: set) -> None:
        started = time.monotonic()
        try:
            todo, read = plugins_to_read(where), []
            for done, (plugin, path, mod) in enumerate(todo):
                with self._lock:
                    self._state.update(done=done, total=len(todo), plugin=plugin)
                try:
                    read.append((plugin, mod, read_plugin(path)))
                except (OSError, ValueError, struct.error) as e:  # one broken plugin: said in the log, the rest still read
                    logger.warning(f"Living World: the NPCs of {path} could not be read ({e})")
            result = collect(read, known)
            with self._lock:
                self._state.update(result=result, searched=True, seconds=round(time.monotonic() - started, 1))
        except Exception as e:  # the outer edge of this thread: the page shows what stopped it
            logger.exception('Living World: the look through the mods stopped')
            with self._lock:
                self._state.update(error=str(e))
        finally:
            with self._lock:
                self._state['running'] = False


SCAN = Scan()
