"""Runs MRB_Dates.psc (outings agreed in a talk) on a made-up game. Run: py -3.11 test/test_outings.py"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'Integration Hub' / 'server' / 'tests'))
import script_sim  # noqa: E402
from papyrus_sim import Person  # noqa: E402

SOURCES = {name: (REPO / 'Relationships/Source/Scripts' / f'{name}.psc').read_text(encoding='utf-8').replace('(self, ', '(None, ')
           .replace('Actor Property PlayerRef Auto\n', '').replace('Actor[] members\n', 'Actor members = None\n')
           .replace('Actor[] homeward ', 'Actor homeward = None ') for name in ('MRB_Dates',)}
FAILS = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)


class Npc(Person):
    fights, moved, home = False, 0, 0
    lost = 1  # the first move home is lost, as in the live test
    def MoveToMyEditorLocation(self): self.home += 1
    def GetCurrentLocation(self): return 'home' if self.home > self.lost else 'away'
    def GetEditorLocation(self): return 'home'
    def IsInCombat(self): return self.fights
    def GetActorBase(self): return self
    def EvaluatePackage(self): pass
    def MoveTo(self, ref, x=0, y=0, z=0): self.moved += 1; self.loaded = True


class Lists:
    """StorageUtil's string lists."""
    def __init__(self, storage): self.rows, self.storage = [], storage
    def __getattr__(self, name): return getattr(self.storage, name)
    def StringListAdd(self, form, key, value, again=True):
        if again or value not in self.rows: self.rows.append(value)
    def StringListCount(self, form, key): return len(self.rows)
    def StringListGet(self, form, key, at): return self.rows[at]
    def StringListClear(self, form, key): self.rows.clear()


class Trip:
    def __init__(self, *people, answer='Yes', at=100.5):
        self.events, self.walking, self.here = [], [], 'Riverwood'
        common = NS(AddEvent=self.events.append, Hud=lambda line: None, NpcFile=lambda npc: f'MantellaLivingWorld/npc/{npc.form_id:06X}.json', FileIsOthers=lambda base, path: False,
                  IsMinor=lambda npc: npc.child, ListAdd=lambda done, item, last: item if not done else done + (' and ' if last else ', ') + item)
        self.lists = Lists(None)
        walk = object()
        self.game = script_sim.start(
            SOURCES, {'Skyrim.esm': {0x04B037: walk}}, MRB_Common=common, StorageUtil=self.lists, UnregisterForUpdate=lambda: None,
            ActorUtil=NS(CountPackageOverride=lambda npc: sum(name == npc.name for name, _ in self.walking),
                         AddPackageOverride=lambda npc, pack, rank, flags: self.walking.append((npc.name, pack is walk)),
                         RemovePackageOverride=lambda npc, pack: self.walking.remove((npc.name, True)) if (npc.name, True) in self.walking else None))
        self.game.day = at
        self.game.player.__class__ = Npc
        self.game.player.GetCurrentLocation = lambda: NS(GetName=lambda: self.here)
        self.people = []
        for row in people:
            npc = Npc(self.game, row[0], 0x1000 + len(self.people), **row[1])
            self.people.append(npc)
        self.answer = answer
        self.script = self.game.MRB_Dates

    def plan(self, place='Riverwood', when='now', date=False):
        self.game.answers.append(self.answer)
        self.script.Plan(script_sim.Array(self.people + [None] * (3 - len(self.people))), place, when, date)
        return self

    def tick(self, times=1, hours=0.0):
        for _ in range(times):
            self.game.day += hours / 24
            self.script.OnUpdate()
        return self

    def file(self, npc):
        path = f'MantellaLivingWorld/npc/{npc.form_id:06X}.json'
        return self.game.files.disk.get(path, {})

    def memory(self, npc, prefix='memory_add_moment_'):
        return [v for k, v in self.file(npc).items() if k.startswith(prefix)]


LYDIA, HULDA, LUCIA = ('Lydia', dict(teammate=True)), ('Hulda', {}), ('Lucia', dict(child=True))

t = Trip(HULDA).plan(date=True)
check('the box names who, where and that it is a date', t.game.boxes[0][0] == 'Date with Hulda to Riverwood?', t.game.boxes)
check('she walks along, and knows it', t.walking == [('Hulda', True)] and 'as a date' in t.file(t.people[0])['fact_maras_outing'], t.file(t.people[0]))
t.here = 'Whiterun'; t.tick(4, hours=0.5); t.script.EndOuting('they said goodbye')
text = t.memory(t.people[0])
check('one moment: who, where, how long, how it ended',
      text == ['100|0.9|Kai and I went out together, as a date: Riverwood and Whiterun, for about 2 hours; it ended when they said goodbye.'], text)
