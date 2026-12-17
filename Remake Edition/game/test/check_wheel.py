"""Runs the Conversation Wheel's scripts offline (World's papyrus_sim) on a made-up game, no Skyrim needed:
  - all eight places are filled in every situation, and an option never moves;
  - an option that cannot be used now says why, is grey, and does nothing but show that reason when picked;
  - the wheel works with any of the modules missing;
  - children and Jarls are never asked along, guards and stewards are;
  - picking an option does what it says, in a second ring too;
  - our copy of MantellaRepository only adds to Mantella Remake's (when its source is here).
usage: py -3 test/check_wheel.py
"""
import difflib
import itertools
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
GAME = Path(__file__).resolve().parent.parent
ROOT = GAME.parent.parent
sys.path.insert(0, str(ROOT / 'World' / 'test'))
import checklib
import papyrus_sim
from checklib import check

SOURCE = GAME / 'Source' / 'Scripts'
REMAKE = ROOT / 'build' / 'remake-src' / 'spell' / 'Scripts' / 'Source'
SCRIPTS = ['MantellaWheel', 'MLWR_Modules', 'MLWR_Ask', 'MLWR_WheelParty', 'MLWR_WheelWorld', 'MLWR_WheelHub', 'MLWR_WheelText']
KEYWORDS = ('If', 'ElseIf', 'Else', 'EndIf', 'While', 'EndWhile', 'Return', 'Function', 'EndFunction')
HUB, FOLLOWERS, WORLD = (f'Mantella Living World - {name}.esp' for name in ('Integration Hub', 'Followers', 'World'))
NFF = 'nwsFollowerFramework.esp'
EVERYTHING = {HUB, FOLLOWERS, WORLD, NFF}
TOO_LONG = 40  # letters: more would be too small to read in the middle of the wheel

# place, clockwise from the top right -> the labels it may have
FIRST = [{'Talk', 'Interrupt', 'Step in', 'Join'}, {'Tell everyone'}, {'Approach'}, {'Show'}, {'My party'}, {'Ask along', 'Orders...'},
         {'Make a deal'}, {'More...'}]
MORE = [{'To us'}, {'Around us'}, {'Surprise'}, {'A scene'}, {'Private'}, {'Less chatter'}, {'Game dialogue'}, {'Direct'}]
ORDERS = [{'Wait, follow'}, {'Come here'}, {'Fight style'}, {'Fight plan'}, {'Gear'}, {'Keep safe'}, {'Take a rest'}, {'Part ways'}]


class Person(papyrus_sim.Person):
    """Someone in the made-up game."""

    def __init__(self, game, name, form_id, **values):
        self.jarl = values.pop('jarl', False)
        self.member = values.pop('member', False)
        self.unavailable = values.pop('unavailable', '')
        self.waiting = values.pop('waiting', 0)
        super().__init__(game, name, form_id, **values)
        self.teammate = self.teammate or self.member
        self.sent, self.fighting = [], False

    def IsDisabled(self): return False
    def GetDistance(self, other): return other.distance
    def IsInCombat(self): return self.fighting
    def GetActorValue(self, name): return self.waiting
    def GetCombatTarget(self): return None
    def SendModEvent(self, name): self.sent.append(name)


class Recorder:
    """Any function call is written down as (name, arguments)."""

    def __init__(self, **values):
        self.calls = []
        self.__dict__.update(values)

    def __getattr__(self, name):
        return lambda *args: self.calls.append((name, *args))

    def called(self, name):
        return [call[1:] for call in self.calls if call[0] == name]


class Talk(Recorder):
    """Mantella Remake's conversation."""

    def __init__(self, running=False, player_in=False, npc_event=False, shouting=False, pending=False, people=()):
        super().__init__(running=running, player_in=player_in, npc_event=npc_event, shouting=shouting, pending=pending)
        self.people, self.turn = list(people), True
        self.Participants = papyrus_sim.Namespace(HasForm=lambda who: who in self.people)

    def IsRunning(self): return self.running
    def IsPlayerInConversation(self): return self.player_in
    def IsNpcEvent(self): return self.npc_event
    def IsShouting(self): return self.shouting
    def IsEventPending(self): return self.pending
    def IsPlayersTurn(self): return self.turn
    def GetIsTalking(self): return False
    def Start(self): self.running = True

    def StartConversation(self, people):
        self.player_in, self.people = True, list(people)
        self.calls.append(('StartConversation', *people))

    def AddActorsToConversation(self, people):
        self.people += people
        self.calls.append(('AddActorsToConversation', *people))


