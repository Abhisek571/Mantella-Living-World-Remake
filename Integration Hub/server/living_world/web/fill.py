"""Fill everything: one request to the AI model turns notes, or a follower's mod page, into a draft of the whole Edit form.
Nothing is saved here: the page puts the draft in the form and the player saves it."""
from fastapi import Body

from .. import awareness, fill_all, npc_page_ui
from . import ask
from .http import not_possible, text_of


def _levels(found: dict | None) -> dict:
    if not found:
        return {}
    return {'levels': {**found['areas'], **found['topics']},
            'levels_like': found['template'] if found['template'] in awareness.TEMPLATES else ''}


def as_form(draft: dict) -> dict:
    """The draft by the form's own fields, only those it says something about."""
    background = draft['background']
    fields = {'bio': draft['bio'], 'voice': draft['voice'], **{k: background[k] for k in ('race', 'sex', 'role', 'religion', 'values')},
              'always_true': draft['facts'] + [npc_page_ui.KNOWS_PREFIX + line for line in draft['knows']]}
    return {**{name: value for name, value in fields.items() if value}, **_levels(draft['knowledge'])}


def add(router, site) -> None:
    @router.post('/people/{person}/fill')
    def fill(person: str, world: str = '', body: dict = Body(...)):
        ctx, notes = site.person(site.world(world), person), text_of(body, 'notes', '')
        _, ready, _ = npc_page_ui.fill_check(ctx, ask.asker, notes)
        if not ready:
            raise not_possible('Paste their mod page or write a few notes first.')
        draft, said = npc_page_ui.fill_run(ctx, ask.asker(site, fill_all.MAX_REPLY_TOKENS), notes)
        if draft is None:
            raise not_possible(said.replace('Press Fill everything again', 'Try again'))
        return {'fields': as_form(draft), 'assumed': draft['assumed'] or None}
