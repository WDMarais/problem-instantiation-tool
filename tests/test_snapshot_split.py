"""The compound snapshot, split one file per record (tests/snapshots/compound/
<id>.json and compound/papers/<paper>.json), holds exactly what the single
compound_characterization.json holds: the same ids, and each record equal.
Numbers only; it goes when the single file does."""

from __future__ import annotations

import json
from pathlib import Path

SNAP = Path(__file__).parent / "snapshots"
SPLIT = SNAP / "compound"


def test_the_split_snapshot_holds_what_the_single_file_holds():
    old = json.loads((SNAP / "compound_characterization.json").read_text())
    for kind, folder in (("compounds", SPLIT), ("papers", SPLIT / "papers")):
        files = {p.stem: p for p in folder.glob("*.json")}
        assert set(files) == set(old[kind]), kind
        for name, path in files.items():
            assert json.loads(path.read_text()) == old[kind][name], name
