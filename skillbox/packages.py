"""Reviewed executable skill contracts; downloaded scripts are never executed."""
import hashlib
import json
from pathlib import Path

SCHEMAS = {
    "csv-summary": {
        "description": "Summarize a named CSV column using sum, mean or count.",
        "properties": {"file": {"type": "string"}, "column": {"type": "string"},
                       "operation": {"type": "string", "enum": ["sum", "mean", "count"]}},
    },
    "document-search": {
        "description": "Find lines containing a literal keyword in UTF-8 text or Markdown.",
        "properties": {"file": {"type": "string"}, "keyword": {"type": "string"}},
    },
    "text-stats": {
        "description": "Count words, lines or characters in a local UTF-8 document.",
        "properties": {"file": {"type": "string"},
                       "metric": {"type": "string", "enum": ["words", "lines", "characters"]}},
    },
    "action-items": {
        "description": "Extract unchecked task items from a local Markdown checklist.",
        "properties": {"file": {"type": "string"}},
    },
}

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def contract(name):
    schema = SCHEMAS[name]
    return {"format": "spark-skillbox/v1", "name": name, "handler": name,
            "version": "0.2.0", "description": schema["description"],
            "parameters": {"type": "object", "properties": schema["properties"],
                           "required": list(schema["properties"]), "additionalProperties": False}}

def load_contract(folder):
    """Require exact reviewed contract. Reject arbitrary executable/package instructions."""
    folder = Path(folder)
    path = folder / "skillbox.json"
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 24000:
        raise ValueError(f"Missing or invalid contract: {folder.name}")
    data = json.loads(path.read_text(encoding="utf8"))
    if folder.name not in SCHEMAS or data != contract(folder.name):
        raise ValueError(f"Unreviewed contract: {folder.name}")
    return data

def tools_for(available):
    return [{"type": "function", "function": {
        "name": name, "description": info["description"], "parameters": info["parameters"]
    }} for name, info in sorted(available.items())]

def validate_args(name, args):
    if not isinstance(args, dict):
        raise ValueError("Arguments must be an object")
    props = SCHEMAS[name]["properties"]
    if set(args) != set(props):
        raise ValueError("Missing or unexpected skill arguments")
    for key, field in props.items():
        value = args[key]
        if not isinstance(value, str) or not value:
            raise ValueError(f"{key} must be a non-empty string")
        if "enum" in field and value not in field["enum"]:
            raise ValueError(f"Invalid {key}")
