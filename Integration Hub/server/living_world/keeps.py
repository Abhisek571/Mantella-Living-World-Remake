"""Small things between an NPC and the player, kept from what was really said: a joke, a nickname, advice, something they told
about themselves, how the player asked to be treated, a wish to see a place. No AI call of its own: the talk's summary
returns them ("keeps", ASK), each with the exact words it rests on, and one whose words are not in the talk is thrown
away. They live in the NPC's memory file ('keeps': [{id, kind, text, day, place, talk, seq}], stamped like memories, so
loading an older save sets newer ones aside). How often each was brought up is in kept_used.json next to it.

One at most goes with a reply, when the player's line touches it (pick); how the player asked to be treated is in the
NPC's fixed part instead (treat_lines)."""
import hashlib
import json
import logging
import os
import re
import threading

from . import lw_state, timeline

logger = logging.getLogger('Mantella')
KINDS = ('joke', 'nickname', 'advice', 'about_self', 'treat_me', 'wish')
MOST_PER_TALK = 2
MOST_PER_NPC = 12
MOST_WISHES = 3
MOST_TREAT = 2
MAX_CHARS = 140
JOKE_REST_DAYS = 5
USED_FILE = 'kept_used.json'

ASK = (
    "\n\nAlso add \"keeps\": a list of at most 2 small things from this conversation worth keeping between one of them and "
    "{player}, usually empty: {{\"who\": \"<{names}>\", \"kind\": \"joke\" (one they shared) | \"nickname\" (a name one of them "
    "started to use for the other) | \"advice\" (what they told {player} to do about a choice) | \"about_self\" (a scar, habit "
    "or story of their own they told) | \"treat_me\" (how {player} asked to be treated from now on) | \"wish\" (a place they "
    "said they long to see), \"text\": \"<one short sentence, with the place's name for a wish>\", \"place\": \"<a wish's place, "
    "else empty>\", \"said\": \"<5 to 12 words copied exactly from the conversation that show it>\"}}. And \"between\": "
    "\"quarrel\" if it ended with them hurt or angry at {player}, \"made_up\" if they accepted {player}'s apology for an older "
    "hurt, else null.")

_STOP_NAME = re.compile(r"\b(?:don'?t|do not|never|stop)\s+(?:ever\s+)?call(?:ing)?\s+me\s+(?:that|this|it|\w+)\b", re.I)
_WORD = re.compile(r"[^\W\d_]{4,}")
_COMMON = {'that', 'this', 'with', 'from', 'have', 'what', 'your', 'they', 'them', 'their', 'there', 'about', 'would', 'could',
           'should', 'were', 'when', 'where', 'which', 'will', 'tell', 'told', 'said', 'says', 'know', 'think', 'like', 'want',
           'just', 'more', 'some', 'than', 'then', 'been', 'into', 'only', 'very', 'good', 'well', 'here', 'much', 'once',
           'player', 'really', 'because', 'never', 'always', 'called', 'calls', 'asked', 'does', 'going', 'come'}
_lock = threading.RLock()


def _plain(text) -> str:
    return ' '.join(re.findall(r"[\w']+", str(text or '').lower().replace('’', "'")))


def _words(text) -> set[str]:
    return {w.lower()[:6] for w in _WORD.findall(str(text or '')) if w.lower() not in _COMMON}


def read(data: dict, said: str, names: list[str]) -> list[dict]:
    """The summary reply's keeps that hold: [{who, kind, text, place}], at most MOST_PER_TALK. said is the whole talk as
    text; a row whose "said" words are not in it was made up."""
    talk = _plain(said)
    out = []
    for row in data.get('keeps') if isinstance(data.get('keeps'), list) else []:
        if not isinstance(row, dict) or row.get('kind') not in KINDS:
            continue
        who = next((n for n in names if n.lower() == str(row.get('who') or '').strip().lower()), names[0] if len(names) == 1 else None)
        text, proof = ' '.join(str(row.get('text') or '').split())[:MAX_CHARS], _plain(row.get('said'))
        if not who or not text or len(proof.split()) < 3 or proof not in talk:
            continue
        place = ' '.join(str(row.get('place') or '').split())[:60] if row['kind'] == 'wish' else ''
        if row['kind'] == 'wish' and not place:
            continue
        out.append({'who': who, 'kind': row['kind'], 'text': text, 'place': place})
    return out[:MOST_PER_TALK]


def between(data: dict) -> str:
    """'quarrel', 'made_up' or ''."""
    return data.get('between') if data.get('between') in ('quarrel', 'made_up') else ''


def add(memory: dict, rows: list[dict], day: int, stamp: dict | None = None, branch=None) -> list[dict]:
    """Puts the rows into an NPC's memory (changed in place): a new nickname replaces the old one, the same thing is not
    kept twice, and the oldest go past the limits. Returns what is new."""
    kept, new = list(memory.get('keeps') or []), []
    for row in rows:
        same = [k for k in kept if k['kind'] == row['kind'] and timeline.usable(branch, k)]
        if any(_plain(k['text']) == _plain(row['text']) or (row['place'] and _plain(k.get('place')) == _plain(row['place'])) for k in same):
            continue
        if row['kind'] == 'nickname':
            kept = [k for k in kept if k not in same]
        item = {'id': hashlib.sha1(f"{row['kind']}|{row['text']}|{day}".encode('utf-8')).hexdigest()[:12], 'kind': row['kind'],
                'text': row['text'], 'day': day, **({'place': row['place']} if row['place'] else {}), **(stamp or {})}
        kept.append(item)
        new.append(item)
    for kind, most in (('wish', MOST_WISHES), ('treat_me', MOST_TREAT), (None, MOST_PER_NPC)):
        mine = [k for k in kept if kind in (None, k['kind'])]
        drop = mine[:max(0, len(mine) - most)]
        kept = [k for k in kept if k not in drop]
    memory['keeps'] = kept
    return [k for k in new if k in kept]


