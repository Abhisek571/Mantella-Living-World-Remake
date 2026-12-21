"""What the Edition tells its players. It ships one readme for all its parts. The parts' own readmes describe the original Mantella 0.14 setup, so
they stay out of the archive. Nor may the Hub tell players to switch to the All in One.
usage: py -3.11 test_readme.py"""
import json
import sys
import tempfile
from pathlib import Path

EDITION = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(EDITION / 'tools'))
import build_remake  # noqa: E402  (needs the path above)
sys.path.insert(0, str(EDITION.parent / 'Integration Hub' / 'server'))
from living_world import update_check  # noqa: E402  (needs the path above)

fails = 0


def check(name, ok):
    global fails
    print(('PASS ' if ok else 'FAIL ') + name)
    fails += not ok


with tempfile.TemporaryDirectory() as folder:
    part = Path(folder) / '19 OStim [test]'
    docs = part / 'Docs' / 'Mantella Living World - OStim Expansion'
    docs.mkdir(parents=True)
    (docs / 'Readme.txt').write_text('Run Setup Backend.cmd', encoding='utf-8')
    (docs / 'LICENSE.txt').write_text('AGPL', encoding='utf-8')
    build_remake.drop_part_readme(str(part))
    check("a part's own readme is dropped", not (docs / 'Readme.txt').exists())
    check('its licence stays', (docs / 'LICENSE.txt').exists())
    build_remake.drop_part_readme(str(part))
    check('a part without a readme is fine', (docs / 'LICENSE.txt').exists())

with tempfile.TemporaryDirectory() as folder:
    versions = Path(folder) / build_remake.SOFTWARE / 'data' / 'living_world' / 'versions'
    versions.mkdir(parents=True)
    (versions / 'hub.json').write_text(json.dumps({'module': 'Integration Hub', 'version': '0.2.7', 'nexus_id': 196849}), encoding='utf-8')
    cache = str(Path(folder) / 'none.json')
    check('the old page id brings the switch notice', update_check.move_line(str(versions), cache) is not None)
    build_remake.clear_page_ids(folder)
    check('the Edition gets no switch notice', update_check.move_line(str(versions), cache) is None)
    check('the version stays', update_check.installed(str(versions))['Integration Hub']['version'] == '0.2.7')

readme = (EDITION / 'readme.md').read_text(encoding='utf-8')
check('no setup steps of the original Mantella', 'Setup Backend' not in readme and 'Python 3.11' not in readme)
check('the OStim part names what it needs', all(need in readme for need in ('OSL Aroused', 'Build Flows.cmd', 'Python 3')))
sys.exit(fails)
