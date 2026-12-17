"""The player's own version of someone: their text and voice (Mantella's character_overrides) and what they always are
(Living World's own file), for every save. An empty field keeps what Mantella and the game have."""
from fastapi import Body

from .. import awareness, bio_evolve, characters, npc_page_ui, ui_overrides
from . import overrides
from .http import bad, flag_of, not_possible, text_of
from .site import need_store

TEXTS = ('bio', 'values', 'voice', 'race', 'sex', 'age', 'role', 'religion', 'war_side', 'likes', 'dislikes', 'levels_like')
SLOTS = ('war_side', 'likes', 'dislikes')  # boxes of the character sheet; religion and values have a place of their own
OTHER = ('always_true', 'talks_may_change', 'levels')
IN_THIS_SAVE = {'now': 'text', 'told_others': 'others'}  # field -> the same in bio_evolve; kept in the save, not for every one
TELLS = ('original', 'id', 'name', 'choices', 'levels_now', 'met')  # what the answer holds beside the fields
LEVELS = (*awareness.AREAS, *awareness.TOPICS)
MANTELLA_FIELDS = ('bio', 'voice')
LEVEL_FIELDS = ('levels_like', 'levels')


def _age_choices() -> list[str]:
    return [a for a in characters.LOCKED_CHOICES['age_group'] if a]


def _flat(found: dict) -> dict:
    """{'village': 4, ..., 'wilds': 2}"""
    return {**found['areas'], **found['topics']}


def _levels(ctx) -> dict:
    """levels: the player's own, None while they come from who the NPC is. levels_now: those in use either way."""
    key = npc_page_ui.awareness_key(ctx)
    saved, used = awareness.get(key), awareness.levels_for(key, None, ctx.speaker)
    mine = saved is not None and saved.get('source') == 'user'
    return {'levels_like': saved['template'] if mine else '', 'levels': _flat(saved) if mine else None, 'levels_now': _flat(used)}


def sheet_fields(entry: dict) -> dict:
    """The form's fields that a character sheet holds."""
    locked, pinned = entry.get('locked') or {}, entry.get('pinned') or {}
    return {'always_true': characters.custom_lines(entry.get('custom', '')),
            'race': locked.get('race', ''), 'sex': locked.get('sex', ''), 'age': locked.get('age_group', ''), 'role': pinned.get('role', ''),
            **{name: characters.slot_value(entry, name) for name in ('values', 'religion', *SLOTS)},
            'talks_may_change': not set(characters.SHEET_SLOTS) <= set(entry.get('locks') or [])}


def _in_this_save(ctx) -> dict:
    """now: their situation as they believe it. told_others: what others who know them are told about them."""
    state = bio_evolve.load(ctx.store, ctx.name, ctx.ref) if ctx.store is not None else {}
    return {'met': ctx.store is not None, **{name: state.get(key, '') for name, key in IN_THIS_SAVE.items()}}


def view(site, ctx) -> dict:
    cells = overrides.own_cells(site.overrides, ctx.row)
    base = next((r for r in ui_overrides._base_rows(site.csv) if ui_overrides._same(r, ctx.row)), {})
    return {'id': ctx.p['id'], 'name': ctx.name, 'bio': cells.get('bio', ''),
            'voice': cells.get(overrides.VOICE_CELL) or cells.get('voice_model', ''),
            **sheet_fields(ctx.sheet_entry()), **_levels(ctx), **_in_this_save(ctx),
            'original': {'bio': base.get('bio') or None, 'voice': base.get('voice_model') or None},
            'choices': {'age': _age_choices(), 'levels_like': list(awareness.TEMPLATES),
                        'levels_of': {name: _flat(levels) for name, levels in awareness.TEMPLATES.items()}}}


def _levels_of(body: dict) -> dict | None:
    """Every level from 1 to 5, or None: back to who they are."""
    found = body['levels']
    if found is None:
        return None
    fits = lambda n: isinstance(n, int) and not isinstance(n, bool) and awareness.MIN_LEVEL <= n <= awareness.MAX_LEVEL
    if not isinstance(found, dict) or set(found) != set(LEVELS) or not all(fits(n) for n in found.values()):
        raise bad(f'Knowledge needs a level from {awareness.MIN_LEVEL} to {awareness.MAX_LEVEL} for each of: {", ".join(LEVELS)}.')
    return found


