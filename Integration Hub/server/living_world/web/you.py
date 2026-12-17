"""You: how people see the player. What their reputation is, what others can see on them, and how far their name goes."""
from .. import characters, game_names, npc_block, reputation, ui_overrides, world_note, worldlog
from . import news
from .words import to_player

# the Survival part writes these for everyone who sees the player
SEEN = ('fact_surv_player_', game_names.FACT_SEES_VAMPIRE, 'fact_surv_v_signs', game_names.FACT_SEES_WEREWOLF)


def _line(key: str, name: str, text: str, tone: str | None = None) -> dict:
    return {'id': key, 'name': name, 'text': text[:1].upper() + text[1:], 'tone': tone, 'person_id': None}


def _seen_on_player(site, world: str) -> list[dict]:
    """Hunger, cold, wounds, illness, vampirism: what those who saw the player last were told."""
    player = site.player(world)
    found = {to_player(f['text'], player): None for n in site.npcs(world) for f in site.facts(n) if f['key'].startswith(SEEN)}
    return [_line(f'seen-{n}', 'NPCs can see', text, 'soon') for n, text in enumerate(found)]


def _reputation(site, world: str) -> list[dict]:
    """What the news says about the player, where it has reached (reputation.beliefs)."""
    said = [to_player(f'the player {belief}', '') for belief in reputation.beliefs(news.events(site, world), 'you')]
    return [_line(f'said-{n}', 'NPCs say', text, None if 'dragon' in text else 'bad') for n, text in enumerate(said)]


def _deeds(site, world: str) -> list[dict]:
    """The great deeds people speak of (World's events)."""
    rows = site.game_world(world).get('events')
    return [_line(f"deed-{e.get('id') or n}", 'NPCs know', to_player(e['text'].strip(), site.player(world)), 'good')
            for n, e in enumerate(rows if isinstance(rows, list) else []) if isinstance(e, dict) and isinstance(e.get('text'), str) and e['text'].strip()]


def _hood(site, world: str) -> list[dict]:
    if not site.live(world) or not npc_block.face_hidden():
        return []
    return [_line('hood', 'Your face', 'A hood hides it. Only those who know you well see who you are')]


def _fame_words(fame: int) -> str:
    if fame >= world_note.FAMOUS:
        return 'Famous'
    if fame >= world_note.KNOWN:
        return 'Well known'
    return 'Your name has come up' if fame >= world_note.HEARD else 'A stranger'


def places(site, world: str) -> list[dict]:
    """How well the player is known in each hold; nothing without the World part."""
    found = site.game_world(world)
    if not isinstance(found.get('fame'), dict):
        return []
    thane, rows = found.get('thane'), []
    for hold in characters.HOLDS:
        fame, gold = world_note._number(found['fame'], hold), world_note._number(found.get('bounty'), hold)
        is_thane = bool(thane.get(hold)) if isinstance(thane, dict) else hold in thane if isinstance(thane, list) else False
        words = ('Thane. ' if is_thane else '') + _fame_words(fame) + (f'. {gold:,} gold bounty' if gold else '')
        tone = 'bad' if gold else 'good' if is_thane or fame >= world_note.KNOWN else None
        name = worldlog.hold_text(hold)
        rows.append(_line(f'hold-{hold}', name[:1].upper() + name[1:], words, tone))
    return rows


def add(router, site) -> None:
    @router.get('/you')
    def you(world: str = ''):
        world = site.world(world)
        items = _hood(site, world) + _seen_on_player(site, world) + _deeds(site, world) + _reputation(site, world)
        return {'name': site.player(world) if world else None, 'items': items, 'places': places(site, world),
                'description': ui_overrides.player_description(site.config) or None}
