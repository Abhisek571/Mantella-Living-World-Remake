"""NPCs from the player's mods for "Set up an NPC": the look through the enabled plugins (living_world.mod_npcs) and,
for each NPC found, whether the player already wrote an override for that exact NPC."""
import os

from .. import mod_npcs, ui_overrides
from .http import bad, not_possible


def _override_rows(folder: str) -> list[dict]:
    """Every override row of the player's files, read once per answer."""
    try:
        names = sorted(n for n in os.listdir(folder) if n.lower().endswith('.csv'))
    except OSError:
        names = []  # no overrides folder yet: nobody has an override
    rows = [r for n in names for r in ui_overrides.csv_rows(os.path.join(folder, n))]
    return rows + list(ui_overrides._override_rows(folder))


def known_ids(csv_path: str) -> set:
    """{(name, id tail)} of the NPCs in Mantella's own list: they are not mod NPCs."""
    return {(str(r.get('name') or '').lower(), mod_npcs.id_tail(r.get('base_id', ''))) for r in ui_overrides._base_rows(csv_path)}


def answer(site, world: str) -> dict:
    state = mod_npcs.SCAN.status()
    result = state.pop('result') or {}
    items = []
    if result:
        known = {str(r.get('name') or '').strip().lower() for r in ui_overrides._base_rows(site.csv)}
        items = mod_npcs.mark_overrides(result['items'], _override_rows(site.overrides), known, lambda name: site.id_of(world, name))
    return dict(state, plugins=result.get('plugins', 0), unnamed_plugins=result.get('unnamed_plugins', []), items=items)


def add(router, site) -> None:
    @router.get('/mod-npcs')
    def mod_npcs_now(world: str = ''):
        return answer(site, site.world(world))

    @router.post('/mod-npcs/search')
    def search(world: str = ''):
        where = ui_overrides.mod_facts_where()
        if where.get('error'):
            raise bad(where['error'])
        if not mod_npcs.SCAN.start(where, known_ids(site.csv)):
            raise not_possible('Your mods are already being looked through. Wait for it to finish.')
        return answer(site, site.world(world))