class Wheel:
    """UIWheelMenu: keeps what each ring showed, then picks the next prepared place."""

    def __init__(self):
        self.picks, self.rings, self.repository = [], [], None

    def reset(self):
        self.shown = {name: [missing] * 8 for name, missing in
                      (('optionLabelText', ''), ('optionText', ''), ('optionEnabled', False), ('optionTextColor', 0xFFFFFF))}
        return self

    def SetPropertyIndexInt(self, name, slot, value): self.shown[name][slot] = value
    SetPropertyIndexBool = SetPropertyIndexString = SetPropertyIndexInt
    def SetPropertyInt(self, name, value): self.start = value

    def OpenMenu(self, target):
        self.rings.append(self.shown)
        place = self.picks.pop(0) if self.picks else None
        self.repository.choice = -1 if place is None else slot_of(place)
        return 255


class Repository(Recorder):
    """Mantella Remake's MantellaRepository, the parts the wheel asks for."""

    def __init__(self, **values):
        super().__init__(choice=-1, enableVanillaDialogueAwareness=False, microphoneEnabled=False, useHotkeyToStartMic=False, dualInputEnabled=False,
                         heard=True, key_held=True, MantellaSpell=Recorder())
        self.__dict__.update(values)

    def IsHeardLinesInstalled(self): return self.heard
    def GetWheelChoice(self): return self.choice
    def WasWheelCancelled(self): return self.choice < 0
    def NextWheelRing(self): return self.key_held
    def SetVanillaDialogues(self, on): self.enableVanillaDialogueAwareness = on


class Followers(Recorder):
    """The Followers module."""
    ORDER_LEAVE, ORDER_WAIT, ORDER_FOLLOW, ORDER_PASSIVE, ORDER_AGGRESSIVE, ORDER_WEAR, ORDER_STYLE = 1, 2, 3, 4, 5, 6, 10

    def __init__(self, members):
        super().__init__(members=members)

    def Controller(self): return 'nff'
    def InParty(self, nff, who): return who in self.members
    def PartyMembers(self, nff): return (self.members + [None] * 12)[:12]
    def IsMinor(self, who): return who.child
    def IsJarl(self, who): return who.jarl
    def IsMantellaFollower(self, who): return False


def slot_of(place):
    """UIWheelMenu's slots: 0-3 down the left side, 4-7 down the right."""
    return 4 + place if place < 4 else 7 - place


def prepared_sources():
    """The scripts with Remake's lower-case keywords written the way papyrus_sim reads them."""
    folder = Path(tempfile.mkdtemp())
    names = {word.lower(): word for word in KEYWORDS}
    for name in SCRIPTS:
        text = (SOURCE / f'{name}.psc').read_text(encoding='utf-8')
        text = re.sub(r'(?m)^(\s*)(\w+)\b', lambda m: m[1] + names.get(m[2].lower(), m[2]), text)
        text = re.sub(r'(\w+)\.Length\b', r'len(\1)', text)
        (folder / f'{name}.psc').write_text(text, encoding='utf-8')
    return folder


FOLDER = prepared_sources()


