"""Check the published Game.log files against an optional base commit."""
import json
from pathlib import Path
import subprocess
import sys


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key}")
        result[key] = value
    return result


def check(path, base):
    raw = path.read_bytes()
    data = json.loads(raw, object_pairs_hook=unique)
    revision = data["revision"]
    if type(revision) is not int or revision < 1 or data["format_version"] != 1:
        raise ValueError(f"{path}: invalid revision or format")
    if path.name == "instructions.json":
        rules = data["rules"]
        if not isinstance(rules, list) or not rules:
            raise ValueError("expected a non-empty rules list")
        ids = [rule["id"] for rule in rules]
        if len(set(ids)) != len(ids) or not all(ids):
            raise ValueError("empty or duplicate rule ID")
    else:
        for name in ("by_class", "by_guid", "vehicles"):
            table = data.get(name, {}) if name == "vehicles" else data[name]
            if not isinstance(table, dict) or len(table) > 100_000:
                raise ValueError(f"invalid table {name}")
            if not all(key and isinstance(v, str) and v.strip() for key, v in table.items()):
                raise ValueError(f"invalid entry in {name}")
    if base and base.strip("0"):
        old = json.loads(subprocess.check_output(["git", "show", f"{base}:{path}"]))
        if data != old and revision <= old["revision"]:
            raise ValueError(f"{path}: increase revision above {old['revision']}")


if __name__ == "__main__":
    for filename in ("instructions.json", "item_names.json"):
        check(Path("gamelog", filename), sys.argv[1] if len(sys.argv) > 1 else None)
