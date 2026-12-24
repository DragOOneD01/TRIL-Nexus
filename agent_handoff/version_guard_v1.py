"""Read-only SHA-256 snapshot/verification of explicitly selected protected paths.
Only snapshot writes a NEW manifest; it will never overwrite one.
Usage:
 python version_guard_v1.py snapshot NEW_MANIFEST.json --root . --paths nexus028.py runs
 python version_guard_v1.py verify NEW_MANIFEST.json --root .
Select reviewable, complete paths; never include virtualenv-derived caches.
A snapshot of a whole runs directory may include newly created files: verify checks
old files only, permitting genuinely new paths. Refuses symlink paths.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_path(root, name):
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Expected a relative protected path: {name}")
    p = root
    for part in rel.parts:
        p = p / part
        if p.is_symlink():
            raise ValueError(f"Symlink is not a protected regular path: {p}")
    return p


def files_for(root, names):
    files = set()
    for name in names:
        p = safe_path(root, name)
        if p.is_file():
            files.add(p)
        elif p.is_dir():
            for child in p.rglob("*"):
                if child.is_symlink():
                    raise ValueError(f"Symlink found: {child}")
                if child.is_file():
                    files.add(child)
        else:
            raise FileNotFoundError(p)
    if not files:
        raise ValueError("No protected files selected")
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("snapshot", "verify"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--paths", nargs="+")
    a = parser.parse_args()
    root = a.root.resolve()
    try:
        if a.action == "snapshot":
            if not a.paths:
                parser.error("snapshot requires --paths")
            if a.manifest.exists():
                raise FileExistsError(a.manifest)
            files = files_for(root, a.paths)
            rows = {p.relative_to(root).as_posix(): digest(p) for p in files}
            payload = {"schema": 1, "paths": a.paths, "sha256": rows}
            with a.manifest.open("x", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, sort_keys=True)
                f.write("\n")
            print(f"Snapshot: {len(rows)} protected files")
            return 0
        data = json.loads(a.manifest.read_text(encoding="utf-8"))
        if data.get("schema") != 1 or not data.get("sha256"):
            raise ValueError("Invalid/empty snapshot")
        changed = []
        for name, old in data["sha256"].items():
            p = safe_path(root, name)
            if not p.is_file():
                changed.append(("MISSING", name))
            elif digest(p) != old:
                changed.append(("MODIFIED", name))
        for kind, name in changed:
            print(f"{kind}: {name}")
        print(f"Checked {len(data['sha256'])}; changed/missing {len(changed)}")
        return 1 if changed else 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"GUARD ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
