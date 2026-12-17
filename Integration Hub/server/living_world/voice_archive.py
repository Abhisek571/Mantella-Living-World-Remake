"""Voice files inside the game's archives: lists a BSA (version 104 and 105), reads one uncompressed entry and takes the
sound out of a FUZ file. Read only. Compressed entries are not supported (no follower mod was found that packs its voice
lines compressed); read_entry raises Compressed for them."""
import os
import struct
from typing import NamedTuple

HEADER = struct.Struct('<4s8I')
FOLDER_RECORD_SIZE = {104: 16, 105: 24}
FILE_RECORD = struct.Struct('<QII')
FLAG_COMPRESSED, FLAG_NAMES_IN_DATA = 0x4, 0x100
SIZE_MASK, COMPRESSED_TOGGLE = 0x3FFFFFFF, 0x40000000


class Compressed(ValueError):
    """The entry is stored compressed."""


class Entry(NamedTuple):
    """Where one file lies in a game archive (BSA)."""

    name: str          # full path inside Data, backslashes, as stored
    offset: int
    size: int
    compressed: bool
    name_first: bool   # the entry starts with its own path (a length byte and the text)


def _text(raw: bytes) -> str:
    return raw.rstrip(b'\0').decode('cp1252', 'replace')


def _exactly(file, size: int) -> bytes:
    data = file.read(size)
    if len(data) != size:
        raise ValueError('the archive is cut off')
    return data


def list_bsa(path: str) -> list[Entry]:
    """Every file of the archive. ValueError when it is not a BSA this reads, or is cut off."""
    with open(path, 'rb') as f:
        magic, version, at, flags, folders, files, _, names_size, _ = HEADER.unpack(_exactly(f, HEADER.size))
        if magic != b'BSA\0' or version not in FOLDER_RECORD_SIZE:
            raise ValueError('not a Skyrim archive')
        f.seek(at)
        step = FOLDER_RECORD_SIZE[version]
        records = _exactly(f, step * folders)
        rows = []
        for i in range(folders):
            count = struct.unpack_from('<I', records, i * step + 8)[0]
            folder = _text(_exactly(f, _exactly(f, 1)[0]))
            block = _exactly(f, FILE_RECORD.size * count)
            rows += [(folder, size, offset) for _, size, offset in FILE_RECORD.iter_unpack(block)]
        names = _exactly(f, names_size).split(b'\0')
    if len(rows) != files or len(names) < files:
        raise ValueError('the archive list is damaged')
    whole = bool(flags & FLAG_COMPRESSED)
    return [Entry(f"{folder}\\{_text(name)}", offset, size & SIZE_MASK, whole != bool(size & COMPRESSED_TOGGLE),
                  bool(flags & FLAG_NAMES_IN_DATA))
            for (folder, size, offset), name in zip(rows, names)]


def read_entry(path: str, entry: Entry) -> bytes:
    """The bytes of one file of the archive."""
    if entry.compressed:
        raise Compressed(f"{entry.name} in {os.path.basename(path)} is compressed")
    with open(path, 'rb') as f:
        f.seek(entry.offset)
        data = _exactly(f, entry.size)
    return data[1 + data[0]:] if entry.name_first and data else data


def fuz_audio(data: bytes) -> bytes:
    """The sound (xWMA or WAV) inside a FUZ file, without its lip data."""
    if data[:4] != b'FUZE' or len(data) < 12:
        raise ValueError('not a FUZ file')
    audio = data[12 + struct.unpack_from('<I', data, 8)[0]:]
    if not audio:
        raise ValueError('the FUZ file has no sound')
    return audio
