"""Memories: the big moments, the promises and the wishes of everyone the player knows."""
import logging

from .. import archive, keeps, memory, timeline
from ..moments import FLAGS
from .words import to_player

logger = logging.getLogger('Mantella')

MOST_MOMENTS = 50
KEPT = {'open': None, 'kept': True}  # any other end of a promise: not kept


def everyone(site, world: str):
    """(person, their memory file) for each one with memories."""
    store = site.store(world)
    for person in site.with_memories(world):
        try:
            yield person, store.load(person['name'], person.get('ref_id') or '')
        except OSError as e:  # in use by another program: the others are still shown
            logger.warning(f"Living World: the memories of {person['name']} could not be read ({e})")


def _moments(person: dict, found: dict, branch, store) -> list[dict]:
    rows = [e for e in found['recent'] if set(e.get('flags') or []) & set(FLAGS) and not e.get('hidden') and timeline.usable(branch, e)]
    return [{'id': f"{person['id']}-{archive.entry_id(e)}", 'name': person['name'], 'text': memory.entry_text(e, store),
             'day': e['day'] if e['day'] >= 0 else None, 'person_id': person['id']} for e in rows]


def _who_promised(by: str, name: str, player: str) -> str:
    if by.lower() in (player.lower(), 'player', 'the player'):
        return 'You promised: '
    return f'{name} promised: ' if by.lower() == name.lower() else ''


def _promises(person: dict, found: dict, branch, player: str, today: int | None) -> list[dict]:
    """Promises as they were understood in a talk. late: the day has passed and it is still open."""
    rows = []
    for n, fact in enumerate(found['facts']):
        if fact['status'] == memory.WITHDRAWN or fact.get('hidden_with') or not timeline.usable(branch, fact):
            continue
        by, due = fact['by'], fact['due_day'] if fact['due_day'] >= 0 else None
        rows.append({'id': f"{person['id']}-promise-{n}", 'name': person['name'],
                     'text': _who_promised(by, person['name'], player) + fact['text'], 'kept': KEPT.get(fact['status'], False),
                     'late': fact['status'] == 'open' and None not in (today, due) and due < today, 'by': by or None,
                     'due_day': due, 'person_id': person['id']})
    return rows


def _wishes(person: dict, found: dict, branch, player: str) -> list[dict]:
    return [{'id': f"{person['id']}-{k['id']}", 'name': person['name'], 'text': to_player(k['text'], player),
             'tone': 'good' if keeps._done(k, branch) else None, 'done': keeps._done(k, branch), 'place': k.get('place') or None, 'person_id': person['id']}
            for k in found.get('keeps') or [] if k['kind'] == 'wish' and timeline.usable(branch, k)]


def all_moments(site, world: str) -> dict:
    branch, store, player, today = site.branch(world), site.store(world), site.player(world), site.today(world)
    moments, promises, wishes = [], [], []
    for person, found in everyone(site, world):
        moments += _moments(person, found, branch, store)
        promises += _promises(person, found, branch, player, today)
        wishes += _wishes(person, found, branch, player)
    moments.sort(key=lambda m: -(m['day'] or 0))
    promises.sort(key=lambda p: (p['kept'] is not None, not p['late']))
    return {'moments': moments[:MOST_MOMENTS], 'promises': promises, 'wishes': wishes}


def add(router, site) -> None:
    @router.get('/moments')
    def moments(world: str = ''):
        return all_moments(site, site.world(world))
