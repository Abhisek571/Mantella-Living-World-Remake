"""Dual Input in Mantella Remake's program: the speak key's line, with the text key, the NPCs, the end of the talk and a failing
speech-to-text in between. Remake's own Transcriber and our Conversation and GameStateManager run here; the microphone, the speech
detector and the speech-to-text service are fakes, so nothing is recorded.
usage: py -3.11 test/test_dual_input.py"""
import __future__
import ast
import logging
import sys
import threading
import time
import types
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace as Fake

sys.dont_write_bytecode = True
EDITION = Path(__file__).resolve().parents[1]
SOURCE = EDITION / 'program' / 'src'
REMAKE = EDITION.parent / 'build' / 'remake-src' / 'prog' / 'src'
if not REMAKE.is_dir():
    print("SKIP Remake's source is not here")
    sys.exit(0)
logging.disable(logging.CRITICAL)
PATIENCE = 5  # seconds a step may take before the test gives up
fails = 0


def check(name, ok, detail=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f': {detail}'))
    fails += not ok


def fake_module(name, **values):
    module = types.ModuleType(name)
    module.__dict__.update(values)
    sys.modules[name] = module
    return module


def wait_until(what):
    deadline = time.monotonic() + PATIENCE
    while not what():
        if time.monotonic() > deadline:
            raise AssertionError('waited too long')
        time.sleep(0.005)


# ---- the fakes
class Chunk(list):
    def copy(self): return self
    def flatten(self): return self


class NoMicrophone(Exception):
    pass


class Microphone:
    """sounddevice's InputStream. say() gives the sound of a word; SpeechDetector below takes the marks in it."""
    broken, opened, now = False, 0, None

    def __init__(self, callback, **_):
        if Microphone.broken:
            raise NoMicrophone('Error querying device -1')
        self.callback = callback

    def start(self):
        Microphone.now = self
        Microphone.opened += 1

    def stop(self): pass
    def close(self): Microphone.now = None

    @classmethod
    def hear(cls, *marks):
        wait_until(lambda: cls.now)
        for mark in marks:
            cls.now.callback(Chunk([mark]), 1, None, None)


class SpeechDetector:
    def __init__(self, **_): self.triggered = self.temp_end = self.current_sample = 0
    def __call__(self, chunk): return {chunk[0]: 1} if chunk[0] in ('start', 'end') else None