def clean(value) -> list[dict]:
    """The stored rows with the expected shapes, whatever the file held."""
    rows = [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []
    return [r for r in rows if r.get('kind') in KINDS and isinstance(r.get('id'), str) and isinstance(r.get('text'), str) and r['text'].strip()
            and isinstance(r.get('day'), int)][-MOST_PER_NPC * 2:]


def stops_nickname(line: str) -> bool:
    return bool(_STOP_NAME.search(str(line or '')))


def drop_nickname(store, name: str, ref_id: str) -> bool:
    """"Don't call me that": the nickname ends for good. True when there was one."""
    with store.lock(name, ref_id):
        memory = store.load(name, ref_id)
        left = [k for k in memory.get('keeps') or [] if k['kind'] != 'nickname']
        if len(left) == len(memory.get('keeps') or []):
            return False
        memory['keeps'] = left
        store.save(name, ref_id, memory)
        return True


def remove(store, name: str, ref_id: str, keep_id: str) -> bool:
    """Deletes one kept thing (the NPCs page)."""
    with store.lock(name, ref_id):
        memory = store.load(name, ref_id)
        left = [k for k in memory.get('keeps') or [] if k['id'] != keep_id]
        if len(left) == len(memory.get('keeps') or []):
            return False
        memory['keeps'] = left
        store.save(name, ref_id, memory)
        return True


def wish_done(store, name: str, ref_id: str, keep_id: str, day: int) -> bool:
    """Marks a wish as come true in this save's line: after loading an older save it can come true again."""
    with store.lock(name, ref_id):
        memory = store.load(name, ref_id)
        row = next((k for k in memory.get('keeps') or [] if k['id'] == keep_id), None)
        if row is None:
            return False
        row['done'] = {'day': day, **timeline.stamp_now(store)}
        store.save(name, ref_id, memory)
        return True


def _done(row: dict, branch) -> bool:
    return isinstance(row.get('done'), dict) and timeline.usable(branch, row['done'])


# --- how often something was brought up (also used by moments.py) ------------------------------------------------------

def used(store) -> dict:
    """{"<npc key>": {"<id>": day}}; {} when there is none or it cannot be read."""
    try:
        with open(os.path.join(store.root, USED_FILE), encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError, RecursionError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def npc_key(name: str, ref_id: str) -> str:
    return f'{name}|{ref_id}'


def note_used(store, name: str, ref_id: str, item_id: str, day: int) -> None:
    with _lock:
        data = used(store)
        data.setdefault(npc_key(name, ref_id), {})[item_id] = day
        try:
            lw_state.save_json(os.path.join(store.root, USED_FILE), data, indent=None)
        except OSError as e:
            logger.warning(f"Living World: could not note what {name} brought up ({e})")


def days_since(days: dict, item_id: str, today: int) -> int | None:
    """Days since it was last brought up; None when never, or only after the loaded save's day."""
    day = days.get(item_id)
    return today - day if isinstance(day, int) and day <= today else None


# --- what goes into a reply --------------------------------------------------------------------------------------------

_LINES = {
    'joke': "{name} and {player} share a joke: {text}",
    'nickname': "{name} may use the nickname between them now and then: {text}",
    'advice': "{name} once advised {player}: {text}",
    'about_self': "{name} has told {player} this about themselves, and it stays true: {text}",
    'wish': "{name} once wished for this aloud: {text}",
}


def pick(rows: list[dict], days: dict, line: str, today: int, branch=None) -> dict | None:
    """The one kept thing the player's line touches, else the nickname once a day, else None. What they told about
    themselves goes first, so the story stays the same; a joke rests JOKE_REST_DAYS."""
    said = _words(line)
    live = [r for r in rows or [] if timeline.usable(branch, r) and r['kind'] != 'treat_me' and not _done(r, branch)]
    touched = [r for r in live if r['kind'] != 'nickname' and said & (_words(r['text']) | _words(r.get('place')))]
    for row in sorted(touched, key=lambda r: r['kind'] != 'about_self'):
        since = days_since(days, row['id'], today)
        if row['kind'] == 'about_self' or since is None or since >= (JOKE_REST_DAYS if row['kind'] == 'joke' else 1):
            return row
    return next((r for r in live if r['kind'] == 'nickname' and days_since(days, r['id'], today) != 0), None)


def wish_here(rows: list[dict], place: str, today: int, branch=None) -> dict | None:
    """A wish to see a place, when the talk is there now (on a later day than it was spoken)."""
    here = _plain(place)
    return next((r for r in rows or [] if r['kind'] == 'wish' and here and r['day'] < today and timeline.usable(branch, r) and not _done(r, branch)
                 and f" {_plain(r.get('place')) or '-'} " in f' {here} '), None)


def wish_note(row: dict, name: str) -> str:
    return f"({name} is in {row['place']} now, as they once wished aloud: {row['text'].rstrip('.')}. They notice it themselves.)"


def note(row: dict | None, name: str, player: str) -> str:
    return f"(Only if it fits: {_LINES[row['kind']].format(name=name, player=player, text=row['text'].rstrip('.'))}.)" if row else ''


def treat_lines(memory: dict | None, player: str, branch=None) -> list[str]:
    """How the player asked this NPC to treat them, for the NPC's fixed part; a wish, not an order."""
    rows = [r for r in (memory or {}).get('keeps') or [] if r['kind'] == 'treat_me' and timeline.usable(branch, r)]
    return [f"- {player} has asked them: {r['text'].rstrip('.')}. They try to, in their own way." for r in rows[-MOST_TREAT:]]
