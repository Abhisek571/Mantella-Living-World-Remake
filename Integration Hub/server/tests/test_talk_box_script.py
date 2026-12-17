"""Runs MLW_TalkBox.psc on a made-up game (script_sim.py): which buttons show, what each one does, the key, and what is
watched during a talk (a fight, walking away, people called by a shout, what the player aims at).
Run with a Python 3.11: test_talk_box_script.py <repo server dir>"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

SERVER = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(SERVER), str(Path(__file__).resolve().parent)]
import script_sim  # noqa: E402
from papyrus_sim import Person  # noqa: E402

SOURCE = (SERVER.parent / 'Source/Scripts/MLW_TalkBox.psc').read_text(encoding='utf-8')
SOURCE = SOURCE.replace('ObjectReference aimed = None', 'Actor aimed = None').replace('ObjectReference written = None', 'Actor written = None').replace('(self, ', '(None, ').replace('Actor Property PlayerRef Auto', '')
HUB, FOLDER = 'Mantella Living World - Integration Hub.esp', 'MantellaLivingWorld/'
FAILS = []
def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (('  -> ' + str(detail)) if not cond else ''))
    if not cond:
        FAILS.append(name)


class Npc(Person):
    fights = asleep = hostile = False
    dragon = False
    def IsInCombat(self): return self.fights
    def GetSleepState(self): return 3 if self.asleep else 0
    def IsUnconscious(self): return False
    def IsHostileToActor(self, other): return self.hostile
    def GetCurrentScene(self): return None
    def HasKeywordString(self, word): return self.dragon
    def GetActorOwner(self): return None


class Sword:
    def GetDisplayName(self): return 'Iron Sword'
    def GetBaseObject(self): return NS(GetType=lambda: 41)
    def GetActorOwner(self): return NS(GetName=lambda: 'Adrianne')


class Files(script_sim.JsonFiles):
    """Lists and ClearAll too."""
    def ClearAll(self, file): self.copies[file] = {}; self.pending.add(file)
    def _rows(self, file, key): return self.copy(file).setdefault('list ' + key, [])
    def StringListAdd(self, file, key, value): self._rows(file, key).append(value)
    def StringListCount(self, file, key): return len(self._rows(file, key))
    def StringListRemoveAt(self, file, key, at): self._rows(file, key).pop(at)
    IntListCount = StringListCount
    def IntListGet(self, file, key, at): return self._rows(file, key)[at]


class World:
    """One talk with these people; done holds what the box's other scripts and Mantella were asked to do."""

    def __init__(self, *names, ready=1, vision=0, around=(), **switches):
        self.done, self.boxes, self.answers, self.waiting, self.commanded, self.console, self.arousal = [], [], [], True, False, False, False
        self.sky, self.indoors = 0, False
        self.running, self.aim, self.enemy, self.menu = True, None, None, False
        files = Files()
        files.disk[FOLDER + 'talk_box.json'] = {'ready': ready, 'vision': vision}
        files.disk[FOLDER + 'annoyances.json'] = switches
        done = self.done.append
        self.channel = NS(AwaitingPlayer=lambda: self.waiting, TurnRequested=lambda: done('turn'),
                          InMantellaTalk=lambda npc: npc in self.people)
        self.talk = NS(IsRunning=lambda: self.running, IsPlayerInConversation=lambda: True, CountActorsInConversation=lambda: len(self.people),
                       GetActorInConversationByIndex=lambda i: self.people[i], EndConversation=lambda: done('end'),
                       AddTeammatesInEarshot=lambda: done('companions'), AddActorsToConversation=lambda a: self.people.extend(a),
                       AddIngameEvent=lambda text: done(('event', text)), RequestContinueConversation=lambda: done('continue'))
        setup = NS(PickTemperament=lambda npc: done('temperament'))
        self.globals = {0x805: script_sim.Global(199), 0x80C: script_sim.Global(34), 0x80F: script_sim.Global(0), 0x81B: script_sim.Global(48),
                        0x823: self.channel, 0x821: setup}
        everything = lambda *a, **k: None
        self.keys = []
        game = script_sim.start({'MLW_TalkBox': SOURCE}, {HUB: self.globals, 'Mantella.esp': {0x3D41A: self.talk}},
            JsonUtil=files, SkyMessage=NS(ShowArray=self.show), UI=NS(IsTextInputEnabled=lambda: False),
            PapyrusUtil=NS(SliceStringArray=lambda a, first, last: script_sim.Array(a[first:last + 1])),
            MiscUtil=NS(ScanCellNPCs=lambda centre, radius: script_sim.Array(self.around)), UIExtensions=NS(
                InitMenu=everything, OpenMenu=everything, GetMenuResultString=lambda menu: 'It rains.'),
            MLW_Command=NS(Give=lambda: done('command'), HasText=bool, ListNames=lambda n: n.replace('|', ' and '),
                           AskForTurn=lambda talk, channel, event: done(('event turn', event)), RequestEventTurn=lambda talk, channel: done('event turn'),
                           WaitForPlayerTurn=lambda talk, channel: self.waiting),
            MLW_Release=NS(Ask=lambda npc: done('release'), WasCommanded=lambda npc: self.commanded),
            MLW_Common=NS(PluginLoaded=lambda plugin: self.arousal, IsMinor=lambda npc: npc.child),
            MLW_Console=NS(Give=lambda: done('console'), IsOn=lambda: self.console),
            RegisterForKey=self.keys.append, UnregisterForKey=self.keys.remove, RegisterForCrosshairRef=everything,
            UnregisterForCrosshairRef=everything, UnregisterForUpdate=everything,
            Weather=NS(GetCurrentWeather=lambda: NS(GetClassification=lambda: self.sky)))
        self.game, self.files, self.box = game, files, game.MLW_TalkBox
        self.box.Utility.__dict__.update(IsInMenuMode=lambda: self.menu, GetCurrentRealTime=lambda: game.real, Wait=lambda s: None)
        self.box.Game.__dict__['GetCurrentCrosshairRef'] = lambda: self.aim
        self.box.Debug.__dict__['Notification'] = game.notes.append
        self.walked, self.pace = 0.0, 60.0  # the player's own way, 60 units per second unless a test says they stand still
        game.player.GetPositionX, game.player.GetPositionY = lambda: self.walked, lambda: 0.0
        game.player.IsInCombat, game.player.GetCombatTarget = lambda: False, lambda: self.enemy
        game.player.IsInInterior = lambda: self.indoors
        game.player.GetCurrentLocation = lambda: NS(GetName=lambda: 'Riverwood', HasKeyword=lambda kind: False)
        game.player.GetDistance = lambda npc: npc.distance
        self.people = [game.player] + [Npc(game, n, 100 + i) for i, n in enumerate(names)]
        self.around = [Npc(game, n, 200 + i, teammate=n == 'Lydia') for i, n in enumerate(around)]
        self.box.OnInit(); self.box.OnTalkStarted(); self.second()

    def show(self, text, buttons):
        self.boxes.append((text, [b for b in buttons]))
        answer = self.answers.pop(0)
        assert answer in buttons, (answer, buttons)
        return answer

    def tap(self, *answers, hold=0.1):
        self.answers = list(answers)
        before = len(self.boxes)
        self.box.OnKeyUp(48, hold)
        return [buttons for _, buttons in self.boxes[before:]]

    def second(self, times=1):
        for _ in range(times):
            self.game.real += 1
            self.walked += self.pace
            self.box.OnUpdate()

    def picks(self):
        data = self.files.disk.get(FOLDER + 'talk_control.json', {})
        return list(zip(data.get('list do', []), data.get('list text', [])))


