"""Validate the Java question data files.

Checks data/java-coding.json and data/java-output.json (paths resolved
relative to this repo, overridable for testing):

  - file is valid UTF-8 JSON holding a non-empty list of objects, with no
    duplicate keys in any object (json.loads would silently keep the last
    value, so a duplicated "title" would hide the first one)
  - every entry has its required fields, each a non-empty string
    (sampleIn must be present and a string, but may be empty: a program
    that reads no input legitimately has no sample input)
  - no unexpected fields (catches typos like "titel" that the UI would
    silently render as undefined)
  - titles are unique within each file, ignoring case and extra spacing
    ("Factorial" vs " factorial " would render as two identical cards)
  - title and topic carry no leading/trailing whitespace (they are used
    verbatim as card headings and filter values)
  - diff, when present, is one of Easy / Medium / Hard
  - topic is present and non-empty (the UI groups and filters by it)

All problems are reported (not just the first). Exit 0 when both files
are valid, 1 otherwise.

Usage:
    python3 scripts/validate_data.py
    python3 scripts/validate_data.py --coding /tmp/broken.json
"""
import argparse
import json
import pathlib
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent

ALLOWED_DIFF = {"Easy", "Medium", "Hard"}

# field -> must be non-empty (False = present string, empty allowed)
SCHEMAS = {
    "coding": {
        "topic": True,
        "title": True,
        "stmt": True,
        "code": True,
        "logic": True,
        "sampleIn": False,
        "sampleOut": True,
    },
    "output": {
        "topic": True,
        "title": True,
        "code": True,
        "output": True,
        "logic": True,
    },
}
OPTIONAL_FIELDS = {"diff"}


def validate(path, kind):
    """Return (entry_count, [error, ...]) for one data file."""
    errors = []
    try:
        raw = path.read_bytes().decode("utf-8")
    except OSError as exc:
        return 0, [f"{path}: cannot read file ({exc})"]
    except UnicodeDecodeError as exc:
        return 0, [f"{path}: not valid UTF-8 ({exc})"]
    duplicate_keys = []

    def reject_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                duplicate_keys.append(key)
            obj[key] = value
        return obj

    try:
        data = json.loads(raw, object_pairs_hook=reject_duplicates)
    except json.JSONDecodeError as exc:
        return 0, [f"{path}: invalid JSON ({exc})"]
    for key in duplicate_keys:
        errors.append(f"{path}: duplicate key {key!r} in a JSON object")
    if not isinstance(data, list):
        return 0, [f"{path}: top level must be a JSON list, got {type(data).__name__}"]
    if not data:
        return 0, [f"{path}: list is empty"]

    schema = SCHEMAS[kind]
    seen_titles = {}
    for i, entry in enumerate(data):
        where = f"{path.name}[{i}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: entry must be an object, got {type(entry).__name__}")
            continue
        title = entry.get("title")
        if isinstance(title, str) and title.strip():
            where += f" ({title!r})"
            key = " ".join(title.split()).casefold()
            if key in seen_titles:
                errors.append(
                    f"{where}: duplicate title, first seen at index {seen_titles[key]}")
            else:
                seen_titles[key] = i
        for field in ("title", "topic"):
            value = entry.get(field)
            if isinstance(value, str) and value != value.strip():
                errors.append(
                    f"{where}: field {field!r} has leading/trailing whitespace")

        for field, non_empty in schema.items():
            if field not in entry:
                errors.append(f"{where}: missing required field {field!r}")
            elif not isinstance(entry[field], str):
                errors.append(
                    f"{where}: field {field!r} must be a string, "
                    f"got {type(entry[field]).__name__}")
            elif non_empty and not entry[field].strip():
                errors.append(f"{where}: field {field!r} is empty")

        # isinstance first: a list/dict diff is unhashable, so set
        # membership would crash the validator instead of reporting it.
        if "diff" in entry and (not isinstance(entry["diff"], str)
                                or entry["diff"] not in ALLOWED_DIFF):
            errors.append(
                f"{where}: diff {entry['diff']!r} not in {sorted(ALLOWED_DIFF)}")

        for field in entry:
            if field not in schema and field not in OPTIONAL_FIELDS:
                errors.append(f"{where}: unexpected field {field!r}")

    return len(data), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coding", type=pathlib.Path,
                        default=BASE / "data" / "java-coding.json",
                        help="path to java-coding.json")
    parser.add_argument("--output", type=pathlib.Path,
                        default=BASE / "data" / "java-output.json",
                        help="path to java-output.json")
    args = parser.parse_args()

    all_errors = []
    for kind, path in (("coding", args.coding), ("output", args.output)):
        count, errors = validate(path, kind)
        if errors:
            all_errors.extend(errors)
        else:
            print(f"{path.name}: OK ({count} entries)")

    if all_errors:
        for error in all_errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"validation failed: {len(all_errors)} problem(s)", file=sys.stderr)
        return 1
    print("all data files valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
