"""Install the PLC_WorkSpace rule and skill sources. Preview by default, no network."""
from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import zipfile

from sync_kits_to_project import PLATFORM, KIT, mdc_to_claude_rule, CLAUDE_SKIP_SKILLS

SHARED = KIT / "shared"
OPS = KIT / "tia-ops"
FACTORY = KIT / "project-factory"
ORIGIN = "D:/PLC_WorkSpace"


def digest(data):
    return sha256(data).hexdigest() if data is not None else None


def skill_files(root):
    for folder in sorted((root / "skills").glob("*")):
        entry = folder / "SKILL.md"
        if not entry.is_file() or folder.name.startswith("."):
            continue
        yield entry
        for pattern in ("agents/openai.yaml", "reference.md", "references/*.md", "scripts/*.py"):
            yield from sorted(folder.glob(pattern))


def bundle_files():
    yield SHARED / "AGENTS.md"
    yield KIT / "README.md"
    yield PLATFORM / "cursor_kits_manifest.json"
    for name in ("sync_agents.py", "sync_kits_to_project.py", "verify_kits_sync.py"):
        yield PLATFORM / "tools" / name
    for root in (SHARED, OPS, FACTORY):
        yield from skill_files(root)
        yield from sorted(root.glob("rules/*/*.mdc" if root == SHARED else "rules/*.mdc"))
    yield from sorted(FACTORY.glob("specs/*.yaml"))


def pack(path):
    files = list(bundle_files())
    if any(not p.is_file() or p.resolve() != p.absolute() for p in files):
        raise ValueError("Expected regular source files under kit/ and tools/")
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, "PLC_WorkSpace/" + p.relative_to(PLATFORM).as_posix())
    print(f"Portable archive: {path} ({len(files)} files)")