REST = ['Remember this moment', 'Commands...', 'End the talk', 'Close']
# ---------- which buttons ----------
w = World('Hulda')
check('one NPC, waiting for you', w.tap('Close') == [['Shout', *REST]], w.boxes)
w.waiting = False
check('she is speaking: Interrupt first', w.tap('Close') == [['Interrupt', 'Shout', *REST]], w.boxes[-1])
w = World('Hulda', 'Saadia', vision=1, around=['Lydia', 'Mikael'])
w.people[2].distance = 50.0
check('two NPCs, pictures on, a follower left out', w.tap('Close') == [['Whisper to Saadia', 'Shout', 'Look around', 'Bring my companions', *REST]], w.boxes)
w.aim = w.people[1]
check('the one aimed at gets the whisper', w.tap('Close')[0][0] == 'Whisper to Hulda')
w = World('Hulda', 'Saadia', ready=0, vision=1, around=['Lydia'])
check('a Mantella that does not read the picks: only what works without it', w.tap('Close') == [REST], w.boxes)
w = World('Hulda')
check('commands: the two that always work', w.tap('Commands...', 'Back', 'Close')[1] == ['Absolute Command', 'Add an event', 'Back'])
w.commanded = w.console = w.arousal = True
check('commands: all of them', w.tap('Commands...', 'Back', 'Close')[1] == ['Absolute Command', 'Add an event', 'Release from commands', 'Temperament', 'Console command', 'Back'])
check('Back opens the first box again', len(w.tap('Commands...', 'Back', 'Close')) == 3)
w.people[1].child = True
check('no temperament for a child', 'Temperament' not in w.tap('Commands...', 'Back', 'Close')[1])

