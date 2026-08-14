"""tracker migration service.

Encapsulates the v1->v2, v2->v3, and v3->v4 phase logic for the
'tracker migrate' command. v1->v2 and v2->v3 are destructive (they
rewrite entries in place); v3->v4 is append-only (writes successor
entries, leaves originals intact for the audit trail).
"""
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tracker.models.idgen import generate_id
from tracker.models.schema import (
    SCHEMA_CURRENT,
    TYPE_PREFIXES,
    TYPE_TO_FOLDER,
)


V1_LINK_PATTERN = re.compile(r"(?P<key>[\w-]+)=(?P<value>[\w-]+)")

LINK_MAP = {
    "fix-commit": ("LINKS", "commits"),
    "related-feature": ("RELATIONS", "related"),
    "related-issue": ("RELATIONS", "related"),
    "related-adr": ("RELATIONS", "related"),
    "parent": ("RELATIONS", "parent"),
    "depends-on": ("RELATIONS", "depends_on"),
    "blocks": ("RELATIONS", "blocks"),
    "epic": ("RELATIONS", "epic"),
}

V1_BODY_PLACEHOLDER = (
    "Full details. For bugs: what happened, root cause.\n"
    "For features: what it does, why it matters.\n"
    "For issues: context, impact, resolution if applicable."
)

_LEGACY_RELATION_KEYS = {"epic", "contains", "parent", "children"}
_LEGACY_TYPE_V4 = {"epic": ("feature", "epic"), "doc": ("task", "doc")}
_LEGACY_PREFIX_MAP = {"EPIC": "FEAT", "DOC": "TASK"}
_STALE_RELATION_DROPS = {"children"}

_V2_ID_RE = re.compile(r"^[A-Z]+-\d{3}$")
_PREFIX_TO_TYPE = {v: k for k, v in TYPE_PREFIXES.items()}
_PREFIX_TO_TYPE.update({"EPIC": "epic", "DOC": "doc"})
_LEGACY_PREFIX = {"epic": "EPIC", "doc": "DOC"}


def _generate_id_for(type_: str) -> str:
    import ulid
    prefix = _LEGACY_PREFIX.get(type_, TYPE_PREFIXES.get(type_))
    if not prefix:
        raise KeyError(type_)
    return f"{prefix}-{ulid.ULID()}"

def _slugify(name: str) -> str:
    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")

def _write_entry(path: Path, metadata: dict, body: str) -> None:
    from tracker.parsers.frontmatter import format_entry
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(format_entry(metadata, body), encoding="utf-8")


