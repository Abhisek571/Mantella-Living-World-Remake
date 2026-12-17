"""Runs Dual Input's keys and menu offline (World's papyrus_sim) on a made-up conversation, no Skyrim needed: the text key and the
speak key in every state of a talk, and switching it on and off.
usage: py -3 test/check_dual_input.py
"""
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
KEYWORDS = ('If', 'ElseIf', 'Else', 'EndIf', 'While', 'EndWhile', 'Return', 'Function', 'EndFunction', 'Event', 'EndEvent')
FUNCTIONS = ('SetDualInput', 'TypeLine', 'StopListening', 'SpeakLine', 'WaitForFirstTurn', 'SpeakToRoom', 'BindSpeakHotkey', 'IsMantellaHotkey', 'OnKeyDown')
TEXT_KEY, V_KEY, OTHER_KEY = 35, 47, 50
HOTKEYS = ('Start', 'End', 'CustomGameEvent', 'Radiant', 'Interrupt', 'NpcInitiative', 'NpcEvent', 'Wheel', 'Show')


def script_folder():
    """The parts of MantellaRepository Dual Input needs, as a script of its own."""
    text = (SOURCE / 'MantellaRepository.psc').read_text(encoding='utf-8')
    names = {word.lower(): word for word in KEYWORDS}
    parts = ['bool microphoneEnabled = false', 'bool useHotkeyToStartMic = false', 'bool dualInputEnabled = false', 'int MantellaSpeakHotkey = 0',
             f'int MantellaListenerTextHotkey = {TEXT_KEY}', f'int V_KEY = {V_KEY}', 'int HttpPort = 4999', 'bool _isWheelOpen = false',
             *(f'int Mantella{name}Hotkey = -1' for name in HOTKEYS)]
    parts += re.findall(r'(?m)^(?:bool|int) _(?:hadSpeakHotkey|wasMicrophoneEnabled|isTypingLine|isStartingToSpeak|isSpokenLineDue|linesBeforeSpeaking) = \w+', text)
    for name in FUNCTIONS:
        parts.append(re.search(rf'(?msi)^(?:bool )?(?:Function|Event) {name}\(.*?^End(?:Function|Event)', text)[0])
    script = re.sub(r'(?m)^(\s*)(\w+)\b', lambda m: m[1] + names.get(m[2].lower(), m[2]), '\n'.join(parts))
    script = re.sub(r'(?m)^(Actor|Form|int)\[\] (\w+)\s*$', r'\2 = None', script)
    script = script.replace('!utility.', '!Utility.')
    folder = Path(tempfile.mkdtemp())
    (folder / 'Keys.psc').write_text(script, encoding='utf-8')
    return folder


FOLDER = script_folder()


class Talk:
    """Mantella Remake's conversation and program, the parts the keys meet. log: what reached them."""

    def __init__(self, running=True, turn=True, early=False, lines=1, player_in=True):
        self.running, self.accepts, self.early, self.lines, self.player_in = running, turn or early, early, lines, player_in
        self.listening, self.ending, self.log = False, False, []
        self.mConsts = papyrus_sim.Namespace(KEY_REQUESTTYPE='type', KEY_REQUESTTYPE_INTERRUPT='interrupt', HTTP_ROUTE_MAIN='mantella')

    def IsRunning(self): return self.running
    def IsEnding(self): return self.ending
    def IsPlayersTurn(self): return self.accepts and not self.early
    def IsPlayerInConversation(self): return self.player_in
    def NpcLinesReceived(self): return self.lines

    def sendRequestForVoiceTranscribe(self):
        if self.accepts:
            self.accepts, self.listening = False, True
            self.log.append('listen')

    def GetPlayerTextInput(self):
        if self.accepts:
            self.log.append('box')
            self.while_open()
            self.ui.result = self.ui.typed
            if self.accepts and self.ui.typed:
                self.accepts = False
                self.log.append('typed')

    def while_open(self): pass
    def BeginSayToRoom(self): return True
    def EndSayToRoom(self): pass
    def Start(self): self.running, self.lines = True, 0
    def SetRoomStart(self, line, *_): self.log.append(('room', line))
    def StartConversation(self, actors): self.log.append('start')


class Screen:
    """UIExtensions' text box."""

    def __init__(self): self.typed, self.result = 'Hello.', 'an older line'
    def InitMenu(self, name): self.result = ''
    def GetMenuResultString(self, name): return self.result


