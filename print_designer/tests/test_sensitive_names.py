"""No artifact of this app names a client.

The rule of the app (``RULES.md``) forbids the name of a client in the name
of an artifact: the record name, the label, the folder, the file name.  The
guard scans the shipped records of the app and the paths of its source, so
that a name that sneaks in is caught before it reaches a site.

The file holds the words it checks for, and the rule lists this file as an
exception.
"""

import json
import unittest
from pathlib import Path

APP_PATH = Path(__file__).resolve().parents[1]
SOURCE_PATH = APP_PATH / "print_designer"

# The parts of the tree that hold no shipped record of a name.
SKIPPED_PARTS = (
    ".git",
    ".ruff_cache",
    "__pycache__",
    "dist",
    "graphify-out",
    "harness",
    "node_modules",
    "tests",
    "wiki",
)

# The words that name a client and that no artifact of the app may carry.
CLIENT_WORDS = ("inpac", "aero_care", "aerocare", "aero-care", "leping")

# The keys of a shipped record that carry the name of an artifact.
NAME_KEYS = ("name", "label", "title")


def _carries_a_client_name(text):
    """Tell whether the text names a client."""
    lowered = str(text).lower()
    return any(word in lowered for word in CLIENT_WORDS)


def _the_shipped_records():
    """Every shipped JSON of the app that carries a name."""
    for path in sorted(SOURCE_PATH.rglob("*.json")):
        if any(part in SKIPPED_PARTS for part in path.parts):
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        yield path, payload


class TestTheNamesOfTheApp(unittest.TestCase):
    def test_no_shipped_record_names_a_client(self):
        """No name of a shipped record of the app names a client."""
        for path, payload in _the_shipped_records():
            for key in NAME_KEYS:
                value = payload.get(key)
                if not isinstance(value, str):
                    continue
                assert not _carries_a_client_name(value), (
                    f"the '{key}' of {path} names a client: {value!r}"
                )

    def test_no_path_of_the_source_names_a_client(self):
        """No folder and no file of the source of the app names a client."""
        for path in sorted(SOURCE_PATH.rglob("*")):
            if any(part in SKIPPED_PARTS for part in path.parts):
                continue
            assert not _carries_a_client_name(path.name), (
                f"a path of the source of the app names a client: {path}"
            )