class TrackerMigrator:
    def __init__(self, tracker_dir: Path, *, dry_run: bool = False) -> None:
        self.tracker_dir = tracker_dir
        self.dry_run = dry_run
        self.migrated: list[str] = []
        self.skipped: list[str] = []
        self.warnings: list[str] = []
        self.errors: list[str] = []

    def detect_schema(self) -> int:
        from tracker.parsers.frontmatter import scan_entries
        entries = scan_entries(self.tracker_dir)
        if not entries:
            return SCHEMA_CURRENT
        schemas = [e["metadata"].get("SCHEMA") for e in entries]
        defined = [s for s in schemas if isinstance(s, int) and s > 0]
        if not defined:
            return 1
        return min(defined)

    def run(self, target: int = SCHEMA_CURRENT) -> dict[str, Any]:
        current = self.detect_schema()
        if current >= target:
            self.skipped.append(f"already at schema {current}")
            return self._report()
        if current <= 1:
            self.v1_to_v2()
        if self.detect_schema() <= 2:
            self.v2_to_v3()
        if self.detect_schema() <= 3:
            self.v3_to_v4()
        return self._report()

    def _report(self) -> dict[str, Any]:
        return {
            "migrated": list(self.migrated),
            "skipped": list(self.skipped),
            "warnings": list(self.warnings),
            "errors": list(self.errors),
        }

    def _resolve_target_v4(self, target_id: str, all_entries: list[dict]) -> str:
        from tracker.parsers.frontmatter import scan_entries
        if "-" not in target_id:
            return target_id
        prefix = target_id.split("-", 1)[0]
        if prefix not in _LEGACY_PREFIX_MAP:
            return target_id
        successors = [
            e for e in all_entries
            if (e["metadata"].get("RELATIONS") or {}).get("supersedes") == [target_id]
        ]
        if successors:
            successors.sort(key=lambda e: e["metadata"].get("CREATED_AT", ""), reverse=True)
            return successors[0]["metadata"]["ID"]
        swapped = f"{_LEGACY_PREFIX_MAP[prefix]}-{target_id.split('-', 1)[1]}"
        self.warnings.append(
            f"target {target_id} has no successor; prefix-swapping to {swapped} (may dangle)"
        )
        return swapped

    def v1_to_v2(self) -> None:
        from tracker.parsers.frontmatter import parse_entry
        for folder in list(self.tracker_dir.iterdir()):
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            for path in sorted(folder.glob("*.md")):
                if path.name.lower() in ("index.md", "readme.md", "_template.md"):
                    continue
                try:
                    self._migrate_file_v1_to_v2(path, folder.name, parse_entry)
                except (ValueError, Exception) as e:
                    self.errors.append(f"{path.name}: {e}")
        self._regenerate_indexes()

    def _migrate_file_v1_to_v2(self, path: Path, current_folder: str, parse_entry) -> None:
        entry = parse_entry(path)
        meta = entry["metadata"]

        schema = meta.get("SCHEMA")
        if schema is not None and schema >= 2:
            return

        old_id = str(meta.get("ID", ""))
        type_ = str(meta.get("TYPE", "bug")).lower()
        prefix = TYPE_PREFIXES.get(type_, "BUG")

        new_id = f"{prefix}-{old_id.zfill(3)}" if not old_id.startswith(prefix) else old_id
        meta["ID"] = new_id
        meta["SCHEMA"] = 2
        meta.pop("SUMMARY", None)

        v1_links = meta.get("LINKS", "")
        if isinstance(v1_links, str) and v1_links.strip():
            new_links: dict[str, Any] = {}
            new_relations: dict[str, Any] = {}
            for match in V1_LINK_PATTERN.finditer(v1_links):
                key, value = match.group("key"), match.group("value")
                mapping = LINK_MAP.get(key)
                if mapping is None:
                    self.warnings.append(
                        f"{path.name}: unknown link key '{key}', storing in LINKS.raw"
                    )
                    new_links.setdefault("raw", [])
                    new_links["raw"].append(f"{key}={value}")
                    continue
                section, subsection = mapping
                if section == "LINKS":
                    new_links.setdefault(subsection, [])
                    new_links[subsection].append(value)
                elif section == "RELATIONS":
                    if subsection == "related" and key == "related-feature":
                        related_prefix = "FEAT"
                    elif subsection == "related" and key == "related-issue":
                        related_prefix = "TASK"
                    elif subsection == "related" and key == "related-adr":
                        related_prefix = "ADR"
                    else:
                        related_prefix = TYPE_PREFIXES.get(type_, "BUG")
                    ref = f"{related_prefix}-{value.zfill(3)}"
                    new_relations.setdefault(subsection, [])
                    new_relations[subsection].append(ref)
            if new_links:
                meta["LINKS"] = new_links
            elif new_relations:
                meta.pop("LINKS", None)
            if new_relations:
                existing = meta.get("RELATIONS", {}) or {}
                for k, v in new_relations.items():
                    existing.setdefault(k, [])
                    for v_ in v:
                        if v_ not in existing[k]:
                            existing[k].append(v_)
                meta["RELATIONS"] = existing
        elif isinstance(v1_links, dict):
            pass
        else:
            meta.pop("LINKS", None)

        new_folder = TYPE_TO_FOLDER.get(type_, current_folder)
        target_path = self.tracker_dir / new_folder / (
            f"{new_id}-{path.stem.split('-', 1)[-1] if '-' in path.stem else path.stem}.md"
        )

        body = entry["body"]
        if not body.strip() or body.strip() == V1_BODY_PLACEHOLDER:
            body = (
                f"# {meta.get('NAME', path.stem)}\n\n"
                "## Background\n\n\n## Investigation\n\n\n## Decision\n\n\n"
                "## Implementation\n\n\n## Verification\n\n\n## Follow-up\n"
            )

        self.migrated.append(f"{path.relative_to(self.tracker_dir)} -> {target_path.relative_to(self.tracker_dir)}")
        if self.dry_run:
            return
        _write_entry(target_path, meta, body)
        if path != target_path:
            path.unlink(missing_ok=True)

    def v2_to_v3(self) -> None:
        from tracker.parsers.frontmatter import parse_entry, scan_entries
        entries = scan_entries(self.tracker_dir)
        id_map = self._build_id_map_v2_to_v3(entries)
        if not id_map:
            return
        for path in sorted(self.tracker_dir.rglob("*.md")):
            if path.name.lower() in ("index.md", "readme.md", "_template.md"):
                continue
            try:
                self._migrate_file_v2_to_v3(path, id_map, parse_entry)
            except (ValueError, Exception) as e:
                self.errors.append(f"{path.name}: {e}")
        self._regenerate_indexes()

    def _build_id_map_v2_to_v3(self, entries: list[dict]) -> dict[str, str]:
        id_map: dict[str, str] = {}
        for entry in entries:
            meta = entry["metadata"]
            old_id = str(meta.get("ID", ""))
            if not _V2_ID_RE.match(old_id):
                continue
            prefix = old_id.split("-", 1)[0]
            type_ = _PREFIX_TO_TYPE.get(prefix)
            if not type_:
                continue
            id_map[old_id] = _generate_id_for(type_)
        return id_map

    def _migrate_file_v2_to_v3(self, path: Path, id_map: dict[str, str], parse_entry) -> None:
        entry = parse_entry(path)
        meta = entry["metadata"]

        schema = meta.get("SCHEMA")
        if schema is not None and schema >= 3:
            return

        old_id = str(meta.get("ID", ""))
        new_id = id_map.get(old_id, old_id)

        relations = meta.get("RELATIONS")
        if isinstance(relations, dict):
            new_rels: dict[str, list[str]] = {}
            for rel_type, targets in relations.items():
                if not isinstance(targets, list):
                    targets = [targets] if isinstance(targets, str) else []
                rewritten = []
                for t in targets:
                    if not isinstance(t, str):
                        continue
                    rewritten.append(id_map.get(t, t))
                if rewritten:
                    new_rels[rel_type] = rewritten
            meta["RELATIONS"] = new_rels

        meta["ID"] = new_id
        meta["SCHEMA"] = 3
        meta.pop("SUMMARY", None)
        meta.pop("COMPUTED", None)

        slug = path.stem.split("-", 1)[-1] if "-" in path.stem else path.stem
        target_path = path.parent / f"{new_id}-{slug}.md"

        self.migrated.append(f"{path.relative_to(self.tracker_dir)} -> {target_path.relative_to(self.tracker_dir)}")
        if self.dry_run:
            return
        body = entry["body"]
        _write_entry(target_path, meta, body)
        if path != target_path:
            path.unlink(missing_ok=True)

    def v3_to_v4(self) -> None:
        from tracker.parsers.frontmatter import scan_entries
        entries = scan_entries(self.tracker_dir)
        self._v3_to_v4_types(entries)
        entries = scan_entries(self.tracker_dir)
        self._v3_to_v4_relations(entries)

    def _v3_to_v4_types(self, entries: list[dict]) -> None:
        for entry in entries:
            meta = entry["metadata"]
            type_ = (meta.get("TYPE") or "").lower()
            if type_ not in _LEGACY_TYPE_V4:
                continue

            new_type, legacy_tag = _LEGACY_TYPE_V4[type_]
            parent_id = meta.get("ID")
            if not parent_id:
                continue

            if self._has_v4_successor_with_tag(entries, parent_id, legacy_tag):
                self.skipped.append(f"{parent_id}: already migrated (tag={legacy_tag})")
                continue

            original_relations = meta.get("RELATIONS") or {}
            new_relations: dict[str, list[str]] = {}
            for rel_type, targets in (
                original_relations.items()
                if isinstance(original_relations, dict)
                else []
            ):
                if not isinstance(targets, list):
                    targets = [targets] if isinstance(targets, str) else []
                if rel_type == "supersedes":
                    continue
                if rel_type in _STALE_RELATION_DROPS:
                    continue
                rewritten_type = "part_of" if rel_type in _LEGACY_RELATION_KEYS else rel_type
                remapped_targets = [
                    self._resolve_target_v4(t, entries)
                    for t in targets
                    if isinstance(t, str)
                ]
                if remapped_targets:
                    new_relations[rewritten_type] = remapped_targets

            self._write_migrated_v4(
                parent_meta=meta,
                parent_path=entry["path"],
                new_type=new_type,
                name=meta.get("NAME") or meta.get("SUMMARY") or parent_id,
                legacy_tag=legacy_tag,
                new_relations=new_relations,
            )

    def _v3_to_v4_relations(self, entries: list[dict]) -> None:
        for entry in entries:
            meta = entry["metadata"]
            parent_id = meta.get("ID")
            if not parent_id:
                continue

            parent_relations = meta.get("RELATIONS") or {}
            if not isinstance(parent_relations, dict):
                continue
            legacy_keys = [k for k in parent_relations.keys() if k in _LEGACY_RELATION_KEYS]
            if not legacy_keys:
                continue

            if self._has_v4_successor_with_tag(entries, parent_id, "relations-migrated-v4"):
                self.skipped.append(f"{parent_id}: relations already migrated")
                continue

            rewritten: dict[str, list[str]] = {}
            for rel_type, targets in parent_relations.items():
                if rel_type == "supersedes":
                    continue
                if not isinstance(targets, list):
                    targets = [targets] if isinstance(targets, str) else []
                if rel_type in _STALE_RELATION_DROPS:
                    continue
                if rel_type in _LEGACY_RELATION_KEYS:
                    rewritten_type = "part_of"
                    rewritten_targets = [
                        self._resolve_target_v4(t, entries)
                        for t in targets
                        if isinstance(t, str)
                    ]
                else:
                    rewritten_type = rel_type
                    rewritten_targets = [t for t in targets if isinstance(t, str)]
                if rewritten_targets:
                    rewritten[rewritten_type] = rewritten_targets

            parent_type = str(meta.get("TYPE") or "bug").lower()
            if parent_type in _LEGACY_TYPE_V4:
                parent_type = _LEGACY_TYPE_V4[parent_type][0]
            self._write_migrated_v4(
                parent_meta=meta,
                parent_path=entry["path"],
                new_type=parent_type,
                name=meta.get("NAME") or meta.get("SUMMARY") or parent_id,
                legacy_tag="relations-migrated-v4",
                new_relations=rewritten,
                preserve_type=True,
            )

    def _has_v4_successor_with_tag(
        self, entries: list[dict], parent_id: str, tag: str
    ) -> bool:
        for entry in entries:
            meta = entry["metadata"]
            supersedes = (meta.get("RELATIONS") or {}).get("supersedes", [])
            if supersedes != [parent_id]:
                continue
            tags = meta.get("TAGS") or []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            if tag in tags:
                return True
        return False

    def _write_migrated_v4(
        self,
        *,
        parent_meta: dict,
        parent_path: Path,
        new_type: str,
        name: str,
        legacy_tag: str,
        new_relations: dict | None,
        preserve_type: bool = False,
    ) -> dict:
        new_id = _generate_id_for(new_type)
        folder = self.tracker_dir / TYPE_TO_FOLDER[new_type]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{new_id}-{_slugify(name)}.md"

        parent_tags = parent_meta.get("TAGS") or []
        if isinstance(parent_tags, str):
            parent_tags = [t.strip() for t in parent_tags.split(",") if t.strip()]
        tags = list(parent_tags) + [legacy_tag]

        now = datetime.now(timezone.utc).isoformat()
        relations = {"supersedes": [parent_meta["ID"]]}
        if new_relations:
            relations.update(new_relations)

        metadata = {
            "SCHEMA": SCHEMA_CURRENT,
            "FORMAT": "project-tracker",
            "ID": new_id,
            "TYPE": new_type,
            "STATUS": parent_meta.get("STATUS", "PROPOSED"),
            "PRIORITY": parent_meta.get("PRIORITY"),
            "SEVERITY": parent_meta.get("SEVERITY"),
            "EFFORT": parent_meta.get("EFFORT"),
            "OWNER": parent_meta.get("OWNER"),
            "CONFIDENCE": parent_meta.get("CONFIDENCE") or "Medium",
            "TAGS": tags,
            "RELATIONS": relations,
            "AFFECTS": parent_meta.get("AFFECTS"),
            "LINKS": parent_meta.get("LINKS"),
            "VERIFIED_BY": parent_meta.get("VERIFIED_BY"),
            "CREATED_BY": None,
            "UPDATED_BY": None,
            "CREATED_AT": now,
            "UPDATED_AT": now,
        }

        body = parent_path.read_text(encoding="utf-8").split("---", 2)[2].lstrip("\n")
        self.migrated.append(f"{parent_path.relative_to(self.tracker_dir)} -> {path.relative_to(self.tracker_dir)}")
        if self.dry_run:
            return {"path": str(path), "id": new_id}
        _write_entry(path, metadata, body)
        return {"path": str(path), "id": new_id}

    def _regenerate_indexes(self) -> None:
        from tracker.services.graph_builder import GraphBuilder
        from tracker.services.dashboard_builder import DashboardBuilder
        from tracker.parsers.frontmatter import parse_entry, scan_entries
        if self.dry_run:
            return
        entries = scan_entries(self.tracker_dir)
        graph = GraphBuilder(entries, tracker_dir=self.tracker_dir).build()
        DashboardBuilder(self.tracker_dir, entries, graph).rebuild_all()


__all__ = ["TrackerMigrator"]
