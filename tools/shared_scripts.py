"""The helper scripts every module needs, written once in Shared/Scripts. Each module works without the others, and two
mods that ship a script of one name overwrite each other in the game, so the build gives each module its own copy under
the module's own name: Common.psc becomes MLWF_Common for Followers, MRB_Common for Relationships, and so on."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / 'Shared' / 'Scripts'
BUILT = ROOT / 'build' / 'shared-scripts'
PLACEHOLDER = '{MODULE}'
# folder of the module: (start of its script names, the helpers it uses)
MODULES = {
    'Arousal': ('MantellaOSLA', ('Common',)),
    'Followers': ('MLWF', ('Common', 'HubLink', 'Talk')),
    'Integration Hub': ('MLW', ('Common', 'HubLink', 'Talk')),
    'Knowledge': ('MLWK', ('Common',)),
    'Missives': ('MLWM', ('Common',)),
    'OStim Expansion': ('MAE', ('Acts', 'Common', 'HubLink', 'Talk')),
    'Quests': ('MLWQ', ('Common', 'HubLink')),
    'Relationships': ('MRB', ('Acts', 'Common', 'Talk')),
    'Survival': ('MLWS', ('Around', 'Common', 'HubLink')),
    'Touch': ('MLWT', ('Around', 'Common', 'HubLink', 'Talk')),
    'World': ('MLWW', ('Common', 'HubLink', 'Talk')),
}


def script_text(module, helper):
    """The source of a module's copy of one helper script."""
    return (SOURCES / f'{helper}.psc').read_text(encoding='utf-8').replace(PLACEHOLDER, MODULES[module][0])


def copies(module):
    """{script name: source} of every helper script this module ships."""
    prefix, helpers = MODULES[module]
    return {f'{prefix}_{helper}': script_text(module, helper) for helper in helpers}


def write_copies(folder=BUILT):
    """Writes every module's copies afresh, each module's into its own folder there (an import folder for the compiler)."""
    shutil.rmtree(folder, ignore_errors=True)
    for module in MODULES:
        target = Path(folder, module)
        target.mkdir(parents=True)
        for name, text in copies(module).items():
            (target / f'{name}.psc').write_text(text, encoding='utf-8', newline='\n')
