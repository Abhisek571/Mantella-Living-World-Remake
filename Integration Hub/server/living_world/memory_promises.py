"""Promises and debts in an NPC's memory (its facts): found by the summary, kept, lapsed, settled by a trade, or added by a
custom event."""
import logging
import re

from . import annoyances, archive, timeline, trade
from .memory_reply import _summary_data
from .memory_store import MAX_FACT_CHARS, MemoryStore, _int, _whole
from .memory_trades import _refused_payment
from .memory_words import _norm

logger = logging.getLogger('Mantella')

MAX_FACTS = 30  # stored per NPC: open promises always stay, then the newest settled ones
MAX_OPEN = 10  # open promises per NPC; older ones lapse
LAPSE_DAYS = 60  # a promise this long past due lapses
UNDATED_LAPSE_DAYS = 120  # a promise with no date lapses this long after it was made


def add_promises(memory: dict, reply: str, day: int, stamp: dict | None = None, branch=None, refused=()) -> None:
    """Promises and debts the summary found: dates come from the game clock, the model only says how many days. These
    are the model's reading of the talk, so they are marked as such; anything the game recorded stays apart. refused:
    goods of trades World refused in the talk (refused_goods); paying for them is no promise. A promise already there
    keeps the same one from being added only in the loaded save's line (branch, timeline.py), and only while it stands, is
    kept in this same reply, or was withdrawn (a debt the game took over): a debt paid long ago can be made again."""
    data = _summary_data(reply)
    done = [_norm(k) for k in data.get('kept') if isinstance(k, str)] if isinstance(data.get('kept'), list) else []
    stamp = stamp or {}
    known = [_norm(f['text']) for f in memory['facts'] if _stands(f, branch)
             or (f.get('status') == WITHDRAWN and timeline.usable(branch, f))]
    for fact in memory['facts']:
        if _stands(fact, branch) and any(_same_promise(fact['text'], k) for k in done):
            fact.update(status='kept', settled_day=day)
            if stamp:
                fact.update(settled_talk=stamp['talk'], settled_seq=stamp['seq'])
    for item in data.get('promises') if isinstance(data.get('promises'), list) else []:
        text = str(item.get('text') or '').strip()[:MAX_FACT_CHARS] if isinstance(item, dict) else ''
        if not text or day < 0 or any(_same_promise(text, k) for k in known):
            continue
        if _refused_payment(text, refused):
            logger.log(23, f"Living World: not kept as a promise (a trade the game refused): {text}")
            continue
        known.append(_norm(text))
        due = _whole(item.get('due_in_days'))
        due_day = day + due if due is not None and 0 <= due <= 365 else -1
        memory['facts'].append({'kind': 'promise', 'text': text, 'by': str(item.get('by') or ''), 'day': day, 'due_day': due_day,
                                'status': 'open', 'source': 'ai', **stamp})
    if day >= 0:
        _remember_lapsed(memory, day, stamp, branch)
    if len(memory['facts']) > MAX_FACTS:
        settled = [f for f in memory['facts'] if f.get('status') != 'open']
        still_open = [f for f in memory['facts'] if f.get('status') == 'open']
        room = MAX_FACTS - len(still_open)
        memory['facts'] = (settled[-room:] if room > 0 else []) + still_open


def _overdue(fact: dict, day: int) -> bool:
    """Past the days a promise stays open: LAPSE_DAYS after it was due, or UNDATED_LAPSE_DAYS after it was made."""
    due, made = fact.get('due_day', -1), fact.get('day', -1)
    return (due >= 0 and day - due > LAPSE_DAYS) or (due < 0 and made >= 0 and day - made > UNDATED_LAPSE_DAYS)


def _remember_lapsed(memory: dict, day: int, stamp: dict, branch=None) -> None:
    """Lets old promises lapse (lapse_old_promises); one that lapsed by time, not by the open cap, is remembered as not
    kept. With Grudges off (annoyances) nobody holds it against the player."""
    before = {id(f) for f in memory['facts'] if f.get('status') == 'lapsed'}
    lapse_old_promises(memory, day, branch)
    for fact in memory['facts']:
        if fact.get('status') == 'lapsed' and id(fact) not in before and _overdue(fact, day) and annoyances.allowed('broken_promises'):
            memory['recent'].append({'day': day, 'hour': -1, 'text': f"A promise was not kept: {fact['text']}",
                                     'witnesses': [], 'type': 'relationship', 'flags': ['broken_promise'], 'source': 'own',
                                     **stamp})  # of this save's line, like the talk that noticed it