def build(home):
    # Preserve an existing Codex skill location. New installations use .agents.
    legacy = home / ".codex/skills"
    modern = home / ".agents/skills"
    codex = legacy if (legacy / "plc-commissioning/SKILL.md").is_file() else modern
    clients = [codex, home / ".claude/skills"]
    if codex == legacy:
        clients.append(home / ".cursor/skills")
    files = {}

    def emit(dest, data):
        if dest.absolute() != dest.resolve():
            raise ValueError(f"Linked destination, inspect manually: {dest}")
        if dest in files:
            raise ValueError(f"Duplicate source for {dest}")
        files[dest] = data.encode("utf-8") if isinstance(data, str) else data

    def render(data):
        return data.replace(ORIGIN.encode(), PLATFORM.as_posix().encode())

    guide = render((SHARED / "AGENTS.md").read_bytes())
    emit(home / ".codex/AGENTS.md", guide)
    emit(home / ".claude/rules/plc-workspace.md", guide)
    # Use a project rule for Cursor. Installed project kits also reference this guide.
    emit(PLATFORM / ".cursor/rules/plc-shared.mdc",
         b"---\ndescription: Shared PLC workspace instructions\nalwaysApply: true\n---\n\n" + guide)

    for source in sorted(SHARED.glob("rules/*/*.mdc")):
        rel = source.relative_to(SHARED / "rules")
        data = render(source.read_bytes())
        emit(home / ".codex/rules/cursor" / rel, data)
        if rel.parent.name == "superplc-mcp":
            rule = mdc_to_claude_rule(data.decode("utf-8-sig").replace("\r\n", "\n"))
            emit(home / ".claude/rules" / (source.stem + ".md"), rule)

    for root in (SHARED, OPS, FACTORY):
        for src in skill_files(root):
            rel = src.relative_to(root / "skills")
            for directory in clients:
                emit(directory / rel, render(src.read_bytes()))

    # Update only existing shared TIA Ops mirrors. Project context and Factory
    # configuration stay with each project and are handled by the original kit tool.
    roots = [PLATFORM]
    for lane in ("factory", "ops"):
        roots += sorted((PLATFORM / "projects" / lane).glob("*"))
    roots.append(PLATFORM / "projects/_skeleton")
    for project in roots:
        if project != PLATFORM:
            marker = project / ".cursor/kit_sync.json"
            if not marker.is_file() or "backup" in project.name.lower():
                continue
            conf = json.loads(marker.read_text("utf-8-sig"))
            if conf["project"] != project.name or "tia-ops" not in conf["kits"]:
                continue
        for source in sorted(OPS.glob("rules/*.mdc")) + sorted(OPS.glob("skills/*/SKILL.md")):
            rel = source.relative_to(OPS)
            if project != PLATFORM:
                emit(project / ".cursor" / rel, source.read_bytes())
            if project.name == "_skeleton":
                continue
            if source.suffix == ".mdc":
                text = mdc_to_claude_rule(source.read_text("utf8"),
                    "projects/*/*/" if project == PLATFORM else "")
                emit(project / ".claude" / rel.with_suffix(".md"), text)
            elif source.parent.name not in CLAUDE_SKIP_SKILLS:
                emit(project / ".claude" / rel, source.read_text("utf8"))
    return files


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def install(home, apply, review):
    base = home / ".plc-workspace"
    state_file = base / "agent-files.json"
    if state_file.resolve() != state_file.absolute():
        raise ValueError("Unexpected linked state directory")
    state = json.loads(state_file.read_text("utf8")) if state_file.is_file() else {}
    files = build(home)
    changes = {}
    conflicts = {}
    for dest, wanted in files.items():
        old = dest.read_bytes() if dest.exists() else None
        if old == wanted:
            continue
        changes[dest] = old
        if old is not None and digest(old) != state.get(str(dest)):
            conflicts[str(dest)] = [digest(old), digest(wanted)]
    print(f"{len(files)} managed files, {len(changes)} changes, {len(conflicts)} local differences")
    if conflicts:
        key = digest(json.dumps(conflicts, sort_keys=True).encode())[:16]
        for p in conflicts:
            print("REVIEW", p)
        if not apply or review != key:
            print(f"Inspect local differences before applying with --adopt {key}")
            return 2
    if not apply:
        return int(bool(changes))
    if not changes and all(state.get(str(p)) == digest(raw) for p, raw in files.items()):
        return 0
    backup = base / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for dest, old in changes.items():
        if old is not None:
            prefix = PLATFORM if dest.is_relative_to(PLATFORM) else home
            target = backup / ("workspace" if prefix == PLATFORM else "home") / dest.relative_to(prefix)
            replace(target, old)
    if backup.is_dir():
        print("Originals:", backup)
    done = []
    try:
        for dest, old in changes.items():
            if (dest.read_bytes() if dest.exists() else None) != old:
                raise ValueError(f"Changed during sync: {dest}")
            replace(dest, files[dest])
            done.append(dest)
        for dest, wanted in files.items():
            if dest.read_bytes() != wanted:
                raise ValueError(f"Verification failed: {dest}")
        state.update({str(p): digest(raw) for p, raw in files.items()})
        replace(state_file, json.dumps(state, ensure_ascii=False, indent=2).encode("utf8"))
    except BaseException:
        for dest in reversed(done):
            if dest.is_file() and dest.read_bytes() == files[dest]:
                if changes[dest] is None:
                    dest.unlink()
                else:
                    replace(dest, changes[dest])
        raise
    print(f"Verified {len(files)} files, updated {len(done)}.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="compare only (default)")
    group.add_argument("--apply", action="store_true", help="install or refresh and verify")
    group.add_argument("--pack", type=Path, help="write a new portable ZIP, excluding projects and user profiles")
    ap.add_argument("--home", type=Path, default=Path.home(), help="target user home, e.g. for an isolated test")
    ap.add_argument("--adopt", help="accept only the exact local differences listed by a previous check")
    args = ap.parse_args()
    if args.adopt and not args.apply:
        ap.error("--adopt requires --apply")
    if args.pack:
        pack(args.pack)
        return 0
    return install(args.home.resolve(), args.apply, args.adopt)


if __name__ == "__main__":
    raise SystemExit(main())
