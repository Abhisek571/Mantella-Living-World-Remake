"""Puts a follower's voice clip where the voice service reads it, and remembers what the player said they may use it for.

Everything lives in <Mantella's user folder>/voice_clips: <name>/<name>.wav per voice, laid out as XTTS's own speakers
folder, and voice_permissions.json, {"<name>": {"allowed": true, "scenes": false, "mod", "voice", "date", "speaker"}}, which
Mantella - Direct AI Connect reads to give the NPC this voice. When XTTS runs on this PC the clip is also copied into
its speakers folder. A speaker that was already there is only replaced when the player says so; it is then set aside under
a name ending in .before-lw and put back when the voice is removed. <name> is the voice type in lowercase without spaces, as
XTTS matches it, or a name the player gave the voice; "voice" keeps the voice type."""
import json
import os
import re
import shutil
import time
from typing import NamedTuple
from urllib.parse import urlparse

from . import action_filter, lw_state, ui_overrides

FOLDER, FILE = 'voice_clips', 'voice_permissions.json'
SET_ASIDE = '.before-lw'
OWN_NAME = re.compile(r"[A-Za-z0-9 _-]{1,40}")  # becomes a folder name in XTTS's speakers folder
LOCAL_HOSTS = {'127.0.0.1', 'localhost', '::1', '0.0.0.0'}


class Damaged(ValueError):
    """voice_permissions.json cannot be read; it is left as it is."""


class Result(NamedTuple):
    """How an installation went, in words for the page."""

    ok: bool
    text: str


def clean(name: str) -> str:
    """A voice type as the speaker folders are named: lowercase, no spaces."""
    return name.lower().replace(' ', '')


def name_problem(name: str) -> str:
    """What is wrong with a name the player gives a voice, or '' when it can be used."""
    if OWN_NAME.fullmatch(name) and clean(name):
        return ''
    return f"A voice name can have letters, numbers, spaces, - and _ only, at most 40. '{name}' cannot be used."


def installed_as(rows: dict, voice: str) -> str | None:
    """The name a voice type is installed under: its own cleaned name first, else a name the player gave it."""
    name = clean(voice)
    if name in rows:
        return name
    return next((key for key, row in rows.items() if clean(row.get('voice') or '') == name), None)


def root(user_folder: str | None = None) -> str:
    return os.path.join(user_folder or ui_overrides.user_folder(), FOLDER)


def permissions(folder: str) -> dict:
    """{name: row} of the installed voices; {} when none is. Raises Damaged when the file is not readable JSON."""
    path = os.path.join(folder, FILE)
    try:
        with open(path, encoding='utf-8-sig') as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise Damaged(f"{path} could not be read ({e}). It was left as it is: fix or delete it, then try again.") from e
    if not isinstance(data, dict):
        raise Damaged(f"{path} does not hold a list of voices. It was left as it is: fix or delete it, then try again.")
    return {k: v for k, v in data.items() if isinstance(v, dict)}


def _save(folder: str, rows: dict) -> None:
    path = os.path.join(folder, FILE)
    lw_state.save_json(path, rows, indent=2)


def speakers_folder(url: str, server_folder: str, language: str) -> str | None:
    """XTTS's speakers folder for this language when XTTS runs on this PC, else None."""
    host = (urlparse(url if '://' in (url or '') else f"http://{url or ''}").hostname or '').lower()
    speakers = os.path.join(server_folder or '', 'speakers')
    if host not in LOCAL_HOSTS or not server_folder or not os.path.isdir(speakers):
        return None
    return os.path.join(speakers, language or 'en')


def _speaker(speakers: str, name: str) -> str:
    return os.path.join(speakers, name, name + '.wav')


def _is_ours(row: dict, kept: str) -> bool:
    """Whether the speaker in this row is still the clip put there from here, not one the player changed since."""
    speaker = row.get('speaker') or ''
    if not os.path.isfile(speaker) or not os.path.isfile(kept):
        return False
    with open(speaker, 'rb') as theirs, open(kept, 'rb') as ours:
        return theirs.read() == ours.read()


def _already_there(speakers: str, name: str) -> list[str]:
    """The recordings XTTS would read under this name: <name>.wav and every .wav in the folder <name>."""
    folder = os.path.join(speakers, name)
    inside = [os.path.join(folder, f) for f in sorted(os.listdir(folder))] if os.path.isdir(folder) else []
    return [p for p in [folder + '.wav', *inside] if p.lower().endswith('.wav') and os.path.isfile(p)]


def not_ours(speakers: str | None, name: str, row: dict, folder: str) -> list[str]:
    """The recordings XTTS has under this cleaned name that were not put there from here; [] when XTTS is not on this PC.
    row: the name's row in voice_permissions.json, {} when there is none."""
    if not speakers:
        return []
    target = _speaker(speakers, name)
    ours = target if row.get('speaker') == target and _is_ours(row, _speaker(folder, name)) else ''
    return [p for p in _already_there(speakers, name) if p != ours]