class Player:
    """Someone at the keys. waits: what happens at each wait, in order."""

    def __init__(self, talk=None, dual=True):
        self.talk, self.ui, self.waits, self.sent, self.bound = talk or Talk(), Screen(), [], [], []
        self.talk.ui = self.ui
        http = papyrus_sim.Namespace(createDictionary=dict, setString=dict.__setitem__, setBool=dict.__setitem__, sendLocalhostHttpRequest=self.send)
        self.game = papyrus_sim.Game(
            FOLDER, ['Keys'], UIExtensions=self.ui, SKSE_HTTP=http, Quest=papyrus_sim.Namespace(GetQuest=lambda name: self.talk),
            MantellaShout=papyrus_sim.Namespace(SayToRoom=lambda repository, talk: self.talk.log.append('say to room')),
            RegisterHotkeys=lambda: None, UnregisterForKey=lambda key: None, WheelStaysOpen=lambda: False)
        self.keys, self.notes = self.game.Keys, self.game.notes
        self.keys.__dict__['self'] = self.keys
        self.keys.Utility.Wait = lambda seconds: self.waits.pop(0)() if self.waits else None
        self.keys.Utility.__dict__['IsInMenuMode'] = lambda: False
        if dual:
            self.keys.SetDualInput(True)

    def send(self, request, port, route):
        """The program's answer to the text key: it stops listening, unless something was said already."""
        self.sent.append(request)
        if self.talk.listening and not getattr(self.talk, 'spoken', False):
            self.talk.listening = False
            self.waits.append(lambda: setattr(self.talk, 'accepts', True))

    def press(self, key): self.keys.OnKeyDown(key)
    def text(self): self.press(TEXT_KEY)
    def speak(self): self.press(V_KEY)


def in_turn():
    player = Player()
    player.text()
    check('text key in the turn: the box opens and the line goes out', player.talk.log == ['box', 'typed'] and not player.notes, player.talk.log)
    player.talk.accepts = True
    player.speak()
    check('speak key in the next turn: it listens', player.talk.log[2:] == ['listen'], player.talk.log)
    player.speak()
    check('speak key while it listens: nothing more', player.talk.log[2:] == ['listen'], player.talk.log)
    player.text()
    check('text key while nothing was said: listening ends, then the box', player.talk.log[2:] == ['listen', 'box', 'typed'] and not player.talk.listening, player.talk.log)
    check('one request for that', len(player.sent) == 1 and player.sent[0] == {'type': 'interrupt', 'mlwr_type_instead': True}, player.sent)

    player = Player()
    player.speak()
    player.talk.spoken = True
    player.waits += [lambda: None] * 3 + [lambda: setattr(player.talk, 'lines', 2)]
    player.text()
    check('text key after something was said: no box, the NPC answers', player.talk.log == ['listen'] and not player.notes, (player.talk.log, player.notes))


def npcs_turn():
    player = Player(Talk(turn=False))
    player.text()
    player.speak()
    check('while the NPCs talk neither key does anything', not player.talk.log and not player.sent and not player.notes, player.talk.log)

    player = Player()
    player.talk.while_open = player.speak
    player.text()
    check('speak key as the box opens: the typed line is not lost', player.talk.log == ['box', 'typed'], player.talk.log)

    player = Player()

    def npc_speaks():
        player.talk.accepts, player.talk.lines = False, 2

    player.talk.while_open = npc_speaks
    player.text()
    check('an NPC takes the turn while typing: the player is told', player.talk.log == ['box'] and 'someone else spoke first' in str(player.notes), player.notes)

    player = Player()

    def talk_ends():
        player.talk.accepts = player.talk.running = False

    player.talk.while_open = talk_ends
    player.text()
    check('the talk ends while typing: the player is told', 'the conversation has ended' in str(player.notes), player.notes)
    player.ui.typed = ''
    player.notes.clear()
    player.talk.running = player.talk.accepts = True
    player.text()
    check('a box closed without a line says nothing', not player.notes, player.notes)


def starts():
    player = Player(Talk(running=False))
    player.text()
    check('text key with nobody talking: said to the room', player.talk.log == ['say to room'], player.talk.log)
    player = Player(Talk(running=False))
    player.speak()
    check('speak key with nobody talking: a room talk that listens', player.talk.log == [('room', ''), 'start'], player.talk.log)

    player = Player(Talk(early=True, lines=0))
    player.waits += [lambda: None] * 30 + [lambda: setattr(player.talk, 'early', False)]
    player.speak()
    check('speak key while a talk starts: says to wait, then listens', player.talk.log == ['listen'] and player.notes == ['Wait a moment before you speak...'], player.notes)
    player = Player(Talk(early=True, lines=0))
    player.waits += [player.text]
    player.speak()
    check('text key meanwhile: the typed line counts', player.talk.log == ['box', 'typed'], player.talk.log)
    player = Player(Talk(early=True, lines=0))
    player.waits += [lambda: setattr(player.talk, 'running', False)]
    player.speak()
    check('the talk is ended meanwhile: nothing listens', not player.talk.log, player.talk.log)


