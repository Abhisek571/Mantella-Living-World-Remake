"""People: who the player knows in this save, and one person's page."""
import logging
import os
import re
import sys

from fastapi import Body

from .. import action_filter, awareness, characters, memory, mod_npcs, npc_page_ui, ui_overrides
from . import overrides
from .http import bad, has_words, not_possible, paged, text_of

logger = logging.getLogger('Mantella')

WELL, A_LITTLE = 4, 2  # knowledge levels (1 to 5): from 4 they know it well, below 2 next to nothing
TOPIC_WORDS = {'village': 'their own town', 'hold': 'their hold', 'skyrim': 'all of Skyrim', 'tamriel': 'the lands beyond Skyrim',
               'politics': 'rulers and the war', 'magic': 'magic', 'daedra': 'Daedra and vampires', 'ancient': 'old lore and dragons',
               'underworld': 'thieves and assassins', 'wilds': 'beasts and the wilds'}
STAND_WORDS = {'lover': 'Loves you', 'ally': 'Trusts you fully', 'confidant': 'Confides in you', 'friend': 'A friend',
               'rival': 'Does not like you', 'foe': 'Dislikes you', 'enemy': 'Hates you', 'archnemesis': 'Hates you more than anyone'}
TONES = {'lover': 'good', 'ally': 'good', 'confidant': 'good', 'friend': 'good', 'rival': 'bad', 'foe': 'bad', 'enemy': 'bad',
         'archnemesis': 'bad'}
ADULT_WORDS = {'lover'}
LATEST_BLOCK = re.compile(r'\n\s*\n')
HIT_CHARS = 200

_notes: dict = {}  # memory file -> (what it was read from, what the list shows of it)


def is_close(npc: dict) -> bool:
    return characters._int(npc.get('close')) > 0 or characters._int(npc.get('rank')) > 0


def is_companion(npc: dict) -> bool:
    return characters._int(npc.get('follower')) > 0 or characters._int(npc.get('nff')) > 0


def who_line(npc: dict, row: dict | None = None) -> str | None:
    """Who they are in a few words: "Innkeeper, Whiterun". None when nothing is known."""
    role = characters.live_role(npc, 'you')
    race = str(npc.get('race') or (row or {}).get('race') or '').strip()
    if race.isupper():
        race = race.capitalize()
    where = str(npc.get('home_town') or npc.get('hold') or '').strip()
    words = [w for w in (role or race, where) if w]
    return ', '.join(w[:1].upper() + w[1:] for w in words) or None


def standing(npc: dict) -> tuple[str, str | None]:
    """(how they stand with the player in words, 'good' / 'bad' / None); ('', None) when the game says nothing."""
    partner, word = characters.live_partner(npc, 'you'), characters.live_standing(npc)
    if not action_filter.adult(npc):  # never a partner's word about a child, or someone the game has not said is an adult
        return (STAND_WORDS.get(word, ''), TONES.get(word)) if word not in ADULT_WORDS else ('', None)
    if partner:
        partner = partner.replace("you's", 'your')  # the sentence was made for a name
        return partner[:1].upper() + partner[1:], 'good'
    return STAND_WORDS.get(word, ''), TONES.get(word)


def notes_of(site, world: str, person: dict) -> dict:
    """What the list shows of someone's memories: {count, last_day, texts}. Read again only when a file changed."""
    store, name, ref = site.store(world), person['name'], person.get('ref_id') or ''
    path, older = store._path(name, ref), store.archive_path(name, ref)
    made_from = tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in (path, older))
    known = _notes.get(str(path))
    if known and known[0] == made_from:
        return known[1]
    try:
        rows = npc_page_ui.all_memories(store, name, ref)
        talks = [e for e in store.load(name, ref)['recent'] if memory.is_player_talk(e)]
    except OSError as e:  # in use by another program: said in the log, asked again the next time
        logger.warning(f"Living World: the memories of {name} could not be read ({e})")
        return {'count': 0, 'last_day': None, 'texts': []}
    shown = [m for m in rows if not m['hidden']]
    days = [e.get('day', -1) for e in talks] or [m['day'] for m in shown]
    last = max(days, default=-1)
    found = {'count': len(shown), 'last_day': last if last >= 0 else None, 'texts': [m['text'] for m in shown]}
    _notes[str(path)] = (made_from, found)
    return found