class World:
    """One situation: who is looked at, which talk runs, what is installed."""

    def __init__(self, target=None, talk=None, installed=EVERYTHING, members=(), **repository):
        self.talk, self.wheel, self.repository = talk or Talk(), Wheel(), Repository(**repository)
        self.wheel.repository = self.repository
        self.followers, self.services, self.command = Followers(list(members)), Recorder(), Recorder()
        self.shout, self.typed, self.groups = Recorder(), 'A wolf howls.', {1: 1, 5: 1}
        self.ui = Recorder(IsMenuOpen=lambda name: False)
        checks = papyrus_sim.Namespace(UnavailableReason=lambda who, in_combat=False: who.unavailable,
                                       IsAvailableNpc=lambda who: who.unavailable == '')
        self.game = papyrus_sim.Game(
            FOLDER, SCRIPTS, UI=self.ui, MantellaActorChecks=checks, MantellaShout=self.shout, MLW_Command=self.command,
            Quest=papyrus_sim.Namespace(GetQuest=lambda name: self.talk),
            PapyrusUtil=papyrus_sim.Namespace(ActorArray=lambda size: [None] * size),
            MLW_Annoyances=papyrus_sim.Namespace(GroupState=self.groups.get, SetGroup=self.groups.__setitem__, ApplyAll=lambda: None),
            UIExtensions=papyrus_sim.Namespace(GetMenu=lambda name, reset: self.wheel.reset(), InitMenu=lambda name: None,
                                               OpenMenu=lambda name: 0, GetMenuResultString=lambda name: self.typed))
        self.game.storage.HasIntValue = lambda form, key: self.game.storage.GetIntValue(form, key, None) is not None
        self.player, self.notes = Person(self.game, 'Kai', 0x14), self.game.notes
        self.target = target and Person(self.game, **{'form_id': 0x100, **target})
        if self.target and self.target.member:
            self.followers.members.append(self.target)
        if self.talk.player_in:
            self.talk.people.append(self.player)
        self.connect(installed)

    def connect(self, installed):
        """Gives the scripts this situation's game functions."""
        forms = {(0x800, FOLLOWERS): self.followers, (0x80B, WORLD): self.services}
        engine = papyrus_sim.Namespace(
            GetPlayer=lambda: self.player, GetCurrentCrosshairRef=lambda: self.target,
            GetFormFromFile=lambda form, plugin: forms.get((form, plugin)) if plugin in installed else None,
            GetModByName=lambda plugin: 255, GetLightModByName=lambda plugin: 1 if plugin in installed else 65535)
        for name in SCRIPTS:
            script = getattr(self.game, name).__dict__
            script['Game'] = engine
            script['Utility'].__dict__.update(WaitMenuMode=lambda s: None, CreateFloatArray=lambda size: [0.0] * size)
            for module, function in ((FOLLOWERS, 'MLWR_WheelParty'), (WORLD, 'MLWR_WheelWorld'), (HUB, 'MLWR_WheelHub')):
                if module not in installed:
                    script[function] = None  # as in the game: a script that names a missing one cannot be used

    def open(self, *places):
        """Opens the wheel and picks these places, one per ring. Returns what each ring showed, by place."""
        self.wheel.picks, self.wheel.rings = list(places), []
        self.game.MantellaWheel.Open(self.repository)
        return [[{name: values[slot_of(place)] for name, values in ring.items()} for place in range(8)] for ring in self.wheel.rings]


def check_ring(name, ring, places, problems):
    """Every place is filled with its own option, and a grey one gives its reason."""
    for place, (option, labels) in enumerate(zip(ring, places)):
        label, text, grey = option['optionLabelText'], option['optionText'], option['optionTextColor'] != 0xFFFFFF
        if label not in labels:
            problems.append(f'{name}: place {place} is {label!r}')
        if not option['optionEnabled'] or not text or len(text) > TOO_LONG:
            problems.append(f'{name}: {label!r} cannot be read ({text!r})')
        if grey != text.startswith(('Needs', 'Not ', 'Only', 'Look', 'Join the talk', 'Never', 'A Jarl', 'Travels', 'Wait for', 'Private already')):
            problems.append(f'{name}: {label!r} grey={grey} but says {text!r}')


TARGETS = {'nobody': None, 'stranger': {'name': 'Belethor'}, 'child': {'name': 'Mila', 'child': True}, 'jarl': {'name': 'Balgruuf', 'jarl': True},
           'member': {'name': 'Lydia', 'member': True}, 'waiting member': {'name': 'Lydia', 'member': True, 'waiting': 1},
           'other follower': {'name': 'Serana', 'teammate': True}}
