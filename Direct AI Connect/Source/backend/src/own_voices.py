# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""Own voices: the voices of mod NPCs the player installed on Living World's Follower voices page.

Mantella gives an NPC it does not know a generic voice ("Female Nord") before it looks at the voice type the game
reports, so a follower's own voice would never be used. The page lists the installed ones in
<Mantella's user folder>/voice_clips/voice_permissions.json, {"<name>": {"allowed": true, "scenes": false, ...}}; those go
first here. A missing or damaged file means none: everything stays as in stock Mantella.
"""
import json
import os
import wave

FOLDER, FILE = 'voice_clips', 'voice_permissions.json'
SILENCE_RATE = 22050
CHARS_PER_SECOND = 15.0   # how fast a line is spoken, to keep a silent one as long as the spoken one
MIN_SILENCE, MAX_SILENCE = 1.0, 20.0

_memo: dict = {}  # path -> ((mtime_ns, size), {name: row}): read again only when the file changed


def clean(name) -> str:
    """A voice type as the speaker folders are named: lowercase, no spaces."""
    return name.lower().replace(' ', '') if isinstance(name, str) else ''


def installed(user_folder: str) -> dict:
    """{name: row} of the voices the player installed."""
    path = os.path.join(user_folder or '', FOLDER, FILE)
    try:
        stat = os.stat(path)
        stamp = (stat.st_mtime_ns, stat.st_size)
        if path in _memo and _memo[path][0] == stamp:
            return _memo[path][1]
        with open(path, encoding='utf-8-sig') as f:
            data = json.load(f)
    except (OSError, ValueError, RecursionError):
        return {}
    rows = data if isinstance(data, dict) else {}
    out = {clean(k): v for k, v in rows.items() if isinstance(v, dict) and v.get('allowed') is True}
    _memo[path] = (stamp, out)
    return out


def pick(user_folder: str, in_game_voice, advanced_voice_model) -> str | None:
    """The NPC's own voice when the player installed it; None when not, or when they chose another for this NPC."""
    name = clean(in_game_voice)
    if not name or clean(advanced_voice_model) or name not in installed(user_folder):
        return None
    return name


def write_silence(path: str, text: str) -> None:
    """A silent WAV about as long as the line would be, so its subtitle and the talk keep their timing."""
    seconds = min(max(len(text) / CHARS_PER_SECOND, MIN_SILENCE), MAX_SILENCE)
    with wave.open(path, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SILENCE_RATE)
        out.writeframes(bytes(2 * int(seconds * SILENCE_RATE)))
