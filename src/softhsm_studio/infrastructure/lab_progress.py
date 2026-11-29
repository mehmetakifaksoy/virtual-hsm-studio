"""Small, atomic progress records containing only catalog lab and step IDs.

Unrecognized records are preserved. They may belong to a newer application version;
loading such a record must not turn the next checkbox click into data loss.
"""

from __future__ import annotations

import json
import os
import tempfile
from contextlib import suppress
from pathlib import Path

MAX_PROGRESS_BYTES = 64 * 1024
SCHEMA_VERSION = 1


class ProgressStorageError(OSError):
    """Progress is unavailable or could not be saved safely."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate progress field")
        result[key] = value
    return result


class LabProgressStore:
    def __init__(self, path: Path, allowed_steps: dict[str, frozenset[str]]) -> None:
        self.path = Path(path)
        self.allowed_steps = allowed_steps
        self.warning = ""
        self._blocked = False

    def _validate(self, record: object) -> dict[str, set[str]]:
        if not isinstance(record, dict) or set(record) != {"schema_version", "completed_steps"}:
            raise ValueError("Unrecognized progress record")
        version = record["schema_version"]
        if type(version) is not int or version != SCHEMA_VERSION:
            raise ValueError("Unsupported progress version")
        completed = record["completed_steps"]
        if not isinstance(completed, dict):
            raise ValueError("Invalid completion record")
        result = {}
        for lab_id, steps in completed.items():
            if lab_id not in self.allowed_steps or not isinstance(steps, list):
                raise ValueError("Unknown lab record")
            if any(not isinstance(step_id, str) for step_id in steps):
                raise ValueError("Invalid step record")
            selected = set(steps)
            if len(selected) != len(steps) or not selected <= self.allowed_steps[lab_id]:
                raise ValueError("Unknown or duplicate step record")
            if selected:
                result[lab_id] = selected
        return result

    def load(self) -> dict[str, set[str]]:
        try:
            with self.path.open("rb") as stream:
                raw = stream.read(MAX_PROGRESS_BYTES + 1)
            if len(raw) > MAX_PROGRESS_BYTES:
                raise ValueError("Progress record is too large")
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
            return self._validate(record)
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeError, ValueError, RecursionError):
            self._blocked = True
            self.warning = (
                "Saved lab progress could not be read or uses an unsupported format. "
                "The existing file was left untouched. "
                "You can still read the labs and verify files. "
                "Move the progress file aside and reopen the app to start a fresh progress record."
            )
            return {}

    def save(self, completed: dict[str, set[str]]) -> None:
        if self._blocked:
            raise ProgressStorageError(self.warning)
        record = {
            "schema_version": SCHEMA_VERSION,
            "completed_steps": {
                lab_id: sorted(steps) for lab_id, steps in sorted(completed.items()) if steps
            },
        }
        self._validate(record)
        payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
        if len(payload.encode("utf-8")) > MAX_PROGRESS_BYTES:
            raise ProgressStorageError("The lab progress record is too large to save.")
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                dir=self.path.parent,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except OSError:
            raise ProgressStorageError(
                "Lab progress could not be saved. Check that the progress folder is writable. "
                "Your previous saved progress is unchanged."
            ) from None
        finally:
            if temporary is not None:
                with suppress(OSError):
                    temporary.unlink(missing_ok=True)
