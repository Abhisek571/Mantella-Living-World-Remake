"""The memory store as the page reads it. The normal one tidies up while it loads (Mantella's older summaries become
memories, a first archive is made, a broken file is copied aside); a page that is only looked at must change nothing."""
import json

from .. import memory


class ReadStore(memory.MemoryStore):
    """A MemoryStore whose load writes nothing."""

    def load(self, name: str, ref_id: str) -> dict:
        path = self._path(name, ref_id)
        if path.exists():
            try:
                json.loads(memory._read_text(path))
            except (ValueError, RecursionError):
                return memory.empty()  # the next talk copies it aside and says so in the log
        return super().load(name, ref_id)

    def save(self, name: str, ref_id: str, memory: dict) -> None:
        """Nothing: see above."""

    def sync_archive(self, name: str, ref_id: str, memory: dict) -> None:
        """Nothing: see above."""

    def _from_archive(self, name: str, ref_id: str, memory: dict, path) -> None:
        if self.archive_for(name, ref_id).exists():
            super()._from_archive(name, ref_id, memory, path)

    def convert_legacy(self, name: str, ref_id: str) -> dict:
        return memory.empty()
