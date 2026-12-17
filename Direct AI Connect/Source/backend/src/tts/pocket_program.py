# Part of Mantella - Direct AI Connect (not in stock Mantella). Distributed under AGPL-3.0-or-later; see
# SOURCE-AND-LICENSES.txt.
"""Pocket TTS, Kyutai's own program: download it, start and stop it, and keep the voices made from the player's clips.

The program (MIT) and its model (CC BY 4.0) are not part of this mod. They are fetched from Kyutai only after the player
presses the button, into <Mantella's user folder>/pocket_tts. The program listens on this PC only."""
import ctypes
import hashlib
import io
import os
import re
import socket
import subprocess
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

from src import own_voices, utils

logger = utils.get_logger()

FOLDER, EXE, LOG = 'pocket_tts', 'pocket-tts.exe', 'pocket_tts.log'
ZIP_URL = 'https://github.com/kyutai-labs/pocket-tts/releases/download/v4.0.1/pocket-tts-3.3.0-x86_64-pc-windows-msvc.zip'
ZIP_SHA256 = '98753041f2e65744b989776f87bccb93f1f574a08afe1890c5427ec94cd6309c'
TRIES, BUSY = 3, (429, 500, 502, 503, 504)
DOWNLOAD_TIMEOUT = 30

HOST, PORT = '127.0.0.1', 8030
URL = f'http://{HOST}:{PORT}'
START_SECONDS = 600  # the first start fetches the model
LANGUAGES = {'en': 'english', 'fr': 'french', 'de': 'german', 'it': 'italian', 'pt': 'portuguese', 'es': 'spanish', 'nl': 'dutch'}

TOKEN_FILE = 'HUGGINGFACE_SECRET_KEY.txt'
CLONING_MODEL = 'https://huggingface.co/kyutai/pocket-tts/resolve/main/languages/{}/model.safetensors'
EXPORT_SECONDS = 600  # the first voice fetches the cloning model
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


class SetupError(Exception):
    """Something the player has to know; the text is shown to them."""


def home(user_folder: str) -> str:
    return os.path.join(user_folder or '', FOLDER)


def language_name(language: str) -> str:
    return LANGUAGES.get(language, LANGUAGES['en'])


# --- download

def program_path(folder: str) -> str | None:
    """The program in folder, or None when it is not set up."""
    for base, _, files in os.walk(os.path.join(folder, 'program')):
        if EXE in files:
            return os.path.join(base, EXE)
    return None


def install(folder: str, get=None) -> str:
    """Downloads and unpacks the program unless it is there already; its path. Raises SetupError."""
    found = program_path(folder)
    if found:
        return found
    data = _download(get or requests.get)
    if hashlib.sha256(data).hexdigest() != ZIP_SHA256:
        raise SetupError('The download is not the file Kyutai released (cut off or altered), so nothing was installed. Try again.')
    try:
        _unpack(data, os.path.join(folder, 'program'))
    except (OSError, zipfile.BadZipFile) as e:
        raise SetupError(f'Could not unpack Pocket TTS: {e}') from e
    found = program_path(folder)
    if not found:
        raise SetupError(f'{EXE} is missing after unpacking. Antivirus may have removed it: allow the folder {folder}.')
    return found


def _download(get) -> bytes:
    for attempt in range(TRIES):
        if attempt:
            time.sleep(2 ** attempt)
        try:
            with get(ZIP_URL, stream=True, timeout=DOWNLOAD_TIMEOUT) as reply:
                if reply.status_code in BUSY:
                    problem = f'GitHub answered {reply.status_code}'
                    continue
                if reply.status_code != 200:
                    raise SetupError(f'Download failed: GitHub answered {reply.status_code}.')
                return b''.join(reply.iter_content(1 << 16))
        except requests.RequestException as e:
            problem = str(e)
    raise SetupError(f'Download failed: {problem}. Check your internet connection and try again.')


def _unpack(data: bytes, folder: str) -> None:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        inside = os.path.abspath(folder) + os.sep
        if any(not os.path.abspath(os.path.join(folder, name)).startswith(inside) for name in archive.namelist()):
            raise SetupError('The download holds files for other folders, so nothing was installed.')
        os.makedirs(folder, exist_ok=True)
        archive.extractall(folder)


# --- the Hugging Face token (only for copying voices)

def read_token(folder: str) -> str:
    try:
        with open(os.path.join(folder, TOKEN_FILE), encoding='utf-8-sig') as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ''


def save_token(folder: str, token: str) -> None:
    """Keeps the player's token in their user folder; an empty box changes nothing."""
    if token and token.strip():
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, TOKEN_FILE), 'w', encoding='utf-8') as f:
            f.write(token.strip())


