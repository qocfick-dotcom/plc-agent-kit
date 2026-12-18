#!/usr/bin/env python3
"""Verify project .cursor/ matches platform kit/ (hash compare).

Usage:
  py tools/verify_kits_sync.py projects/ops/ExampleProject
  py tools/verify_kits_sync.py projects/factory/ExampleProject --expect-factory
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

PLATFORM = Path(__file__).resolve().parent.parent
KIT = PLATFORM / "kit"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def kit_files(include_factory: bool) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for f in sorted((KIT / "tia-ops" / "rules").glob("*.mdc")):
        out[f"rules/{f.name}"] = f
    for d in sorted((KIT / "tia-ops" / "skills").glob("*")):
        skill = d / "SKILL.md"
        if skill.is_file():
            out[f"skills/{d.name}/SKILL.md"] = skill
    if include_factory:
        for f in sorted((KIT / "project-factory" / "rules").glob("*.mdc")):
            out[f"rules/{f.name}"] = f
        for d in sorted((KIT / "project-factory" / "skills").glob("*")):
            skill = d / "SKILL.md"
            if skill.is_file():
                out[f"skills/{d.name}/SKILL.md"] = skill
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify kit sync to project .cursor")
    ap.add_argument("project_dir", type=Path)
    ap.add_argument("--expect-factory", action="store_true")
    ap.add_argument("--no-claude", action="store_true", help="skip .claude/ checks")
    args = ap.parse_args()

    project = args.project_dir.resolve()
    cursor = project / ".cursor"
    manifest_path = cursor / "kit_sync.json"

    if not manifest_path.is_file():
        print(f"ERROR: no kit_sync.json — run sync_kits_to_project.py first")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    synced_factory = "project-factory" in manifest.get("kits", [])
    if args.expect_factory and not synced_factory:
        print("ERROR: --expect-factory but kit_sync.json has no project-factory")
        return 1

    expected = kit_files(include_factory=synced_factory)
    mismatches: list[str] = []
    missing: list[str] = []

    for rel, src in expected.items():
        dst = cursor / rel.replace("/", "\\")
        if not dst.is_file():
            missing.append(rel)
            continue
        if sha256(src) != sha256(dst):
            mismatches.append(rel)

    extras: list[str] = []
    for dst in cursor.rglob("*"):
        if not dst.is_file():
            continue
        rel = dst.relative_to(cursor).as_posix()
        if rel in ("kit_sync.json",):
            continue
        if rel.startswith("rules/plc-project-context.mdc"):
            continue
        if rel.startswith("rules/00-kit-sync.mdc"):
            continue
        if rel not in expected:
            extras.append(rel)

    ok = not mismatches and not missing
    print(f"verify_kits_sync: {project.name} factory={synced_factory} -> {'OK' if ok else 'FAIL'}")
    if missing:
        print(f"  missing ({len(missing)}):")
        for m in missing:
            print(f"    - {m}")
    if mismatches:
        print(f"  stale ({len(mismatches)}):")
        for m in mismatches:
            print(f"    - {m}")
    if extras:
        print(f"  extra in .cursor ({len(extras)}):")
        for e in extras[:10]:
            print(f"    - {e}")
        if len(extras) > 10:
            print(f"    ... +{len(extras) - 10} more")

    if not args.no_claude and project.name != "_skeleton":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from sync_kits_to_project import claude_expected

        ctx = cursor / "rules" / "plc-project-context.mdc"
        c_expected = claude_expected(synced_factory, extra_rules=[ctx] if ctx.is_file() else [])
        c_missing, c_stale = [], []
        for rel, text in c_expected.items():
            dst = project / ".claude" / rel
            if not dst.is_file():
                c_missing.append(rel)
            elif dst.read_text(encoding="utf-8") != text:
                c_stale.append(rel)
        if not (project / "CLAUDE.md").is_file():
            c_missing.append("../CLAUDE.md")
        c_ok = not c_missing and not c_stale
        print(f"  claude: {'OK' if c_ok else 'FAIL'} ({len(c_expected)} expected)")
        for m in c_missing:
            print(f"    - missing .claude/{m}")
        for m in c_stale:
            print(f"    - stale .claude/{m}")
        ok = ok and c_ok

    if not ok:
        print(f"\nRe-sync: py {PLATFORM}/tools/sync_kits_to_project.py {project}" +
              (" --factory" if synced_factory else ""))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
