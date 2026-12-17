# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""Pocket TTS as a voice service: ready-made voices for everyone, and an NPC's own voice when the player installed it.

The program itself is in pocket_program.py. A line it cannot speak raises at once: the backup voice takes it, or Mantella
shows it as a subtitle."""
import atexit
import hashlib
import threading
import wave

import requests

from src import extensions, own_voices, utils
from src.config.config_loader import ConfigLoader
from src.tts import pocket_program
from src.tts.synthesization_options import SynthesizationOptions
from src.tts.ttsable import TTSable

logger = utils.get_logger()

# Kyutai's ready-made voices. Left out: cosette and jean (not for commercial use, so not for a video either) and alba
# (neither clearly a man nor a woman)
MEN = ('bill_boerst', 'charles', 'daan', 'george', 'giovanni', 'javert', 'juergen', 'marius', 'michael', 'paul',
       'peter_yearsley', 'rafael', 'stuart_bell')
WOMEN = ('anna', 'azelma', 'caro_davy', 'eponine', 'estelle', 'eve', 'fantine', 'jane', 'lola', 'mary', 'vera')
FEMALE = 1  # how the game writes it
LINE_TIMEOUT = (2, 60)  # seconds to connect, and to wait for the line
SAMPLE_RATE, HEADER = 24000, 44


class TTSServiceFailure(Exception):
    pass


def built_in(names: list[str], gender: int | None) -> str:
    """The ready-made voice for an NPC whose voice type is names[0]: always the same one, spread over all of them."""
    names = [own_voices.clean(n) for n in names if own_voices.clean(n)]
    said = next((n for n in names if 'male' in n), '')  # the game's own voice types begin with Male or Female
    female = 'female' in said if said else gender == FEMALE
    voices = WOMEN if female else MEN
    number = int(hashlib.sha256((names[0] if names else '').encode('utf-8')).hexdigest(), 16)
    return voices[number % len(voices)]


_shared: dict = {}  # {user folder: (PocketProgram, ClonedVoices)}


def shared(user_folder: str):
    """The one running program of this Mantella: settings are read again often, the program must not restart each time."""
    if user_folder not in _shared:
        folder = pocket_program.home(user_folder)
        program = pocket_program.PocketProgram(folder)
        atexit.register(program.stop)
        _shared[user_folder] = (program, pocket_program.ClonedVoices(user_folder, folder))
    return _shared[user_folder]


def speak(text: str, voice: str) -> bytes:
    """The line as 16-bit mono samples. voice is a ready-made voice's name or a URL. Raises requests.RequestException
    when the program does not answer and TTSServiceFailure when it refuses the line."""
    reply = requests.post(f'{pocket_program.URL}/tts', files={'text': (None, text), 'voice_url': (None, voice)}, timeout=LINE_TIMEOUT)
    if reply.status_code != 200 or len(reply.content) <= HEADER:
        raise TTSServiceFailure(f"Pocket TTS did not speak with the voice '{voice}' (answer {reply.status_code})")
    return reply.content[HEADER:]  # it streams, so its own header does not know the length


def write_wav(path: str, samples: bytes) -> None:
    with wave.open(path, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        out.writeframes(samples[:len(samples) // 2 * 2])


def copy_voices(user_folder: str, language: str) -> None:
    """Copies the installed follower voices in the background, when the player gave a token."""
    program, cloned = shared(user_folder)
    threading.Thread(target=lambda: cloned.make_all(language, pocket_program.read_token(program.folder)), daemon=True,
                     name='pocket-tts-clone').start()


def start(user_folder: str, language: str) -> None:
    """Starts the program in the background, then loads every voice once: the first use of one takes seconds."""
    program, _ = shared(user_folder)

    def when_ready():
        copy_voices(user_folder, language)
        for voice in MEN + WOMEN:
            try:
                speak('Yes.', voice)
            except (requests.RequestException, TTSServiceFailure) as e:
                logger.warning(f"Pocket TTS could not load the voice '{voice}': {e}")

    program.start(language, when_ready)


class PocketTTS(TTSable):
    @utils.time_it
    def __init__(self, config: ConfigLoader, game=None) -> None:
        super().__init__(config)
        self.unreachable = False  # whether the last line failed because of the program (src.tts.backup reads it)
        self._user_folder = config.save_folder
        self._program, self._cloned = shared(self._user_folder)
        self._genders: dict[str, int] = {}  # voice type -> what the game said: Mantella does not repeat it per line
        self._voice, self._own = '', ''
        start(self._user_folder, self._language)

    @utils.time_it
    def synthesize(self, voice, voiceline, in_game_voice, csv_in_game_voice, voice_accent, synth_options, advanced_voice_model=None):
        self._last_voice = ''  # stock keeps the voice of the NPC before when both share a generic one
        return super().synthesize(voice, voiceline, in_game_voice, csv_in_game_voice, voice_accent, synth_options, advanced_voice_model)

    @utils.time_it
    def change_voice(self, voice: str, in_game_voice: str | None = None, csv_in_game_voice: str | None = None, advanced_voice_model: str | None = None, voice_accent: str | None = None, voice_gender: int | None = None, voice_race: str | None = None):
        names = [own_voices.clean(n) for n in (advanced_voice_model, in_game_voice, csv_in_game_voice, voice) if own_voices.clean(n)]
        if names and voice_gender is not None:
            self._genders[names[0]] = voice_gender
        self._own, self._voice = '', ''
        own = own_voices.pick(self._user_folder, in_game_voice, advanced_voice_model) or (names[0] if names else '')
        url = self._cloned.url(own, self._language) if own else None
        if url:
            self._own, self._voice = own, url
        else:
            self._voice = built_in(names, self._genders.get(names[0]) if names else None)
        self._last_voice = names[0] if names else self._voice

    @utils.time_it
    def tts_synthesize(self, voiceline: str, final_voiceline_file: str, synth_options: SynthesizationOptions):
        if self._own and not extensions.registry().filter('voice_allowed', True, {'voice': self._own}):
            own_voices.write_silence(final_voiceline_file, voiceline)
            return
        if not self._program.ready():
            self.unreachable = True
            raise TTSServiceFailure(f'Pocket TTS is not ready ({self._program.state()})')
        text = ' '.join(voiceline.replace('*', '').split())
        try:
            samples = speak(text, self._voice)
        except requests.RequestException as e:
            self.unreachable = True
            raise TTSServiceFailure(f'Pocket TTS does not answer: {e}') from e
        except TTSServiceFailure:
            self.unreachable = False
            raise
        write_wav(final_voiceline_file, samples)
        self.unreachable = False
