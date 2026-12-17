"""The AI model and the voice: which models there are, saving a key, and trying both without the game."""
import logging
import os
import time

from fastapi import Body

from . import keys
from .http import bad, has_words, missing, not_possible, paged, text_of

logger = logging.getLogger('Mantella')

NO_MODEL = ('', 'custommodel', 'error')  # what Mantella's list says when it has no model
QUESTION = 'Say one short, friendly sentence, as a test.'
LINE = 'Hail, traveler. The roads have been dangerous of late, so keep your blade close.'
ANSWER_CHARS = 300
VOICE_TYPE = 'FemaleEvenToned'
# what went wrong with a request, by the name of the error class: the service's own words may hold a part of the key
TROUBLE = {'AuthenticationError': '{service} refused the key. Check it and save it again.',
           'NoCreditError': 'Your {service} account has no credit left, or reached its spending limit.',
           'PermissionDeniedError': '{service} does not allow this. Check your account there.',
           'NotFoundError': '{service} does not know the model {model}. Pick another one.',
           'BadRequestError': '{service} did not accept the request. Pick another model, or put its settings back.',
           'RateLimitError': '{service} says: too many requests, or no credit left.',
           'APITimeoutError': '{service} did not answer in time.', 'FirstTokenTimeout': '{service} did not answer in time.',
           'APIConnectionError': 'Nothing answered at {service}. Is it running, and are you online?',
           'InternalServerError': '{service} has a problem of its own right now. Try again later.'}


def setting(config, name: str) -> str:
    """A setting as the page shows it now; Mantella itself takes a change over with the game's next request."""
    return str(config.definitions.get_config_value_definition(name).value)


def models(service: str) -> list[dict]:
    """The models a service offers, with Mantella's own line about each (its context and price)."""
    from src.llm.client_base import ClientBase
    from src.llm.key_file_resolver import key_file_resolver
    from src.llm.llm_services import llm_services
    known = next((name for name in llm_services.options() if keys.plain(name) == keys.plain(service)), None)
    if known is None:
        raise missing(f'Mantella knows no service called {service.strip()[:60]}.')
    if keys.state(known) == keys.MISSING:
        raise not_possible(f'Save your {known} key first. Then its models are listed.')
    files = key_file_resolver.get_key_files_for_service(known, keys.CHAT_KEY_FILE)
    try:
        found = ClientBase.get_model_list(known, files[0] if files else keys.CHAT_KEY_FILE).available_models
    except Exception as e:  # each service fails in its own way; its words may hold a part of the key
        logger.warning(f"Living World: {known} did not list its models ({type(e).__name__})")
        raise not_possible(f'{known} did not answer with its models. Is it running, and is the key right?') from e
    return [{'id': str(model), 'name': str(label)} for label, model in found if keys.plain(model) not in NO_MODEL]


def trouble(error: Exception, service: str, model: str) -> str:
    words = next((TROUBLE[c.__name__] for c in type(error).__mro__ if c.__name__ in TROUBLE), None)
    return (words or '{service} could not be asked. Mantella\'s log says more.').format(service=service, model=model)


def ask_ai(config, text: str) -> str | None:
    """One small request with the service and model as they are set now."""
    from src.llm.client_base import ClientBase
    from src.llm.key_file_resolver import key_file_resolver
    from src.llm.messages import UserMessage
    service, model = setting(config, 'llm_api'), setting(config, 'model').split(' |')[0]
    files = key_file_resolver.get_key_files_for_service(service, keys.CHAT_KEY_FILE)
    client = ClientBase(service, model, config.llm_params, config.custom_token_count, files)
    return client.request_call(UserMessage(config, text))


def test_ai(site) -> dict:
    service, model = setting(site.config, 'llm_api'), setting(site.config, 'model').split(' |')[0]
    if keys.state(service) == keys.MISSING:
        return {'ok': False, 'text': f'No key for {service} is saved yet.', 'seconds': None}
    started = time.monotonic()
    try:
        reply = ask_ai(site.config, QUESTION)
    except Exception as e:  # a service that is off, a wrong key, a model that is gone: all of it is the answer of this test
        logger.warning(f"Living World: the AI test failed ({type(e).__name__}, {service}, {model})")
        return {'ok': False, 'text': trouble(e, service, model), 'seconds': None}
    seconds = round(time.monotonic() - started, 1)
    if not str(reply or '').strip():
        return {'ok': False, 'text': f'{model} answered without a word. Try again, or pick another model.', 'seconds': seconds}
    return {'ok': True, 'text': ' '.join(reply.split())[:ANSWER_CHARS], 'seconds': seconds}


def play(path: str) -> None:
    """On this PC's speakers, without waiting for the end."""
    import winsound
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


def speak(site, service: str, voice: str) -> str:
    """Mantella's own test line in a voice; the sound file."""
    from src.tts.test_line import speak_with_service
    return speak_with_service(site.config, lambda: getattr(site.manager(), 'chat_manager', None), service, voice, LINE)


def test_voice(site, voice: str) -> dict:
    service = site.config.chosen_voice_service_name()
    started = time.monotonic()
    try:
        path = speak(site, service, voice or VOICE_TYPE)
    except (ValueError, ConnectionError, RuntimeError) as e:  # these say in plain words what is missing
        logger.warning(f"Living World: the voice test failed ({service}, {type(e).__name__})")
        return {'ok': False, 'text': str(e)[:ANSWER_CHARS] or f'{service} could not speak.', 'seconds': None}
    except Exception as e:  # a voice program has many ways to fail; the log has the whole of it
        logger.warning(f"Living World: the voice test failed ({service}, {type(e).__name__})")
        return {'ok': False, 'text': f'{service} could not speak. Is it running? Mantella\'s log says more.', 'seconds': None}
    seconds = round(time.monotonic() - started, 1)
    if not path or not os.path.isfile(path):
        return {'ok': False, 'text': f'{service} made no sound file.', 'seconds': seconds}
    play(path)
    return {'ok': True, 'text': f'{service} spoke: "{LINE}"', 'seconds': seconds}


def voices(site) -> list[dict]:
    """The voice types Mantella can try: the usual ones and every one with a clip from the game."""
    from src.tts.test_line import voice_type_choices
    return [{'id': name, 'name': name, 'source': None} for name in voice_type_choices(site.config.save_folder)]


def add(router, site) -> None:
    @router.get('/models')
    def list_models(service: str = '', q: str = ''):
        items = [m for m in models(service or setting(site.config, 'llm_api')) if has_words(q, m['id'], m['name'])]
        return {'items': items, 'total': len(items)}

    @router.put('/key')
    def save_key(body: dict = Body(...)):
        service, key = text_of(body, 'service'), text_of(body, 'key')
        if not service.strip():
            raise bad('Say which service the key is for.')
        with site.writing:
            keys.save(site.config, service, key)
        return {'key': keys.SAVED}

    @router.get('/voices')
    def list_voices(page: int = 1, size: int = 50, q: str = ''):
        return paged([v for v in voices(site) if has_words(q, v['name'])], page, size)

    @router.post('/test/ai')
    def try_ai(body: dict = Body(default={})):
        return test_ai(site)

    @router.post('/test/voice')
    def try_voice(body: dict = Body(default={})):
        return test_voice(site, text_of(body, 'voice', '').strip())
