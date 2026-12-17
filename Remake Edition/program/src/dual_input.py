"""Dual Input: one key to type and one to speak, in the same conversation.

The game plays in text mode. Its Speak Your Line key sends the request the microphone sends (no text, the details follow),
which plain Remake never does in text mode: that is how it is recognised here, so nothing has to be switched on in the program.
"""
import time

from sounddevice import PortAudioError

from src.logs.log_topic import LogTopic
from src.logs.topic_logger import get_topic_logger
from src.stt import Transcriber
from src.stt_backends.base import SpeechError

log = get_topic_logger(LogTopic.MICROPHONE)

# In an interrupt request: the text key was pressed while the speak key listens
KEY_TYPE_INSTEAD = 'mlwr_type_instead'

NO_SPEECH_SECONDS = 20  # With nothing said for this long the microphone closes and the player can press either key again
CHECK_SECONDS = 0.1
BUSY_SECONDS = 0.2  # A recording is looked at within milliseconds; held longer than this, it is being turned into text

# Shown in the game, so short
SPEECH_FAILED = "Speech-to-text doesn't work: see Mantella's window. You can still type"
NO_MICROPHONE = "Mantella can't open the microphone. You can still type"
NOTHING_HEARD = 'Nothing was heard. Press a key to speak or type'


class LineTranscriber(Transcriber):
    """Remake's Transcriber, which can also take a single line for the speak key. Until is_for_speak_key is set it behaves as
    Remake's. Then the key was pressed already, so push-to-talk and the repeated updates while speaking are off."""

    def __init__(self, *args, **kwargs) -> None:
        self.is_for_speak_key = False
        self.__note = ''
        super().__init__(*args, **kwargs)

    @property
    def ptt_enabled(self) -> bool:
        return self.__ptt_setting and not self.is_for_speak_key

    @ptt_enabled.setter
    def ptt_enabled(self, value: bool) -> None:
        self.__ptt_setting = value

    @property
    def proactive_mic_mode(self) -> bool:
        return self.__proactive_setting and not self.is_for_speak_key

    @proactive_mic_mode.setter
    def proactive_mic_mode(self, value: bool) -> None:
        self.__proactive_setting = value

    def _Transcriber__report(self, error: SpeechError) -> None:
        """Takes the place of Transcriber.__report, the one place every speech-to-text problem passes through"""
        self.__note = SPEECH_FAILED
        super()._Transcriber__report(error)

    def take_note(self) -> str:
        """Why the last line for the speak key came to nothing, for the player. Empty when they ended it themselves"""
        note, self.__note = self.__note, ''
        return note

    def start_line(self, hint: str, names: list[str]) -> None:
        """Opens the microphone for one line. Not when speech-to-text failed while it was set up: take_note says so first"""
        if self.__note:
            return
        try:
            self.start_listening(hint, names)
        except PortAudioError as e:
            log.error(f'The microphone could not be opened: {e}')
            self.stop_listening()
            self.__note = NO_MICROPHONE

    def wait_for_line(self) -> str:
        """The player's line, or an empty text: nothing was said or understood, it failed, or the wait was cancelled"""
        patience = NO_SPEECH_SECONDS + (self._temporary_pause or 0)
        deadline = time.monotonic() + patience
        while not self._transcription_ready.wait(CHECK_SECONDS):
            if not self._running:  # Never opened, or closed by new settings
                return ''
            if self.has_player_spoken:
                deadline = time.monotonic() + patience
            elif time.monotonic() > deadline and not self._transcription_ready.is_set():
                self.__note = NOTHING_HEARD
                return ''
        with self._lock:
            is_empty = not self._is_wait_cancelled and not self._current_transcription
        if is_empty:
            self.__note = self.__note or NOTHING_HEARD
            return ''
        return self.get_latest_transcription()

    def cancel_if_silent(self) -> None:
        """The player wants to type after all: ends the wait, unless they already said something. Then that line counts"""
        if not self._lock.acquire(timeout=BUSY_SECONDS):
            return
        try:
            if self._speech_detected or self._transcription_ready.is_set():
                return
            self._is_wait_cancelled = True
        finally:
            self._lock.release()
        self._transcription_ready.set()