def cloning_state(token: str, language: str, head=None) -> str:
    """Whether Kyutai's cloning model is open to this token: 'ok', 'no_token', 'bad_token', 'terms' (not accepted yet)
    or 'unknown' (Hugging Face did not answer)."""
    if not token:
        return 'no_token'
    try:
        reply = (head or requests.head)(CLONING_MODEL.format(language_name(language)), timeout=10, allow_redirects=False,
                                        headers={'Authorization': f'Bearer {token}'})
    except (requests.RequestException, ValueError):  # ValueError: characters no header may hold
        return 'unknown'
    return {200: 'ok', 302: 'ok', 307: 'ok', 401: 'bad_token', 403: 'terms'}.get(reply.status_code, 'unknown')


# --- the running program

def _has_avx2() -> bool:
    avx2_instructions = 40  # PF_AVX2_INSTRUCTIONS_AVAILABLE
    return os.name != 'nt' or bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(avx2_instructions))


def _port_free() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORT)) != 0


def _end_with_mantella(child) -> None:
    """Puts the child in a Windows job that ends with this process, so a killed Mantella leaves nothing running."""
    if os.name != 'nt' or not hasattr(child, '_handle'):
        return

    class Limits(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION; only LimitFlags is set
        _fields_ = [('times', ctypes.c_int64 * 2), ('flags', ctypes.c_uint32), ('rest', ctypes.c_size_t * 15)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.restype = ctypes.c_void_p
    job = kernel.CreateJobObjectW(None, None)  # never closed: Windows closes it when Mantella ends
    limits = Limits(flags=0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    extended = 9  # JobObjectExtendedLimitInformation
    if not (kernel.SetInformationJobObject(ctypes.c_void_p(job), extended, ctypes.byref(limits), ctypes.sizeof(limits))
            and kernel.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(int(child._handle)))):
        logger.warning(f'Pocket TTS may stay open when Mantella is killed (Windows error {ctypes.get_last_error()})')


def _environment(folder: str, **extra) -> dict:
    return {**os.environ, 'HF_HOME': os.path.join(folder, 'models'), **extra}


class PocketProgram:
    """The program while it runs. popen, get, port_free, has_avx2 and threaded are replaced in tests."""

    def __init__(self, folder: str, popen=subprocess.Popen, get=None, port_free=_port_free, has_avx2=_has_avx2, threaded=True):
        self.folder, self.child, self.language = folder, None, ''
        self._popen, self._get, self._port_free, self._has_avx2, self._threaded = popen, get or requests.get, port_free, has_avx2, threaded
        self._failed, self._answered, self._lock = '', False, threading.Lock()

    def start(self, language: str, when_ready=lambda: None) -> None:
        """Starts the program for a language unless it already runs for it; returns at once. when_ready is called from
        a background thread when it can speak."""
        if language not in LANGUAGES:
            logger.warning(f"Pocket TTS has no model for the language '{language}'; it speaks English")
        with self._lock:
            name = language_name(language)
            if self.child and self.child.poll() is None and self.language == name:
                return
            self._stop()
            self.language = name
            exe = program_path(self.folder)
            self._failed = self._problem(exe)
            if self._failed:
                logger.error(f'Pocket TTS: {self._failed}')
                return
            with open(os.path.join(self.folder, LOG), 'wb') as log:
                self.child = self._popen([exe, 'serve', '--host', HOST, '--port', str(PORT), '--language', name],
                                         env=_environment(self.folder), stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                                         creationflags=NO_WINDOW)
            _end_with_mantella(self.child)
        if self._threaded:
            threading.Thread(target=self._wait, args=(self.child, when_ready), daemon=True, name='pocket-tts-start').start()

    def _problem(self, exe: str | None) -> str:
        if not exe:
            return 'not set up yet. Press "Set up Pocket TTS" on the Text-to-Speech tab.'
        if not self._has_avx2():
            return 'this processor is too old for it (it needs AVX2).'
        if not self._port_free():
            return f'another program already uses port {PORT}. Close it and try again.'
        return ''

    def _wait(self, child, when_ready) -> None:
        end = time.monotonic() + START_SECONDS
        while child is self.child and child.poll() is None and time.monotonic() < end:
            if self.ready():
                logger.log(23, 'Pocket TTS is ready')
                when_ready()
                return
            time.sleep(0.5)
        if child is self.child:
            logger.error(f'Pocket TTS did not start: {self.state()}')

    def stop(self) -> None:
        with self._lock:
            self._stop()

    def _stop(self) -> None:
        child, self.child, self._answered, self._failed = self.child, None, False, ''
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()

    def ready(self) -> bool:
        if not self.child or self.child.poll() is not None:
            return False
        if not self._answered:
            try:
                self._answered = self._get(f'{URL}/health', timeout=0.5).status_code == 200
            except requests.RequestException:
                pass  # not listening yet
        return self._answered

    def state(self) -> str:
        """'off', 'starting', 'ready' or 'failed: <reason>'."""
        if self._failed:
            return f'failed: {self._failed}'
        if not self.child:
            return 'off'
        if self.child.poll() is not None:
            return f'failed: it closed by itself. See {os.path.join(self.folder, LOG)}'
        return 'ready' if self.ready() else 'starting'


# --- voices made from the player's clips

class ClonedVoices:
    """Saved voices of the clips installed on Living World's Follower voices page, for the program to load.

    The program only loads voices over http, so a small server on this PC hands them out. Mantella's own server can not:
    it answers nothing while it waits for the line these voices speak."""

    def __init__(self, user_folder: str, folder: str, run=subprocess.run):
        self.user_folder, self._folder, self.run = user_folder, folder, run
        self._server = ThreadingHTTPServer((HOST, 0), self._handler())
        threading.Thread(target=self._server.serve_forever, daemon=True, name='pocket-tts-voices').start()

    def folder(self, language: str) -> str:
        return os.path.join(self._folder, 'voices', language_name(language))

    def _clip(self, name: str) -> str | None:
        folder = os.path.join(self.user_folder, own_voices.FOLDER, name)
        clips = sorted(f for f in os.listdir(folder) if f.lower().endswith('.wav')) if os.path.isdir(folder) else []
        return os.path.join(folder, clips[0]) if clips else None

    def _saved_as(self, name: str, clip: str) -> str:
        with open(clip, 'rb') as f:
            digest = hashlib.sha256(name.encode('utf-8') + b'\0' + f.read()).hexdigest()[:16]
        return f"{re.sub('[^a-z0-9_]', '', name)}-{digest}.safetensors"

    def url(self, name: str, language: str) -> str | None:
        """Where the program finds the saved voice of name; None when there is none for the clip as it is now."""
        try:
            clip = self._clip(name) if name in own_voices.installed(self.user_folder) else None
            file = self._saved_as(name, clip) if clip else None
        except OSError as e:
            logger.warning(f"Pocket TTS: the clip of '{name}' cannot be read ({e})")
            return None
        if not file or not os.path.isfile(os.path.join(self.folder(language), file)):
            return None
        return f'http://{HOST}:{self._server.server_port}/{language_name(language)}/{file}'

    def make_all(self, language: str, token: str) -> None:
        """Makes the missing saved voices and removes those of changed or removed clips. Takes seconds per voice."""
        exe = program_path(self._folder)
        if not token or not exe:
            return
        folder, wanted = self.folder(language), set()
        os.makedirs(folder, exist_ok=True)
        for name in sorted(own_voices.installed(self.user_folder)):
            clip = self._clip(name)
            if clip:
                file = self._saved_as(name, clip)
                wanted.add(file)
                if not os.path.isfile(os.path.join(folder, file)):
                    self._make(exe, name, clip, os.path.join(folder, file), language, token)
        for old in set(os.listdir(folder)) - wanted:
            os.remove(os.path.join(folder, old))

    def _make(self, exe: str, name: str, clip: str, target: str, language: str, token: str) -> None:
        part = target[:-len('.safetensors')] + '.part.safetensors'  # the program goes by the ending
        try:
            done = self.run([exe, 'export-voice', clip, part, '--language', language_name(language), '-q'],
                            env=_environment(self._folder, HF_TOKEN=token), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=EXPORT_SECONDS, creationflags=NO_WINDOW)
            worked = done.returncode == 0 and os.path.isfile(part)
            if worked:
                os.replace(part, target)
        except (OSError, subprocess.TimeoutExpired):
            worked = False
        logger.log(23, f"Pocket TTS: the voice of '{name}' is ready" if worked else
                   f"Pocket TTS could not copy the voice '{name}' from its clip; a ready-made voice speaks instead")

    def _handler(self):
        voices = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                language, _, file = self.path.lstrip('/').partition('/')
                folder = os.path.join(voices._folder, 'voices', language)
                # only names that are really in the folder: no path can lead out of it
                if language not in LANGUAGES.values() or not os.path.isdir(folder) or file not in os.listdir(folder):
                    self.send_error(404)
                    return
                with open(os.path.join(folder, file), 'rb') as f:
                    data = f.read()
                self.send_response(200)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass  # one line per spoken line would fill Mantella's window

        return Handler

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
