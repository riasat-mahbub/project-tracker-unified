import argparse
import os

from tracker.models.schema import VALID_TYPES, VALID_STATUSES, VALID_PRIORITIES, VALID_SEVERITIES, VALID_EFFORTS, SCHEMA_CURRENT


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tracker", description="Project knowledge graph tool")
    parser.add_argument("--tracker-dir", default=None,
                        help="Data directory name (default: tracker; env: TRACKER_DIR)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new tracker/ directory")
    p_init.add_argument("path", nargs="?", default=None, help="Project root (default: cwd)")
    p_init.set_defaults(func=lambda a: _import_and_run("init", a))

    p_new = sub.add_parser("new", help="DEPRECATED: use 'tracker create' instead")
    p_new.add_argument("type", choices=sorted(VALID_TYPES))
    p_new.add_argument("name")
    p_new.add_argument("--summary")
    p_new.add_argument("--status", default="PROPOSED", choices=sorted(VALID_STATUSES))
    p_new.add_argument("--tags", default="")
    p_new.add_argument("--priority", choices=sorted(VALID_PRIORITIES))
    p_new.add_argument("--severity", choices=sorted(VALID_SEVERITIES))
    p_new.add_argument("--effort", choices=sorted(VALID_EFFORTS))
    p_new.add_argument("--owner")
    p_new.add_argument("--description")
    p_new.set_defaults(func=lambda a: _import_and_run("new", a))

    p_create = sub.add_parser("create", help="Create a new entry (canonical verb)")
    p_create.add_argument("type", choices=sorted(VALID_TYPES))
    p_create.add_argument("name")
    p_create.add_argument("--summary")
    p_create.add_argument("--status", default="PROPOSED", choices=sorted(VALID_STATUSES))
    p_create.add_argument("--tags", default="")
    p_create.add_argument("--priority", choices=sorted(VALID_PRIORITIES))
    p_create.add_argument("--severity", choices=sorted(VALID_SEVERITIES))
    p_create.add_argument("--effort", choices=sorted(VALID_EFFORTS))
    p_create.add_argument("--owner")
    p_create.add_argument("--description")
    p_create.set_defaults(func=lambda a: _import_and_run("create", a))

    p_update = sub.add_parser("update", help="Create a new version of an entry (append-only)")
    p_update.add_argument("id", help="Entry ID prefix (e.g. BUG-01J5Q)")
    p_update.add_argument("--status", choices=sorted(VALID_STATUSES), help="New status")
    p_update.add_argument("--name", help="Entry name (defaults to parent name)")
    p_update.add_argument("--tags", default="")
    p_update.add_argument("--priority", choices=sorted(VALID_PRIORITIES))
    p_update.add_argument("--severity", choices=sorted(VALID_SEVERITIES))
    p_update.add_argument("--effort", choices=sorted(VALID_EFFORTS))
    p_update.add_argument("--owner")
    p_update.add_argument("--note", help="Body text describing what changed")
    p_update.add_argument("--description", help="Full background text")
    p_update.add_argument("--resolution", default="", help="Resolution text (for DONE transitions)")
    p_update.add_argument("--verified-by", dest="verified_by", default=None, help="Override actor for DONE verification")
    p_update.add_argument("--no-verify", dest="no_verify", action="store_true", help="Skip actor resolution on DONE; records verified_by: null")
    p_update.add_argument("--sever-relation", dest="sever_relation", action="append", default=[], help="Sever relation type:target on the parent (repeatable)")
    p_update.add_argument("--sever-stale", dest="sever_stale", action="store_true", help="Sever all flagged stale relations (currently duplicate_of on DUPLICATE reopens)")
    p_update.set_defaults(func=lambda a: _import_and_run("update", a))

    p_close = sub.add_parser("close", help="DEPRECATED: use 'tracker update <id> --status DONE --resolution \"...\"' instead")
    p_close.add_argument("id", help="Entry ID prefix (e.g. BUG-01J5Q)")
    p_close.add_argument("--resolution", default="")
    p_close.set_defaults(func=lambda a: _import_and_run("close", a))

    p_reopen = sub.add_parser("reopen", help="DEPRECATED: use 'tracker update <id> --status IN_PROGRESS --note \"...\"' instead")
    p_reopen.add_argument("id", help="Entry ID prefix (e.g. BUG-01J5Q)")
    p_reopen.add_argument("--reason", default="")
    p_reopen.set_defaults(func=lambda a: _import_and_run("reopen", a))

    p_history = sub.add_parser("history", help="Show full chain of an entry (root to head)")
    p_history.add_argument("id", help="Entry ID prefix (e.g. BUG-01J5Q)")
    p_history.set_defaults(func=lambda a: _import_and_run("history", a))
    p_val = sub.add_parser("validate", help="Check all entries against schema")
    p_val.set_defaults(func=lambda a: _import_and_run("validate", a))

    p_rebuild = sub.add_parser("rebuild", help="Regenerate graph.json")
    p_rebuild.set_defaults(func=lambda a: _import_and_run("rebuild", a))

    p_doctor = sub.add_parser("doctor", help="Validate and auto-fix common issues")
    p_doctor.set_defaults(func=lambda a: _import_and_run("doctor", a))
    p_migrate = sub.add_parser("migrate", help=f"Migrate to target schema (default: {SCHEMA_CURRENT}); destructive for v1/v2->v3, append-only for v3->v4")
    p_migrate.add_argument("--to", type=int, default=SCHEMA_CURRENT, help=f"Target schema version (default: {SCHEMA_CURRENT})")
    p_migrate.set_defaults(func=lambda a: _import_and_run("migrate", a))
    p_search = sub.add_parser("search", help="Full-text and field search (tantivy-backed)")
    p_search.add_argument("query", help="Search terms; supports tantivy query syntax (phrases, +, -, field:value)")
    p_search.add_argument("--type", dest="type_filter", default=None, choices=sorted(VALID_TYPES), help="DEPRECATED: prefer `type:bug` in query; filter by entry type")
    p_search.add_argument("--status", dest="status_filter", default=None, choices=sorted(VALID_STATUSES), help="DEPRECATED: prefer `status:done` in query; filter by status")
    p_search.add_argument("--fixes", default=None, help="DEPRECATED: prefer `+fixes:ID` in query; filter by fixes relation")
    p_search.add_argument("--part-of", dest="part_of", default=None, help="DEPRECATED: prefer `+part_of:ID` in query; filter by part_of relation")
    p_search.add_argument("--depends-on", dest="depends_on", default=None, help="DEPRECATED: prefer `+depends_on:ID` in query")
    p_search.add_argument("--blocks", default=None, help="DEPRECATED: prefer `+blocks:ID` in query")
    p_search.add_argument("--related", default=None, help="DEPRECATED: prefer `+related:ID` in query")
    p_search.add_argument("--verified-by", dest="verified_by", default=None, help="DEPRECATED: prefer `+verified_by:NAME` in query")
    p_search.add_argument("--all", dest="all_flag", action="store_true", help="Include superseded entries (default: chain heads only)")
    p_search.add_argument("--limit", type=int, default=25, help="Max results to return (default: 25)")
    p_search.add_argument("--format", dest="format", choices=["table", "json", "ids"], default="table", help="Output format")
    p_search.add_argument("--sort", choices=["relevance", "date"], default="relevance", help="Sort order (date = newest UPDATED_AT first)")
    p_search.set_defaults(func=lambda a: _import_and_run("search", a))

    p_affects = sub.add_parser("affects", help="Find entries that affect a file path")
    p_affects.add_argument("path", help="File path to look up (exact match)")
    p_affects.set_defaults(func=lambda a: _import_and_run("affects", a))

    p_stats = sub.add_parser("stats", help="Aggregated entry counts (chain heads only)")
    p_stats.set_defaults(func=lambda a: _import_and_run("stats", a))

    args = parser.parse_args(argv)
    if args.tracker_dir:
        os.environ["TRACKER_DIR"] = args.tracker_dir
    args.func(args)


def _import_and_run(cmd: str, args: argparse.Namespace) -> None:
    import importlib
    module = importlib.import_module(f"tracker.commands.{cmd}")
    getattr(module, f"cmd_{cmd}")(args)


if __name__ == "__main__":
    main()
