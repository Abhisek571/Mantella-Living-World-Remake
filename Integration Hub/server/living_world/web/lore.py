"""The player's own facts about the world that people know (the Knowledge part's world knowledge, its own packs only)."""
import logging
import re
from importlib import import_module

from fastapi import Body

from .http import bad, has_words, missing, not_possible, paged, text_of
from .people import _knowledge

logger = logging.getLogger('Mantella')

PACK = 'My knowledge'  # the pack a new fact goes into
EVERYONE, COMPANIONS = 'Everyone', 'Your companions'
WORDS_FOR_ALL = ('', 'everyone', 'everybody', 'anyone', 'all')
WORDS_FOR_COMPANIONS = ('your companions', 'my companions', 'companions', 'followers', 'my followers')
NO_PART = 'This needs the Knowledge part of Living World.'


def packs_module():
    """The Knowledge part's world_knowledge, or None."""
    package = _knowledge()
    return import_module(package.__name__ + '.world_knowledge') if package else None


def needed():
    found = packs_module()
    if found is None:
        raise not_possible(NO_PART)
    return found


def conditions(wk, who: str) -> str:
    """Who knows it, as the part's condition text: "The Rift" is a hold, "Riverwood" a place. Refused when it is neither."""
    low = who.strip().lower()
    if low in WORDS_FOR_ALL:
        return ''
    if low in WORDS_FOR_COMPANIONS:
        return 'faction: follower'
    if ':' in low:
        return who.strip()  # the part's own words, as "faction: guard and hold: Whiterun"
    place = re.sub(r'^(?:people|everyone) (?:in|of|from) ', '', who.strip(), flags=re.I)
    table = wk.K.places()
    if place.lower() in table and not place.lower().endswith('hold') and place.lower() not in (h.lower() for h in wk.K.HOLDS):
        return f'location: {place}'
    hold = wk.K.norm_hold(place)
    if hold:
        return f'hold: {hold}'
    raise bad(f'There is no place called {place[:60]}. Write a hold, a town, "everyone" or "your companions".')


def who_words(wk, entry: dict) -> str:
    cond = entry.get('conditions')
    if not cond:
        return EVERYONE
    if len(cond) == 1:
        (key, value), = cond.items()
        if key in ('hold', 'location'):
            return f'People in {value}'
        if key == 'faction' and str(value).lower() == 'follower':
            return COMPANIONS
    return wk.conditions_text(cond)


def entries(wk) -> list[dict]:
    """Newest first. Packs that come from a mod are theirs: not shown here."""
    rows = [{'id': f"{pack['id']}.{e['id']}", 'text': e['text'], 'who': who_words(wk, e), 'on': bool(e.get('enabled', True))}
            for pack in wk.load_packs() if wk.editable(pack) for e in pack['entries']]
    return rows[::-1]


def find(wk, wanted: str) -> tuple[dict, dict]:
    pack_id, _, entry_id = wanted.rpartition('.')
    pack = wk.find_pack(wk.load_packs(), pack_id)
    entry = next((e for e in pack['entries'] if e['id'] == entry_id), None) if pack and wk.editable(pack) else None
    if entry is None:
        raise missing('That fact is gone.')
    return pack, entry


def own_pack(wk) -> dict:
    return next((p for p in wk.load_packs() if wk.editable(p) and p['name'] == PACK), None) or wk.new_pack(PACK)


def _save(wk, pack: dict, entry: dict | None, text: str, cond: str) -> dict:
    """entry None: a new fact. What the page does not show (when it comes up, its keywords) is kept."""
    old = entry or {}
    try:
        saved, problems = wk.save_entry(pack, old.get('id'), text, old.get('mode', 'always'), old.get('keywords') or [], cond,
                                        old.get('enabled', True))
    except OSError as e:
        logger.warning(f"Living World: the player's fact could not be saved ({e})")
        raise not_possible('That could not be saved. Another program may be using the file.') from e
    if saved is None:
        raise bad('That does not work: ' + '; '.join(problems) + '.')
    tell_game(wk)
    _, entry = find(wk, f"{pack['id']}.{saved}")
    return {'id': f"{pack['id']}.{saved}", 'text': entry['text'], 'who': who_words(wk, entry), 'on': bool(entry.get('enabled', True))}


def tell_game(wk) -> None:
    """The game checks quests and factions the facts ask for."""
    import_module(wk.__name__.rpartition('.')[0] + '.hookup').write_checks()


def _text(body: dict, default=None) -> str:
    text = text_of(body, 'text', default).strip()
    if not text:
        raise bad('Write what people should know.')
    return text


def add(router, site) -> None:
    @router.get('/lore')
    def list_lore(page: int = 1, size: int = 20, q: str = ''):
        wk = packs_module()
        return paged([r for r in entries(wk) if has_words(q, r['text'], r['who'])] if wk else [], page, size)

    @router.post('/lore')
    def add_lore(body: dict = Body(...)):
        with site.writing:
            wk = needed()
            text, cond = _text(body), conditions(wk, text_of(body, 'who', ''))
            return _save(wk, own_pack(wk), None, text, cond)

    @router.patch('/lore/{wanted}')
    def change_lore(wanted: str, body: dict = Body(...)):
        with site.writing:
            wk = needed()
            pack, entry = find(wk, wanted)
            same = 'who' not in body or text_of(body, 'who').strip() == who_words(wk, entry)
            cond = wk.conditions_text(entry.get('conditions')) if same else conditions(wk, text_of(body, 'who'))
            return _save(wk, pack, entry, _text(body, entry['text']), cond)

    @router.delete('/lore/{wanted}')
    def remove_lore(wanted: str):
        with site.writing:
            wk = needed()
            pack, entry = find(wk, wanted)
            wk.delete_entry(pack, entry['id'])
            tell_game(wk)
            return {'id': wanted, 'gone': True}
