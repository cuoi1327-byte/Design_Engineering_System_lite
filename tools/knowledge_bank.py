"""Validate and resolve the canonical bank without copying knowledge."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTER = "BANK_ROOT"
KINDS = ("brand-references", "colours", "typography", "layouts", "components",
         "ux-patterns", "visual-references", "anti-patterns", "feedback",
         "decisions", "test-evidence")
LEGACY = {
    "README.md": "0262a7893c70635b127e43823b3560a9a686f775d2f4bef83c5b22bb8899390b",
    "colours.json": "3eabe0307ca25d080a74c8a55a4be28df560e6669d4fc58506f2d168b6be23f8",
    "anti-patterns/README.md": "c57c76117f28b4735dd79216cd00c2962f698fe2133f60d36154b045bb24c48c",
}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                          parse_constant=reject_constant)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalize_hex(value):
    require(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", value),
            f"Expected opaque RGB HEX: {value!r}")
    if len(value) == 4:
        value = "#" + "".join(character * 2 for character in value[1:])
    return value.upper()


def normalize_palette(palette):
    require(isinstance(palette, dict) and {"name", "tags", "swatches", "approved_projects"} <= palette.keys()
            and palette.keys() <= {"name", "tags", "swatches", "approved_projects", "source_image"},
            "Invalid palette fields")
    result = dict(palette)
    for key in ("name", "source_image"):
        if key in result:
            require(isinstance(result[key], str) and result[key].strip(), f"Invalid {key}")
    for key in ("tags", "approved_projects"):
        values = result[key]
        require(isinstance(values, list) and all(isinstance(item, str) and item.strip() for item in values),
                f"Invalid {key}")
        require(len(set(values)) == len(values), f"Duplicate {key}")
    require(isinstance(result["swatches"], list) and result["swatches"], "Missing palette swatches")
    swatches = []
    for item in result["swatches"]:
        require(isinstance(item, dict) and set(item) == {"hex", "precision"}
                and item["precision"] in ("exact", "approximate"), "Invalid swatch")
        swatches.append({"hex": normalize_hex(item["hex"]), "precision": item["precision"]})
    result["swatches"] = swatches
    palette_signature(result)
    return result


def palette_signature(palette):
    colours = [item["hex"] for item in palette["swatches"]]
    require(len(set(colours)) == len(colours), "Duplicate palette swatch")
    return tuple(sorted(colours))


def validate(bank, *, colour_candidate=None, visual_candidate=None):
    schema = read_json(bank / "entry.schema.json")
    fields = schema["properties"]
    expected = set(schema["required"])
    ids = {}
    counts = {}
    palettes = {}
    candidates = {"colours": colour_candidate, "visual-references": visual_candidate}
    for kind in KINDS:
        path = bank / f"{kind}.json"
        data = candidates.get(kind)
        if data is None:
            data = read_json(path)
        require(isinstance(data, dict) and set(data) == {"schema_version", "entries"}
                and type(data["schema_version"]) is int and data["schema_version"] == 1
                and isinstance(data["entries"], list), f"{path}: invalid collection")
        counts[kind] = len(data["entries"])
        for number, entry in enumerate(data["entries"], 1):
            where = f"{path} entry {number}"
            optional = {"palette"} if kind == "colours" else set()
            require(isinstance(entry, dict) and expected <= entry.keys()
                    and entry.keys() <= expected | optional, f"{where}: invalid fields")
            if "palette" in entry:
                palette = normalize_palette(entry["palette"])
                require(palette == entry["palette"], f"{where}: palette HEX must be normalised")
                signature = palette_signature(palette)
                require(signature not in palettes, f"{where}: duplicate palette colours")
                palettes[signature] = where
                require(bool(palette["approved_projects"]) ==
                        (entry["application_status"] == "approved_for_project"),
                        f"{where}: project approval status and approved_projects disagree")
            for key in expected:
                rule = fields[key]
                value = entry[key]
                if rule["type"] == "string":
                    valid = isinstance(value, str) and bool(value.strip())
                elif rule["type"] == "integer":
                    valid = type(value) is int and value >= rule["minimum"]
                else:
                    valid = isinstance(value, list) and all(
                        isinstance(item, str) and item.strip() for item in value
                    )
                if valid and "enum" in rule:
                    valid = value in rule["enum"]
                if valid and "pattern" in rule:
                    valid = bool(re.fullmatch(rule["pattern"], value))
                require(valid, f"{where}: invalid {key}")
            identifier = entry["id"]
            require(identifier not in ids, f"Duplicate ID {identifier}: {ids.get(identifier)} and {where}")
            ids[identifier] = where
            if entry["knowledge_type"] == "external_reference":
                require(entry["preference_status"] != "confirmed",
                        f"{where}: external reference cannot be a confirmed preference")
    return counts


def check_legacy(folder):
    if not folder.exists() and not folder.is_symlink():
        return []
    require(folder.is_dir() and not folder.is_symlink(), f"Conflicting bank path: {folder}")
    files = {}
    for path in folder.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unexpected legacy bank entry: {path}")
        name = path.relative_to(folder).as_posix()
        if path.is_file():
            files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            require(name in {"references", "anti-patterns"}, f"Unexpected legacy directory: {path}")
    changed = sorted(name for name in files.keys() | LEGACY.keys() if files.get(name) != LEGACY.get(name))
    require(not changed, "Conflicting legacy edits (preserved): " + ", ".join(changed))
    return sorted(files)


def resolve(kit, skill_dir=None, *, link=False, dry_run=False):
    kit = kit.resolve(strict=True)
    bank = kit / "bank"
    counts = validate(bank)
    summary = {"canonical_bank": str(bank), "entries": counts, "action": "validate",
               "legacy_files_preserved": [], "dry_run": dry_run}
    if skill_dir is None:
        return summary
    skill_dir = skill_dir.resolve(strict=True)
    pointer = skill_dir / POINTER
    summary["legacy_files_preserved"] = check_legacy(skill_dir / "bank")
    if pointer.exists() or pointer.is_symlink():
        require(pointer.is_file() and not pointer.is_symlink(), f"Invalid pointer: {pointer}")
        location = Path(pointer.read_text(encoding="utf-8").rstrip("\n"))
        require(location.is_absolute() and location == kit, f"Conflicting pointer: {pointer}")
        summary["action"] = "already-linked"
    elif link:
        summary["action"] = "would-create-pointer" if dry_run else "created-pointer"
        if not dry_run:
            with pointer.open("x", encoding="utf-8") as output:
                output.write(str(kit) + "\n")
    else:
        require(skill_dir == kit / ".agents/skills/design-orchestrator",
                "Missing BANK_ROOT; link this installation from the canonical kit")
        summary["action"] = "workspace-legacy-route"
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "resolve", "link"])
    parser.add_argument("--skill-dir", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.command != "check" and args.skill_dir is None:
        parser.error("--skill-dir is required")
    try:
        summary = resolve(ROOT, args.skill_dir, link=args.command == "link", dry_run=args.dry_run)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
