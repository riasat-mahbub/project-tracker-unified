import ulid
from pathlib import Path
from typing import Optional

from tracker.models.schema import TYPE_PREFIXES
from tracker.parsers.frontmatter import scan_entries


def generate_id(type_: str) -> str:
    prefix = TYPE_PREFIXES[type_]
    uid = str(ulid.ULID())
    return f"{prefix}-{uid}"


def resolve_id_prefix(tracker_dir: Path, prefix_query: str) -> str:
    matches = []
    for entry in scan_entries(tracker_dir):
        eid = entry["metadata"].get("ID", "")
        if eid and eid.startswith(prefix_query):
            matches.append(eid)
    if len(matches) == 0:
        raise ValueError(f"No entry matches prefix '{prefix_query}'")
    if len(matches) > 1:
        ids = ", ".join(sorted(matches))
        raise ValueError(f"Ambiguous prefix '{prefix_query}' matches: {ids}")
    return matches[0]


def find_entry_path(tracker_dir: Path, entry_id: str) -> Optional[Path]:
    for entry in scan_entries(tracker_dir):
        if entry["metadata"].get("ID") == entry_id:
            return entry["path"]
    return None
