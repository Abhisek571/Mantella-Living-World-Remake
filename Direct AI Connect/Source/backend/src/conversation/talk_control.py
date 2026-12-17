# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""What the player picked for the running talk in Mantella Living World's talk box: interrupt, whisper, shout, look, and
the walk-away and danger signals. The game adds each one to SKSE/Plugins/StorageUtilData/MantellaLivingWorld/
talk_control.json (PapyrusUtil's shape: {"stringList": {"key": [...], "do": [...], "text": [...]}}); a key is used once.

Picks already in the file when a talk starts belong to an older one and are ignored. A missing, half-written or damaged
file changes nothing and is read again at the next look.

Files for the game in the same folder: talk_box.json ({"int": {"ready": 1, "vision": 0 or 1}}) at each talk start, and
shout_join.json: which people of shout_near.json ({"stringList": {"name": [...]}}) a shouted line names.
"""
import json
import os
import re
import time

# Mantella runs with SKSE/Plugins/MantellaSoftware as its working folder
DEFAULT_PATH = os.path.join('..', 'StorageUtilData', 'MantellaLivingWorld', 'talk_control.json')
CUTS = ('interrupt', 'danger')          # the rest of the reply is dropped
VOICES = ('normal', 'whisper', 'shout')
MOST_CALLED = 2                         # people who come to a shout


def called(line: str, names: list[str]) -> list[int]:
    """The places in names of the people a shouted line names, by full name or one word of it ("Hulda!", "Guard!"), in
    the order they are named, at most MOST_CALLED."""
    found = []
    for place, name in enumerate(names):
        words = [w for w in re.findall(r"[\w'-]+", name) if len(w) > 2 and w.lower() not in ('the', 'and')]
        spots = [m.start() for w in words for m in re.finditer(rf"\b{re.escape(w)}\b", line, re.IGNORECASE)]
        if spots:
            found.append((min(spots), place))
    return [place for _, place in sorted(found)[:MOST_CALLED]]


class TalkControl:
    """The picks of one talk. poll() reads new ones; each is handed out once."""

    def __init__(self, path: str | None = None, vision: bool = False):
        self._path = os.path.abspath(path or DEFAULT_PATH)
        self._stamp = None
        self._seen: set[str] = set()
        self._cut = ''
        self._leave = self._look = False
        self._voice = ('normal', '')
        self._read_new()  # an older talk's picks
        self._tell_game('talk_box.json', {'int': {'ready': 1, 'vision': int(vision)}})

    def _tell_game(self, name: str, data: dict) -> None:
        """Writes one of the files for the game; without Living World there is no folder and nothing to tell."""
        folder = os.path.dirname(self._path)
        try:
            if os.path.isdir(folder):
                with open(os.path.join(folder, name), 'w', encoding='utf-8') as f:
                    json.dump(data, f)
        except OSError:
            pass  # the box then shows fewer buttons, or nobody comes to the shout

    def shouted(self, line: str) -> None:
        """The player shouted line: tells the game who nearby it names, so they can join the talk."""
        try:
            with open(os.path.join(os.path.dirname(self._path), 'shout_near.json'), 'rb') as f:
                names = [str(n) for n in json.loads(f.read().decode('utf-8-sig'))['stringList']['name']]
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            return
        coming = called(line, names)
        if coming:
            self._tell_game('shout_join.json', {'string': {'key': str(time.time_ns())}, 'intList': {'who': coming}})

    def _read_new(self) -> list[tuple[str, str]]:
        """(what, text) of the entries not seen before, oldest first."""
        try:
            stat = os.stat(self._path)
            stamp = (stat.st_mtime_ns, stat.st_size)
            if stamp == self._stamp:
                return []
            with open(self._path, 'rb') as f:
                lists = json.loads(f.read().decode('utf-8-sig'))['stringList']
            rows = list(zip(lists['key'], lists['do'], lists['text']))
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            return []
        self._stamp = stamp
        new = [(str(what).lower(), str(text)) for key, what, text in rows if key not in self._seen]
        self._seen = {key for key, _, _ in rows}
        return new

    def poll(self) -> None:
        for what, text in self._read_new():
            if what in CUTS:
                self._cut = what
            elif what == 'leave':
                self._leave = True
            elif what == 'look':
                self._look = True
            elif what in VOICES:
                self._voice = (what, text)

    def take_cut(self) -> str:
        """'interrupt', 'danger' or '': whether the rest of this reply is to be dropped."""
        cut, self._cut = self._cut, ''
        return cut

    def take_leave(self) -> bool:
        """Whether the player walked away."""
        leave, self._leave = self._leave, False
        return leave

    def take_look(self) -> bool:
        """Whether the next reply is to see the screen, for a reply without a line of the player's."""
        self.poll()
        look, self._look = self._look, False
        return look

    def take_line(self) -> dict:
        """How the player says the line that is being sent: {'voice': one of VOICES, 'to': name, 'look': bool}. An
        interrupt that came in after the reply had ended is over with it."""
        self.poll()
        (voice, to), look = self._voice, self._look
        self._voice, self._look, self._cut = ('normal', ''), False, ''
        return {'voice': voice, 'to': to, 'look': look}
