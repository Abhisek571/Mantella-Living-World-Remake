"""Deals: debts, things kept safe, agreements and jobs, and bounties. The game's own ledger, as it was at each person's last
talk; what was only promised in a talk is on the Memories page."""
import re

from .. import game_names
from ..characters import HOLDS
from .words import to_player

LOAN = re.compile(r'^(?P<who>.+?) (?:has|have) a debt to (?P<whom>.+?)(?P<why> for .+?)?, (?P<gold>\d+) gold unpaid'
                  r'(?:, to be repaid within (?P<days>\d+) days?)?(?P<late>; the repayment day has passed)?', re.I)
OWED = re.compile(r'^(?P<who>.+?) owes (?P<whom>.+?) (?P<gold>[\d,]+) gold(?P<rest>.*)$')
DUE = re.compile(r',? ?(?P<due>due in \d+ days?|due now|\d+ days? late)')
KEPT = re.compile(r'^.+? keeps safe for .+?: (?P<things>.+)$')
NO_DAY = 'No day was agreed'


def _loan(text: str, npc_name: str, player: str) -> dict | None:
    """World's line about a loan: "Dova has a debt to them, 250 gold unpaid, to be repaid within 3 days"."""
    found = LOAN.match(text)
    if found is None:
        return None
    yours = found['who'].lower() in (player.lower(), 'the player')
    gold = f"{int(found['gold']):,} gold{found['why'] or ''}"
    days = found['days']
    state = 'Overdue' if found['late'] else f"Due in {days} day{'' if days == '1' else 's'}" if days else NO_DAY
    return {'text': f'You owe {npc_name} {gold}' if yours else f'{npc_name} owes you {gold}', 'state': state,
            'late': bool(found['late']), 'yours': yours}


def _owed(text: str, player: str) -> dict | None:
    """A line of the ledger: "Dova owes Belethor 250 gold for a horse, due in 3 days"."""
    found = OWED.match(text)
    if found is None:
        return None
    due = DUE.search(text)
    said, more = (text[:due.start()], text[due.end():].strip(' ,')) if due else (text, '')
    state = (due['due'] if due else NO_DAY) + (f'. {to_player(more, player)}' if more else '')
    return {'text': to_player(said, player), 'state': state[:1].upper() + state[1:], 'late': 'late' in state.split('.')[0],
            'yours': found['who'].lower() == player.lower()}


def debts(site, world: str, npcs: list[dict]) -> list[dict]:
    """Late ones first. A debt between two people stands in both their files and is listed once."""
    player, found = site.player(world), {}
    for npc in npcs:
        name, person = str(npc['name']), site.id_of(world, npc['name'], npc.get('ref_id'))
        facts = {f['key']: f['text'] for f in site.facts(npc)}
        ledger = [_owed(part.strip(), player) for part in facts.get(game_names.FACT_DEBTS, '').split('; ')]
        for row in filter(None, [_loan(facts.get(game_names.FACT_LOAN, ''), name, player), *ledger]):
            found.setdefault(row['text'], dict(row, id=f"{npc.get('base_id') or name}-{len(found)}", person_id=person, name=name))
    return sorted(found.values(), key=lambda d: (not d['late'], not d['yours']))


def _line(site, world: str, npc: dict, text: str, key: str, tone: str | None = None) -> dict:
    return {'id': f"{npc.get('base_id') or npc['name']}-{key}", 'name': str(npc['name']), 'text': text, 'tone': tone,
            'person_id': site.id_of(world, npc['name'], npc.get('ref_id'))}


def kept(site, world: str, npcs: list[dict]) -> list[dict]:
    rows = [(n, f['text']) for n in npcs for f in site.facts(n, game_names.FACT_SAFEKEEPING)]
    return [_line(site, world, n, found['things'] if (found := KEPT.match(text)) else text, 'kept') for n, text in rows]


def jobs(site, world: str, npcs: list[dict]) -> list[dict]:
    """Agreements of the ledger (each once, though both sides know it), then jobs of the notice board (Missives)."""
    player, agreed = site.player(world), {}
    for npc in npcs:
        for fact in site.facts(npc, game_names.FACT_CONTRACTS):
            for part in fact['text'].split('Agreed: '):  # the ledger parts two agreements, and their endings, with "; "
                text = to_player(part.strip().removesuffix(';'), player) if part.strip() else ''
                if text:
                    agreed.setdefault(text, _line(site, world, npc, text, f'deal-{len(agreed)}', 'bad' if ' late' in text else None))
    board = [n for n in npcs if str(n.get('job') or '').strip()] if 'Missives' in site.installed() else []
    return list(agreed.values()) + [_line(site, world, n, to_player(n['job'].strip(), player), 'job') for n in board]


def bounties(site, world: str) -> list[dict]:
    """Where the player has a bounty, highest first."""
    table = site.game_world(world).get('bounty')
    rows = [(hold, table.get(hold)) for hold in HOLDS] if isinstance(table, dict) else []
    rows = [(hold, gold) for hold, gold in rows if isinstance(gold, int) and gold > 0]
    return [{'id': hold, 'hold': ('The ' if hold in ('Reach', 'Pale', 'Rift') else '') + hold, 'gold': gold}
            for hold, gold in sorted(rows, key=lambda row: -row[1])]


def add(router, site) -> None:
    @router.get('/deals')
    def deals(world: str = ''):
        world = site.world(world)
        npcs = site.npcs(world)
        return {'debts': debts(site, world, npcs), 'kept': kept(site, world, npcs), 'jobs': jobs(site, world, npcs),
                'bounties': bounties(site, world)}
