"""What the game's own trade lines in a talk say about a memory: trades that were refused, and what really changed hands."""
import re

from . import trade
from .memory_words import _norm

# A trade World refused is a non-event for the memory. Read as it stands, the line "(Nothing happened: ... Goat Cheese Wedge
# is worth 13 gold.)" became a promise to pay for goods never handed over, and the next greeting asked for the money. So the
# summary reads such a line marked, and a payment promise for goods of a refused trade (never handed over later in the talk)
# is not kept.
REFUSED = re.compile(r"\(Nothing happened:(?:[^()]|\([^()]*\))*\)")
REFUSED_NOTE = " (That hand-over did not happen: nothing changed hands, and nothing is owed for it.)"
# the goods a refused World trade line names (MLWW_Trade GiveItem, AskItem, OfferTrade)
_REFUSED_GOODS = (re.compile(r'called "([^"]+)"'), re.compile(r", and (?:\d+ )?([^,;()]+?) is worth \d+ gold"),
                  re.compile(r"; (?:\d+ )?([^,;()]+?) costs \d+"), re.compile(r"(?:declined to buy|not to hand over) (?:\d+ )?([^,;()]+?)(?: for \d+ gold)?\.?\)?$"))
_HANDED = re.compile(r"(?:it was|were) handed over")
_PAYMENT = re.compile(r"\b(?:gold|coins?|septims?|pay|pays|paid|owe|owes|owed|debt)\b", re.I)
_SMALL_WORDS = {'the', 'and', 'for', 'with'}


def mark_refused(text):
    """The summary's transcript with REFUSED_NOTE after each trade line World refused (once each)."""
    if not isinstance(text, str) or 'Nothing happened:' not in text:
        return text

    def note(match):
        rest = text[match.end():match.end() + len(REFUSED_NOTE)]
        return match.group(0) if rest == REFUSED_NOTE else match.group(0) + REFUSED_NOTE

    return REFUSED.sub(note, text)


def refused_goods(texts) -> list[str]:
    """The goods named in trade lines World refused in this talk, without those handed over later in it."""
    lines = [str(t) for t in texts or []]
    goods, handed = [], []
    for line in lines:
        for refused in REFUSED.findall(line):
            body = refused[len('(Nothing happened:'):-1].strip()
            goods += [m.group(1).strip() for pattern in _REFUSED_GOODS for m in [pattern.search(body)] if m]
        if _HANDED.search(line):
            handed.append(_norm(line))
    return [g for g in dict.fromkeys(goods) if g and not any(_norm(g) in h for h in handed)]


# What changed hands is the game's record (World's trade result lines, trade.ledger), not the words: a summary may say "they
# paid ten gold" while no gold moved, and the next talk repeats it. So the summary reads the record (RECORD_ASK), and a memory
# that speaks of a payment or a hand-over the record does not show carries the record after it. Both are worded as plain
# facts of the talk: an NPC says words like "game record" aloud.
RECORD_NOTE = " (What really happened in that talk: {records}.)"
_CLAIM_PAID = re.compile(r"\b(?:paid|pays|pay|payment|bought)\b", re.I)
_CLAIM_GOODS = re.compile(r"\b(?:handed|hands|gave|given|gives|sold|sells)\b", re.I)


def trade_records(lines, names, player: str) -> list:
    """[(name, trade.ledger record)] for each NPC of the talk when it was about gold or a trade (a World trade result or
    refusal, or gold or paying named), else []."""
    lines = [str(l) for l in lines or []]
    if not player or not any('Nothing happened:' in l or trade.TRADE_RESULT.search(l) or _PAYMENT.search(l) for l in lines):
        return []
    return [(name, trade.ledger(lines, name, player)) for name in names or []]


def records_text(records, player: str) -> str:
    """What changed hands with each NPC (trade_records), as sentences without the last full stop."""
    sentences = [trade.ledger_sentence(record, name, player) for name, record in records]
    return '. '.join(s if i == 0 else s[:1].upper() + s[1:] for i, s in enumerate(sentences))


def with_record(text: str, records, player: str) -> str:
    """The memory text, with the game's record after it when it speaks of a payment while no gold moved, or of goods
    handed over while none were (whatever it says about them)."""
    if not records or not isinstance(text, str):
        return text
    gold = any(r['paid'] or r['back'] for _, r in records)
    goods = any(r['goods_in'] or r['goods_out'] for _, r in records)
    if (_CLAIM_PAID.search(text) and not gold) or (_CLAIM_GOODS.search(text) and not goods):
        return text + RECORD_NOTE.format(records=records_text(records, player))
    return text


def _goods_words(name: str) -> set:
    """The words of a ware's name that tell it apart."""
    return {w for w in _norm(name).split() if len(w) >= 3 and w not in _SMALL_WORDS}


def _refused_payment(text: str, goods) -> bool:
    """True for a promise to pay (or a debt) for goods of a refused trade: every word of the goods' name is in it."""
    if not goods or not _PAYMENT.search(text):
        return False
    words = set(_norm(text).split())
    words |= {w[:-1] for w in words if w.endswith('s')}
    return any(_goods_words(g) and _goods_words(g) <= words for g in goods)
