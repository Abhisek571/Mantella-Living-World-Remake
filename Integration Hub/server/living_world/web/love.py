"""Love and family: partners, weddings and outings from M.A.R.A.S and the game, and how everyone the game rates stands with
the player. Nothing here comes from a talk alone."""
from .. import action_filter, characters, game_names
from .people import standing
from .words import to_player

ABOUT_LOVE = (game_names.FACT_WEDDING, game_names.FACT_WEDDING_PLAN, 'fact_maras_band', 'fact_maras_household', 'fact_maras_rank_change',
              'fact_maras_anniversary', 'fact_maras_left_behind')
OUTING, CHILD = game_names.FACT_OUTING, 'fact_maras_adopted'
PARTNERS = ('married', 'engaged', 'eloped', 'dating', 'lover')


def line(site, world: str, npc: dict, text: str, tone: str | None, key: str = 'love') -> dict:
    return {'id': f"{npc.get('base_id') or npc['name']}-{key}", 'name': str(npc['name']), 'text': text, 'tone': tone,
            'person_id': site.id_of(world, npc['name'], npc.get('ref_id'))}


def _partner(site, world: str, npc: dict) -> dict:
    facts = {f['key']: f['text'] for f in site.facts(npc, game_names.MARAS_FACTS)}
    said = [to_player(facts[key], site.player(world)) for key in ABOUT_LOVE if key in facts]
    tone = 'bad' if characters._int(npc.get('mrb_standing_down')) > 0 or characters._int(npc.get('dead')) > 0 else 'good'
    return line(site, world, npc, '. '.join(t.rstrip('.') for t in [standing(npc)[0], *said]), tone)


def _told(site, world: str, npcs: list[dict], prefix: str) -> list[dict]:
    """One line for everyone with a fact of this kind."""
    player = site.player(world)
    return [line(site, world, n, to_player(f['text'], player, str(n['name'])), None, f['key']) for n in npcs for f in site.facts(n, prefix)]


def outings(site, world: str, npcs: list[dict]) -> list[dict]:
    return _told(site, world, npcs, OUTING)


def add(router, site) -> None:
    @router.get('/love')
    def love(world: str = ''):
        world = site.world(world)
        npcs, installed = site.npcs(world), site.installed()
        partners = [n for n in npcs if action_filter.adult(n) and characters.player_kind(n, installed) in PARTNERS]
        rated = [(n, *standing(n)) for n in npcs if n not in partners]
        return {'partners': [_partner(site, world, n) for n in partners], 'outings': outings(site, world, npcs),
                'family': _told(site, world, npcs, CHILD),
                'standing': [line(site, world, n, text, tone) for n, text, tone in rated if text]}
