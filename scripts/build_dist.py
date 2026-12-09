"""Build dist/<skill>.skill archives from the skill folders listed in the marketplace manifest.

Usage: python scripts/build_dist.py [--check]
--check builds nothing and exits with status 1 if an archive is missing or its
contents differ from the sources (line endings are ignored).
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
SKIPPED_PARTS = {"__pycache__", ".git"}


def skill_dirs() -> list[Path]:
    manifest = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    return [ROOT / path for plugin in manifest["plugins"] for path in plugin["skills"]]


def normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n") if b"\0" not in data else data


def source_entries(skill: Path) -> dict[str, bytes]:
    files = (p for p in sorted(skill.rglob("*")) if p.is_file() and not SKIPPED_PARTS & set(p.parts))
    return {f"{skill.name}/{p.relative_to(skill).as_posix()}": normalized(p.read_bytes()) for p in files}


def archive_entries(archive: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(archive) as zf:
        return {name: normalized(zf.read(name)) for name in zf.namelist() if not name.endswith("/")}


def build(skill: Path) -> None:
    DIST.mkdir(exist_ok=True)
    with zipfile.ZipFile(DIST / f"{skill.name}.skill", "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in source_entries(skill).items():
            zf.writestr(zipfile.ZipInfo(name, FIXED_TIME), data, zipfile.ZIP_DEFLATED)


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for skill in skill_dirs():
        archive = DIST / f"{skill.name}.skill"
        if check:
            if not archive.exists() or archive_entries(archive) != source_entries(skill):
                stale.append(archive.name)
        else:
            build(skill)
            print("built", archive.relative_to(ROOT).as_posix())
    if stale:
        print("stale archives:", ", ".join(stale), "- run python scripts/build_dist.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