def by_name(site, world: str) -> dict:
    """{name in lower case: what the game wrote about them}"""
    return {str(n['name']).lower(): n for n in site.npcs(world)}


def summary(site, world: str, person: dict, npc: dict) -> dict:
    notes = notes_of(site, world, person) if person['has'] else {'count': 0, 'last_day': None}
    return {'id': person['id'], 'name': person['name'], 'who': who_line(npc), 'last_day': notes['last_day'],
            'memories': notes['count'], 'close': is_close(npc), 'companion': is_companion(npc) or bool(person.get('follower'))}


def _hit(site, world: str, person: dict, npc: dict, q: str) -> str | None:
    """The memory or fact of theirs that holds the words looked for; None when only their name does, or nothing."""
    if has_words(q, person['name']):
        return None
    texts = list(reversed(notes_of(site, world, person)['texts'])) + [f['text'] for f in site.facts(npc)]
    return next((t[:HIT_CHARS] for t in texts if has_words(q, t)), None)


def known_people(site, world: str) -> list[dict]:
    """Those the player has talked to, travels with or wrote a version of, newest talk first."""
    npcs = by_name(site, world)
    rows = [summary(site, world, p, npcs.get(p['name'].lower(), {})) for p in site.people(world)
            if p['has'] or p.get('follower') or p.get('custom')]
    return sorted(rows, key=lambda r: (-(r['last_day'] or 0), r['name'].lower()))


def search_people(site, world: str, q: str) -> list[dict]:
    """Everyone whose name, memories or facts hold the words: people the player knows first."""
    npcs, known, others = by_name(site, world), [], []
    for person in site.people(world):
        npc = npcs.get(person['name'].lower(), {})
        hit = _hit(site, world, person, npc, q) if person['has'] or npc else None
        if hit is None and not has_words(q, person['name']):
            continue
        (known if person['has'] or person.get('follower') else others).append(dict(summary(site, world, person, npc), hit=hit))
    return known + others


def levels_line(ctx, live: bool) -> str | None:
    """What they know, from their knowledge levels: "Knows their own town well. Little about magic"."""
    if not live and awareness.get(npc_page_ui.awareness_key(ctx)) is None:
        return None
    levels = awareness.levels_for(npc_page_ui.awareness_key(ctx), None, ctx.speaker)
    if levels.get('source') == 'default':
        return None
    every = {**levels['areas'], **levels['topics']}
    well = [TOPIC_WORDS[k] for k, level in every.items() if level >= WELL]
    little = [TOPIC_WORDS[k] for k, level in levels['topics'].items() if level < A_LITTLE]
    parts = ([f"Knows {', '.join(well)} well"] if well else []) + ([f"nothing much of {', '.join(little)}"] if little else [])
    line = '; '.join(parts)
    return line[:1].upper() + line[1:] if line else None


def _knowledge():
    """The Knowledge part's package, when it is installed."""
    parent = __package__.rpartition('.living_world')[0]
    return sys.modules.get((parent + '.' if parent else '') + 'lw_knowledge')


def strengths(ctx) -> tuple[str | None, str | None]:
    """(good at, not good at) from the Knowledge part's line about them: "good with prices; little magic"."""
    package = _knowledge()
    if package is None:
        return None, None
    try:
        from importlib import import_module
        wits, table = import_module(package.__name__ + '.wits'), import_module(package.__name__ + '.knowledge')
        line = wits.line(table.profile_for(ctx.name, ctx.race, ctx.speaker.get('base_id') or ctx.row.get('base_id') or ''))
    except Exception as e:  # another package's code: its page stays without this line, nothing else breaks
        logger.warning(f"Living World: no strengths for {ctx.name} ({e})")
        return None, None
    good, _, poor = line.partition(';')
    return good.strip() or None, poor.strip() or None


