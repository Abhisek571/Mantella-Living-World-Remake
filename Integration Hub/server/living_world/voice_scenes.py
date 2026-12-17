"""Keeps a follower's own voice silent in sex scenes unless the player said it may speak there.

Mantella - Direct AI Connect asks before each line (its voice_allowed hook). The voices and what each may do are listed in
<Mantella's user folder>/voice_clips/voice_permissions.json, {"<name>": {"allowed": true, "scenes": false, ...}}. This only
reads that list; it never makes or installs a voice."""
import json
import os

from . import action_filter, lw_state, ui_overrides

FOLDER, FILE = 'voice_clips', 'voice_permissions.json'


class Damaged(ValueError):
    """voice_permissions.json cannot be read; it is left as it is."""


def clean(name: str) -> str:
    """A voice type as the speaker folders are named: lowercase, no spaces."""
    return name.lower().replace(' ', '')


def root(user_folder: str | None = None) -> str:
    return os.path.join(user_folder or ui_overrides.user_folder(), FOLDER)


def permissions(folder: str) -> dict:
    """{name: row} of the listed voices; {} when there is no list. Raises Damaged when the file is not readable JSON."""
    path = os.path.join(folder, FILE)
    try:
        with open(path, encoding='utf-8-sig') as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise Damaged(f"{path} could not be read ({e})") from e
    if not isinstance(data, dict):
        raise Damaged(f"{path} does not hold a list of voices")
    return {k: v for k, v in data.items() if isinstance(v, dict)}


def in_scene() -> bool:
    """Whether anyone in the talk is in a sex scene. An NPC file that cannot be read counts as yes."""
    for base_id in lw_state.speaking_ids():
        npc = lw_state.load_npc(base_id)
        unreadable = not npc and os.path.isfile(os.path.join(lw_state.DATA_DIR, 'npc', f'{base_id}.json'))
        if unreadable or action_filter.GATE_OPEN['scene'](npc):
            return True
    return False


def voice_allowed(allowed: bool, ctx: dict, folder: str | None = None) -> bool:
    """The voice_allowed hook: a listed voice without permission for sex scenes is silent in them."""
    try:
        row = permissions(folder or root()).get(clean(str(ctx.get('voice') or '')))
    except Damaged:
        return allowed and not in_scene()  # what the voices may do is unknown
    if row is None or row.get('scenes') is True:
        return allowed
    return allowed and not in_scene()