# ---------- what they do ----------
for button, done in (('Absolute Command', 'command'), ('Add an event', ('event', 'It rains.\n')), ('Release from commands', 'release'),
                     ('Console command', 'console')):
    w.done.clear(); w.tap('Commands...', button)
    check(f'{button}: the hotkey\'s own', w.done == [done], w.done)
w.people[1].child = False; w.done.clear(); w.tap('Commands...', 'Temperament'); check('Temperament: the hotkey\'s own', w.done == ['temperament'])
w.done.clear(); w.tap('End the talk'); check('End the talk', w.done == ['end'])
w = World('Hulda', 'Saadia', around=['Lydia'])
w.tap('Bring my companions'); check('companions: Mantella\'s own rule', w.done == ['companions'])
w.tap('Whisper to Hulda'); check('whisper is told to Mantella\'s side', w.picks() == [('whisper', 'Hulda')])
w.tap('Say it normally')
check('the box says so and lets you take it back', 'You whisper your next line.' in w.boxes[-1][0] and w.picks()[-1] == ('normal', ''))
w.people[1].distance = 300.0; w.aim = w.people[1]; w.tap('Whisper to Hulda')
check('too far away to whisper: you hear it', w.game.notes[-1] == 'Step closer to Hulda before you whisper.')
w.waiting = True; w.second(); w.waiting = False; w.second()
check('once the line is said the next is ordinary', 'Say it normally' not in w.tap('Close')[0])
for _ in range(25):
    w.tap('Shout')
    w.tap('Say it normally')
check('the file stays short', len(w.picks()) == 20)

w = World('Hulda', vision=1); w.sky = 2; w.game.day = 100.75
w.tap('Remember this moment')
check('a moment: what, where, when, the weather, and a picture', w.done == [('event', 'The player asks everyone here to remember this moment: Riverwood, at dusk, in the rain.'), 'event turn']
      and w.picks() == [('look', '')], w.done)
w.box.OnTalkStarted(); here = w.files.disk[FOLDER + 'here.json']
check('the talk\'s place and weather for the Hub', (here['weather'], here['outdoors'], here['hour']) == ('rain', 1, 18), here)
w.indoors = True; w.box.OnTalkStarted(); check('no weather indoors', w.files.disk[FOLDER + 'here.json']['weather'] == '')

# ---------- the key ----------
w = World('Hulda'); w.waiting = False
w.tap(hold=0.5); check('holding it interrupts, no box', w.picks() == [('interrupt', '')] and not w.boxes)
w.waiting = True; w.tap(hold=0.5); check('nothing to interrupt while she waits for you', len(w.picks()) == 1)
w.menu = True; check('nothing in a menu', w.tap() == []); w.menu = False
w.running = False; check('nothing outside a talk', w.tap() == [])
check('its own key', w.keys == [48])
w.globals[0x81B].value = 34; w.box.SyncKey(); check('a key the hub already uses is left to that', w.keys == [])
w.globals[0x81B].value = 0; w.box.SyncKey(); check('no key', w.keys == [])

# ---------- a fight ----------
w = World('Hulda'); w.waiting = False
w.enemy = Npc(w.game, 'Bandit', 300); w.people[1].fights = True; w.second(3)
check('a fight cuts the reply and they speak once', w.picks() == [('danger', '')] and w.done == [('event turn', 'A fight breaks out with Bandit.')], w.done)
w.people[1].fights = False; w.second(); w.people[1].fights = True; w.second()
check('again within 30 s: nothing', len(w.done) == 1)
w.people[1].fights = False; w.second(40); w.enemy.dragon = True; w.waiting = True; w.people[1].fights = True; w.second()
check('a dragon later, while they wait for you: no cut, one turn', len(w.picks()) == 1 and w.done[-1] == ('event turn', 'A dragon attacks.'))
w = World('Hulda', fight_cuts_in=0); w.people[1].fights = True; w.second(2); check('switched off', w.done == [] and w.picks() == [])
w = World('Hulda'); w.enemy = w.people[1]; w.people[1].fights = True; w.second(2); check('the enemy is the one you talk to: left alone', w.done == [])