def check(body: dict) -> dict:
    """The fields to change, each of the right kind; anything the page does not know is refused."""
    unknown = [k for k in body if k not in (*TEXTS, *OTHER, *IN_THIS_SAVE, *TELLS)]
    if unknown:
        raise bad(f'There is no field called {unknown[0]}.')
    found = {name: text_of(body, name).strip() for name in (*TEXTS, *IN_THIS_SAVE) if name in body}
    if 'always_true' in body:
        lines = body['always_true']
        if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
            raise bad('What is always true must be a list of texts.')
        found['always_true'] = [' '.join(line.split()) for line in lines if line.strip()]
    if 'talks_may_change' in body:
        found['talks_may_change'] = flag_of(body, 'talks_may_change')
    if 'levels' in body:
        found['levels'] = _levels_of(body)
    if found.get('age') and found['age'].lower() not in _age_choices():
        raise bad(f"Age is one of: {', '.join(_age_choices())}.")
    if found.get('levels_like') and found['levels_like'] not in awareness.TEMPLATES:
        raise bad(f"Knows as much as is one of: {', '.join(awareness.TEMPLATES)}.")
    return found


def _save_background(ctx, now: dict, wanted: dict) -> None:
    """Everything but bio, voice and knowledge, through the Hub's own saving (it keeps what the page does not show)."""
    entry = ctx.entry()
    slots = {name: wanted[name] for name in SLOTS if name in wanted}
    may_change, locks = wanted.get('talks_may_change', now['talks_may_change']), entry.get('locks') or []
    if may_change != now['talks_may_change']:
        locks = [] if may_change else characters.SHEET_SLOTS
    merged = dict(now, **wanted)
    sheet = {'age_group': merged['age'], 'slots': slots, 'locks': {slot: slot in locks for slot in characters.SHEET_SLOTS}}
    world = npc_page_ui.lw_state.load_world()
    npc_page_ui.save_background(
        ctx, merged['race'], merged['sex'], merged['role'], bool(merged['role']), merged['religion'], merged['values'],
        characters.stance_rows(ctx.sheet_entry(), ctx.speaker, world), '\n'.join(merged['always_true']),
        [bool((entry.get('flags') or {}).get(key)) for key in characters.FLAG_KEYS], sheet)


def _save_levels(ctx, template: str, levels: dict | None) -> None:
    """levels win over the template they started from; without either they come from who the NPC is again."""
    key = npc_page_ui.awareness_key(ctx)
    if levels is None and not template:
        awareness.remove(key)
        return
    levels = levels or _flat(awareness.TEMPLATES[template])
    awareness.save(key, {'template': template, 'areas': {k: levels[k] for k in awareness.AREAS},
                         'topics': {k: levels[k] for k in awareness.TOPICS}}, 'user')


def _save_in_this_save(ctx, changed: dict) -> None:
    need_store(ctx)
    bio_evolve.edit(ctx.store, ctx.name, ctx.ref, **{IN_THIS_SAVE[name]: text for name, text in changed.items()})


def save(site, world: str, person: str, body: dict) -> dict:
    wanted, ctx = check(body), site.person(world, person, change=True)
    now = view(site, ctx)
    changed = {k: v for k, v in wanted.items() if v != now[k]}
    if any(k in changed for k in MANTELLA_FIELDS):
        _save_mantella(site, ctx, changed.get('bio', now['bio']), changed.get('voice', now['voice']))
    if any(k not in (*MANTELLA_FIELDS, *LEVEL_FIELDS, *IN_THIS_SAVE) for k in changed):
        _save_background(ctx, now, changed)
    if any(k in changed for k in LEVEL_FIELDS):
        _save_levels(ctx, wanted.get('levels_like', now['levels_like']), wanted.get('levels'))
    if any(k in changed for k in IN_THIS_SAVE):
        _save_in_this_save(ctx, {k: v for k, v in changed.items() if k in IN_THIS_SAVE})
    site.forget_people()
    return view(site, site.person(world, person, change=True))


def _save_mantella(site, ctx, bio: str, voice: str) -> None:
    try:
        overrides.save(site.overrides, site.csv, ctx.row, bio, voice)
    except OSError as e:
        raise not_possible(f'{ctx.name} could not be saved ({e.strerror}). Another program may be using the file.') from e
    ui_overrides.request_reload(site.config)  # used from the next conversation


def reset(site, world: str, person: str) -> dict:
    """Back to the original: text, voice, what is always true and what they know. Their memories stay."""
    ctx = site.person(world, person, change=True)
    if overrides.remove(site.overrides, ctx.row):
        ui_overrides.request_reload(site.config)
    npc_page_ui.reset_background(ctx)
    awareness.remove(npc_page_ui.awareness_key(ctx))
    site.forget_people()
    gone = not any(p['id'] == person for p in site.people(world))  # someone the player added, who has no memories yet
    return {'id': person, 'gone': True} if gone else view(site, site.person(world, person, change=True))


def add(router, site) -> None:
    @router.get('/people/{person}/own')
    def own(person: str, world: str = ''):
        return view(site, site.person(site.world(world), person))

    @router.put('/people/{person}/own')
    def save_own(person: str, world: str = '', body: dict = Body(...)):
        with site.writing:
            return save(site, site.world(world), person, body)

    @router.delete('/people/{person}/own')
    def reset_own(person: str, world: str = ''):
        with site.writing:
            return reset(site, site.world(world), person)
