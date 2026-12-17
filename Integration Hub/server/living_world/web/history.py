"""The facts someone is told about themselves and the player: what the game and the player set, with who set it, and which
of them they know."""
from fastapi import Body

from .. import characters, contracts, facts_history, game_names, memory, npc_page_ui, settings
from .http import bad, flag_of, missing, not_possible, paged, text_of
from .site import NO_REF, need_store

OWNER_WORDS = {'game': 'The game', 'user': 'You', 'command': 'An absolute command', 'talk': 'A talk'}
NOW = 'now-'   # before the key of a fact the game wrote for right now
GAME_FACT = "The game sets this one again at every talk, so it cannot be changed here. Add a line of your own instead."
KIND_LINES = {'married': 'Married to {}', 'engaged': 'Engaged to {}', 'spouse': 'Married to {}', 'dating': 'Dating {}',
              'courting': 'Courting {}', 'lover': 'Lover of {}', 'eloped': 'Eloped with {}'}


def room_for_facts(values: dict) -> int:
    return values['memory_facts_tokens']


def _line(row: dict) -> dict:
    label = facts_history.LABELS.get(row['fact'])
    text = f"{label}: {row.get('value', '')}" if label else str(row.get('value', ''))
    owner = row.get('owner')
    return {'id': row['id'], 'text': text, 'source': OWNER_WORDS.get(owner, 'You'), 'known': bool(row.get('visible', True)),
            'can_change': owner != 'game'}


def _tie(link: dict, ctx) -> dict:
    """A marriage or courtship, from this person's side."""
    me = {'key': facts_history.npc_key(ctx.name, ctx.ref), 'base': contracts.base_key(ctx.speaker.get('base_id')), 'name': ctx.name}
    other = link['b'] if facts_history._is(link['a'], me) else link['a']
    name = ctx.player if other == facts_history.PLAYER else (other.get('name') if isinstance(other, dict) else '') or 'someone'
    words = KIND_LINES.get(link['kind'], str(link['kind']).capitalize() + ' with {}').format(name)
    return {'id': link['id'], 'text': words, 'source': OWNER_WORDS['game'], 'known': bool(link.get('visible', True)), 'can_change': True}


def facts(site, world: str, ctx) -> list[dict]:
    """Written down in this save first, then what the game says right now."""
    found = facts_history.history(ctx.store, ctx.name, ctx.ref) if ctx.store is not None else {'lines': [], 'links': []}
    current = lambda rows: [r for r in rows if r.get('status') == 'current']
    items = [_line(r) for r in current(found['lines'])] + [_tie(r, ctx) for r in current(found['links'])]
    if not found['lines']:  # nothing is written down before their first talk
        live = characters.live_values(ctx.speaker, ctx.player) if site.live(world) else {}
        items += [{'id': NOW + key, 'text': f"{facts_history.LABELS.get(key, key)}: {value}", 'source': OWNER_WORDS['game'],
                   'known': True, 'can_change': False} for key, value in live.items() if value]
    for fact in site.facts(ctx.speaker):
        items.append({'id': NOW + fact['key'], 'text': fact['text'], 'source': source_of(fact['key']), 'known': True, 'can_change': False})
    return items


# Which part of the page a fact the game wrote belongs to, by the start of its key
PART_WORDS = ((game_names.MARAS_FACTS, 'Love and family'), (game_names.FOLLOWERS_FACTS, 'Companions'), (game_names.SURVIVAL_FACTS, 'You'),
              (game_names.FACT_LOAN, 'Deals'), (game_names.FACT_LENDER, 'Deals'), (game_names.FACT_DEBTS, 'Deals'),
              (game_names.FACT_CONTRACTS, 'Deals'), (game_names.FACT_SAFEKEEPING, 'Deals'), (game_names.FACT_CUSTOMER, 'Deals'),
              (game_names.FACT_AFFECTION, 'Love and family'), (game_names.OSTIM_FACTS, 'Love and family'), (game_names.TOUCH_FACTS, 'You'))


def source_of(key: str) -> str:
    return next((words for prefix, words in PART_WORDS if key.startswith(prefix)), 'Skyrim')


def set_known(site, world: str, person: str, fact: str, known: bool) -> dict:
    if fact.startswith(NOW):
        raise not_possible(GAME_FACT)
    ctx = site.person(world, person, change=True)
    need_store(ctx)
    line, is_link = npc_page_ui._find_line(ctx.store, fact)
    if line is None:
        raise missing('That fact is gone. Load the page again.')
    if not is_link and line.get('owner') == 'game':
        raise not_possible(GAME_FACT)
    facts_history.set_visible(ctx.store, fact, known)
    changed = next((f for f in facts(site, world, ctx) if f['id'] == fact), None)
    if changed is None:
        raise missing('That fact has ended.')
    if changed['known'] != known:
        raise not_possible('That could not be saved. Another program may be using the file.')
    return changed


def add_fact(site, world: str, person: str, text: str) -> dict:
    """A line of the player's own, known from today on."""
    ctx = site.person(world, person, change=True)
    if ctx.store is None:
        raise not_possible(NO_REF)
    before = {f['id'] for f in facts(site, world, ctx)}
    said = npc_page_ui.add_fact(ctx, 'custom', text)
    added = next((f for f in facts(site, world, ctx) if f['id'] not in before), None)
    if added is None:
        raise not_possible(said)
    return added


def add(router, site) -> None:
    @router.get('/people/{person}/facts')
    def list_facts(person: str, world: str = '', page: int = 1, size: int = 100):
        world = site.world(world)
        items = facts(site, world, site.person(world, person))
        used = sum(memory.tokens(f['text']) for f in items if f['known'])
        return paged(items, page, size, used=used, room=room_for_facts(settings.load(settings.PATH)))

    @router.post('/people/{person}/facts')
    def new_fact(person: str, world: str = '', body: dict = Body(...)):
        text = text_of(body, 'text').strip()
        if not text:
            raise bad('Write the fact first.')
        return add_fact(site, site.world(world), person, text)

    @router.patch('/people/{person}/facts/{fact}')
    def change_fact(person: str, fact: str, world: str = '', body: dict = Body(...)):
        return set_known(site, site.world(world), person, fact, flag_of(body, 'known'))
