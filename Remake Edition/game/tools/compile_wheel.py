"""Compiles the wheel's scripts against Mantella Remake's own sources and the real modules.

usage: py -3 compile_wheel.py [--out <folder>] [--remake <Remake's Scripts/Source>]   (no --out: only checks that they compile)
"""
import argparse
import os
import sys
import tempfile

sys.dont_write_bytecode = True
GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(GAME))
sys.path.insert(0, os.path.join(ROOT, 'Integration Hub', 'tools'))
import build as hub

SOURCE = os.path.join(GAME, 'Source', 'Scripts')
REMAKE = os.path.join(ROOT, 'build', 'remake-src', 'spell', 'Scripts', 'Source')


def import_folders(remake):
    """Searched in this order: Remake's scripts come before the modules' stubs of the original Mantella."""
    modules = [os.path.join(ROOT, module, 'Source', 'Scripts') for module in ('Followers', 'World', 'Integration Hub')]
    shared = [os.path.join(hub.SHARED, module) for module in ('Followers', 'World', 'Integration Hub')]
    mods = [os.path.join(hub.MODS, hub.DEPS[name]) for name in ('skse', 'papyrusutil', 'skymessage', 'po3')]
    stubs = [os.path.join(ROOT, module, 'build', 'stubs') for module in ('Followers', 'World', 'Integration Hub')]
    return [SOURCE, remake, os.path.join(GAME, 'stubs'), *modules, *shared, *stubs, *mods, hub.VANILLA]


def compile_wheel(out, remake=REMAKE):
    """Compiles every script of the game folder into out and returns their names; stops at the first error."""
    hub.shared_scripts.write_copies()
    folders = import_folders(remake)
    missing = [folder for folder in folders if not os.path.isdir(folder)]
    if missing:
        raise SystemExit(f'import folders missing: {missing}')
    names = sorted(name[:-4] for name in os.listdir(SOURCE) if name.endswith('.psc'))
    for name in names:
        hub.run([hub.COMPILER, os.path.join(SOURCE, name + '.psc'), f'-f={hub.FLAGS}', '-i=' + ';'.join(folders), f'-o={out}', '-op'])
        hub.neutral_pex_header(os.path.join(out, name + '.pex'))
    return names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out')
    parser.add_argument('--remake', default=REMAKE)
    options = parser.parse_args()
    if options.out:
        os.makedirs(options.out, exist_ok=True)
        print('compiled:', ', '.join(compile_wheel(options.out, options.remake)))
        return
    with tempfile.TemporaryDirectory() as folder:
        print('compile without errors:', ', '.join(compile_wheel(folder, options.remake)))


if __name__ == '__main__':
    main()
