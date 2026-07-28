from tracker._utils import find_tracker_root
from tracker.models.idgen import resolve_id_prefix
from tracker.parsers.frontmatter import scan_entries


def cmd_history(args) -> None:
    root = find_tracker_root()
    entry_id = resolve_id_prefix(root, args.id)

    entries_map = {}
    for entry in scan_entries(root):
        eid = entry["metadata"].get("ID", "")
        if eid:
            entries_map[eid] = entry

    if entry_id not in entries_map:
        print(f"Entry '{entry_id}' not found")
        return

    chain = _walk_chain(entries_map, entry_id)
    chain.reverse()

    print(f"{'ID':<35} {'Status':<15} {'Timestamp':<28} {'Summary'}")
    print("-" * 120)
    for entry in chain:
        meta = entry["metadata"]
        eid = meta.get("ID", "?")
        status = str(meta.get("STATUS", ""))
        ts = meta.get("CREATED_AT", "")
        if ts:
            ts = ts[:19]
        summary = meta.get("NAME") or meta.get("SUMMARY", "")
        body = entry.get("body", "").strip()
        if not summary and body:
            first_line = body.split("\n", 1)[0].lstrip("#").strip()
            summary = first_line[:60]
        supersedes = meta.get("RELATIONS", {}) or {}
        supersedes_list = supersedes.get("supersedes", [])
        if supersedes_list:
            summary += f" [supersedes: {', '.join(supersedes_list)}]"
        print(f"{eid:<35} {status:<15} {ts:<28} {summary[:55]}")


def _walk_chain(entries_map, entry_id):
    chain = [entries_map[entry_id]]
    cursor = entry_id
    while True:
        relations = entries_map[cursor]["metadata"].get("RELATIONS", {}) or {}
        supersedes = relations.get("supersedes", [])
        if supersedes:
            parent_id = supersedes[0]
            if parent_id in entries_map:
                chain.append(entries_map[parent_id])
                cursor = parent_id
            else:
                break
        else:
            break
    return chain