TALKS = {'no talk': {}, 'in a talk': {'running': True, 'player_in': True}, 'shouting': {'running': True, 'player_in': True, 'shouting': True},
         'event on its way': {'running': True, 'player_in': True, 'pending': True}, 'watching a scene': {'running': True, 'npc_event': True},
         'others talk': {'running': True}}


def every_situation():
    """Each target, talk and set of installed modules: nothing moves, nothing is left empty, nothing breaks."""
    problems, seen = [], 0
    installs = [set(some) for size in range(5) for some in itertools.combinations(sorted(EVERYTHING), size)]
    for (who, target), (state, talk), installed in itertools.product(TARGETS.items(), TALKS.items(), installs):
        name = f'{who}, {state}, with {sorted(installed)}'
        world = World(target and dict(target), Talk(**talk), installed, heard=bool(len(installed) % 2))
        first, more = world.open(7)
        check_ring(name, first, FIRST, problems)
        check_ring(name, more, MORE, problems)
        seen += 2
        if first[5]['optionLabelText'] == 'Orders...':
            check_ring(name, world.open(5)[1], ORDERS, problems)
            seen += 1
        if not {FOLLOWERS, NFF} <= installed and not first[5]['optionText'].startswith('Needs'):
            problems.append(f'{name}: asking along without the Followers module')
        if who in ('child', 'jarl') and first[5]['optionTextColor'] == 0xFFFFFF:
            problems.append(f'{name}: can be asked along')
        for place, option in enumerate(first):  # a grey option only shows its reason
            if option['optionTextColor'] != 0xFFFFFF:
                world.talk.calls.clear()
                world.notes.clear()
                world.open(place)
                if world.notes != [option['optionText']] or world.talk.calls or world.player.sent:
                    problems.append(f'{name}: picking grey {option["optionLabelText"]!r} did {world.notes} {world.talk.calls}')
    check(f'{seen} rings: every option in its place, readable, grey ones with their reason', not problems, problems[:5])


def asking_along():
    """The talk starts, the event is neutral and goes out in the player's turn; a child is never asked."""
    event = 'Kai asks Belethor to travel along with them.'
    world = World({'name': 'Belethor'})
    world.open(5)
    check('Ask along: starts the talk', world.talk.called('StartConversation') == [(world.player, world.target)], world.talk.calls)
    check('Ask along: one neutral event, then the NPC goes on', world.talk.calls[-2:] == [('AddIngameEvent', event), ('SayAsPlayer', '.')], world.talk.calls)

    world = World({'name': 'Belethor'}, Talk(running=True, player_in=True))
    world.open(5)
    check('Ask along in a talk: they are added, no second talk', world.talk.called('AddActorsToConversation') == [(world.target,)]
          and not world.talk.called('StartConversation'), world.talk.calls)
    world.talk.calls.clear()
    world.open(5)
    check('Ask along: someone in the talk is not added again', not world.talk.called('AddActorsToConversation') and world.talk.called('AddIngameEvent') == [(event,)],
          world.talk.calls)

    world = World({'name': 'Belethor'}, microphoneEnabled=True)
    world.open(5)
    check('Ask along, open microphone: the event waits for the next line', world.talk.called('AddIngameEvent') == [(event,)] and not world.talk.called('SayAsPlayer'),
          world.talk.calls)

    world = World({'name': 'Belethor', 'unavailable': 'asleep'})
    world.open(5)
    check("Ask along: someone who can't talk starts nothing and it says why", world.notes == ["Belethor can't talk now: asleep"] and not world.talk.calls, world.notes)

    for talk in TALKS.values():
        world = World({'name': 'Mila', 'child': True}, Talk(**talk))
        world.open(5)
        check('a child is never asked along', not world.talk.called('AddIngameEvent') and not world.talk.called('StartConversation'), world.talk.calls)

    world = World({'name': 'Belethor'})
    world.open(6)
    check('Make a deal: the event names the matter only', world.talk.called('AddIngameEvent') == [('Kai has a matter of gold or goods to settle with Belethor.',)], world.talk.calls)