def private_thought(site, world: str, person: dict) -> str | None:
    """Their newest private thought: the last paragraph of the newest file Mantella Remake keeps of them."""
    name, ref = memory.file_name(person['name']), person.get('ref_id') or ''
    if not world:
        return None
    for folder in (f'{name} - {ref}', name):
        path = os.path.join(site.data_folder, 'thoughts', world, memory.safe_part(folder) if '..' in folder else folder)
        try:
            files = [f for f in os.listdir(path) if re.fullmatch(re.escape(name) + r'_thoughts_\d+\.txt', f)]
            newest = max(files, key=lambda f: int(re.findall(r'\d+', f)[-1]), default=None)
            if newest is None:
                continue
            with open(os.path.join(path, newest), encoding='utf-8', errors='replace') as f:
                blocks = [b.strip() for b in LATEST_BLOCK.split(f.read()) if b.strip()]
        except OSError:
            continue  # no thoughts of them yet
        return blocks[-1] if blocks else None
    return None


def detail(site, world: str, person_id: str) -> dict:
    ctx = site.person(world, person_id)
    npc, entry = ctx.speaker, ctx.sheet_entry()
    feels = None
    if ctx.store is not None:
        found = ctx.store.load(ctx.name, ctx.ref)
        feels = memory.mood_text(found, site.today(world), site.branch(world)) or found.get('feeling') or None
    stand = standing(npc)[0] or characters.slot_value(entry, 'partner_talk') or characters.slot_value(entry, 'standing_talk')
    good, poor = strengths(ctx)
    return {'id': person_id, 'name': ctx.name, 'who': who_line(npc, ctx.row), 'stand': stand or None, 'feels': feels,
            'knows': levels_line(ctx, site.live(world)), 'good_at': good, 'bad_at': poor,
            'thought': private_thought(site, world, ctx.p), 'companion': is_companion(npc), 'close': is_close(npc),
            'custom': bool(ctx.p.get('custom')), 'met': bool(ctx.p.get('has'))}


def add_person(site, world: str, body: dict) -> dict:
    name, bio = text_of(body, 'name').strip(), text_of(body, 'bio').strip()
    race, voice = text_of(body, 'race', '').strip(), text_of(body, 'voice', '').strip()
    if not bio:
        raise bad('Write a few words about them first.')
    if not name:
        raise bad('Type their name first, exactly as it shows in the game.')
    base_id = text_of(body, 'base_id', '').strip()
    if base_id and not mod_npcs.is_listed_id(base_id):
        raise bad(f'{base_id} is not an id from the list of NPCs in your mods.')
    row = {'name': name, 'race': race, 'base_id': base_id, 'bio': '', 'voice_model': '', 'exact_id': bool(base_id)}
    # one NPC picked from the mods is told apart by its id, even when it shares a name with an NPC Mantella knows, and
    # has no page of its own to change it on: picked again, its override is saved over
    problem = '' if base_id else ui_overrides.new_npc_problem(name, site.csv)
    if problem or (not base_id and overrides.own_cells(site.overrides, row)):
        raise not_possible(f'{name} is already there. Open their page and change them instead.')
    overrides.save(site.overrides, site.csv, row, bio, voice)
    site.forget_people()
    ui_overrides.request_reload(site.config)
    added = next((p for p in site.people(world) if p['name'].lower() == name.lower()), None)
    if added is None:
        raise not_possible(f'{name} could not be saved.')
    return summary(site, world, added, {})


def add(router, site) -> None:
    @router.get('/people')
    def people(world: str = '', page: int = 1, size: int = 20, q: str = ''):
        world = site.world(world)
        return paged(search_people(site, world, q) if q.strip() else known_people(site, world), page, size)

    @router.post('/people')
    def new_person(world: str = '', body: dict = Body(...)):
        with site.writing:
            return add_person(site, site.world(world), body)

    @router.get('/people/{person}')
    def one(person: str, world: str = ''):
        return detail(site, site.world(world), person)
