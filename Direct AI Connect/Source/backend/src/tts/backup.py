# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""Backup voice: a second voice service that speaks when the first one does not answer.

The first service is started in the background, so a talk never waits for it longer than START_WAIT. While it is missing
or has just failed, the backup speaks; the first is tried again in the background after RETRY_SECONDS, then at twice the
gap each time up to MAX_RETRY_SECONDS. Without a backup (the default) nothing here is used."""
import threading
import time

from src import utils
from src.config.definitions.tts_definitions import TTSEnum
from src.tts.tts_factory import create_tts, parse_tts_service

logger = utils.get_logger()

SETTING, NONE = 'backup_tts_service', 'None'
START_WAIT = 5.0
RETRY_SECONDS, MAX_RETRY_SECONDS = 60.0, 600.0


def chosen(config) -> TTSEnum | None:
    """The backup service the player set; None when none is set or it is the first service itself."""
    try:
        service = parse_tts_service(config.definitions.get_string_value(SETTING))
    except Exception as e:  # a config without the setting: no backup
        logger.debug(f"Backup voice setting not read ({e})")
        return None
    return None if service == config.tts_service else service


def create(config, game):
    """Mantella's voice service, with the backup behind it when the player set one."""
    backup = chosen(config)
    if backup is None:
        return create_tts(config.tts_service, config, game)
    return WithBackup(lambda: create_tts(config.tts_service, config, game), lambda: create_tts(backup, config, game),
                      config.tts_service.display_name, backup.display_name)


class WithBackup:
    """The calls Mantella makes on a voice service, answered by the first service or by its backup."""

    def __init__(self, make_main, make_backup, main_name: str, backup_name: str, wait: float = START_WAIT):
        self._make_main, self._make_backup = make_main, make_backup
        self._main_name, self._backup_name = main_name, backup_name
        self._main = self._backup = None
        self._starting = False
        self._gap, self._retry_at = RETRY_SECONDS, 0.0
        started = self._start_main()
        started.join(wait)
        if self._main is None:
            self._get_backup()  # ready before the first line

    def _start_main(self) -> threading.Thread:
        self._starting = True
        thread = threading.Thread(target=self._try_main, daemon=True, name='first-voice-service')
        thread.start()
        return thread

    def _try_main(self) -> None:
        try:
            self._main = self._make_main()
            self._gap = RETRY_SECONDS
            logger.log(23, f"{self._main_name} speaks")
        except Exception as e:  # the thread's outer edge: whatever keeps the service from starting means the backup speaks
            logger.warning(f"{self._main_name} did not start ({e}). {self._backup_name} speaks until it does.")
            self._wait_longer()
        finally:
            self._starting = False

    def _wait_longer(self) -> None:
        self._retry_at = time.monotonic() + self._gap
        self._gap = min(self._gap * 2, MAX_RETRY_SECONDS)

    def _get_backup(self):
        if self._backup is None:
            self._backup = self._make_backup()
        return self._backup

    def _working(self):
        """The first service when it is there; None sends the line to the backup."""
        if self._main is None and not self._starting and time.monotonic() >= self._retry_at:
            self._start_main()
        return self._main

    def synthesize(self, *args, **kwargs):
        main = self._working()
        if main is not None:
            try:
                return main.synthesize(*args, **kwargs)
            except Exception as e:  # any failure of the service: the line is still spoken
                logger.warning(f"{self._main_name} did not voice the line ({e}). {self._backup_name} speaks for now.")
                if getattr(main, 'unreachable', True):  # XTTS tells a missing voice (False) from a server that is gone
                    self._main = None
                    self._wait_longer()
        return self._get_backup().synthesize(*args, **kwargs)

    def change_voice(self, *args, **kwargs):
        main = self._working()
        return (main if main is not None else self._get_backup()).change_voice(*args, **kwargs)
