"""Where the page's answers come from: Mantella's settings and folders, the save being looked at, the people in it and what
the game wrote about them."""
import os
import re
import sys
import threading

from .. import characters, lw_state, memory, memory_ui, npc_page_ui, timeline, ui_overrides, ui_tab
from .http import missing, not_possible
from .read_store import ReadStore

NO_SAVE = 'There is no save yet. Talk to someone in the game first.'
NO_REF = 'The game has not met them yet. Talk to them once first.'


def slug(name: str) -> str:
    return re.sub(r'[^\w]+', '-', name.lower()).strip('-') or 'someone'


def person_id(name: str, ref_id: str = '') -> str:
    """"lydia-0A2C94": stays the same in every save and can be read in an address. x: no reference id yet."""
    return f"{slug(name)}-{ref_id.upper() or 'x'}"


def _stamp(path) -> int:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return 0


class Site:
    """What every page of one server shares. world: the name of a save's folder, '' for none."""

    def __init__(self, config, game_fn):
        self.config, self.game_fn = config, game_fn
        self.writing = threading.RLock()  # one change of the settings files at a time
        self._people: dict = {}  # world -> (what it was made from, list)

    # --- folders -----------------------------------------------------------------------------------------------------------

    @property
    def data_folder(self) -> str:
        """<the player's Mantella folder>/data/Skyrim"""
        folder = getattr(self.config, 'save_folder', None)
        return os.path.join(folder if isinstance(folder, str) and folder else ui_overrides.user_folder(), 'data', 'Skyrim')

    @property
    def conversations(self) -> str:
        return os.path.join(self.data_folder, 'conversations')

    @property
    def overrides(self) -> str:
        return npc_page_ui.OVERRIDES or os.path.join(self.data_folder, 'character_overrides')

    @property
    def csv(self) -> str:
        return npc_page_ui.CSV or ui_overrides.DEFAULT_CSV

    # --- the running game --------------------------------------------------------------------------------------------------

    def manager(self):
        """Mantella's GameStateManager, or None before the game has connected."""
        return self.game_fn() if self.game_fn else None

    def installed(self) -> set:
        """The parts of Living World that are installed."""
        return set(ui_tab.installed_modules())

    # --- saves -------------------------------------------------------------------------------------------------------------

    def worlds(self) -> list[str]:
        return memory_ui.saves(self.conversations)

    def newest(self) -> str:
        """The save of the last talk, else the one whose memories changed last; '' without saves."""
        hub = sys.modules.get(__package__.rpartition('.')[0])
        last = (getattr(hub, '_last_store', None) or {}).get('world_id')
        return npc_page_ui.default_save(self.conversations, self.worlds(), last) or ''

    def world(self, wanted: str = '') -> str:
        """The save to answer for: the one asked for, else the newest ('' when there is none)."""
        if not wanted:
            return self.newest()
        if wanted not in self.worlds():
            raise missing('That save is gone.')
        return wanted

    def live(self, world: str) -> bool:
        """The game's own files (who is with you, debts, fame) are about this save's character. They hold one character
        at a time, so for any other save they say nothing."""
        player = lw_state.load_player_name()
        if not world:
            return not self.worlds()
        return world == self.newest() and (not player or world.lower().startswith(memory.safe_part(player).lower()))

    def player(self, world: str) -> str:
        """The player character's name; a save's folder is named after them, with a number behind."""
        return (lw_state.load_player_name() if self.live(world) else '') or re.sub(r'\d+$', '', world).strip() or 'the player'

    def store(self, world: str) -> ReadStore:
        return ReadStore(self.conversations, world)

    def real_store(self, world: str) -> memory.MemoryStore:
        """For a change only."""
        if not world:
            raise not_possible(NO_SAVE)
        return memory.MemoryStore(self.conversations, world)

    # --- what the game wrote ----------------------------------------------------------------------------------------------

    def game_world(self, world: str) -> dict:
        return lw_state.load_world() if self.live(world) else {}

    def today(self, world: str) -> int | None:
        """The game's day in Mantella's count, as memories are dated (the first day is 1)."""
        day = lw_state.load_today() if self.live(world) else None
        return None if day is None else day + memory.MANTELLA_DAY

    def npcs(self, world: str) -> list[dict]:
        """Everyone the game wrote a file about, for this save's character: the newest file of each."""
        if not self.live(world):
            return []
        player, found = lw_state.load_player_name(), {}
        for data, stamp, base in characters._npc_files():
            name = str(data.get('name') or '').strip()
            if not name or lw_state.other_character(data.get('player'), player):
                continue
            data.setdefault('base_id', base)
            key = (name.lower(), memory_ui.mantella_ref(str(data.get('ref_id') or '')))
            if key not in found or stamp > found[key][0]:
                found[key] = (stamp, data)
        return sorted((data for _, data in found.values()), key=lambda d: str(d['name']).lower())

    def facts(self, npc: dict, prefix: str = 'fact_') -> list[dict]:
        """What the installed parts wrote down about someone (lw_state.game_facts)."""
        return lw_state.game_facts(npc, lw_state.load_today(), self.installed(), prefix)

    # --- people ------------------------------------------------------------------------------------------------------------

    def people(self, world: str) -> list[dict]:
        """[{id, name, ref_id, has, custom, follower, label}]: npc_page_ui.npc_list, made again when a file in one of its
        folders changed."""
        made_from = tuple(_stamp(p) for p in (self.csv, self.overrides, os.path.join(self.conversations, world),
                                              os.path.join(self.conversations, world, 'living_world'),
                                              os.path.join(lw_state.DATA_DIR, 'npc')))
        known = self._people.get(world)
        if known and known[0] == made_from:
            return known[1]
        followers = {str(n['name']) for n in self.npcs(world) if characters._int(n.get('follower')) > 0}
        listed = npc_page_ui.npc_list(self.conversations, world, csv_path=self.csv, overrides_dir=self.overrides, followers=followers)
        rows = [dict(p, id=person_id(p['name'], p.get('ref_id') or '')) for p in listed]
        self._people[world] = (made_from, rows)
        return rows

    def forget_people(self) -> None:
        self._people.clear()

    def find(self, world: str, wanted: str) -> dict:
        found = next((p for p in self.people(world) if p['id'] == wanted), None)
        if found is None:
            raise missing('There is nobody like that in this save.')
        return found

    def id_of(self, world: str, name: str, ref_id: str = '') -> str | None:
        """The page's id of someone named in a fact or an event; None when they have no page of their own."""
        low, ref = str(name or '').strip().lower(), memory_ui.mantella_ref(str(ref_id or ''))
        same = [p for p in self.people(world) if p['name'].lower() == low]
        exact = [p for p in same if ref and str(p.get('ref_id') or '').upper() == ref]
        chosen = exact or (same if len(same) == 1 else [])
        return chosen[0]['id'] if chosen else None

    def person(self, world: str, wanted: str, change: bool = False) -> npc_page_ui.Ctx:
        """One person as the Hub's own functions take them. change: with the real store, for a call that saves."""
        ctx = npc_page_ui.Ctx(self.conversations, world, self.find(world, wanted))
        ctx.player = self.player(world)
        if not change:
            ctx.store = self.store(world) if ctx.store is not None else None
            ctx.save_store = self.store(world) if ctx.save_store is not None else None
        if not self.live(world):
            ctx._speaker = {'name': ctx.name, 'ref_id': ctx.ref}  # what the game says is about another save
        return ctx

    def with_memories(self, world: str) -> list[dict]:
        """Those this save has something written down about."""
        return [p for p in self.people(world) if p['has']] if world else []

    def branch(self, world: str):
        """Which memories belong to the save that is loaded now (timeline.py); None: all of them."""
        return timeline.current(self.store(world)) if world and self.live(world) else None


def need_store(ctx) -> None:
    if ctx.store is None:
        raise not_possible(NO_REF if ctx.world_id else NO_SAVE)
