"""The page of Living World on Mantella Remake: a JSON API at /living-world/api and the built page at /living-world/.

register_routes(app, config, game_fn) adds both to Mantella's own FastAPI app. Every module here answers one page of it;
the facts come from the functions the rest of this package already has. Reading never changes a file."""
from fastapi import APIRouter

from . import (companions, deals, files, fill, history, launch, limits, lore, love, memories, mod_voices, moments, news, own, people, player, prompt,
               services, settings_api, state, switches, today, versions, wipe, you)
from .http import API, ApiRoute, refuse_unknown
from .site import Site

PAGES = (state, today, people, history, memories, own, mod_voices, versions, fill, prompt, companions, love, deals, news, lore, moments, wipe,
         you, player, switches, limits, settings_api, services)


def register_routes(app, config, game_fn) -> None:
    """app: Mantella's FastAPI app. config: its ConfigLoader. game_fn: answers its GameStateManager, or None before the
    game has connected."""
    site = Site(config, game_fn)
    router = APIRouter(prefix=API, route_class=ApiRoute, include_in_schema=False)
    for page in PAGES:
        page.add(router, site)
    refuse_unknown(router)  # last: a wrong address under the API gets an answer in JSON, never the page
    app.include_router(router)
    files.add(app)
    launch.open_instead_of_mantella(config)
