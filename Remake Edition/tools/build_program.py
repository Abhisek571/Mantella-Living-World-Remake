"""Puts Living World's door into Mantella Remake's program.

Remake's own Mantella.exe is taken as it is; only the modules under program/src are replaced or added. The build stops
when the exe or one of its modules is not the version these files were made from.

    py -3.11 tools/build_program.py <Remake's Mantella.exe> <output folder>
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDITION = HERE.parent
PROGRAM = EDITION / 'program'
CONTRACT = PROGRAM / 'build-contract.json'
sys.path.insert(0, str(EDITION.parent / 'Direct AI Connect' / 'Source' / 'backend'))
import frozen_patch  # noqa: E402  (needs the path above)


def our_modules() -> dict:
    """{module name: compiled code} of every file under program/src."""
    modules = {}
    for path in sorted((PROGRAM / 'src').rglob('*.py')):
        parts = path.relative_to(PROGRAM).with_suffix('').parts
        source = path.read_bytes().decode('utf-8').replace('\r\n', '\n')
        modules['.'.join(parts)] = frozen_patch.compile_source(source, '\\'.join(parts) + '.py')
    return modules


def read_contract(exe: bytes, names: list[str], renew: bool) -> dict:
    """The exe and module versions the program files were made from. renew: take them from this exe (after the files were
    brought up to a new Remake)."""
    if not renew:
        return json.loads(CONTRACT.read_text(encoding='utf-8'))
    pyz = frozen_patch.parse_pyz(frozen_patch.parse_carchive(exe).entry_data('PYZ.pyz'))
    contract = {'exe_sha256': frozen_patch.sha256(exe),
                'modules': {name: frozen_patch.code_fingerprint(pyz.code(name)) for name in names if name in pyz.toc}}
    CONTRACT.write_text(json.dumps(contract, indent=1) + '\n', encoding='utf-8', newline='\n')
    return contract


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('exe', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--renew-contract', action='store_true')
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 11):
        sys.exit("Remake's program runs on Python 3.11, so it has to be built with 3.11")
    exe, modules = args.exe.read_bytes(), our_modules()
    contract = read_contract(exe, list(modules), args.renew_contract)
    patched, report = frozen_patch.patch_executable(
        exe, replacements=modules, expected_exe_sha256=contract['exe_sha256'],
        expected_module_fingerprints=contract['modules'])
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'Mantella.exe').write_bytes(patched)
    print(f"{args.output / 'Mantella.exe'}: {len(patched):,} bytes, {len(contract['modules'])} modules replaced, "
          f"{len(modules) - len(contract['modules'])} added, sha256 {report['output_sha256']}")


if __name__ == '__main__':
    main()
