"""Companions: who travels with the player, and the plan agreed for the next fight."""
import re

from .. import characters, game_names, lw_state
from .people import is_companion
from .words import to_player

PLAN_HOURS = 12  # MLWF_Plan.PLAN_HOURS
NEEDS = ('fact_surv_self_', 'fact_surv_hungry')  # what the Survival part sees on someone: hunger, cold, wounds, illness
NOTES = (game_names.FACT_PARTY_WAITED, game_names.FACT_PARTY_BACK, game_names.FACT_PARTY_TOGETHER, game_names.FACT_PARTY_GROWN,
         game_names.FACT_PARTY_LOYALTY)
PART = re.compile(r'^(?P<plan>.*) \((?P<name>[^():]+): (?P<part>[^()]+)\)$', re.S)


def _state(npc: dict, facts: dict) -> str:
    if characters._int(npc.get('dead')) > 0:
        return 'Dead'
    return 'Waiting for you' if game_names.FACT_PARTY_WAITED in facts else 'With you'


def companion(site, world: str, npc: dict) -> dict:
    name, player, rows = str(npc['name']), site.player(world), site.facts(npc)
    facts = {f['key']: f['text'] for f in rows}
    needs = [to_player(f['text'], player, name) for f in rows if f['key'].startswith(NEEDS)]
    note = next((to_player(facts[key], player, name) for key in NOTES if key in facts), None)
    planned = plan_part(npc)
    return {'id': site.id_of(world, name, npc.get('ref_id')) or '', 'name': name, 'state': _state(npc, facts),
            'fights': to_player(planned[1], player).capitalize() if planned else None, 'note': needs[0] if needs else note,
            'bad': bool(needs), 'needs': needs, 'orders': to_player(facts.get(game_names.FACT_PARTY_ORDERS, ''), player, name) or None}


def plan_part(npc: dict) -> tuple[float, str, str] | None:
    """(game day it was agreed, their part, the plan) of a plan that is still on; the file has "start|end|text"."""
    start, _, rest = str(npc.get('battle_plan') or '').partition('|')
    end, _, text = rest.partition('|')
    found = PART.match(text.strip())
    try:
        return (float(start), found['part'], found['plan']) if found and float(end) <= 0 else None
    except ValueError:
        return None


def _now() -> float:
    day = lw_state._read(game_names.WORLD).get('day')
    return day if isinstance(day, (int, float)) else lw_state.load_today() or 0


def plan(site, world: str, npcs: list[dict]) -> dict:
    """{plan: [{name, part}], plan_ends, plan_text}; empty once its hours are over."""
    parts = [(n, found) for n in npcs if (found := plan_part(n)) and _now() - found[0] < PLAN_HOURS / 24]
    if not parts:
        return {'plan': [], 'plan_ends': None, 'plan_text': None}
    left = max(1, round(PLAN_HOURS - 24 * max(0.0, _now() - min(found[0] for _, found in parts))))
    player = site.player(world)
    rows = [{'id': str(n.get('base_id') or n['name']), 'name': n['name'], 'part': to_player(found[1], player)} for n, found in parts]
    return {'plan': rows, 'plan_ends': f"After the next big fight, or in {left} hour{'' if left == 1 else 's'}",
            'plan_text': to_player(parts[0][1][2], player)}


def add(router, site) -> None:
    @router.get('/companions')
    def companions(world: str = ''):
        world = site.world(world)
        npcs = [n for n in site.npcs(world) if is_companion(n)]
        return {'items': [companion(site, world, n) for n in npcs], **plan(site, world, npcs)}
