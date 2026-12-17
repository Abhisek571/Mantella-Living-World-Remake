"""What someone remembers of the player: read, search, add, reword and hide. Nothing is ever deleted here."""
from fastapi import Body

from .. import archive, embed, memory, npc_page_ui, settings
from . import people
from .http import bad, flag_of, has_words, missing, not_possible, paged, text_of
from .site import need_store

SOURCES = {'seen': 'From a talk, or seen', 'own thought': 'Their own thought', 'rumour': 'A rumour', 'moment': 'A big moment'}
FOUND = 20  # memories a search by meaning answers with at most
NOT_SAVED = 'That could not be saved. Another program may be using the file. Try again in a moment.'


def _item(m: dict) -> dict:
    """state: mind (sent in the next talk as far as it fits), older (comes back when a talk is about it), hidden, aside or
    other (from a save that is not the one loaded now)."""
    known = m['known']
    source = SOURCES.get(known) or (known[:1].upper() + known[1:])
    return {'id': m['id'], 'day': m['day'] if m['day'] >= 0 else None, 'text': m['text'], 'source': source, 'hidden': m['hidden'],
            'state': m['state']}


def all_of(ctx) -> list[dict]:
    """Newest first."""
    try:
        return [_item(m) for m in reversed(npc_page_ui.all_memories(ctx.store, ctx.name, ctx.ref))] if ctx.store is not None else []
    except OSError as e:
        raise not_possible(f'The memories of {ctx.name} are in use by another program. Try again in a moment.') from e


def room_for(site, ctx, values: dict) -> int:
    close = people.is_close(ctx.speaker) or people.is_companion(ctx.speaker)
    return values['memory_budget'] if close else values['memory_budget_stranger']


def used_now(site, world: str, ctx, room: int) -> int:
    """Tokens their memories would take in a talk now."""
    if ctx.store is None:
        return 0
    found = ctx.store.load(ctx.name, ctx.ref)
    return memory.tokens(memory.render(found, room, ctx.store, site.today(world), branch=site.branch(world)))


def search(ctx, line: str) -> list[dict]:
    """The memories a talk about this line would bring back, best first (archive.rank, without counting as remembered)."""
    items = {m['id']: m for m in all_of(ctx) if not m['hidden']}
    rows = [dict(r, text=items[r['id']]['text']) for r in _rows(ctx) if r['id'] in items]
    ranked = archive.rank(line, rows, None, engine=embed.current(), limit=FOUND)
    return [items[row['id']] for _, row in ranked]


def _rows(ctx) -> list[dict]:
    kept = ctx.store.archive_for(ctx.name, ctx.ref)
    old = {r['id']: r for r in (kept.rows() if kept.exists() else [])}
    new = {archive.entry_id(e): dict(e, id=archive.entry_id(e)) for e in ctx.store.load(ctx.name, ctx.ref)['recent']}
    return list({**new, **old}.values())


def _by_id(ctx, wanted: str) -> dict:
    found = next((m for m in all_of(ctx) if m['id'] == wanted), None)
    if found is None:
        raise missing('That memory is gone or was changed meanwhile. Load the page again.')
    return found


def add_memory(ctx, text: str) -> dict:
    text = ' '.join(text.split())
    if not text:
        raise bad('Write the memory first.')
    before = {m['id'] for m in all_of(ctx)}
    memory.add_memory(ctx.store, ctx.name, ctx.ref, text, kind='experience')
    added = next((m for m in all_of(ctx) if m['id'] not in before), None)
    if added is None:
        raise not_possible('Nothing was added: they already remember this.')
    return added


def change(ctx, wanted: str, body: dict) -> dict:
    """A new text and/or hidden. A new text gives the memory a new id; the answer has it."""
    if 'text' not in body and 'hidden' not in body:
        raise bad('Send a text, or hidden as true or false.')
    found = _by_id(ctx, wanted)
    if 'hidden' in body and flag_of(body, 'hidden') != found['hidden']:
        act = npc_page_ui.hide_memory if body['hidden'] else npc_page_ui.unhide_memory
        act(ctx, '#' + wanted)
        if _by_id(ctx, wanted)['hidden'] != body['hidden']:
            raise not_possible(NOT_SAVED)
    if 'text' not in body or ' '.join(text_of(body, 'text').split()) == found['text']:
        return _by_id(ctx, wanted)
    return _reword(ctx, wanted, text_of(body, 'text'))


def _reword(ctx, wanted: str, text: str) -> dict:
    if not text.strip():
        raise bad('The text is empty. To take a memory away, hide it.')
    before = {m['id'] for m in all_of(ctx)}
    said = npc_page_ui.edit_memory(ctx, '#' + wanted, text)
    changed = next((m for m in all_of(ctx) if m['id'] not in before), None)
    if changed is None:
        raise not_possible(said)
    return changed


def add(router, site) -> None:
    @router.get('/people/{person}/memories')
    def list_memories(person: str, world: str = '', page: int = 1, size: int = 20, q: str = '', find: str = ''):
        world = site.world(world)
        ctx = site.person(world, person)
        room = room_for(site, ctx, settings.load(settings.PATH))
        if find.strip():
            items = search(ctx, find) if ctx.store is not None else []
        else:
            items = [m for m in all_of(ctx) if has_words(q, m['text'], m['source'])]
        return paged(items, page, size, used=used_now(site, world, ctx, room), room=room)

    @router.post('/people/{person}/memories')
    def new_memory(person: str, world: str = '', body: dict = Body(...)):
        ctx = site.person(site.world(world), person, change=True)
        need_store(ctx)
        return add_memory(ctx, text_of(body, 'text'))

    @router.patch('/people/{person}/memories/{wanted}')
    def change_memory(person: str, wanted: str, world: str = '', body: dict = Body(...)):
        ctx = site.person(site.world(world), person, change=True)
        need_store(ctx)
        return change(ctx, wanted, body)
