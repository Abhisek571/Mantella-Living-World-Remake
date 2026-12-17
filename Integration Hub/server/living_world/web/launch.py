"""Opens the Living World page when Mantella starts, in place of Mantella's own page.

Mantella opens its page (/ui) at start when its setting Auto Launch UI is on. The page is added to Mantella's server before
Mantella's own, so this takes the setting over for this run only: Mantella then skips its page and this opens ours. The
setting in config.ini stays as the player set it, and with it off nothing opens."""
import logging
import webbrowser

from .http import ROOT

log = logging.getLogger(__name__)


def page_link(config) -> str:
    return f'http://localhost:{config.port}{ROOT}/'


def open_instead_of_mantella(config, opener=webbrowser.open) -> bool:
    """Opens the page if Mantella was going to open its own. Returns whether it did."""
    if not getattr(config, 'auto_launch_ui', False):
        return False
    config.auto_launch_ui = False  # this run only: Mantella reads it once, when it adds its page
    link = page_link(config)
    log.info(f'Living World page: {link}')
    if not opener(link, new=2):
        log.warning(f'The Living World page could not be opened by itself. Open it here: {link}')
    return True
