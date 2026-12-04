"""Verify the package and install a project-local copy without network access."""
import argparse
from hashlib import sha256
from pathlib import Path, PurePosixPath
import shutil

ROOT = Path(__file__).resolve().parent
SKILL = "design-engineering-v2"
MANIFEST = "RELEASE.sha256"


def checked_files():
    files = []
    seen = set()
    for line in (ROOT / MANIFEST).read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = PurePosixPath(name)
        if (path.is_absolute() or ".." in path.parts or str(path) != name
                or name in seen or name == MANIFEST):
            raise ValueError(f"Invalid manifest path: {name}")
        seen.add(name)
        source = ROOT / name
        if (source.resolve(strict=True) != source or not source.is_file()
                or sha256(source.read_bytes()).hexdigest() != digest):
            raise ValueError(f"Integrity check failed for {name}")
        files.append(name)
    if not {"SKILL.md", "install.py", "README.md"} <= seen:
        raise ValueError("Required files absent from manifest")
    return files


def install(project, files):
    root = project.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Project must be an existing directory")
    target = root
    for part in (".agents", "skills"):
        target = target / part
        if target.is_symlink():
            raise ValueError("Installation parent is a symlink")
        target.mkdir(exist_ok=True)
    target = target / SKILL
    target.mkdir()  # Refuse to merge into or overwrite an existing installation.
    for name in [*files, MANIFEST]:
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--verify", action="store_true")
    modes.add_argument("--project", type=Path)
    args = parser.parse_args()
    try:
        files = checked_files()
        if args.verify:
            print(f"{len(files)} files verified")
        else:
            print(install(args.project, files))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
