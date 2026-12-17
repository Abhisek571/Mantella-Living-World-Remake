"""What every call of the page shares: who may call, errors as {"error": sentence}, and lists in pages."""
import logging
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

logger = logging.getLogger('Mantella')

ROOT = '/living-world'
API = ROOT + '/api'
THIS_PC = ('localhost', '127.0.0.1')
CHANGES = ('POST', 'PUT', 'PATCH', 'DELETE')
JSON_TYPE = 'application/json'
DEFAULT_SIZE = 20
MOST_PER_PAGE = 500
NO_STORE = {'Cache-Control': 'no-store'}


class ApiError(Exception):
    """A call that cannot be done, in words for the player."""

    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status, self.text = status, text


def bad(text: str) -> ApiError:
    return ApiError(400, text)


def missing(text: str) -> ApiError:
    return ApiError(404, text)


def not_possible(text: str) -> ApiError:
    return ApiError(409, text)


def _host(address: str) -> str:
    """The host of "http://localhost:4999" or "localhost:4999"; '' when there is none to read."""
    try:
        return (urlsplit(address if '//' in address else '//' + address).hostname or '').lower()
    except ValueError:
        return ''


def check_caller(request: Request) -> None:
    """Only pages of this PC may call, and changes must be JSON: another site open in the same browser can then neither
    read the player's data nor change it (it cannot send JSON here without asking first)."""
    origin = request.headers.get('origin')
    if _host(request.headers.get('host', '')) not in THIS_PC or (origin is not None and _host(origin) not in THIS_PC):
        raise ApiError(403, 'Only this PC may use this page.')
    kind = request.headers.get('content-type', '').split(';')[0].strip().lower()
    if request.method in CHANGES and kind != JSON_TYPE:
        raise ApiError(415, 'Changes must be sent as JSON.')


def error_answer(status: int, text: str) -> JSONResponse:
    return JSONResponse({'error': text}, status_code=status, headers=NO_STORE)


def _bad_input(error: RequestValidationError) -> str:
    """The first thing wrong with a call. Only the name of the field: what was sent may be a key."""
    where = [str(part) for part in error.errors()[0].get('loc', ()) if part not in ('query', 'body', 'path')]
    return f"This value does not fit: {where[-1]}." if where and not where[-1].isdigit() else 'The call could not be read as JSON.'


class ApiRoute(APIRoute):
    """Checks the caller and turns every error into {"error": sentence}, for our own routes only: Mantella's keep
    theirs."""

    def get_route_handler(self):
        answer = super().get_route_handler()

        async def checked(request: Request):
            try:
                check_caller(request)
                response = await answer(request)
                response.headers.update(NO_STORE)
                return response
            except ApiError as e:
                return error_answer(e.status, e.text)
            except RequestValidationError as e:
                return error_answer(400, _bad_input(e))
            except HTTPException as e:
                return error_answer(e.status_code, str(e.detail))
            except Exception:  # the outer edge of the page: logged, and one broken page never stops the others
                logger.exception(f"Living World: the page's call {request.method} {request.url.path} failed")
                return error_answer(500, "That did not work. Mantella's log says why.")
        return checked


def refuse_unknown(router) -> None:
    @router.api_route('/{rest:path}', methods=['GET', *CHANGES])
    def unknown(rest: str):
        raise missing('There is no such call.')


def paged(rows: list, page: int, size: int, **extra) -> dict:
    """One page of rows as {items, total}, with anything else the page shows beside the list."""
    size = min(max(1, size), MOST_PER_PAGE)
    start = (max(1, page) - 1) * size
    return {'items': rows[start:start + size], 'total': len(rows), **extra}


def has_words(q: str, *texts) -> bool:
    """Every word of q is somewhere in the texts (an empty q fits everything)."""
    everything = ' '.join(str(t or '') for t in texts).lower()
    return all(word in everything for word in q.lower().split())


def text_of(body: dict, name: str, default: str | None = None) -> str:
    """A text field of a JSON body; default (None: it must be there) when it is missing."""
    value = body.get(name, default)
    if not isinstance(value, str):
        raise bad(f'This value must be a text: {name}.')
    return value


def flag_of(body: dict, name: str) -> bool:
    value = body.get(name)
    if not isinstance(value, bool):
        raise bad(f'This value must be true or false: {name}.')
    return value