def installed_file(row: dict, folder: str, name: str) -> str:
    """The file of an installed voice: in XTTS's speakers folder, or the kept copy when XTTS runs on another PC."""
    return row.get('speaker') or _speaker(folder, name)


def _set_aside(path: str) -> str:
    """Renames a speaker of the player's so XTTS no longer reads it; its new path."""
    number, kept = 1, path + SET_ASIDE
    while os.path.exists(kept):
        number += 1
        kept = f'{path}{SET_ASIDE}{number}'
    os.rename(path, kept)
    return kept


def _given_to_another(row: dict, name: str, voice: str) -> str:
    """When the name already holds another voice type given to XTTS from here: why it is refused, else ''."""
    holder = row.get('voice') or name  # rows written before names could be chosen are named after their voice type
    if not row or clean(holder) == clean(voice):
        return ''
    return f"You already gave XTTS a voice named {name}, the voice {holder}. Pick another name, or take that one out first."


def install(voice: str, clip: str, mod: str, scenes: bool, folder: str, speakers: str | None, replace: bool = False,
            as_name: str = '') -> Result:
    """Installs one clip under the voice type's name, or under as_name, a name the player chose (checked with
    name_problem first). speakers: speakers_folder(), None when XTTS is not on this PC."""
    name, shown = clean(as_name or voice), as_name or voice
    kept = _speaker(folder, name)
    try:
        rows = permissions(folder)
        row = rows.get(name, {})
        if taken := _given_to_another(row, name, voice):
            return Result(False, taken)
        target = _speaker(speakers, name) if speakers else ''
        others = not_ours(speakers, name, row, folder)
        if others and not replace:
            return Result(False, f"XTTS already has a voice named {name}, not made here. Tick Replace it to use this clip instead.")
        aside = [*(row.get('aside') or []), *([path, _set_aside(path)] for path in others)]
        for path in filter(None, (target, kept)):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            shutil.copyfile(clip, path)
        rows[name] = {'allowed': True, 'scenes': bool(scenes), 'mod': mod, 'voice': voice, 'date': time.strftime('%Y-%m-%d'),
                      'speaker': target, **({'aside': aside} if aside else {})}
        _save(folder, rows)
    except Damaged as e:
        return Result(False, str(e))
    except OSError as e:
        return Result(False, f"Could not install {shown}: {e}")
    if target:
        return Result(True, f"Installed. {shown} is used from the next talk.")
    return Result(True, f"Saved. If XTTS runs on another PC, copy the folder {os.path.dirname(kept)} into its speakers\\en "
                        "folder (or your language's).")


def set_scenes(voice: str, scenes: bool, folder: str) -> Result:
    """Changes only whether an installed voice may speak in sex scenes."""
    name = clean(voice)
    try:
        rows = permissions(folder)
        if name not in rows:
            return Result(False, 'Install the voice first.')
        rows[name]['scenes'] = bool(scenes)
        _save(folder, rows)
    except (Damaged, OSError) as e:
        return Result(False, str(e))
    return Result(True, 'Also speaks in sex scenes.' if scenes else 'Stays silent in sex scenes; the subtitles still show.')


def remove(voice: str, folder: str) -> Result:
    """Takes a voice out again. The speaker in XTTS's folder goes only when it is still the clip put there from here."""
    name = clean(voice)
    kept = _speaker(folder, name)
    try:
        rows = permissions(folder)
        row = rows.pop(name, None)
        if row is None:
            return Result(False, f"{voice} is not installed.")
        ours = _is_ours(row, kept)
        _save(folder, rows)  # first: from here on nothing uses the files
        for path in filter(None, (row['speaker'] if ours else '', kept)):
            if os.path.isfile(path):
                os.remove(path)
                if not os.listdir(os.path.dirname(path)):
                    os.rmdir(os.path.dirname(path))
        for path, saved in row.get('aside') or []:
            if os.path.isfile(saved) and not os.path.exists(path):
                os.rename(saved, path)
    except (Damaged, OSError) as e:
        return Result(False, f"Could not remove {voice}: {e}")
    return Result(True, f"Removed. {voice} uses Mantella's own voice again.")


def in_scene() -> bool:
    """Whether anyone in the talk is in a sex scene. An NPC file that cannot be read counts as yes."""
    for base_id in lw_state.speaking_ids():
        npc = lw_state.load_npc(base_id)
        unreadable = not npc and os.path.isfile(os.path.join(lw_state.DATA_DIR, 'npc', f'{base_id}.json'))
        if unreadable or action_filter.GATE_OPEN['scene'](npc):
            return True
    return False


def voice_allowed(allowed: bool, ctx: dict, folder: str | None = None) -> bool:
    """The voice_allowed hook: an installed voice without permission for sex scenes is silent in them."""
    try:
        row = permissions(folder or root()).get(clean(str(ctx.get('voice') or '')))
    except Damaged:
        return allowed and not in_scene()  # what the voices may do is unknown
    if row is None or row.get('scenes') is True:
        return allowed
    return allowed and not in_scene()
