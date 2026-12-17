"""One NPC, or every NPC of one save, forgets the player. The files move to a dated backup folder; nothing is deleted."""
import os

from .. import memory_ui
from .http import bad, not_possible
from .site import need_store

BACKUPS = 'living_world_memory_removed'


def counts(site, world: str) -> dict:
    npcs, memories = memory_ui.save_counts(site.conversations, world) if world else (0, 0)
    return {'npcs': npcs, 'memories': memories}


def _in_use(error: OSError):
    return not_possible(f'Not everything could be moved ({error.strerror}). Close Skyrim, then try again.')


def wipe_one(site, world: str, person: str) -> dict:
    ctx, backups = site.person(world, person, change=True), os.path.join(site.data_folder, BACKUPS)
    need_store(ctx)
    try:
        done = memory_ui.reset_memory(ctx.store, ctx.name, ctx.ref, backups)
    except OSError as e:
        raise _in_use(e) from e
    if not done:
        raise not_possible(f'{ctx.name} has no memories in this save.')
    site.forget_people()
    return {'folder': backups}


def wipe(site, world: str) -> dict:
    """{npcs, memories, folder}: what was moved, and where to."""
    moved, backups = counts(site, world), os.path.join(site.data_folder, BACKUPS)
    if not moved['npcs']:
        raise not_possible('There are no memories in this save.')
    try:
        memory_ui.purge_save(site.conversations, world, backups)
    except OSError as e:
        raise _in_use(e) from e
    # an empty place for new memories: the page then still counts this save as the newest, instead of turning to another
    os.makedirs(os.path.join(site.conversations, world, 'living_world'), exist_ok=True)
    site.forget_people()
    return dict(moved, folder=backups)


def add(router, site) -> None:
    @router.delete('/people/{person}/memories')
    def forget_you(person: str, world: str = ''):
        with site.writing:
            return wipe_one(site, site.world(world), person)

    @router.get('/memories/all')
    def how_many(world: str = ''):
        return counts(site, site.world(world))

    @router.delete('/memories/all')
    def forget_all(world: str = ''):
        if not world:  # never a guess: the newest save can change between looking and wiping
            raise bad('Say which save to wipe.')
        with site.writing:
            return wipe(site, site.world(world))
