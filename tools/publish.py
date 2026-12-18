"""Commit only reviewed public paths from a dedicated clone. No device or IDE calls."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
LIST = "public-files.json"
NAME = "PLC Agent Kit"
EMAIL = "noreply" + "@" + "users.noreply.github.com"
TITLE = "Sync public PLC rules, skills and workspace guides"
ENV = dict(os.environ, GIT_AUTHOR_NAME=NAME, GIT_COMMITTER_NAME=NAME,
           GIT_AUTHOR_EMAIL=EMAIL, GIT_COMMITTER_EMAIL=EMAIL, GIT_TERMINAL_PROMPT="0")
for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
    ENV.pop(var, None)
ENV["GIT_AUTHOR_DATE"] = ENV["GIT_COMMITTER_DATE"] = datetime.now(timezone.utc).isoformat(timespec="seconds")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, env=ENV).decode("utf-8").strip()


def allowed():
    doc = ROOT / LIST
    if not doc.is_file() or doc.resolve() != doc:
        raise ValueError("Missing or linked public file list")
    paths = json.loads(doc.read_text("utf8"))
    if len(paths) != len(set(paths)) or LIST not in paths:
        raise ValueError("Invalid public file list")
    for item in paths:
        if (not re.fullmatch(r"[A-Za-z0-9_.\-/]+", item) or ".." in item or
                not re.fullmatch(r"(?:(?:kit|tools|docs)/[A-Za-z0-9_./-]+\.(?:mdc?|yaml|py)|README\.md|AGENTS\.md|CLAUDE\.md|cursor_kits_manifest\.json|\.gitignore|\.gitattributes|Sync-GitHub\.cmd|public-files\.json)", item)):
            raise ValueError("Non-public path in file list")
    return sorted(paths)


# Reject common indicators, never print a matching value. Synthetic IO fixtures
# use only reserved documentation addresses and locally administered MACs.
BLOCK = [
    ("local identity", r"(?i)(?:[a-z]:[/\\](?:users|documents and settings)[/\\]|[/\\](?:home|users)[/\\](?!<|~)|\b[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[a-z]{2,})"),
    ("private network", r"(?<![\d.])(?!(?:0\.0\.0\.0|192\.0\.2\.\d{1,3})\b)(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("network identifier", r"(?i)(?<![a-f0-9])(?!(?:02:00:00:00:00:0[12])\b)(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}\b"),
    ("project identifier", r"(?i)(?:\b[A-Z]{2,6}\d{2}[A-Z]\d{2}|(?<![a-z])(?:cs|op)\d{2,4}\b|[/\\]projects[/\\](?:factory|ops)[/\\](?![<*{]|ExampleProject|MyProject|_skeleton)[\w.-]+)"),
    ("private data", r"(?i)(?:\b1[3-9]\d{9}\b|[\u4e00-\u9fff]{2,}(?:有限公司|股份公司)|(?<!\w)[a-f0-9]{40,}(?!\w))"),
    ("credential", r"(?i)(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pours]_[a-zA-Z0-9]{20,}|github_pat_[a-z0-9_]{25,}|sk-[a-z0-9_-]{25,}|https?://[^\s/]+@|(?:password|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*['\x22]?[a-z0-9+/_.=-]{6,})"),
]


def check(rel, content):
    if len(content) > 256000 or b"\0" in content:
        raise ValueError("Non-text or oversized file: " + rel)
    text = content.decode("utf-8-sig")
    for row, line in enumerate(text.splitlines(), 1):
        for reason, pattern in BLOCK:
            if re.search(pattern, line):
                raise ValueError(f"Review {rel}:{row} ({reason})")


def snapshot():
    entries = {}
    for rel in allowed():
        path = ROOT / rel
        if not path.is_file() or path.resolve() != path:
            raise ValueError("Missing or linked file: " + rel)
        data = path.read_bytes()
        check(rel, data)
        raw = data.replace(b"\r\n", b"\n")
        entries[rel] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return entries


def verify_tree(tree, expected):
    rows = git("ls-tree", "-r", tree).splitlines()
    actual = {}
    for row in rows:
        meta, rel = row.split("\t", 1)
        mode, kind, oid = meta.split()
        if mode != "100644" or kind != "blob":
            raise ValueError("Only regular files permitted")
        actual[rel] = oid
    if actual != expected:
        raise ValueError("Git snapshot differs from checked public content")


def publish_commit(head, upstream, expected):
    verify_tree(head, expected)
    if git("show", "-s", "--format=%P", head) != upstream:
        raise ValueError("Unexpected commit ancestry")
    meta = git("show", "-s", "--format=%an%n%ae%n%cn%n%ce%n%B", head)
    if meta != "\n".join([NAME, EMAIL, NAME, EMAIL, TITLE]):
        raise ValueError("Unexpected author or message")
    git("-c", "push.followTags=false", "push", "origin", head + ":refs/heads/main")
    remote = git("ls-remote", "--refs", "origin", "refs/heads/main").split()
    if not remote or remote[0] != head:
        raise ValueError("Recheck remote main before retrying")
    print("Published and verified", head[:12])


def main():
    if sys.argv[1:] not in ([], ["--check"], ["--push"]):
        raise ValueError("Use --check or --push")
    expected = snapshot()
    print(f"Checked {len(expected)} allowlisted public files.")
    if sys.argv[1:] != ["--push"]:
        return
    if not (ROOT / ".git").is_dir() or Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT:
        raise ValueError("Run from the dedicated clone only")
    if git("branch", "--show-current") != "main":
        raise ValueError("Expected branch main")
    repo = git("config", "--local", "--get", "plcKit.publishRepo")
    url = f"https://github.com/{repo}.git"
    if (not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", repo)
            or git("remote", "get-url", "--all", "origin") != url
            or git("remote", "get-url", "--push", "--all", "origin") != url):
        raise ValueError("Unapproved GitHub remote")
    if git("diff", "--cached", "--name-only"):
        raise ValueError("Index has pre-existing changes, review them first")
    remote = git("ls-remote", "--refs", "origin", "refs/heads/main")
    upstream = remote.split()[0] if remote else ""
    branch = git("for-each-ref", "--format=%(objectname)", "refs/heads/main")
    if branch:
        if git("show", "HEAD:" + LIST) != (ROOT / LIST).read_text("utf8").strip():
            raise ValueError("Changes to the public file list require manual review.")
    marker = ROOT / ".git" / "plc-kit-pending"
    if branch != upstream:
        # Retry only a previously checked commit from this tool after network failure.
        if not branch or not marker.is_file() or marker.read_text("ascii") != branch:
            raise ValueError("Local and remote main differ. Review before continuing.")
        publish_commit(branch, upstream, expected)
        marker.unlink()
        return
    marker.unlink(missing_ok=True)
    git("add", "--", *expected)
    tree = git("write-tree")
    verify_tree(tree, expected)
    if branch and git("rev-parse", "HEAD^{tree}") == tree:
        print("Already synchronized.")
        return
    git("-c", "commit.gpgsign=false", "commit", "--quiet", "-m", TITLE)
    head = git("rev-parse", "HEAD")
    marker.write_text(head, encoding="ascii")
    publish_commit(head, upstream, expected)
    marker.unlink()


if __name__ == "__main__":
    main()