check('she goes home, nothing left behind', t.walking == [] and 'fact_maras_outing' not in t.file(t.people[0]))
t.script.EndOuting('they said goodbye'); check('ending twice does nothing', len(t.memory(t.people[0])) == 1)

t = Trip(HULDA, answer='No').plan()
check('No: nothing happens, the talk hears it', t.walking == [] and 'chose not to go' in t.events[0])
t = Trip(LYDIA, HULDA, LUCIA).plan(date=True)
check('with a child along it is no date for anyone', t.game.boxes[0][0].startswith('Outing with Lydia, Hulda and Lucia') and not any('date' in str(t.file(p)) for p in t.people))
check('a follower already walks with you', [n for n, _ in t.walking] == ['Hulda', 'Lucia'])
t.tick(2, hours=1); t.script.EndOuting('they said goodbye')
check('each remembers the others', 'with Hulda and Lucia' in t.memory(t.people[0])[0] and 'with Lydia and Lucia' in t.memory(t.people[1])[0])

t = Trip(HULDA).plan(); t.walking.clear(); t.tick()
check('another mod took her walk away: she walks along again, once', t.walking == [('Hulda', True)], t.walking)
t.tick(); check('and is not given it twice', t.walking == [('Hulda', True)], t.walking)

t = Trip(HULDA).plan(); t.tick(13, hours=1)
check('over after twelve hours', t.walking == [] and len(t.memory(t.people[0])) == 1)
t = Trip(HULDA).plan(); t.tick(1, hours=1); t.game.player.fights = True; t.tick(11)
check('a short fight does not end it', t.walking != []); t.tick(1)
check('a long one does', t.walking == [] and 'a fight broke out' in t.memory(t.people[0])[0])
t = Trip(HULDA, LYDIA).plan(); t.tick(1, hours=1); t.people[0].dead = True; t.tick()
check('somebody died: only the living remember, and not as a fond moment', t.walking == [] and t.memory(t.people[0], 'memory_add_') == [] and t.memory(t.people[1]) == [] and 'someone died' in t.memory(t.people[1], 'memory_add_rel_')[0])
t = Trip(HULDA).plan(); t.tick(1, hours=1); t.people[0].loaded = False; t.tick(1, hours=4)
check('fast travel: she comes along', t.people[0].moved == 1 and t.walking != [])
trip = Trip(HULDA).plan(); trip.tick(1, hours=4)  # the game took her along by itself, as in the live test
check('not moved to you when she is there already', trip.people[0].moved == 0); trip.script.EndOuting('they said goodbye')
trip.tick(); check('far from home: not moved while you see her', trip.people[0].home == 0)
trip.people[0].loaded = False; trip.tick(6); check('put back home out of sight, again when the first move was lost, then left alone', trip.people[0].home == 2, trip.people[0].home)
t.people[0].loaded = False; t.tick(12)
check('left behind: they parted', t.walking == [] and 'separate ways' in t.memory(t.people[0])[0])
t = Trip(HULDA).plan(); t.script.EndOuting('they said goodbye')
check('a minute is no outing to remember', t.memory(t.people[0]) == [] and t.walking == [])

t = Trip(HULDA).plan(when='evening')
check('this evening: nobody walks yet', t.walking == [] and 'this evening' in t.game.boxes[0][0])
t.tick(1, hours=5.9); check('not before six', t.walking == [])
t.people[0].distance = 90000.0; t.tick(1, hours=0.5); check('not while she is elsewhere', t.walking == [])
t.people[0].distance = 300.0; t.tick(); check('at six, when you are there', t.walking != [])
t = Trip(HULDA).plan(when='evening'); t.people[0].distance = 90000.0; t.tick(2, hours=7)
check('you never came', t.walking == [] and 'did not come' in t.memory(t.people[0], 'memory_add_rel_')[0])
t = Trip(HULDA).plan(when='evening'); t.script.EndOuting('x'); t.tick(2, hours=7)
check('called off: no hard feelings', t.memory(t.people[0], 'memory_add_rel_') == [])
t = Trip(HULDA, at=100.8).plan(when='evening'); check('already evening: now', t.walking != [])
t = Trip(HULDA).plan(); t.script.Plan(script_sim.Array([t.people[0], None, None]), 'Riften', 'now', False)
check('one outing at a time', len(t.game.boxes) == 1 and 'already out' in t.events[-1])

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
