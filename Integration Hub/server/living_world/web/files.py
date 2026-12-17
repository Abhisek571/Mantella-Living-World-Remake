"""The built page: the files in web/static, with index.html for every address the page itself knows."""
import mimetypes
import os
from pathlib import Path

from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse

from .http import ROOT

STATIC = Path(os.path.dirname(os.path.abspath(__file__))) / 'static'
INDEX = 'index.html'
NOT_BUILT = 'The Living World page is not installed here: its files (web/static) are missing.'
# Windows takes these from the registry, where another program may have changed them; a script with a wrong type never runs
TYPES = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.svg': 'image/svg+xml',
         '.json': 'application/json', '.woff2': 'font/woff2'}
# No other site may show the page in a frame and have the player click in it
HEADERS = {'X-Frame-Options': 'SAMEORIGIN', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-cache'}


def page_file(rest: str, folder: Path) -> Path | None:
    """The file for an address under /living-world/, the index page for any other, None when nothing is built."""
    index = folder / INDEX
    if not index.is_file():
        return None
    found = (folder / rest).resolve()
    inside = found.is_relative_to(folder.resolve())
    return found if inside and found.is_file() else index


def add(app) -> None:
    @app.get(ROOT, include_in_schema=False)
    def to_page():
        return RedirectResponse(ROOT + '/')

    @app.get(ROOT + '/{rest:path}', include_in_schema=False)
    def page(rest: str):
        file = page_file(rest, STATIC)
        if file is None:
            return PlainTextResponse(NOT_BUILT, status_code=404)
        kind = TYPES.get(file.suffix.lower()) or mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
        return FileResponse(file, media_type=kind, headers=HEADERS)
