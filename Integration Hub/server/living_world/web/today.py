"""Today: what is going on now, gathered from the other pages. Urgent things first."""
from .. import game_names
from . import companions, deals, love, moments, news
from .people import is_companion
from .words import to_player

SOON_DAYS = 3  # a promise due within this many days is shown
NEWS_DAYS = 3  # news this recent is shown
MOST_NEWS, MOST_WISHES, MOST_PROMISES = 5, 3, 5
WEDDINGS = (game_names.FACT_WEDDING_PLAN, game_names.FACT_WEDDING)


def _item(key: str, kind: str, page: str, who: str, text: str, person: str | None, urgent: bool = False, late: bool = False) -> dict:
    """urgent goes on top of the list. late says that it should have been done by now."""
    return {'id': f'{kind}-{key}', 'who': who, 'person_id': person, 'text': text, 'kind': kind, 'urgent': urgent, 'late': late, 'page': page}


def _debts(site, world: str, npcs: list[dict]) -> list[dict]:
    return [_item(d['id'], 'debt', 'deals', d['name'], f"{d['text']}. {d['state']}", d['person_id'], d['late'], d['late'])
            for d in deals.debts(site, world, npcs)]


def _love(site, world: str, npcs: list[dict]) -> list[dict]:
    """Weddings that are planned, then outings."""
    rows = []
    for npc in npcs:
        facts = {f['key']: f['text'] for f in site.facts(npc, game_names.MARAS_FACTS)}
        text = next((facts[key] for key in WEDDINGS if key in facts), '')
        if text:
            found = love.line(site, world, npc, to_player(text, site.player(world)), None)
            rows.append(_item(found['id'], 'wedding', 'love', found['name'], found['text'], found['person_id'], True))
    return rows + [_item(o['id'], 'wedding', 'love', o['name'], o['text'], o['person_id']) for o in love.outings(site, world, npcs)]


def _companions(site, world: str, npcs: list[dict]) -> list[dict]:
    """Only those who need something or are not with the player."""
    found = [companions.companion(site, world, n) for n in npcs if is_companion(n)]
    return [_item(c['id'], 'companion', 'companions', c['name'], c['note'] or c['state'], c['id'] or None, c['bad'])
            for c in found if c['bad'] or c['state'] != 'With you']


def _talks(site, world: str) -> list[dict]:
    """Promises that are due soon or late, and wishes."""
    today, found = site.today(world), moments.all_moments(site, world)
    due = [p for p in found['promises'] if p['kept'] is None and None not in (p['due_day'], today) and p['due_day'] - today <= SOON_DAYS]
    wishes = [w for w in found['wishes'] if not w['done']]
    return ([_item(p['id'], 'promise', 'memories', p['name'], p['text'], p['person_id'], p['late'], p['late']) for p in due[:MOST_PROMISES]]
            + [_item(w['id'], 'wish', 'memories', w['name'], w['text'], w['person_id']) for w in wishes[:MOST_WISHES]])


def _news(site, world: str) -> list[dict]:
    today, rows = site.today(world), [news.item(site, world, e) for e in news.events(site, world)[:MOST_NEWS]]
    return [_item(n['id'], 'news', 'skyrim', n['place'] or 'Skyrim', n['name'], None) for n in rows
            if None in (today, n['day']) or today - n['day'] <= NEWS_DAYS]


def add(router, site) -> None:
    @router.get('/today')
    def what_is_on(world: str = ''):
        world = site.world(world)
        npcs = site.npcs(world)
        rows = _debts(site, world, npcs) + _love(site, world, npcs) + _companions(site, world, npcs) + _talks(site, world) + _news(site, world)
        return {'items': sorted(rows, key=lambda r: not r['urgent'])}