class SpeechError(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind, self.message = kind, message


class Service:
    """The speech-to-text service: text is what it makes of a recording, problem what goes wrong."""
    takes_hint, text, problem, load_problem, gate = True, 'Hello there.', None, None, None
    at_work = threading.Event()  # set while a recording waits at the gate

    def load(self):
        if Service.load_problem:
            raise Service.load_problem

    def transcribe(self, audio, hint, names, language):
        if Service.gate:
            Service.at_work.set()
            Service.gate.wait(PATIENCE)
        if Service.problem:
            raise Service.problem
        return Service.text


def build_backend(*_):
    if isinstance(Service.load_problem, ImportError):
        raise Service.load_problem
    return Service()


quiet = logging.getLogger('quiet')
choice = Fake(preset=Fake(name='Test', online=False, key_file=''), model='m', identity='same')
fake_module('numpy', float32=float, ndarray=list, array=lambda values, dtype=None: list(values), concatenate=lambda parts: [x for p in parts for x in p])
fake_module('onnxruntime', set_default_logger_severity=lambda level: None)
fake_module('sounddevice', InputStream=Microphone, PortAudioError=NoMicrophone)
fake_module('silero_vad', VADIterator=SpeechDetector, load_silero_vad=lambda onnx: None)
src = fake_module('src', __path__=[str(SOURCE), str(REMAKE)])
src.utils = fake_module('src.utils', time_it=lambda function: function, play_no_mic_input_detected_sound=lambda: None, clean_text=str.strip)
fake_module('src.config', __path__=[])
fake_module('src.config.config_loader', ConfigLoader=object)
fake_module('src.logs', __path__=[])
fake_module('src.logs.log_topic', LogTopic=Fake(MICROPHONE='m'))
fake_module('src.logs.topic_logger', get_topic_logger=lambda topic: quiet)
src.stt_backends = fake_module('src.stt_backends', __path__=[], STTChoice=object, chosen=lambda config: choice, build_backend=build_backend,
                               language_problem=lambda *_: '', key_for=lambda *_: ('', ''))
fake_module('src.stt_backends.base', SpeechBackend=object, SpeechError=SpeechError)
fake_module('src.stt_backends.names', is_hint_copy=lambda text, hint: False)

from src import dual_input  # noqa: E402  (needs the fakes above)

constants = {}
exec((REMAKE / 'http' / 'communication_constants.py').read_text(encoding='utf-8'), constants)
comm = constants['communication_constants']


def part_of(file, class_name, methods, **names):
    """The class with only these methods, as they stand in our file: the rest of the program isn't needed for them."""
    tree = ast.parse((SOURCE / file).read_text(encoding='utf-8'))
    found = next(node for node in tree.body if getattr(node, 'name', '') == class_name)
    found.bases, found.body = [], [node for node in found.body if getattr(node, 'name', '') in methods]
    missing = set(methods) - {node.name for node in found.body}
    assert not missing, missing
    code = compile(ast.Module([found], []), file, 'exec', __future__.annotations.compiler_flag)
    space = {'comm_consts': comm, 'utils': src.utils, 'time': time, 'log': quiet, 'microphone_log': quiet, **names}
    exec(code, space)
    return space[class_name]


class Nothing:
    """A conversation type or state no test here uses."""


ConversationPart = part_of('conversation/conversation.py', 'Conversation', [
    'uses_microphone', 'set_mic_setup', 'stop_waiting_for_player', 'type_instead', 'forget_event_picked', 'process_player_input',
    '__get_mic_names', 'stop_now'], shout=Nothing, ShoutState=Nothing, multi_npc_game_master=Nothing,
    stt_names=Fake(MicNames=lambda: Fake(hint='Lydia.', names=['Lydia'])), UserMessage=lambda config, text, name, system: Message(text),
    hold_players_line=lambda *_: None)
GamePart = part_of('game_manager.py', 'GameStateManager', [
    '__handle_player_input', '__take_spoken_line', '__prepare_speak_key', 'interrupt_conversation', 'process_stt_setup'],
    KEY_TYPE_INSTEAD=dual_input.KEY_TYPE_INSTEAD, LineTranscriber=dual_input.LineTranscriber, SPEECH_FAILED=dual_input.SPEECH_FAILED, LISTEN='listen')


class Message:
    def __init__(self, text): self.text = text
    def count_ingame_events(self): return 0
    def get_heard_dialogue(self): return ''


def settings(**values):
    return Fake(**{**dict(stt_language='en', listen_timeout=30, play_cough_sound=False, min_refresh_secs=0.3, pause_threshold=1, audio_threshold=0.4,
                          ptt_enabled=False, ptt_hotkey='V', proactive_mic_mode=False, save_mic_input=False, all_actions=[]), **values})


class Talk(ConversationPart):
    """A conversation in the player's turn. said: what reached the NPCs."""

    def __init__(self, config, people):
        self.said, self.stopped = [], False
        player = Fake(name='Kai')
        self.context = Fake(config=config, shout=None, npc_initiative=False, npcs_in_conversation=Fake(
            get_player_character=lambda: player, contains_multiple_npcs=lambda: people > 1, last_added_character=None))
        values = dict(
            context=self.context, mic_input=False, mic_ptt=False, stt=None, mic_names=None, is_event_picked=False, is_stopping=False,
            is_waiting_for_speech=False, speech_wait_lock=threading.Lock(), generation_start_lock=nullcontext(), allow_mic_input=True,
            game_master_turns=Fake(on_player_input=lambda: None), conversation_type=Fake(is_director_mode=lambda: False), was_directed=False,
            sentences=[], events_refresh_time=10, shown_picture=None, cancel_game_master_turn=lambda: None, stop_generation=lambda: None,
            build_mic_names=lambda: None, start_generating_npc_sentences=lambda: None, get_player_voiceline=lambda *_: None,
            does_dismiss_npc_from_conversation=lambda text: None, has_conversation_ended=lambda text: False,
            messages=Fake(forget_shown_pictures=lambda: None, add_message=lambda message: self.said.append(message.text)))
        for name, value in values.items():
            setattr(self, f'_Conversation__{name}', value)

    def update_game_events(self, message): return message
    def npc_actions(self): return []
    def request_interrupt(self): pass
    def interrupt_now(self): return True


class Game(GamePart):
    """The program as the game sees it, in text mode unless said otherwise."""

    def __init__(self, people=1, config=None, input_type=comm.KEY_INPUTTYPE_TEXT):
        config = config or settings()
        for name, value in dict(config=config, stt=None, mic_input=False, mic_ptt=False, is_taking_spoken_line=False, is_typing_instead=False,
                                stt_api_file='', api_file='', event_cancel_count=0, get_quest_tag_announcements=lambda data: [],
                                update_context=lambda *_: None).items():
            setattr(self, f'_GameStateManager__{name}', value)
        self.config, self.people, self.reply = config, people, None
        self.start(input_type)

    def start(self, input_type=comm.KEY_INPUTTYPE_TEXT):
        self.process_stt_setup({comm.KEY_INPUTTYPE: input_type})
        self.talk = Talk(self.config, self.people)
        self._GameStateManager__talk = self.talk
        self.set_up_talk()

    def switch_to(self, input_type):
        """The continue request after the microphone was switched in the game's menu."""
        self.process_stt_setup({comm.KEY_INPUTTYPE: input_type})
        self.set_up_talk()

    def set_up_talk(self):
        self.talk.set_mic_setup(self.stt, self._GameStateManager__mic_input, self._GameStateManager__mic_ptt)

    @property
    def stt(self): return self._GameStateManager__stt

    def type(self, line):
        return self._GameStateManager__handle_player_input({comm.KEY_REQUESTTYPE_PLAYERINPUT: line})

    def press_speak(self):
        """The speak key; the answer comes into self.reply."""
        def request():
            self.reply = self._GameStateManager__handle_player_input({comm.KEY_REQUESTTYPE_PLAYERINPUT: '', comm.KEY_PLAYERINPUT_DETAILSFOLLOW: True})
        self.reply, self.request = None, threading.Thread(target=request, daemon=True)
        self.request.start()

    def listening(self):
        self.press_speak()
        wait_until(lambda: self.talk._Conversation__is_waiting_for_speech)

    def press_text(self):
        self.interrupt_conversation({dual_input.KEY_TYPE_INSTEAD: True})

    def answer(self):
        self.request.join(PATIENCE)
        return self.reply

    def speak(self):
        """One whole line by voice, sent again by the game as it does."""
        self.listening()
        Microphone.hear('start', 'word', 'end')
        reply = self.answer()
        if reply.get(comm.KEY_REPLYTYPE) == comm.KEY_REQUESTTYPE_TTS:
            self.type(reply[comm.KEY_TRANSCRIBE])
        return reply


def fresh(**service):
    Microphone.broken, Microphone.opened, Microphone.now = False, 0, None
    for name, value in {'text': 'Hello there.', 'problem': None, 'load_problem': None, 'gate': None, **service}.items():
        setattr(Service, name, value)


TURN, HEARD, NPCS = comm.KEY_REPLYTYPE_PLAYERTALK, comm.KEY_REQUESTTYPE_TTS, comm.KEY_REPLYTYPE_NPCTALK


def note_of(reply): return reply.get(comm.KEY_VOICE_NOTICES)
def kind_of(reply): return reply and reply.get(comm.KEY_REPLYTYPE)


def line_by_line():
    for people in (1, 3):
        fresh()
        game = Game(people)
        typed = game.type('Good day.')
        check(f'{people} NPC(s): typing never opens the microphone', kind_of(typed) == NPCS and Microphone.opened == 0 and game.stt is None, typed)
        spoken = game.speak()
        check(f'{people} NPC(s): the speak key takes one line', kind_of(spoken) == HEARD and game.talk.said == ['Good day.', 'Hello there.'], game.talk.said)
        check(f'{people} NPC(s): the microphone is closed before they answer', Microphone.now is None and not game.stt.is_listening)
        game.type('And goodbye.')
        game.speak()
        check(f'{people} NPC(s): typed and spoken in turn, each once', game.talk.said == ['Good day.', 'Hello there.', 'And goodbye.', 'Hello there.'], game.talk.said)
    model = game.stt
    game.start()
    check('the next talk keeps the loaded model, with a closed microphone', game.stt is model and not model.is_listening)


def typing_while_listening():
    fresh()
    game = Game()
    game.listening()
    game.press_text()
    reply = game.answer()
    check('typing while nothing was said yet: the turn comes back without a note', reply == {comm.KEY_REPLYTYPE: TURN}, reply)
    check('typing while nothing was said yet: the microphone is closed', Microphone.now is None)
    game.type('I type.')
    game.speak()
    check('typing while listening: neither line is lost or doubled', game.talk.said == ['I type.', 'Hello there.'], game.talk.said)

    game.listening()
    Microphone.hear('start', 'word')
    wait_until(lambda: game.stt.has_player_spoken)
    game.press_text()
    Microphone.hear('end')
    check('typing after the first word: the spoken line counts', kind_of(game.answer()) == HEARD, game.reply)

    fresh(gate=threading.Event())
    game.listening()
    Microphone.hear('start', 'word', 'end')
    Service.at_work.wait(PATIENCE)
    game.press_text()
    Service.gate.set()
    check('typing while the recording becomes text: the spoken line counts', kind_of(game.answer()) == HEARD, game.reply)

    game.press_text()
    check('the text key with nothing listening changes nothing', kind_of(game.speak()) == HEARD, game.reply)


def typing_before_listening():
    """The key comes while the model is still loading: nothing is listened to, and the next press works."""
    fresh()
    game, loading, go_on = Game(), threading.Event(), threading.Event()
    load = Service.load

    def slow_load(self):
        loading.set()
        go_on.wait(PATIENCE)

    Service.load = slow_load
    try:
        game.press_speak()
        loading.wait(PATIENCE)
        game.press_text()
        go_on.set()
        reply = game.answer()
    finally:
        Service.load = load
    check('typing while speech-to-text loads: the turn comes back', kind_of(reply) == TURN and Microphone.now is None, reply)
    check('and the next spoken line is heard', kind_of(game.speak()) == HEARD, game.reply)


def ends_and_events():
    fresh()
    game = Game()
    game.listening()
    game.talk.stop_now()
    check('the talk ends while listening: no line, microphone closed', kind_of(game.answer()) == TURN and not game.talk.said and Microphone.now is None, game.reply)
    game.start()
    check('and the next talk listens again', kind_of(game.speak()) == HEARD, game.reply)
    game.listening()
    game.interrupt_conversation({comm.KEY_EVENT_KIND: 'random'})
    check('an event from the wheel ends the listening', game.answer() == {comm.KEY_REPLYTYPE: TURN} and Microphone.now is None, game.reply)


def nothing_heard():
    patience, dual_input.NO_SPEECH_SECONDS = dual_input.NO_SPEECH_SECONDS, 0.2
    try:
        fresh()
        game = Game()
        game.press_speak()
        reply = game.answer()
        check('nobody speaks: the microphone closes by itself and it says so', note_of(reply) == [dual_input.NOTHING_HEARD] and Microphone.now is None, reply)
        game.listening()
        Microphone.hear('start')
        time.sleep(0.5)
        Microphone.hear('word', 'end')
        check('a line longer than the wait is heard to its end', kind_of(game.answer()) == HEARD, game.reply)
    finally:
        dual_input.NO_SPEECH_SECONDS = patience
    fresh(text='')
    reply = game.speak()
    check('only noise: the turn comes back', kind_of(reply) == TURN and note_of(reply) == [dual_input.NOTHING_HEARD], reply)


def not_set_up():
    for name, service in (('no key', {'load_problem': SpeechError('no_key', 'No key')}), ('its program is missing', {'load_problem': ImportError('gone')}),
                          ('the service refuses', {'problem': SpeechError('key_refused', 'Refused')})):
        fresh(**service)
        game = Game()
        reply = game.speak() if 'problem' in service else (game.press_speak(), game.answer())[1]
        check(f'speech-to-text, {name}: the player is told', kind_of(reply) == TURN and note_of(reply) == [dual_input.SPEECH_FAILED], reply)
        check(f'speech-to-text, {name}: typing works', kind_of(game.type('Hello.')) == NPCS and game.talk.said == ['Hello.'], game.talk.said)
        fresh()
        check(f'speech-to-text, {name}: it works once it is fixed', kind_of(game.speak()) == HEARD, game.reply)
    fresh()
    Microphone.broken = True
    game = Game()
    game.press_speak()
    check('no microphone: the player is told', note_of(game.answer()) == [dual_input.NO_MICROPHONE], game.reply)
    Microphone.broken = False
    check('and it works once there is one', kind_of(game.speak()) == HEARD, game.reply)


def switched_mid_talk():
    config = settings(ptt_enabled=True, proactive_mic_mode=True)
    fresh()
    game = Game(config=config, input_type=comm.KEY_INPUTTYPE_MIC)
    check("the microphone alone keeps the player's push-to-talk", game.stt.ptt_enabled and game.stt.proactive_mic_mode)
    game.switch_to(comm.KEY_INPUTTYPE_TEXT)
    check('switched on during a talk: the speak key works, push-to-talk or not', kind_of(game.speak()) == HEARD, game.reply)
    game.switch_to(comm.KEY_INPUTTYPE_MIC)
    check('switched off during a talk: the microphone settings are back', game.stt.ptt_enabled and game.stt.proactive_mic_mode and game.talk.uses_microphone)

    fresh()
    game = Game(input_type=comm.KEY_INPUTTYPE_MIC)
    game.listening()
    game.press_text()
    check('switched on while the open microphone listens: the text key still ends it', kind_of(game.answer()) == TURN and Microphone.now is None, game.reply)


def without_dual_input():
    fresh()
    game = Game()
    game.type('Hello.')
    game.start()
    check('off, typing: no speech-to-text is loaded', game.stt is None)
    game = Game(input_type=comm.KEY_INPUTTYPE_MIC)
    check('off, microphone: a line is heard as before', kind_of(game.speak()) == HEARD and game.talk.said == ['Hello there.'], game.talk.said)
    game.switch_to(comm.KEY_INPUTTYPE_TEXT)
    check('off, microphone switched off: speech-to-text is let go', game.stt is None)


for test in (line_by_line, typing_while_listening, typing_before_listening, ends_and_events, nothing_heard, not_set_up, switched_mid_talk, without_dual_input):
    test()
print(f'{fails} failed')
sys.exit(1 if fails else 0)
