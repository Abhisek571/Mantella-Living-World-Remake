"""Builds the Mantella Living World edition for Mantella Remake: our Mantella program (Remake's own with Living World's door
in it), the modules compiled for Remake, the web page and the wheel, as one FOMOD archive in "Remake Edition/dist".

usage: py -3.11 build_remake.py --remake-exe <Remake's Mantella.exe> [--version 0.2.0] [--no-pack]
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
EDITION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(EDITION)
sys.path[:0] = [os.path.join(ROOT, 'Integration Hub', 'tools'), os.path.join(EDITION, 'game', 'tools')]
import build as hub  # noqa: E402  (both need the paths above)
import compile_wheel  # noqa: E402

NAME = 'Mantella Living World - Remake Edition'
STAGE = os.path.join(ROOT, 'build', 'remake-edition')
DIST = os.path.join(EDITION, 'dist')
STUBS = os.path.join(EDITION, 'stubs')
WEB = os.path.join(EDITION, 'web', 'dist')
SOFTWARE = os.path.join('SKSE', 'Plugins', 'MantellaSoftware')
PROGRAM = '01 Mantella Program'

# key, folder in the archive, what it does, plugin that makes the option Recommended (None: always Recommended)
MODULES = [
    ('hub', '00 Integration Hub', 'The base every module needs: memory, the page and the wheel. Always installed.', None),
    ('program', PROGRAM, "Mantella Remake's own program with Living World built in. Always installed.", None),
    ('world', '10 World', "Debts and contracts, trading by talking, settling a bounty with a guard, blessings, tempering, recharging and "
     "safekeeping. Needs Address Library for SKSE Plugins.", None),
    ('relationships', '11 Relationships', "Outings, how much people think of you, marriage through M.A.R.A.S, family ties through Relations "
     "Finder. Each part needs only its own mod.", None),
    ('knowledge', '12 Knowledge', "People know the world they live in and the news that reached them, and no more than that.", None),
    ('survival', '13 Survival', 'People notice hunger, cold, wounds and vampirism, and share food or warm you. Hunger needs Survival Mode; cold '
     'and tiredness need Survival Mode Improved. Needs Address Library for SKSE Plugins.', None),
    ('quests', '14 Quests', "People use the game's own lines in a talk when you agree: quests, rooms, training and carriages. Needs Address "
     "Library for SKSE Plugins.", None),
    ('followers', '15 Followers', "Party orders, combat styles and fight plans by talking. Needs Nether's Follower Framework.",
     'nwsFollowerFramework.esp'),
    ('missives', '16 Missives', 'Job posters who know their own jobs. Needs Missives.', 'Missives.esp'),
    ('touch', '17 Touch', "People know when you pat, poke or hug them. Needs Awwww - Interactive Touch or I'm Glad You're Here.", 'Awww.esp'),
    ('arousal', '18 Arousal', 'Adult. Moods from OSL Aroused, for grown-ups only. Needs OSL Aroused.', 'OSLAroused.esp'),
    ('ostim', '19 OStim Expansion', 'Adult. Scenes people agree to in a talk and remember, for grown-ups only. Needs OStim '
     'Standalone with an animation pack, OSL Aroused, and Python 3 once to build the scene flows (see the readme).', 'OStim.esp'),
]
REQUIRED = {'hub', 'program'}


def stage_program(remake_exe):
    """The program, the page and the wheel."""
    dest = os.path.join(STAGE, PROGRAM)
    software = os.path.join(dest, SOFTWARE)
    subprocess.run([sys.executable, os.path.join(EDITION, 'tools', 'build_program.py'), remake_exe, software], check=True)
    page = os.path.join(software, 'extensions', 'living_world', 'web', 'static')
    shutil.copytree(WEB, page)
    stage_wheel(dest)


def stage_wheel(dest):
    """Remake's scripts with Living World's wheel in them, and the wheel's own."""
    scripts = os.path.join(dest, 'Scripts')
    os.makedirs(os.path.join(scripts, 'Source'))
    for name in compile_wheel.compile_wheel(scripts):
        shutil.copy2(os.path.join(compile_wheel.SOURCE, name + '.psc'), os.path.join(scripts, 'Source'))


