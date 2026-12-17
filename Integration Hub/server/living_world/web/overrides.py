"""The player's own bio and voice of someone, as files in character_overrides. Mantella Remake keeps the ones of its Bio
Editor in one CSV file, Living World one JSON file per person; the game reads both. So both are read here, and a change
goes into the file that already holds that person."""
import logging
import os

from .. import ui_overrides
from .http import ApiError

logger = logging.getLogger('Mantella')

BIO_EDITOR_FILE = 'character_overrides.csv'
VOICE_CELL = 'custom_voice'  # the voice of the services that copy voices; voice_model is the game's own voice type
KEPT_CELLS = ('bio', 'voice_model', VOICE_CELL)


def _file_rows(folder: str, row: dict) -> list[tuple[str, dict]]:
    """[(file name, that file's row)] for this person, in the order the game applies them."""
    try:
        names = sorted(n for n in os.listdir(folder) if n.lower().endswith('.csv'))
    except OSError:
        names = []
    found = [(n, r) for n in names for r in ui_overrides.csv_rows(os.path.join(folder, n))]
    found += [('', r) for r in ui_overrides._override_rows(folder)]
    return [(n, r) for n, r in found if ui_overrides._same(dict(r, name=r.get('name') or ''), row)]


def own_cells(folder: str, row: dict) -> dict:
    """What the player's files say about this person: {bio, voice_model, custom_voice}, only those that are set."""
    cells = {}
    for _, found in _file_rows(folder, row):
        cells.update({k: str(found[k]) for k in KEPT_CELLS if str(found.get(k) or '').strip()})
    return cells


def _has_json(folder: str, row: dict) -> bool:
    return any(ui_overrides._same(r, row) for r in ui_overrides._override_rows(folder))


def _csv_files(folder: str, row: dict) -> list[str]:
    """The CSV files with a bio or a voice of this person in them."""
    return sorted({n for n, r in _file_rows(folder, row) if n and any(str(r.get(k) or '').strip() for k in ('bio', VOICE_CELL))})


def _remake():
    """Mantella Remake's own saving of an override file (it keeps the file's other cells and a backup); None outside it."""
    try:
        from src.ui import bio_override_file
        return bio_override_file
    except ImportError as e:
        logger.info(f"Living World: no Bio Editor file to write ({e}); the person gets a file of their own")
        return None


def _write_csv(remake, path: str, row: dict, bio: str, voice: str) -> None:
    try:
        remake.save_npc(path, row['name'], row.get('base_id') or '', row.get('race') or '', bio, {VOICE_CELL: voice}, None)
    except remake.NotSaved as e:
        raise ApiError(409, str(e)) from e


def _write_json(folder: str, csv_path: str, row: dict, bio: str, voice: str, exact_id: bool = False) -> None:
    """The person's own file. An emptied text leaves the file, so the original is used again. exact_id: row's base_id
    is from mod_npcs and is saved with it."""
    wanted = {'bio': bio, 'voice_model': voice}
    # compared with nothing, so that a text put back to the original replaces the one in the file
    ui_overrides.save_override(folder, dict(row, bio='', voice_model=''), wanted, csv_path, exact_id=exact_id)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name)
        data = ui_overrides._preset_file(path) if name.endswith('.json') else {}
        if not data.get('name') or not ui_overrides._same(data, row):
            continue
        kept = {k: v for k, v in data.items() if k not in KEPT_CELLS}
        kept.update({k: v for k, v in dict(wanted, **{VOICE_CELL: voice}).items() if v.strip()})
        if kept != data:
            ui_overrides._write_presets(path, kept)


def save(folder: str, csv_path: str, row: dict, bio: str, voice: str) -> None:
    """bio and voice, as they are to be from now on ('': the original one)."""
    if row.get('exact_id'):  # one NPC of a mod, told apart from others of that name by its id: a file of its own
        _write_json(folder, csv_path, row, bio, voice, exact_id=True)
        return
    remake, files, own_file = _remake(), _csv_files(folder, row), _has_json(folder, row)
    if remake is not None and (files or not own_file):
        for name in files or [BIO_EDITOR_FILE]:
            _write_csv(remake, os.path.join(folder, name), row, bio, voice)
    if remake is None or own_file:
        _write_json(folder, csv_path, row, bio, voice)


def remove(folder: str, row: dict) -> bool:
    """Back to the original. A file of their own moves to character_overrides_removed, a row in a shared file keeps its
    other cells. True when there was anything."""
    moved = ui_overrides.reset_override(folder, row, os.path.join(os.path.dirname(folder), 'character_overrides_removed'))
    remake, files = _remake(), _csv_files(folder, row)
    for name in files if remake is not None else []:
        _write_csv(remake, os.path.join(folder, name), row, '', '')
    return bool(moved or files)
