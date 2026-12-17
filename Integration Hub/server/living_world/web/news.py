"""News: what happened in this save (the world log), who knows of it, and taking it back."""
from fastapi import Body

from .. import news, npc_page_ui, worldlog
from .http import flag_of, has_words, missing, not_possible, paged
from .site import need_store
from .words import to_player

KIND_NAMES = {'marriage': 'A wedding', 'engagement': 'An engagement', 'divorce': 'A divorce', 'breakup': 'A broken engagement',
              'death': 'A death', 'killing': 'A killing', 'crime': 'A crime', 'fight': 'A fight', 'intimate': 'Something private'}
OTHER_KIND = 'Something that happened'
BAD, GOOD = ('death', 'killing', 'crime', 'divorce', 'breakup'), ('marriage', 'engagement')
HOW = {'seen': 'Was there', 'told': 'Was told', 'rumour': 'Heard a rumour', 'hearsay': 'Heard it from others', 'own': 'Knows it themselves'}


def events(site, world: str) -> list[dict]:
    """Newest first. A lost memory or a lifted spell is for the record only: nobody knows of it, so it is no news."""
    if not world:
        return []
    store, branch = site.store(world), site.branch(world)
    return [e for e in sorted(worldlog.events(store), key=lambda e: -worldlog._float(e.get('day')))
            if e.get('kind') not in worldlog.NEVER_NEWS_KINDS and not e.get('retracted') and worldlog.usable(e, branch)]


def knowers(site, world: str, event: dict) -> list[dict]:
    """Everyone it reached, each once: the Hub names someone who was there and took part twice."""
    return list({k['key']: k for k in news.who_knows(site.store(world), event['id'])}.values())


def _reach(event: dict, found: list[dict]) -> str:
    """Who has heard of it so far, in a few words."""
    names = [k['name'] for k in found if k['name'] and not k['wiped']]
    if not names:
        return 'Nobody you know has heard of it'
    more = len(names) - 2
    who = ' and '.join(names) if more <= 0 else f"{names[0]}, {names[1]} and {more} more"
    only = 'Only ' if worldlog.is_private(event) else ''
    return f"{only}{who} know{'s' if len(names) == 1 else ''}"


def item_name(site, world: str, event: dict) -> str:
    text = to_player(event.get('true_text') or event.get('public_text') or '', site.player(world))
    return text or KIND_NAMES.get(event.get('kind'), OTHER_KIND)


def item(site, world: str, event: dict) -> dict:
    day, place, kind = npc_page_ui._day(event.get('day')), event.get('place') or {}, event.get('kind')
    return {'id': str(event['id']), 'name': item_name(site, world, event),
            'text': _reach(event, knowers(site, world, event)), 'kind': KIND_NAMES.get(kind, OTHER_KIND),
            'day': int(day) if day else None, 'place': place.get('town') or place.get('location') or place.get('hold') or None,
            'big': event.get('size') == 'big', 'tone': 'bad' if kind in BAD else 'good' if kind in GOOD else None, 'can_retract': True}


def _event(site, world: str, wanted: str) -> dict:
    event = worldlog.find(site.store(world), wanted) if world else None
    if event is None:
        raise missing('That is no longer in the news.')
    return event


def _knower(site, world: str, k: dict) -> dict:
    by, since = k.get('by'), npc_page_ui._day(k.get('since'))
    text = HOW.get(k['how'], 'Knows') + (f' by {by}' if by and k['how'] == 'told' else '') + (f', day {since}' if since else '')
    return {'id': str(k['key']), 'name': k['name'] or 'A child', 'knows': not k['wiped'], 'person_id': site.id_of(world, k['name'], k.get('ref')),
            'text': 'It was taken from their memory' if k['wiped'] else text}


def who(site, world: str, wanted: str) -> list[dict]:
    """Those it reached, then those the player knows whom it has not reached."""
    event = _event(site, world, wanted)
    rows = [_knower(site, world, k) for k in knowers(site, world, event)]
    names = {r['name'].lower() for r in rows}
    return rows + [{'id': p['id'], 'name': p['name'], 'knows': False, 'person_id': p['id'], 'text': 'Has not heard of it'}
                   for p in site.with_memories(world) if p['name'].lower() not in names]


def retract(site, world: str, wanted: str) -> dict:
    """It did not happen after all: the news stops, and the memories it gave are hidden (nothing is deleted)."""
    _event(site, world, wanted)
    store = site.real_store(world)
    hidden = worldlog.retract(store, wanted, by='you')
    if not (worldlog.find(store, wanted) or {}).get('retracted'):
        raise not_possible('That could not be taken back. Another program may be using the file.')
    return {'id': wanted, 'retracted': True, 'hidden': hidden}


def known_to(site, world: str, person: str) -> list[dict]:
    """Every piece of news from one NPC's side: what they know and how, and what has not reached them."""
    ctx, all_news = site.person(world, person), events(site, world)
    if ctx.store is None:
        return []
    known = {e['id']: e for e in news.known_events(site.store(world), npc_page_ui._npc(ctx))}
    return [_heard(site, world, event, known.get(event['id'])) for event in all_news]


def _heard(site, world: str, event: dict, k: dict | None) -> dict:
    words = item_name(site, world, event)
    if k is None:
        return {'id': str(event['id']), 'name': words, 'knows': False, 'text': 'Has not heard of it'}
    row = _knower(site, world, dict(k, key=event['id'], name=words))
    return {name: row[name] for name in ('id', 'name', 'knows', 'text')}


def set_known(site, world: str, wanted: str, person: str, knows: bool) -> dict:
    """Tells one NPC now, or takes it from their memory (hidden, nothing is deleted) and keeps it from reaching them again."""
    event, ctx = _event(site, world, wanted), site.person(world, person, change=True)
    need_store(ctx)
    npc = npc_page_ui._npc(ctx)
    if knows:
        news.tell_event(ctx.store, npc, event['id'])
    else:
        news.forget_event(ctx.store, npc, event['id'], by='you')
    now = next(e for e in known_to(site, world, person) if e['id'] == str(event['id']))
    if now['knows'] == knows:
        return now
    if npc['minor'] and event.get('kind') in worldlog.NO_CHILD_KINDS:
        raise not_possible('A child is never told about that. Is it an adult? Talk to them once in the game first.')
    raise not_possible('That could not be changed. Another program may be using the file.')


def add(router, site) -> None:
    @router.get('/people/{person}/news')
    def heard(person: str, world: str = '', page: int = 1, size: int = 20):
        return paged(known_to(site, site.world(world), person), page, size)

    @router.put('/news/{event}/who/{person}')
    def tell_or_forget(event: str, person: str, world: str = '', body: dict = Body(...)):
        with site.writing:
            return set_known(site, site.world(world), event, person, flag_of(body, 'knows'))

    @router.get('/news')
    def list_news(world: str = '', page: int = 1, size: int = 20, q: str = ''):
        world = site.world(world)
        rows = [e for e in events(site, world) if has_words(q, e.get('true_text'), e.get('public_text'), *(e.get('place') or {}).values())]
        answer = paged(rows, page, size)
        return dict(answer, items=[item(site, world, e) for e in answer['items']])

    @router.get('/news/{event}/who')
    def who_knows(event: str, world: str = '', page: int = 1, size: int = 100):
        return paged(who(site, site.world(world), event), page, size)

    @router.post('/news/{event}/retract')
    def take_back(event: str, world: str = '', body: dict = Body(default={})):
        return retract(site, site.world(world), event)
