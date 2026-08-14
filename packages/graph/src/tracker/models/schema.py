SCHEMA_CURRENT = 3
SCHEMA_MINIMUM = 1
SCHEMA_COMPATIBLE_READ = {1, 2, 3}

VALID_TYPES = {"bug", "feature", "adr", "task", "epic", "doc"}
VALID_STATUSES = {
    "PROPOSED", "PLANNED", "IN_PROGRESS", "BLOCKED",
    "DONE", "WONTFIX", "CANCELLED", "ABANDONED", "DUPLICATE",
}
TERMINAL_STATUSES = {"DONE", "WONTFIX", "CANCELLED", "ABANDONED", "DUPLICATE"}
TERMINAL_STATUSES_REQUIRING_NOTE = {"WONTFIX", "CANCELLED", "ABANDONED"}
VALID_PRIORITIES = {"Critical", "High", "Medium", "Low"}
VALID_SEVERITIES = {"Critical", "High", "Medium", "Low"}
VALID_EFFORTS = {"XS", "S", "M", "L", "XL"}
VALID_CONFIDENCES = {"High", "Medium", "Low"}

VALID_RELATION_TYPES = {
    "depends_on", "blocks", "fixes", "implements",
    "duplicate_of", "related", "supersedes", "superseded_by",
    "epic", "contains", "parent",
    "depended_by", "blocked_by", "fixed_by", "implemented_by",
    "has_duplicate", "part_of", "children",
}

INVERSE_MAP = {
    "depends_on": "depended_by",
    "blocks": "blocked_by",
    "fixes": "fixed_by",
    "implements": "implemented_by",
    "duplicate_of": "has_duplicate",
    "related": "related",
    "supersedes": "superseded_by",
    "superseded_by": "supersedes",
    "contains": "part_of",
    "epic": "contains",
    "parent": "children",
}

TYPE_PREFIXES = {
    "bug": "BUG",
    "feature": "FEAT",
    "adr": "ADR",
    "task": "TASK",
    "epic": "EPIC",
    "doc": "DOC",
}

TYPE_TO_FOLDER = {
    "bug": "bugs",
    "feature": "features",
    "adr": "decisions",
    "task": "tasks",
    "epic": "epics",
    "doc": "docs",
}

FOLDER_TO_TYPES = {
    "bugs": ("bug",),
    "features": ("feature",),
    "decisions": ("adr",),
    "tasks": ("task",),
    "epics": ("epic",),
    "docs": ("doc",),
}
REQUIRED_FIELDS = {"SCHEMA", "ID", "TYPE", "STATUS"}

OPTIONAL_FIELDS = {
    "FORMAT", "PRIORITY", "SEVERITY", "EFFORT", "OWNER",
    "CONFIDENCE", "TAGS", "RELATIONS", "AFFECTS", "LINKS",
    "VERIFIED_BY",
    "CREATED_BY", "UPDATED_BY", "CREATED_AT", "UPDATED_AT",
    "COMPUTED", "NAME", "SUMMARY",
}