_AMOUNT = re.compile(r"(?<![\d,.])(\d[\d,]*)\s*(?:gold|septims?|coins?)\b", re.I)


def _promiser_side(fact: dict, name: str, player: str) -> str:
    """'player' or 'npc': who made the promise ('' for someone else, whose promise a trade here cannot settle)."""
    by = ' '.join(str(fact.get('by') or '').split()).lower()
    if by in (player.lower(), 'the player'):
        return 'player'
    return 'npc' if by in ('', name.lower()) else ''


def _trade_keeps(text: str, gold: int, goods: list) -> bool:
    """True when what was handed over is exactly what the promise names: its gold amount, or a ware's whole name
    (a plural 's' aside). Anything looser leaves the promise alone."""
    if gold and any(int(amount.replace(',', '')) == gold for amount in _AMOUNT.findall(str(text))):
        return True
    words = f" {_norm(text)} "
    for ware in goods:
        ware = _norm(re.sub(r"^\d[\d,]*\s+", '', str(ware)))
        if ware and (f" {ware} " in words or f" {ware}s " in words):
            return True
    return False


def settle_by_trade(memory: dict, texts, name: str, player: str, day: int, stamp: dict | None = None, branch=None) -> list[str]:
    """Open promises the game's own trade results in this talk kept (World's "X handed Y ...; it was handed over"
    lines): the player's by what they handed this NPC, the NPC's by what they handed the player. Each kept one is
    marked kept and remembered in one line, with how late it was. Returns the promises kept."""
    if day < 0 or not player or not name:
        return []
    record = trade.ledger(texts, name, player)
    if not trade.moved(record):
        return []
    handed = {'player': (record['paid'], record['goods_in']), 'npc': (record['back'], record['goods_out'])}
    stamp = stamp or {}
    kept = []
    for fact in memory['facts']:
        side = _promiser_side(fact, name, player) if _stands(fact, branch) else ''
        if not side or not _trade_keeps(fact.get('text'), *handed[side]):
            continue
        fact.update(status='kept', settled_day=day, settled_by='trade', **({'settled_talk': stamp['talk'], 'settled_seq': stamp['seq']}
                                                                          if stamp else {}))
        due = fact.get('due_day', -1)
        late = day - due if isinstance(due, int) and 0 <= due < day else 0
        who = player if side == 'player' else name
        memory['recent'].append({'day': day, 'hour': -1, 'witnesses': [], 'type': 'relationship', 'source': 'own',
                                 'text': f"{who} kept a promise: {fact['text']}" + (f" ({late} day{'s' if late != 1 else ''} late)" if late else ''),
                                 **stamp})
        kept.append(fact['text'])
    return kept


def _same_promise(a: str, b: str) -> bool:
    """The model may copy a promise back a little differently ("take Lydia to Solitude." / "Take her to Solitude"
    is still too loose; this only forgives case, punctuation and one text containing the other)."""
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return False
    return a == b or (min(len(a), len(b)) >= 12 and (a in b or b in a))


def lapse_old_promises(memory: dict, day: int, branch=None) -> None:
    """Promises don't stay open forever: one LAPSE_DAYS past due, or UNDATED_LAPSE_DAYS old with no date, lapses, and
    only the MAX_OPEN newest stay open. A lapsed one is kept as history but no longer shown or sent to the model.
    Only promises of the loaded save's line (branch, timeline.py) count: one made in a talk set aside neither lapses
    nor takes an open place."""
    open_ones = [f for f in memory['facts'] if f.get('status') == 'open' and timeline.usable(branch, f)]
    for fact in open_ones:
        if _overdue(fact, day):
            fact.update(status='lapsed', settled_day=day)
    still_open = [f for f in memory['facts'] if f.get('status') == 'open' and timeline.usable(branch, f)]
    for fact in still_open[:max(0, len(still_open) - MAX_OPEN)]:
        fact.update(status='lapsed', settled_day=day)