def party():
    """My party is the framework's party: near, free to talk, nearest first; without the module Remake's own list."""
    def members(game):
        near, far, busy, close = (Person(game, name, 0x200 + i) for i, name in enumerate(('Uthgerd', 'Mjoll', 'Jenassa', 'Lydia')))
        near.distance, far.distance, busy.unavailable, close.distance = 400.0, 9000.0, 'asleep', 100.0
        return near, far, busy, close

    world = World()
    near, far, busy, close = members(world.game)
    world.followers.members += [near, far, busy, close]
    world.open(4)
    check('My party: the members nearby who can talk, nearest first', world.talk.called('StartConversation') == [(world.player, close, near)]
          and len(world.talk.called('SetGroupStart')) == 1, world.talk.calls)
    world = World()
    world.open(4)
    check('My party: nobody there starts nothing', not world.talk.calls and world.notes == ['Nobody from your party is nearby and free to talk'], world.notes)
    world = World(installed={HUB, WORLD})
    near, *_ = members(world.game)
    world.game.MantellaWheel.__dict__['FindNearbyCompanions'] = lambda repository, talk: [near]
    world.open(4)
    check("My party without the Followers module: Remake's companions", world.talk.called('StartConversation') == [(world.player, near)], world.talk.calls)


def orders():
    """Each order reaches the module's own function."""
    cases = [({'name': 'Lydia', 'member': True}, 0, [], ('Order', 2)), ({'name': 'Lydia', 'member': True, 'waiting': 1}, 0, [], ('Order', 3)),
             ({'name': 'Lydia', 'member': True}, 1, [], ('Gather',)), ({'name': 'Lydia', 'member': True}, 2, ['Bow'], ('Order', 10, 'ranged')),
             ({'name': 'Lydia', 'member': True}, 2, ['Keep out of fights'], ('Order', 4)), ({'name': 'Lydia', 'member': True}, 2, ['Cancel'], None),
             ({'name': 'Lydia', 'member': True}, 4, [], ('Order', 6)), ({'name': 'Lydia', 'member': True}, 6, [], ('Relax',)),
             ({'name': 'Lydia', 'member': True}, 7, [], ('Order', 1))]
    for target, place, answers, expected in cases:
        world = World(dict(target))
        world.game.answers += answers
        world.open(5, place)
        calls = [tuple(part for part in call if part is not world.target) for call in world.followers.calls]
        check(f'Orders, {sorted(ORDERS[place])[0]} {answers}', calls == ([expected] if expected else []), calls)
    world = World({'name': 'Lydia', 'member': True})
    world.open(5, 5)
    check('Orders, Keep safe', world.services.calls == [('KeepSafe', world.target)], world.services.calls)
    world.open(5, 3)
    check('Orders, Fight plan: a talk about it', 'plan for the next fight' in str(world.talk.called('AddIngameEvent')), world.talk.calls)
    world = World({'name': 'Lydia', 'member': True}, key_held=False)
    check('letting the key go between two rings opens and does nothing more', len(world.open(5, 7)) == 1 and not world.followers.calls, world.followers.calls)


def more():
    """The More ring: chatter off and back as it was, and Direct."""
    world = World()
    world.groups[5] = 0
    world.open(7, 5)
    check('Less chatter: both groups off', world.groups == {1: 0, 5: 0}, world.groups)
    ring = world.open(7, 5)[1]
    check('Less chatter again: each as it was before', world.groups == {1: 1, 5: 0} and 'back' in ring[5]['optionText'], world.groups)

    for answer, typed, event in (('Just this scene', 'A wolf howls.', [('A wolf howls.',)]), ('Just this scene', '', []), ('Cancel', 'x', [])):
        world = World(None, Talk(running=True, player_in=True))
        world.typed = typed
        world.game.answers.append(answer)
        world.open(7, 7)
        check(f'Direct, {answer}, typed {typed!r}', world.talk.called('AddIngameEvent') == event and not world.command.calls, world.talk.calls)
    world = World(None, Talk(running=True, player_in=True))
    world.game.answers.append('Until I release it')
    world.open(7, 7)
    check("Direct, Until I release it: the Hub's Absolute Command", world.command.calls == [('Give',)], world.command.calls)
    world = World(None, Talk(running=True, player_in=True, shouting=True))
    world.open(7, 4)
    check('Private: shouting ends', world.talk.called('SetShout') == [(False,)], world.talk.calls)
    world = World(None, Talk(running=True, player_in=True))
    world.open(1)
    check('Tell everyone in a talk: shouting on, text box open', world.talk.calls == [('SetShout', True), ('GetPlayerTextInput',)], world.talk.calls)
    check('the text moves to the middle of the circle', middle_text() == (250.0, 250.0), middle_text())


