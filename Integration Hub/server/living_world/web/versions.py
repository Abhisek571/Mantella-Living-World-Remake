"""Versions of an NPC: the original, the one in use, and those the player kept under a name (bio and background). Picking
one only fills the form; nothing is in use until it is saved."""
import os

from fastapi import Body

from .. import npc_page_ui, ui_overrides
from . import overrides, own
from .http import bad, missing, text_of

FILE = 'living_world_npc_presets.json'


def _file(site) -> str:
    return npc_page_ui.PRESETS or os.path.join(site.data_folder, FILE)


def _bios(site, ctx) -> tuple[str, str]:
    """(the original bio, the player's own one that is saved now or '')"""
    return ui_overrides.default_bio(ctx.row, site.csv), overrides.own_cells(site.overrides, ctx.row).get('bio', '')


def _kept(path: str, row: dict, name: str, bio: str) -> dict:
    profile = ui_overrides.npc_preset_profile(path, row, name)
    return {'id': name, 'name': name.removesuffix(ui_overrides.ANY_NPC), 'mine': True,
            'fields': {'bio': bio, **(own.sheet_fields(profile) if profile else {})}}


def view(site, ctx) -> dict:
    path, (original, mine) = _file(site), _bios(site, ctx)
    kept = ui_overrides.npc_presets(path, ctx.row)
    items = [{'id': ui_overrides.DEFAULT_VERSION, 'name': 'Original', 'mine': False, 'fields': {'bio': ''}}] if original.strip() else []
    items += [_kept(path, ctx.row, name, bio) for name, bio in kept.items()]
    active = ui_overrides.matching_preset(mine, kept) if mine else ui_overrides.DEFAULT_VERSION if original.strip() else None
    return {'items': items, 'active': active}


def keep(site, ctx, name: str) -> dict:
    """What is saved for this NPC now, under a name."""
    original, mine = _bios(site, ctx)
    if not (mine or original).strip():
        raise bad('Write and save a bio first.')
    problem = ui_overrides.save_npc_preset(_file(site), ctx.row, name, mine or original, ctx.entry() or None)
    if problem:
        raise bad(problem.replace('the override preset', 'it'))
    return view(site, ctx)


def delete(site, ctx, name: str) -> dict:
    if not ui_overrides.delete_npc_preset(_file(site), ctx.row, name):
        raise missing('That is not one of your versions.')
    return view(site, ctx)


def add(router, site) -> None:
    @router.get('/people/{person}/versions')
    def versions(person: str, world: str = ''):
        return view(site, site.person(site.world(world), person))

    @router.post('/people/{person}/versions')
    def new_version(person: str, world: str = '', body: dict = Body(...)):
        with site.writing:
            return keep(site, site.person(site.world(world), person), text_of(body, 'name'))

    @router.delete('/people/{person}/versions/{version}')
    def old_version(person: str, version: str, world: str = ''):
        with site.writing:
            return delete(site, site.person(site.world(world), person), version)