# ---------- walking away ----------
w = World('Hulda')
for d in (900, 1000, 1100): w.people[1].distance = d; w.second()
check('three seconds: not yet', w.done == [] and w.picks() == [])
w.people[1].distance = 1200; w.second()
check('four seconds: goodbye through Mantella', w.picks() == [('leave', '')] and w.done == ['turn', 'continue'], w.done)
w = World('Hulda')
for d in (900, 1000, 500, 900, 1000, 1100): w.people[1].distance = d; w.second()
check('coming back cancels it', w.picks() == [])
w = World('Hulda')
for d in (1200, 1150, 1100, 1000, 900): w.people[1].distance = d; w.second()
check('she leads and you catch up: stays', w.picks() == [])
w = World('Hulda'); w.people[1].distance = 900; w.second(); w.people[1].distance = 90000; w.second(4)
check('fast travel: ends without a goodbye', w.picks() == [] and w.done[:1] == ['end'])
w = World('Hulda'); w.people[1].teammate = True
for d in (900, 1000, 1100, 1200, 1300): w.people[1].distance = d; w.second()
check('never with a follower', w.picks() == [] and w.done == [])
w = World('Hulda'); w.pace = 0.0
for d in (900, 1000, 1100, 1200, 1300): w.people[1].distance = d; w.second()
check('she walks on and you stand still: the talk stays', w.picks() == [] and w.done == [])
w = World('Hulda'); w.waiting = False; w.tap('Remember this moment')
check('their turn never comes: the moment is kept anyway', [d[0] for d in w.done] == ['event'])
w = World('Hulda', walk_away_ends=0)
for d in (900, 1000, 1100, 1200, 1300): w.people[1].distance = d; w.second()
check('switched off', w.picks() == [] and w.done == [])

# ---------- a shout ----------
w = World('Hulda', around=['Mikael', 'Saadia', 'Sinmir', 'Bandit'])
w.around[2].asleep = w.around[3].hostile = True
w.tap('Shout')
near = w.files.disk[FOLDER + 'shout_near.json']['list name']
check('only people awake and friendly can come', near == ['Mikael', 'Saadia'], near)
w.files.disk[FOLDER + 'shout_join.json'] = {'key': '1', 'list who': [1]}; w.second(2)
check('the one called joins once and they react', [p.name for p in w.people[1:]] == ['Hulda', 'Saadia'] and w.done == [('event turn', 'Saadia heard the shout and joined the talk.')], w.done)
w = World('Hulda', around=['Mikael']); w.files.disk[FOLDER + 'shout_join.json'] = {'key': '1', 'list who': [0]}; w.second(3)
check('no shout: an old answer is ignored', len(w.people) == 2)
w = World('Hulda', around=['Mikael'], shout_joins=0); w.tap('Shout')
check('switched off: nobody can be called', w.files.disk[FOLDER + 'shout_near.json'] == {})

# ---------- what the player aims at ----------
w = World('Hulda'); aimed = lambda: w.files.disk[FOLDER + 'pointing.json']
w.box.InMantellaTalk = None
w.box.OnCrosshairRefChange(Sword()); w.box.__dict__['cast'] = lambda value, kind: (value if kind != 'Actor' or isinstance(value, Person) else None) if kind not in ('int',) else int(bool(value))
w.second(); check('a sword and its owner', aimed() == {'name': 'Iron Sword', 'kind': 'item', 'dead': 0, 'owner': 'Adrianne', 'gone': 0}, aimed())
w.box.OnCrosshairRefChange(None); w.second(); check('looked away', aimed()['gone'] == 1)
w.box.OnCrosshairRefChange(w.people[1]); w.second(); check('the one you talk to is never "this"', aimed()['gone'] == 1)

print('RESULT: ' + ('ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}'))
sys.exit(1 if FAILS else 0)