def switching():
    player = Player(dual=False)
    player.speak()
    player.text()
    check('off: the speak key does nothing, the text key is as before', player.talk.log == ['box', 'typed'] and player.keys.MantellaSpeakHotkey == 0, player.talk.log)
    player.keys.SetDualInput(True)
    check('switched on the first time: V is the speak key', player.keys.MantellaSpeakHotkey == V_KEY)
    player.keys.BindSpeakHotkey(-1)
    player.keys.SetDualInput(False)
    player.keys.SetDualInput(True)
    check('a key the player took away stays away', player.keys.MantellaSpeakHotkey == -1)
    player = Player(dual=False)
    player.keys.__dict__['MantellaWheelHotkey'] = V_KEY
    player.keys.SetDualInput(True)
    check('V in use by the wheel: no speak key yet', player.keys.MantellaSpeakHotkey == 0)

    player = Player(Talk(turn=False), dual=False)
    player.keys.__dict__['microphoneEnabled'] = player.talk.listening = True
    player.keys.SetDualInput(True)
    check("switched on: Remake's open microphone is off", not player.keys.microphoneEnabled)
    player.text()
    check('switched on while the microphone listened: the text key works at once', player.talk.log == ['box', 'typed'], player.talk.log)
    player.talk.accepts = True
    player.keys.SetDualInput(False)
    check('switched off in the turn: the microphone is back and listens', player.keys.microphoneEnabled and player.talk.log[-1] == 'listen', player.talk.log)


class Menu:
    """SkyUI's menu: options by number, with what they show."""
    OPTION_FLAG_NONE, OPTION_FLAG_DISABLED, OPTION_FLAG_WITH_UNMAP, TOP_TO_BOTTOM = 0, 1, 4, 2

    def __init__(self): self.options, self.messages = [], []

    def add(self, text, value=None, flags=0):
        self.options.append([text, value, flags])
        return len(self.options) - 1

    AddToggleOption = AddKeyMapOption = AddSliderOption = AddHeaderOption = add
    def SetToggleOptionValue(self, option, value): self.options[option][1] = value
    SetKeymapOptionValue = SetKeyMapOptionValue = SetToggleOptionValue
    def SetOptionFlags(self, option, flags): self.options[option][2] = flags
    def ShowMessage(self, text, *_): self.messages.append(text)
    def __getattr__(self, name): return -1 if name.startswith('oid_') else lambda *_: None


def menu():
    text = (SOURCE / 'MantellaMCM_GeneralSettings.psc').read_text(encoding='utf-8')
    names = {word.lower(): word for word in KEYWORDS}
    text = re.sub(r'(?m)^(\s*)(\w+)\b', lambda m: m[1] + names.get(m[2].lower(), m[2]), text)
    for written, meant in (('continue', 'go_on'), ('function', 'Function'), ('optionId', 'optionID'), ('debug', 'Debug')):  # Python minds its own words and case
        text = re.sub(rf'\b{written}\b', meant, text)
    folder = Path(tempfile.mkdtemp())
    (folder / 'MantellaMCM_GeneralSettings.psc').write_text(re.sub(r'(?i)\brepository\b', 'Repository', text), encoding='utf-8')
    page = papyrus_sim.Game(folder, ['MantellaMCM_GeneralSettings']).MantellaMCM_GeneralSettings
    player, mcm = Player(dual=False), Menu()
    repository = player.keys
    repository.__dict__.update({name: 0 for name in re.findall(r'Repository\.(\w+)', text, re.I) if name not in repository.__dict__})
    page.Render(mcm, repository)
    toggle, key = repository.oid_dualInputEnabled, repository.oid_keymapSpeakHotkey
    check('menu: off, with no key yet', mcm.options[toggle][1:] == [False, 0] and mcm.options[key][1] == -1, mcm.options)
    page.OptionUpdate(mcm, toggle, repository)
    microphone = [option[2] for option in mcm.options if option[0] in ('Enabled', 'Use Hotkey to Start Mic')][:2]
    check('menu: switched on, it shows the key and greys the microphone options', mcm.options[toggle][1] and mcm.options[key][1] == V_KEY
          and microphone == [1, 1] and repository.dualInputEnabled, mcm.options)
    page.KeyMapChange(mcm, key, TEXT_KEY, '', '', repository)
    check('menu: the text key cannot be the speak key too', repository.MantellaSpeakHotkey == V_KEY and 'a key each' in mcm.messages[-1], mcm.messages)
    page.KeyMapChange(mcm, key, OTHER_KEY, '', '', repository)
    check('menu: another key', repository.MantellaSpeakHotkey == OTHER_KEY and mcm.options[key][1] == OTHER_KEY, mcm.options[key])


for test in (in_turn, npcs_turn, starts, switching, menu):
    test()
print(f'{checklib.fails} failed')
sys.exit(1 if checklib.fails else 0)