def middle_text():
    """Where MLWR_WheelText puts the middle of the text field (its box is -2 to 111 by -2 to 56.1 in wheelmenu.swf)."""
    world = World()
    world.game.MLWR_WheelText.MoveToMiddle()
    set_to = {path.rsplit('.', 1)[1]: value for menu, path, value in world.ui.called('SetFloat')}
    return (round(set_to['_x'] + 54.5 * set_to['_xscale'] / 100), round(set_to['_y'] + 27.05 * set_to['_yscale'] / 100))


def ring_script():
    """The part of our MantellaRepository that tells the closing of one ring from the next, as a script of its own."""
    text = (SOURCE / 'MantellaRepository.psc').read_text(encoding='utf-8')
    names = {word.lower(): word for word in (*KEYWORDS, 'Event', 'EndEvent')}
    parts = ['bool _isWheelOpen = true', 'bool _isRingShown = true', 'int _wheelChoice = -1', 'bool _wasWheelCancelled = false', 'int MantellaWheelHotkey = 48']
    for name in ('NextWheelRing', 'IsThisRingClosed', 'OnWheelClosed'):
        parts.append(re.search(rf'(?ms)^(?:bool Function|Event) {name}\(.*?^End(?:Function|Event)', text)[0])
    script = re.sub(r'(?m)^(\s*)(\w+)\b', lambda m: m[1] + names.get(m[2].lower(), m[2]), '\n'.join(parts))
    folder = Path(tempfile.mkdtemp())
    (folder / 'Ring.psc').write_text(script, encoding='utf-8')
    screen = {'open': False, 'closes_after': None}

    def wait(seconds):
        if screen['closes_after'] is not None:
            screen['closes_after'] -= 1
            screen['open'] = screen['closes_after'] > 0

    game = papyrus_sim.Game(folder, ['Ring'], UI=papyrus_sim.Namespace(IsMenuOpen=lambda name: screen['open']), WheelStaysOpen=lambda: False,
                            EndWheelWait=lambda: None, Input=papyrus_sim.Namespace(IsKeyPressed=lambda key: True))
    game.Ring.Utility.WaitMenuMode = wait
    return game.Ring, screen


def late_closing():
    """The first ring's closing can be reported after the second is on its way: that must not close the second (found in review)."""
    def closed(ring):
        ring.OnWheelClosed('', '', 0.0, None)
        return ring.__dict__['_wasWheelCancelled']

    ring, screen = ring_script()
    ring.NextWheelRing()
    check('a late closing before the second ring shows is not for it', not closed(ring))
    ring, screen = ring_script()
    screen['open'] = True
    check('a late closing while the second ring stays on screen is not for it', not closed(ring))
    ring, screen = ring_script()
    check('Escape closes the ring', closed(ring))
    ring, screen = ring_script()
    screen.update(open=True, closes_after=3)
    check('Escape closes the ring, reported before it is off the screen', closed(ring))


def same_as_remake():
    """Our MantellaRepository holds every line of Remake's, in order: a newer Remake shows up here."""
    name = 'MantellaRepository.psc'
    if not (REMAKE / name).is_file():
        print("SKIP Remake's source is not here")
        return
    theirs, ours = ((folder / name).read_text(encoding='utf-8').splitlines() for folder in (REMAKE, SOURCE))
    changed = [line for line in difflib.ndiff(theirs, ours) if line.startswith('- ')]
    check("MantellaRepository: only lines added to Remake's", not changed, changed[:3])


def main():
    every_situation()
    asking_along()
    party()
    orders()
    more()
    late_closing()
    same_as_remake()
    print(f'{checklib.fails} failed')
    sys.exit(1 if checklib.fails else 0)


if __name__ == '__main__':
    main()