def option_xml(key, folder, description, plugin):
    if key in REQUIRED:
        kind = '<type name="Required"/>'
    elif plugin:
        kind = ('<dependencyType><defaultType name="Optional"/><patterns><pattern><dependencies operator="And">'
                f'<fileDependency file="{escape(plugin)}" state="Active"/></dependencies><type name="Recommended"/></pattern></patterns></dependencyType>')
    else:
        kind = '<type name="Recommended"/>'
    return f'''
					<plugin name="{escape(folder[3:])}">
						<description>{escape(description)}</description>
						<files><folder source="{escape(folder)}" destination="" priority="0"/></files>
						<typeDescriptor>{kind}</typeDescriptor>
					</plugin>'''


def write_installer(version):
    fomod = os.path.join(STAGE, 'fomod')
    os.makedirs(fomod)
    with open(os.path.join(fomod, 'info.xml'), 'w', encoding='utf-8') as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<fomod>\n\t<Name>{NAME}</Name>\n\t<Author>itsPigeon2000</Author>\n'
                f'\t<Version>{version}</Version>\n\t<Description>Mantella Living World for Mantella Remake.</Description>\n</fomod>\n')
    options = ''.join(option_xml(*module) for module in MODULES)
    with open(os.path.join(fomod, 'ModuleConfig.xml'), 'w', encoding='utf-8') as f:
        f.write(f'''<?xml version="1.0" encoding="UTF-8"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://qconsulting.ca/fo3/ModConfig5.0.xsd">
	<moduleName>{NAME}</moduleName>
	<requiredInstallFiles>
		<folder source="Docs Edition" destination=""/>
	</requiredInstallFiles>
	<installSteps order="Explicit">
		<installStep name="Modules">
			<optionalFileGroups order="Explicit">
				<group name="Modules" type="SelectAny">
					<plugins order="Explicit">{options}
					</plugins>
				</group>
			</optionalFileGroups>
		</installStep>
	</installSteps>
</config>
''')


def drop_part_readme(folder):
    """The parts' own readmes describe the original Mantella 0.14 setup. The Edition's readme covers every part instead."""
    for readme in glob.glob(os.path.join(glob.escape(folder), 'Docs', '*', 'Readme.txt')):
        os.remove(readme)


def clear_page_ids(folder):
    """The old module pages belong to the original Mantella edition: with their ids the Hub would tell players to switch to
    the All in One. Id 0 means no page to ask about."""
    for path in glob.glob(os.path.join(glob.escape(folder), SOFTWARE, 'data', 'living_world', 'versions', '*.json')):
        with open(path, encoding='utf-8') as f:
            info = json.load(f)
        info['nexus_id'] = 0
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=2)


def write_readme(version):
    docs = os.path.join(STAGE, 'Docs Edition', 'Docs', NAME)
    os.makedirs(docs)
    with open(os.path.join(EDITION, 'readme.md'), encoding='utf-8') as f:
        text = f.read().replace('{VERSION}', version)
    with open(os.path.join(docs, 'Readme.txt'), 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--remake-exe', required=True)
    parser.add_argument('--version', default='0.2.0')
    parser.add_argument('--no-pack', action='store_true')
    args = parser.parse_args()
    shutil.rmtree(STAGE, ignore_errors=True)
    stage_program(args.remake_exe)
    for key, folder, *_ in MODULES:
        if key != 'program':
            hub.build(key, args.version, False, stage=os.path.join(STAGE, folder), first=[STUBS])
            drop_part_readme(os.path.join(STAGE, folder))
            clear_page_ids(os.path.join(STAGE, folder))
    write_readme(args.version)
    write_installer(args.version)
    if args.no_pack:
        return
    os.makedirs(DIST, exist_ok=True)
    archive = os.path.join(DIST, f'{NAME} {args.version}.7z')
    if os.path.exists(archive):
        os.remove(archive)
    hub.run([hub.SEVEN_ZIP, 'a', '-t7z', '-mx=5', archive, '.\\*'], cwd=STAGE)
    print(archive)


if __name__ == '__main__':
    main()
