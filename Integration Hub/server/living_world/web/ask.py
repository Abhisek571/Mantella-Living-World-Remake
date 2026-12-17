"""One request to the player's own AI model, for the pages that write a first draft."""
import logging

from .. import ui_overrides
from . import keys
from .http import not_possible
from .services import setting, trouble

logger = logging.getLogger('Mantella')

FAILED = ('Could not ask the model', 'The model gave no answer')


def asker(site, max_tokens: int = 1500):
    """ask(system, text) -> reply. Refused at once when there is no key. A failed request raises in the page's words: the
    service's own may hold a part of the key."""
    service = setting(site.config, 'llm_api')
    if keys.state(service) == keys.MISSING:
        raise not_possible(f'No key for {service} is saved yet. Add it on the AI model (LLM) page.')
    ask = ui_overrides.model_asker(site.config, max_tokens=max_tokens)

    def safely(system: str, text: str) -> str:
        try:
            return ask(system, text)
        except Exception as e:  # a wrong key, no credit, a service that is off: each fails in its own way
            logger.warning(f'Living World: a draft could not be written ({type(e).__name__}, {service})')
            raise RuntimeError(trouble(e, service, setting(site.config, 'model'))) from None
    return safely


def text_or_refuse(reply: str) -> str:
    """The Hub's helpers answer a failed request with a sentence; here that is an error, never a draft."""
    if reply.startswith(FAILED):
        raise not_possible(reply)
    return reply
