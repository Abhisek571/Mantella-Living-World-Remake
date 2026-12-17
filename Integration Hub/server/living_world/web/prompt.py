"""What the AI model gets about one person, part by part."""
from .. import bio_optimise, npc_block
from . import overrides

TITLES = {'Background and Now': 'Who they are and how things stand', 'Personality': 'Their text', 'Memories': 'What they remember',
          'Commands': 'Absolute commands'}


def parts(site, world: str, person: str) -> list[dict]:
    ctx = site.person(world, person)
    bio = overrides.own_cells(site.overrides, ctx.row).get('bio') or ctx.row.get('bio') or ''
    found = npc_block.preview(ctx.store, ctx.name, ctx.ref, bio=bio_optimise.used_bio(ctx.name, bio), speaker=ctx.speaker,
                              player=ctx.player, world=site.game_world(world))
    return [{'title': TITLES.get(name, name), 'text': text} for name, text in found['sections']]


def add(router, site) -> None:
    @router.get('/people/{person}/prompt')
    def prompt(person: str, world: str = ''):
        return parts(site, site.world(world), person)
