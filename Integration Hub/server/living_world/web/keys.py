"""The player's keys. They stay in the text files Mantella reads them from: this page can save one and say whether one is
there, and no answer ever holds a key."""
from importlib import import_module

from .http import bad, missing, not_possible

CHAT_KEY_FILE = 'GPT_SECRET_KEY.txt'  # OpenRouter and OpenAI share it
CHAT_FILES = {'openrouter': CHAT_KEY_FILE, 'openai': CHAT_KEY_FILE, 'nanogpt': 'NANOGPT_SECRET_KEY.txt',
              'claude(anthropic)': 'ANTHROPIC_SECRET_KEY.txt'}
LOCAL = ('koboldcpp', 'kobold', 'textgenwebui', 'player2')  # programs on this PC: they need no key
# the modules of the voice services with a key of their own
VOICE_MODULES = {'huggingface': 'pocket_tts', 'pockettts': 'pocket_tts', 'elevenlabs': 'elevenlabs', 'inworld': 'inworld', 'heygen': 'heygen',
                 'qwen': 'qwen', 'bosonai': 'boson', 'iodine': 'iodine'}
SAVED, MISSING, NOT_NEEDED = 'saved', 'missing', 'not needed'


def plain(name: str) -> str:
    return str(name or '').strip().lower().replace(' ', '').replace('-', '')


def _own_service(name: str):
    """One of the player's own services (Your LLM services), or None."""
    from src.llm.llm_services import llm_services
    return llm_services.find(name)


def key_file(service: str) -> str | None:
    """The file a service's key is in; None when nobody knows the service."""
    from src.stt_backends import presets
    name, own = plain(service), _own_service(service)
    if name in CHAT_FILES:
        return CHAT_FILES[name]
    if own is not None:
        return own.key_file
    if name in VOICE_MODULES:
        return import_module('src.tts.' + VOICE_MODULES[name]).KEY_FILE
    preset = next((p for p in presets.PRESETS if plain(p.name) == name and p.key_file), None)
    return preset.key_file if preset else None


def state(service: str) -> str:
    """saved, missing or not needed."""
    from src.llm.key_file_resolver import key_file_resolver
    from src.stt_backends.keys import read_key
    own = _own_service(service)
    if plain(service) in LOCAL or service.strip().lower().startswith('http://'):  # Mantella sends no key to a program on the PC
        return NOT_NEEDED
    files = key_file_resolver.get_key_files_for_service(service, CHAT_KEY_FILE)
    if any(read_key(file) for file in files):
        return SAVED
    return NOT_NEEDED if own is not None and own.runs_on_pc else MISSING


def has_key(service: str) -> bool:
    from src.stt_backends.keys import read_key
    file = key_file(service)
    return bool(file and read_key(file))


def save(config, service: str, key: str) -> None:
    from src.stt_backends.keys import save_key
    key, file = key.strip(), key_file(service)
    if file is None:
        raise missing(f'Mantella knows no service called {service.strip()[:60]}.')
    if not key:
        raise bad('Paste the key first.')  # an empty one would delete the saved key
    if not key.isprintable() or any(c.isspace() for c in key):
        raise bad('That is not one key. Copy it again, without spaces or line breaks.')
    if save_key(file, key) is None:
        raise not_possible("The key could not be saved. Mantella's log says why.")
    config.notify_keys_changed()  # used from the next request
