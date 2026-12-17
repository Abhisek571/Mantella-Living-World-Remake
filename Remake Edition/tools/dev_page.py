"""Serves Living World's page and its calls on made-up data, without Mantella.exe or the game. For building and testing
the page only; never part of a release.

usage: build\\page-venv\\Scripts\\python.exe "Remake Edition\\tools\\dev_page.py" [--port 7820] [--folder <folder>] [--program <Mantella Remake's source>]

It copies Mantella Remake's source data and its config into a new temporary folder (or --folder, which keeps it) and works
only there: no settings, keys or saves of the player are read or written. The page is served from
Integration Hub/server/living_world/web/static when it is built; a page server on another port of this PC (npm run dev)
may call it too. The AI model, the voice and the model lists answer with made-up results, without the internet."""
import argparse
import importlib.abc
import importlib.machinery
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

REPO = Path(__file__).resolve().parents[2]
PORT = 7820
# sound, speech and window packages of Mantella the page never uses; replaced only where they are not installed
STAND_INS = {'soundfile', 'pyaudio', 'sounddevice', 'faster_whisper', 'silero_vad', 'onnx_asr', 'moonshine_onnx', 'av', 'cv2', 'mss', 'win32gui',
             'win32con', 'win32api', 'win32ui', 'win32process', 'scipy', 'aiohttp', 'onnxruntime', 'torch', 'torchaudio', 'pywintypes', 'win32com',
             'pythoncom', 'ctranslate2', 'gradio'}


class StandIn(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in STAND_INS:
            return importlib.machinery.ModuleSpec(name, self, is_package=True)

    def create_module(self, spec):
        module = MagicMock(name=spec.name)
        module.__spec__, module.__path__, module.__name__ = spec, [], spec.name
        return module

    def exec_module(self, module):
        pass


class Game:
    """Stands in for Mantella's GameStateManager: the game is connected and the microphone is on."""
    chat_manager = None
    _GameStateManager__mic_input = True


# fits both requests the page can make: a draft for an NPC, and the player's description
MADE_UP = '{"bio": "A ranger who sings on the road.", "facts": ["Can swim"], "assumed": "the age"}'


def stay_offline(services) -> None:
    """Made-up answers where the page would ask an online service or speak."""
    from living_world import ui_overrides
    services.ask_ai = lambda config, text: 'Well met, traveler. The road is clear today.'
    services.speak = lambda site, service, voice: __file__  # any file that is there; nothing plays it
    services.play = lambda path: None
    ui_overrides.model_asker = lambda config, summary=False, max_tokens=0: lambda system, text: MADE_UP
    services.models = lambda service: [{'id': f'{maker}/{name}', 'name': f'{maker}/{name} | Context: 128k'} for maker, name in (
        ('deepseek', 'deepseek-chat'), ('google', 'gemini-flash'), ('mistralai', 'mistral-small'), ('openrouter', 'free'))]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--folder', help='where the made-up files go; default: a new temporary folder, removed at the end')
    parser.add_argument('--program', default=str(REPO / 'build' / 'remake-src' / 'prog'), help="Mantella Remake's source")
    parser.add_argument('--no-game', action='store_true', help='as before the game has connected')
    return parser.parse_args()


def make_files(folder: Path, own: Path, program: Path) -> None:
    """Mantella's data next to the made-up save, and a user folder of its own."""
    shutil.copytree(program / 'data', own / 'data', dirs_exist_ok=True)
    (folder / 'user').mkdir(parents=True, exist_ok=True)
    (own / 'custom_user_folder.ini').write_text(f"[UserFolder]\ncustom_user_folder = {folder / 'user'}\n", encoding='utf-8')


def make_app(folder: Path, program: Path, connected: bool = True):
    """(the FastAPI app with Living World's page, Mantella's config), on made-up files under folder."""
    from fastapi import FastAPI
    sys.path[:0] = [str(program), str(REPO / 'Integration Hub' / 'server'), str(REPO / 'Knowledge' / 'server'),
                    str(REPO / 'Integration Hub' / 'server' / 'tests')]
    sys.meta_path.append(StandIn())  # last: a package that is installed is used as it is
    import web_sample
    own = folder / web_sample.PROGRAM
    make_files(folder, own, program)
    os.chdir(own)  # before the imports: both programs look for their folders from here
    from src import utils
    utils.resolve_path = lambda: str(own)  # else its key files would be read from and saved next to the source
    web_sample.make(folder)
    from living_world import web
    from src.setup import MantellaSetup
    config, _ = MantellaSetup().initialise(config_file='config.ini', logging_file='logging.log', language_file='data/language_support.csv', version='1.2')
    app, game = FastAPI(), Game() if connected else None
    config.auto_launch_ui = False  # a dev or test run never opens a browser window
    web.register_routes(app, config, lambda: game)
    return app, config


def main() -> None:
    import uvicorn
    options = arguments()
    folder = Path(options.folder or tempfile.mkdtemp(prefix='lw-page-')).resolve()
    here = os.getcwd()
    try:
        app, _ = make_app(folder, Path(options.program).resolve(), not options.no_game)
        from living_world.web import services
        stay_offline(services)
        print(f'http://127.0.0.1:{options.port}/living-world/  (files: {folder}; stop with Ctrl+C)', flush=True)
        uvicorn.run(app, host='127.0.0.1', port=options.port, log_level='warning')
    finally:
        os.chdir(here)
        if not options.folder:
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == '__main__':
    main()