_DEBT = re.compile(r"\bowes?\b|\bdebt\b", re.I)


def is_debt(text: str) -> bool:
    """A promise that is a debt ("Brom owes Sven 50 gold", "I owe ...", "the debt ..."): what debt_lines stops."""
    return bool(_DEBT.search(text or ''))


def _stands(fact: dict, branch=None) -> bool:
    """A promise made in the loaded save's line (branch, timeline.py) and open there: not settled, or only in a talk that
    save never had."""
    if not timeline.usable(branch, fact):
        return False
    settled = {'talk': fact.get('settled_talk'), 'seq': fact.get('settled_seq')}
    return fact.get('status') == 'open' or (fact.get('status') == 'kept' and not timeline.usable(branch, settled))


def open_promises(memory: dict, branch=None) -> list[str]:
    """The texts of the open promises; with branch (timeline.current), only those of the loaded save's line."""
    return [f['text'] for f in memory.get('facts', []) if _stands(f, branch) and not f.get('hidden_with')]


WITHDRAWN = 'withdrawn'  # a debt whose custom event was taken back: kept, never shown


def add_debt(store: MemoryStore, name: str, ref_id: str, text: str, by: str, day: int, due_day: int = -1,
             event_id: str = '', known: bool = False, run: str = '') -> bool:
    """A debt agreed in a custom event ("deal:", effects.py) as an open promise in this NPC's memory, stored like one
    the summary found (open_promises, the sheet's Debt line). known: someone else's debt this NPC was shown proof of.
    run: which apply of that event placed it (set_debt_status acts on one run only). False when the same debt is
    already open, or nothing could be saved. Never raises."""
    text = ' '.join(str(text or '').split())[:MAX_FACT_CHARS]
    if not text or not name:
        return False
    try:
        with store.lock(name, ref_id):
            mem = store.load(name, ref_id)
            branch = timeline.current(store)
            if any(_stands(f, branch) and _same_promise(f.get('text', ''), text) for f in mem['facts']):
                return False
            fact = {'kind': 'promise', 'text': text, 'by': str(by or ''), 'day': _int(day), 'due_day': _int(due_day),
                    'status': 'open', 'source': 'custom event', 'custom_event': str(event_id or ''),
                    'effect_run': str(run or '')}
            if known:
                fact['known'] = True
            fact.update(branch.stamp() if branch is not None else {})
            mem['facts'].append(fact)
            store.save(name, ref_id, mem)
            return True
    except OSError as e:  # the file is locked or cannot be written
        logger.warning(f"Living World: could not add a debt for {name} ({e})")
        return False


def set_debt_status(store: MemoryStore, name: str, ref_id: str, event_id: str, status: str, run: str | None = None) -> int:
    """The debts one custom event added (add_debt) open again ('open') or withdrawn (WITHDRAWN); run: only those that
    apply placed (an edit's earlier, replaced debt stays withdrawn). A debt paid or lapsed meanwhile is left as it is.
    Returns how many changed. Never raises."""
    before = WITHDRAWN if status == 'open' else 'open'
    try:
        with store.lock(name, ref_id):
            mem = store.load(name, ref_id)
            mine = [f for f in mem['facts'] if event_id and f.get('custom_event') == event_id and f.get('status') == before
                    and (run is None or f.get('effect_run', '') == run)]
            for fact in mine:
                fact['status'] = status
            if mine:
                store.save(name, ref_id, mem)
            return len(mine)
    except OSError as e:  # the file is locked or cannot be written
        logger.warning(f"Living World: could not change a debt for {name} ({e})")
        return 0


def _link_promises(entry: dict, memory: dict, reply: str, day: int, stamp: dict | None = None, branch=None,
                   refused=()) -> None:
    """Adds the reply's promises to the facts and notes on the entry the ones it made: while any of them is still open,
    that memory does not fade, and it carries the 'promise' flag."""
    before = {id(f) for f in memory['facts']}
    add_promises(memory, reply, day, stamp, branch, refused)
    made = [f['text'] for f in memory['facts'] if id(f) not in before and f.get('status') == 'open']
    if made:
        entry['promises'] = made
        archive.add_flag(entry, 'promise')
