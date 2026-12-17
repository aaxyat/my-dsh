#!/usr/bin/env python3
"""my-dsh control CLI: capture, apply, link, skills, check and doctor.

Standard library only, so it runs on a fresh Mac and on a bare CI runner.
The repository is the source of truth; ~/.dsh and ~/.agents are deploy targets.
The durable helper workspace lives under ~/Documents/Agents by default.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import plistlib
import re
import shlex
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

VERSION = "0.2.0"
ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "harness" / "manifest.json"
INVENTORY_PATH = ROOT / "machine" / "inventory.json"
SKILL_PACKS_PATH = ROOT / "harness" / "skills" / "packs.json"

REQUIRED_DOCS = [
    "README.md",
    "SETUP.md",
    "AGENTS.md",
    "HANDOFF.md",
    "CHANGELOG.md",
    "docs/architecture.md",
    "docs/layout.md",
    "docs/workflow.md",
    "docs/secrets.md",
    "docs/troubleshooting.md",
    "docs/host-readiness.md",
    "docs/decisions/README.md",
    "harness/profile/README.md",
    "harness/skills/README.md",
    "harness/plugins/README.md",
    "harness/mcp/servers.yaml",
    "harness/tools/README.md",
    "harness/instructions/AGENTS.md",
    "harness/instructions/RULES.md",
    "agents/README.md",
]

# Empty skeleton written by DSH when a profile is first initialized. It is a
# generated file, not a captured artifact: DSH may rewrite it at any time.
GENERATED_CORDIS_YML = (
    "# dsh profile root — an empty entry list. The tree is composed as patches:\n"
    "# each bundle in package.json's dsh.profile.bundles, then cordis.patch.yml, then any\n"
    "# --patch overlays. Edit cordis.patch.yml, not this file.\n"
    "[]\n"
)

SECRET_PATTERNS = [
    (
        "private key block",
        re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----[\s\S]{0,200}?[A-Za-z0-9+/=]{40,}"),
    ),
    ("openai-style key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    (
        "github token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    ),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("credentialed url", re.compile(r"https?://[^\s/:@]+:[^\s/@]+@")),
    (
        "assigned secret value",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*[\"']?"
            r"([A-Za-z0-9_\-./+=]{20,})"
        ),
    ),
]

BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".gz",
    ".tgz", ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".mov", ".asar",
}


# --------------------------------------------------------------------------
# generic helpers
# --------------------------------------------------------------------------

def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def expand(value) -> Path:
    return Path(os.path.expanduser(str(value)))


def display(path) -> str:
    p = Path(path)
    home = Path.home()
    try:
        return "~/" + str(p.relative_to(home))
    except ValueError:
        return str(p)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 256), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(tmp, path)


def run(cmd, cwd=None):
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, check=False
    )


class Findings:
    def __init__(self, title: str):
        self.title = title
        self.errors = []
        self.warnings = []
        if self.title:
            print(f"{self.title}")

    def error(self, message: str) -> None:
        self.errors.append(message)
        print(f"  ERROR     {message}")

    def warn(self, message: str) -> None:
        self.warnings.append(message)
        print(f"  WARN      {message}")

    def note(self, message: str) -> None:
        print(f"  {message}")

    def finish(self, ok_message: str = "all checks passed") -> int:
        print("")
        if self.errors:
            print(f"  {len(self.errors)} error(s), {len(self.warnings)} warning(s)")
            return 1
        if self.warnings:
            print(f"  OK with warnings: {len(self.warnings)} warning(s) — {ok_message}")
        else:
            print(f"  OK: {ok_message}")
        return 0


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        raise SystemExit("error: harness/manifest.json is missing")
    try:
        manifest = read_json(MANIFEST_PATH)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot parse harness/manifest.json: {exc}")
    if not isinstance(manifest, dict):
        raise SystemExit("error: harness/manifest.json must contain a JSON object")
    return manifest


def copy_artifacts(manifest: dict):
    return [a for a in manifest.get("artifacts", []) if a.get("mode") == "copy"]


def link_artifacts(manifest: dict):
    return [a for a in manifest.get("artifacts", []) if a.get("mode") in ("symlink", "symlink-tree")]


def pack_artifacts(manifest: dict):
    return [a for a in manifest.get("artifacts", []) if a.get("mode") == "packs"]


def primary_profile(manifest: dict) -> str:
    return manifest.get("primaryProfile") or "desktop"


def profile_dir(manifest: dict, name: str | None = None) -> Path:
    return expand(manifest["homes"]["dsh"]) / "profiles" / (name or primary_profile(manifest))


def manifest_profiles(manifest: dict) -> list[str]:
    names = []
    for artifact in copy_artifacts(manifest):
        profile = artifact.get("profile")
        if profile and profile not in names:
            names.append(profile)
    return names


def manifest_plugins(manifest: dict) -> list[dict]:
    plugins = manifest.get("plugins") or []
    return [plugin for plugin in plugins if isinstance(plugin, dict)]


# --------------------------------------------------------------------------
# skill packs
#
# Third-party skills are never vendored. harness/skills/packs.json records the
# upstream repository, the reviewed commit and the selected skill directories;
# `skills sync` clones each pack into the agent workspace and links only those
# directories into the agents home, where DeepSeek Harness discovers them.
# --------------------------------------------------------------------------

SKILL_PACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SKILL_PACK_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def load_skill_packs() -> dict:
    if not SKILL_PACKS_PATH.is_file():
        raise SystemExit(f"error: {SKILL_PACKS_PATH.relative_to(ROOT)} is missing")
    try:
        data = read_json(SKILL_PACKS_PATH)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot parse {SKILL_PACKS_PATH.relative_to(ROOT)}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"error: {SKILL_PACKS_PATH.relative_to(ROOT)} must contain a JSON object")
    return data


def skill_stage_dir(manifest: dict) -> Path:
    workspace = manifest.get("agentWorkspace") or {}
    base = expand(workspace.get("target") or "~/.cache/my-dsh")
    return base / "tools" / "skill-packs"


def skill_link_root(manifest: dict) -> Path:
    for artifact in pack_artifacts(manifest):
        return expand(artifact["target"])
    return expand(manifest["homes"]["agents"]) / "skills"


def validate_skill_packs(data: dict, findings: Findings) -> None:
    label = "harness/skills/packs.json"
    if data.get("version") != 1:
        findings.error(f"{label}: version must be 1")
    packs = data.get("packs")
    if not isinstance(packs, list) or not packs:
        findings.error(f"{label}: 'packs' must be a non-empty list")
        return
    seen_ids = set()
    owners = {}
    local = {
        child.name
        for child in (ROOT / "harness" / "skills").iterdir()
        if child.is_dir() and not child.name.startswith((".", "_"))
    } if (ROOT / "harness" / "skills").is_dir() else set()
    for index, pack in enumerate(packs):
        plabel = f"{label}: packs[{index}]"
        if not isinstance(pack, dict):
            findings.error(f"{plabel} must be an object")
            continue
        pack_id = pack.get("id")
        if not isinstance(pack_id, str) or not SKILL_PACK_ID_RE.match(pack_id):
            findings.error(f"{plabel}: 'id' must be lower-case kebab-case")
        elif pack_id in seen_ids:
            findings.error(f"{label}: duplicate pack id '{pack_id}'")
        else:
            seen_ids.add(pack_id)
            plabel = f"{label}: {pack_id}"
        for key in ("title", "repo", "license"):
            if not isinstance(pack.get(key), str) or not pack[key].strip():
                findings.error(f"{plabel}: '{key}' must be a non-empty string")
        commit = pack.get("commit")
        if not isinstance(commit, str) or not SKILL_PACK_COMMIT_RE.match(commit):
            findings.error(f"{plabel}: 'commit' must be a full 40-character commit SHA")
        include = pack.get("include")
        if not isinstance(include, list) or not include:
            findings.error(f"{plabel}: 'include' must be a non-empty list")
        else:
            for entry in include:
                if not isinstance(entry, str) or entry.startswith("/") or ".." in Path(entry).parts:
                    findings.error(f"{plabel}: include entry {entry!r} must be a repo-relative path")
                    continue
                name = Path(entry).name
                if name in owners:
                    findings.error(
                        f"{plabel}: skill name '{name}' is already provided by pack '{owners[name]}'"
                    )
                elif name in local:
                    findings.error(
                        f"{plabel}: skill name '{name}' collides with personal skill harness/skills/{name}"
                    )
                else:
                    owners[name] = pack_id
        exclude = pack.get("exclude", {})
        if not isinstance(exclude, dict):
            findings.error(f"{plabel}: 'exclude' must be an object mapping path to reason")
        else:
            for path, reason in exclude.items():
                if not isinstance(reason, str) or len(reason.strip()) < 3:
                    findings.error(f"{plabel}: exclude '{path}' needs a reason")
    skipped = data.get("skipped", [])
    if not isinstance(skipped, list):
        findings.error(f"{label}: 'skipped' must be a list")
    else:
        for index, entry in enumerate(skipped):
            if not isinstance(entry, dict) or not entry.get("id") or not entry.get("reason"):
                findings.error(f"{label}: skipped[{index}] needs 'id' and 'reason'")


def git_head(directory: Path) -> str:
    result = run(["git", "-C", str(directory), "rev-parse", "HEAD"])
    return result.stdout.strip() if result.returncode == 0 else ""


def git_failure(result) -> str:
    text = (result.stderr or result.stdout or "").strip()
    return text.splitlines()[-1] if text else f"exit {result.returncode}"


def ensure_pack_checkout(pack: dict, stage: Path, findings: Findings) -> bool:
    """Clone the pack and check out its pinned commit. True when the tree is at the pin."""
    dest = stage / pack["id"]
    commit = pack["commit"]
    if not (dest / ".git").exists():
        if dest.exists():
            findings.error(f"{pack['id']}: {display(dest)} exists but is not a git checkout")
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        cloned = run(
            ["git", "clone", "--quiet", "--no-checkout", "--filter=blob:none", pack["repo"], str(dest)]
        )
        if cloned.returncode != 0:
            findings.error(f"{pack['id']}: git clone failed: {git_failure(cloned)}")
            return False
    if git_head(dest) != commit:
        fetched = run(["git", "-C", str(dest), "fetch", "--quiet", "--depth", "1", "origin", commit])
        if fetched.returncode != 0:
            # Servers that refuse a bare-SHA fetch still accept a branch fetch.
            fetched = run(["git", "-C", str(dest), "fetch", "--quiet", "origin"])
        if fetched.returncode != 0:
            findings.error(f"{pack['id']}: git fetch failed: {git_failure(fetched)}")
            return False
        checked_out = run(["git", "-C", str(dest), "checkout", "--quiet", "--detach", commit])
        if checked_out.returncode != 0:
            findings.error(
                f"{pack['id']}: cannot check out {commit[:12]}: {git_failure(checked_out)}"
            )
            return False
        if git_head(dest) != commit:
            findings.error(
                f"{pack['id']}: checkout landed on {git_head(dest)[:12] or 'nothing'}, not {commit[:12]}"
            )
            return False
    # A `clone --no-checkout` leaves the index populated and the worktree empty,
    # so `checkout` alone can report success without writing a single file.
    # Reset is what actually materializes the tree.
    reset = run(["git", "-C", str(dest), "reset", "--hard", "--quiet"])
    if reset.returncode != 0:
        findings.error(f"{pack['id']}: git reset failed: {git_failure(reset)}")
        return False
    return True


def frontmatter_defect(path: Path):
    """Return a reason when a SKILL.md frontmatter cannot be parsed by a strict YAML reader.

    DSH parses frontmatter with a strict YAML parser and silently drops a skill it
    cannot read, so an unquoted `key: value: more` would remove the skill from the
    catalog without any visible failure. Catch that shape here instead.
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return f"unreadable: {exc}"
    if not lines or lines[0].strip() != "---":
        return "no YAML front matter"
    for line in lines[1:]:
        if line.strip() == "---":
            return None
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, _, value = line.partition(":")
        if key.strip() not in ("name", "description"):
            continue
        value = value.strip()
        if not value or value[0] in "\"'|>":
            continue
        if ": " in value:
            return (
                f"unquoted '{key.strip()}:' value contains ': ', which is invalid YAML; "
                "a strict parser drops the skill"
            )
    return "unterminated YAML front matter"


def collect_pack_links(packs, stage: Path, findings: Findings) -> dict:
    """Map skill name -> checked-out skill directory for every selected entry."""
    links = {}
    for pack in packs:
        base = stage / pack["id"]
        for entry in pack["include"]:
            directory = base / entry
            skill_md = directory / "SKILL.md"
            if not skill_md.is_file():
                findings.error(f"{pack['id']}: {entry}/SKILL.md is missing at the pinned commit")
                continue
            defect = frontmatter_defect(skill_md)
            if defect:
                findings.error(f"{pack['id']}: {entry}/SKILL.md {defect}")
                continue
            fields, _body = parse_front_matter(skill_md)
            if fields is None:
                findings.error(f"{pack['id']}: {entry}/SKILL.md has no YAML front matter")
                continue
            name = fields.get("name") or directory.name
            if name != directory.name:
                findings.error(
                    f"{pack['id']}: {entry}/SKILL.md declares name '{name}' but the directory is "
                    f"'{directory.name}'; the link would shadow or mismatch"
                )
                continue
            if not fields.get("description"):
                findings.warn(f"{pack['id']}: {entry}/SKILL.md has no description; the model cannot route to it")
            if name in links:
                findings.error(f"duplicate skill name '{name}' across packs")
                continue
            links[name] = directory
    return links


def describe_pack_links(manifest: dict) -> dict:
    """Report pack state without touching the network."""
    data = load_skill_packs()
    stage = skill_stage_dir(manifest)
    root = skill_link_root(manifest)
    selected, problems = {}, []
    for pack in data["packs"]:
        dest = stage / pack["id"]
        head = git_head(dest) if (dest / ".git").exists() else ""
        if not head:
            problems.append(f"{pack['id']} is not cloned ({display(dest)})")
            continue
        if head != pack["commit"]:
            problems.append(f"{pack['id']} is at {head[:12]}, pinned {pack['commit'][:12]}")
            continue
        for entry in pack["include"]:
            if not (dest / entry / "SKILL.md").is_file():
                problems.append(f"{pack['id']}: {entry}/SKILL.md is missing from the checkout")
                continue
            selected.setdefault(Path(entry).name, []).append(pack["id"])
    linked, stale = [], []
    if root.is_dir():
        stage_real = os.path.realpath(str(stage))
        for entry in sorted(root.iterdir()):
            if not entry.is_symlink():
                continue
            real = os.path.realpath(str(entry))
            if not (real + os.sep).startswith(stage_real + os.sep):
                continue
            if entry.name in selected:
                linked.append(entry.name)
            else:
                stale.append(entry.name)
    missing = sorted(name for name in selected if name not in linked)
    return {
        "packs": data["packs"],
        "selected": selected,
        "linked": linked,
        "stale": stale,
        "missing": missing,
        "problems": problems,
    }


def sync_skill_packs(manifest: dict, dry_run: bool = False, offline: bool = False, prune: bool = True) -> int:
    print(f"skills — {'dry run: ' if dry_run else ''}{'offline' if offline else 'pinned packs'}")
    findings = Findings("")
    data = load_skill_packs()
    validate_skill_packs(data, findings)
    if findings.errors:
        print("\n  refused: fix harness/skills/packs.json before syncing")
        return 1
    packs = data["packs"]
    stage = skill_stage_dir(manifest)
    root = skill_link_root(manifest)
    for pack in packs:
        dest = stage / pack["id"]
        if offline:
            if not (dest / ".git").exists():
                findings.error(f"{pack['id']}: not cloned yet ({display(dest)}); run without --offline")
            elif git_head(dest) != pack["commit"]:
                findings.error(f"{pack['id']}: checkout is not at the pinned commit; run without --offline")
            else:
                print(f"  ok        {pack['id']} @ {pack['commit'][:12]}")
            continue
        if dry_run:
            if (dest / ".git").exists() and git_head(dest) == pack["commit"]:
                print(f"  ok        {pack['id']} @ {pack['commit'][:12]}")
            elif (dest / ".git").exists():
                print(f"  would fetch {pack['id']} @ {pack['commit'][:12]}")
            else:
                print(f"  would clone {pack['id']} @ {pack['commit'][:12]} -> {display(dest)}")
            continue
        fresh = not (dest / ".git").exists()
        if ensure_pack_checkout(pack, stage, findings):
            print(f"  {'cloned   ' if fresh else 'ok       '} {pack['id']} @ {pack['commit'][:12]}")
    if findings.errors:
        print("\n  refused: no links were changed")
        return 1
    if dry_run and not (stage / packs[0]["id"] / packs[0]["include"][0] / "SKILL.md").is_file():
        print("\n  would link the selected skills once the packs are cloned")
        return 0
    links = collect_pack_links(packs, stage, findings)
    if findings.errors:
        print("\n  refused: no links were changed")
        return 1

    changes = 0
    conflicts = 0
    if prune and root.is_dir():
        stage_real = os.path.realpath(str(stage))
        for entry in sorted(root.iterdir()):
            if not entry.is_symlink():
                continue
            real = os.path.realpath(str(entry))
            if not (real + os.sep).startswith(stage_real + os.sep):
                continue
            desired = links.get(entry.name)
            if desired is not None and os.path.realpath(str(desired)) == real:
                continue
            changes += 1
            if dry_run:
                print(f"  would unlink {display(entry)}")
            else:
                entry.unlink()
                print(f"  unlinked  {display(entry)}")

    for name in sorted(links):
        link = root / name
        target = links[name]
        target_real = os.path.realpath(str(target))
        if link.is_symlink():
            real = os.path.realpath(str(link))
            if real == target_real:
                continue
            if not (real + os.sep).startswith(os.path.realpath(str(stage)) + os.sep):
                conflicts += 1
                findings.error(
                    f"{display(link)} is a symlink owned by another source; "
                    "packs only replace links they created"
                )
                continue
            changes += 1
            if dry_run:
                print(f"  would relink {display(link)}")
            else:
                link.unlink()
                os.symlink(str(target), str(link))
                print(f"  relinked  {display(link)} -> {display(target)}")
            continue
        if link.exists():
            conflicts += 1
            findings.error(
                f"{display(link)} exists and is not a symlink; move it aside, packs never overwrite real files"
            )
            continue
        changes += 1
        if dry_run:
            print(f"  would link {display(link)} -> {display(target)}")
        else:
            root.mkdir(parents=True, exist_ok=True)
            os.symlink(str(target), str(link))
            print(f"  linked    {display(link)} -> {display(target)}")

    print("")
    if conflicts:
        print(f"  {conflicts} conflict(s); nothing was overwritten")
        return 1
    verb = "would change" if dry_run else "changed"
    print(f"  {len(links)} skill(s) selected from {len(packs)} pack(s); {changes} link(s) {verb}")
    return 0


def cmd_skills(args) -> int:
    command = getattr(args, "skills_command", None)
    if command == "status":
        manifest = load_manifest()
        state = describe_pack_links(manifest)
        print(f"my-dsh skills — {display(skill_stage_dir(manifest))}")
        for pack in state["packs"]:
            count = sum(1 for name, owners in state["selected"].items() if pack["id"] in owners)
            print(f"  {pack['id']:<12} {pack['commit'][:12]}  {count:>3} skill(s)  {pack['license']}")
        print("")
        print(f"  linked   {len(state['linked'])}")
        print(f"  stale    {len(state['stale'])}{': ' + ', '.join(state['stale']) if state['stale'] else ''}")
        print(f"  missing  {len(state['missing'])}{': ' + ', '.join(state['missing']) if state['missing'] else ''}")
        for problem in state["problems"]:
            print(f"  PROBLEM  {problem}")
        if state["problems"] or state["stale"] or state["missing"]:
            print("\n  run ./bin/dsh skills sync")
            return 1
        return 0
    if command == "sync":
        manifest = load_manifest()
        return sync_skill_packs(
            manifest,
            dry_run=getattr(args, "dry_run", False),
            offline=getattr(args, "offline", False),
            prune=not getattr(args, "no_prune", False),
        )
    print("usage: ./bin/dsh skills {sync,status}")
    return 2


# --------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------

def tracked_files():
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True, check=True,
        )
        found = []
        for raw in result.stdout.split(b"\0"):
            if not raw:
                continue
            path = ROOT / raw.decode("utf-8", "replace")
            if path.is_file():
                found.append(path)
        return found
    except (OSError, subprocess.CalledProcessError):
        ignored = {".git", "node_modules", "__pycache__", ".venv"}
        return [
            p for p in ROOT.rglob("*")
            if p.is_file() and not (set(p.relative_to(ROOT).parts) & ignored)
        ]


def parse_front_matter(path: Path):
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None, ""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            fields = {}
            fm_lines = lines[1:index]
            pos = 0
            while pos < len(fm_lines):
                line = fm_lines[pos]
                pos += 1
                if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t")):
                    continue
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                key = key.strip()
                value = value.strip()
                if value[:1] in (">", "|"):
                    # Block scalar (folded/literal): gather following indented lines.
                    parts = []
                    while pos < len(fm_lines):
                        nxt = fm_lines[pos]
                        if nxt.strip() and not nxt.startswith((" ", "\t")):
                            break
                        if nxt.strip():
                            parts.append(nxt.strip())
                        pos += 1
                    fields[key] = " ".join(parts)
                else:
                    fields[key] = value.strip("\"'")
            return fields, "\n".join(lines[index + 1:])
    return None, text


def check_front_matter(path: Path, findings: Findings, require_name=True) -> None:
    fields, _body = parse_front_matter(path)
    rel = path.relative_to(ROOT)
    if fields is None:
        findings.error(f"{rel}: missing YAML front matter (--- ... ---)")
        return
    name = fields.get("name", "")
    description = fields.get("description", "")
    if require_name:
        if not name:
            findings.error(f"{rel}: front matter is missing `name`")
        elif not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            findings.error(f"{rel}: name '{name}' must be lower-case kebab-case")
        elif path.parent.name not in (name, "skills") and path.name != f"{name}.md":
            findings.warn(f"{rel}: name '{name}' does not match its directory '{path.parent.name}'")
    if not description:
        findings.error(f"{rel}: front matter is missing `description`")
    elif len(description) < 10:
        findings.warn(f"{rel}: description is very short; the model only sees this line")
    if path.stat().st_size > 32 * 1024:
        findings.warn(f"{rel}: larger than 32 KB; move detail into references/")


def validate_manifest(manifest: dict, findings: Findings) -> None:
    if manifest.get("version") != 1:
        findings.error("manifest: 'version' must be 1")
    primary = manifest.get("primaryProfile")
    if not isinstance(primary, str) or not primary:
        findings.error("manifest: 'primaryProfile' must be a non-empty string")
    elif not (ROOT / "harness" / "profile" / primary).is_dir():
        findings.error(f"manifest: harness/profile/{primary}/ does not exist")

    homes = manifest.get("homes")
    if not isinstance(homes, dict) or not homes.get("dsh") or not homes.get("agents"):
        findings.error("manifest: 'homes' must define 'dsh' and 'agents'")
    else:
        for key, value in homes.items():
            if not (str(value).startswith("~/") or str(value).startswith("/")):
                findings.error(f"manifest: homes.{key} must start with '~/' or '/'")

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        findings.error("manifest: 'artifacts' must be a non-empty list")
        return

    seen = set()
    for index, artifact in enumerate(artifacts):
        label = f"manifest.artifacts[{index}]"
        if not isinstance(artifact, dict):
            findings.error(f"{label}: must be an object")
            continue
        artifact_id = artifact.get("id")
        if not artifact_id:
            findings.error(f"{label}: missing 'id'")
        elif artifact_id in seen:
            findings.error(f"{label}: duplicate id '{artifact_id}'")
        else:
            seen.add(artifact_id)
        mode = artifact.get("mode")
        if mode not in ("symlink", "symlink-tree", "copy", "packs"):
            findings.error(f"{label}: mode must be symlink, symlink-tree, copy or packs")
        target = artifact.get("target")
        if not isinstance(target, str) or not (
            target.startswith("~/") or target.startswith("/")
        ):
            findings.error(f"{label}: target must start with '~/' or '/'")
        source = artifact.get("source")
        if not isinstance(source, str) or source.startswith("/") or ".." in Path(source).parts:
            findings.error(f"{label}: source must be a repo-relative path")
        elif not (ROOT / source).exists():
            findings.error(f"{label}: source '{source}' does not exist")
        elif mode == "copy" and not (ROOT / source).is_file():
            findings.error(f"{label}: copy source '{source}' must be a file")
        elif mode == "packs" and not (ROOT / source).is_file():
            findings.error(f"{label}: packs source '{source}' must be a file")
        profile = artifact.get("profile")
        if profile is not None:
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(profile)):
                findings.error(f"{label}: 'profile' must be lower-case kebab-case")
            elif not (ROOT / "harness" / "profile" / str(profile)).is_dir():
                findings.error(f"{label}: harness/profile/{profile}/ does not exist")

    plugins = manifest_plugins(manifest)
    if not isinstance(manifest.get("plugins", []), list):
        findings.error("manifest: 'plugins' must be a list")
        plugins = []
    seen_plugins = set()
    for index, plugin in enumerate(plugins):
        label = f"manifest.plugins[{index}]"
        package_name = plugin.get("package")
        if not package_name:
            findings.error(f"{label}: missing 'package'")
            continue
        if package_name in seen_plugins:
            findings.error(f"{label}: duplicate package '{package_name}'")
        seen_plugins.add(package_name)
        install = plugin.get("install")
        if install == "npm":
            profile = plugin.get("profile")
            version = plugin.get("version")
            if not profile or not (ROOT / "harness" / "profile" / str(profile)).is_dir():
                findings.error(f"{label}: 'profile' must name a captured profile directory")
                continue
            if not version or not isinstance(version, str):
                findings.error(f"{label}: npm plugin needs an exact 'version'")
                continue
            repo_pkg_path = ROOT / "harness" / "profile" / str(profile) / "package.json"
            try:
                repo_pkg = read_json(repo_pkg_path)
            except (OSError, ValueError) as exc:
                findings.error(f"{label}: cannot read {repo_pkg_path.relative_to(ROOT)}: {exc}")
                continue
            deps = repo_pkg.get("dependencies") or {}
            bundles = ((repo_pkg.get("dsh") or {}).get("profile") or {}).get("bundles") or []
            if deps.get(package_name) != version:
                findings.error(
                    f"{label}: harness/profile/{profile}/package.json must pin "
                    f"{package_name}@{version} (found {deps.get(package_name)!r})"
                )
            if package_name not in bundles:
                findings.error(
                    f"{label}: {package_name} is not selected in "
                    f"harness/profile/{profile}/package.json dsh.profile.bundles"
                )
        elif install == "link":
            source = plugin.get("source")
            if not source or not (ROOT / source).is_dir():
                findings.error(f"{label}: source directory '{source}' does not exist")
                continue
            pkg_path = ROOT / source / "package.json"
            if not pkg_path.is_file():
                findings.error(f"{source}/package.json is missing")
                continue
            try:
                pkg = read_json(pkg_path)
            except ValueError as exc:
                findings.error(f"{source}/package.json is invalid JSON: {exc}")
                continue
            if pkg.get("name") != package_name:
                findings.error(
                    f"{source}/package.json name '{pkg.get('name')}' != manifest package '{package_name}'"
                )
            bundle = (pkg.get("dsh") or {}).get("bundle") or {}
            patch = bundle.get("patch")
            if not patch:
                findings.error(f"{source}/package.json does not declare dsh.bundle.patch")
            elif not (ROOT / source / patch).is_file():
                findings.error(f"{source}: bundle patch '{patch}' does not exist")
            if patch and (ROOT / source / patch).is_file():
                patch_text = (ROOT / source / patch).read_text(encoding="utf-8", errors="replace")
                if "insert:" not in patch_text:
                    findings.warn(f"{source}/{patch}: no 'insert:' entry; is the row declared elsewhere?")
            entry = pkg.get("dsh", {}).get("client", {})
            if not entry.get("platform"):
                findings.warn(f"{source}: no dsh.client.platform (host-only bundle)")
        else:
            findings.error(f"{label}: 'install' must be 'npm' or 'link'")

    mcp = manifest.get("mcp") or {}
    if mcp.get("source") and not (ROOT / mcp["source"]).is_file():
        findings.error(f"manifest.mcp.source '{mcp['source']}' does not exist")

    workspace = manifest.get("agentWorkspace")
    if not isinstance(workspace, dict):
        findings.error("manifest: 'agentWorkspace' must be an object")
    else:
        source = workspace.get("source")
        if not source or not (ROOT / source).is_dir():
            findings.error(f"manifest.agentWorkspace.source '{source}' is not a directory")
        target = workspace.get("target")
        if not isinstance(target, str) or not (target.startswith("/") or target.startswith("~/")):
            findings.error("manifest.agentWorkspace.target must be an absolute path")
        provisioner = workspace.get("provisionedBy")
        if not provisioner or not (ROOT / provisioner).is_file():
            findings.error(f"manifest.agentWorkspace.provisionedBy '{provisioner}' is missing")


def check_profile(manifest: dict, findings: Findings) -> None:
    profiles = manifest_profiles(manifest)
    if primary_profile(manifest) not in profiles:
        findings.error("manifest: primaryProfile is not among the captured profiles")
    for profile in profiles:
        _check_one_profile(manifest, profile, findings)


def _check_one_profile(manifest: dict, profile: str, findings: Findings) -> None:
    directory = ROOT / "harness" / "profile" / profile
    if not directory.is_dir():
        findings.error(f"harness/profile/{profile}/ is missing")
        return

    patch = directory / "cordis.patch.yml"
    if not patch.is_file():
        findings.error(f"{patch.relative_to(ROOT)} is missing")
    else:
        text = patch.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            findings.error(f"{patch.relative_to(ROOT)} is empty")
        if "\t" in text:
            findings.error(f"{patch.relative_to(ROOT)} contains tab characters (invalid YAML)")
        body = "\n".join(
            line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")
        ).strip()
        if body.startswith("{"):
            findings.warn(f"{patch.relative_to(ROOT)} is JSON-style YAML; DSH normally uses a block list")

    package_path = directory / "package.json"
    package = {}
    if not package_path.is_file():
        findings.error(f"{package_path.relative_to(ROOT)} is missing")
    else:
        try:
            package = read_json(package_path)
        except ValueError as exc:
            findings.error(f"{package_path.relative_to(ROOT)} is invalid JSON: {exc}")
    bundles = ((package.get("dsh") or {}).get("profile") or {}).get("bundles")
    if not isinstance(bundles, list) or not bundles:
        findings.error(f"{package_path.relative_to(ROOT)} lacks dsh.profile.bundles")
    else:
        if "@deepseek-ai/dsh-base" not in bundles:
            findings.warn(f"{profile}: profile bundles do not include @deepseek-ai/dsh-base")
    dependencies = package.get("dependencies", {})
    if not isinstance(dependencies, dict):
        findings.error(f"{package_path.relative_to(ROOT)}: dependencies must be an object")
    else:
        for name, spec in dependencies.items():
            if isinstance(spec, str) and spec.startswith("link:/"):
                linked = Path(spec[len("link:"):])
                try:
                    linked.resolve().relative_to(ROOT)
                except ValueError:
                    findings.warn(
                        f"profile dependency {name} links outside this repo ({spec}); "
                        "run ./bin/dsh apply --with-plugins to point it at harness/plugins/ on this machine"
                    )

    workspace = directory / "pnpm-workspace.yaml"
    if not workspace.is_file():
        findings.error(f"{workspace.relative_to(ROOT)} is missing")
    elif "\t" in workspace.read_text(encoding="utf-8", errors="replace"):
        findings.error(f"{workspace.relative_to(ROOT)} contains tabs")


def check_skills(findings: Findings) -> None:
    root = ROOT / "harness" / "skills"
    if not root.is_dir():
        findings.error("harness/skills/ is missing")
        return
    count = 0
    for child in sorted(root.iterdir()):
        if child.name.startswith((".", "_")) or child.name == "README.md":
            continue
        if child.is_dir():
            skill_file = child / "SKILL.md"
            if not skill_file.is_file():
                findings.error(f"harness/skills/{child.name}/SKILL.md is missing")
                continue
            check_front_matter(skill_file, findings)
            count += 1
        elif child.suffix == ".md":
            check_front_matter(child, findings)
            count += 1
    findings.note(f"skills: {count} personal skill(s)")


def check_secrets(findings: Findings) -> None:
    files = tracked_files()
    scanned = 0
    for path in files:
        if path.name == ".credentials.yaml" or path.suffix.lower() in BINARY_SUFFIXES:
            if path.name == ".credentials.yaml":
                findings.error(f"{display(path)} is tracked — remove it from Git immediately")
            continue
        try:
            if path.stat().st_size > 1024 * 1024:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        for name, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                value = match.group(1) if match.groups() else ""
                if name == "assigned secret value" and re.fullmatch(r"[A-Z][A-Z0-9_]{3,}", value):
                    continue  # an environment-variable name, not a value
                line_no = text.count("\n", 0, match.start()) + 1
                findings.error(
                    f"possible {name} in {display(path)}:{line_no} — do not commit; see docs/secrets.md"
                )
    findings.note(f"secret scan: {scanned} text file(s)")


def check_markdown_links(findings: Findings) -> None:
    link_pattern = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    checked = 0
    for path in tracked_files():
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(ROOT)
        if rel.parts[:2] == ("docs", "templates"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        in_fence = False
        for line_no, line in enumerate(text.splitlines(), start=1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in link_pattern.finditer(line):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:")):
                    continue
                target = target.strip("<>")
                if not target or any(ch in target for ch in "{}<>*"):
                    continue
                target = unquote(target.split("#", 1)[0])
                if not target:
                    continue
                if target.startswith("/"):
                    findings.error(f"{rel}:{line_no}: absolute link '{match.group(1)}'")
                    continue
                checked += 1
                resolved = (path.parent / target).resolve()
                try:
                    resolved.relative_to(ROOT)
                except ValueError:
                    findings.error(f"{rel}:{line_no}: link escapes the repository: '{target}'")
                    continue
                if not resolved.exists():
                    findings.error(f"{rel}:{line_no}: broken link '{target}'")
    findings.note(f"markdown links: {checked} internal link(s)")


def check_inventory(manifest: dict, findings: Findings) -> None:
    if not INVENTORY_PATH.is_file():
        findings.warn("machine/inventory.json is missing — run ./bin/dsh capture")
        return
    try:
        inventory = read_json(INVENTORY_PATH)
    except ValueError as exc:
        findings.error(f"machine/inventory.json is invalid JSON: {exc}")
        return
    if inventory.get("schema") != 1:
        findings.warn("machine/inventory.json schema is not 1")
    managed = inventory.get("managedFiles") or {}
    stale = []
    for artifact in copy_artifacts(manifest):
        source = artifact["source"]
        entry = managed.get(source)
        if not entry:
            stale.append(f"{source} (not recorded)")
            continue
        path = ROOT / source
        if not path.is_file():
            continue
        if sha256_file(path) != entry.get("sha256"):
            stale.append(source)
    if stale:
        findings.warn(
            "profile files changed since the last capture: "
            + ", ".join(stale)
            + " — run ./bin/dsh capture"
        )
    findings.note(f"inventory: captured {inventory.get('capturedAt', 'unknown')}")


def cmd_check(_args) -> int:
    findings = Findings(f"my-dsh check — {ROOT}")
    manifest = load_manifest()
    validate_manifest(manifest, findings)
    check_profile(manifest, findings)
    check_skills(findings)
    if SKILL_PACKS_PATH.is_file():
        try:
            packs = load_skill_packs()
        except SystemExit as exc:
            findings.error(str(exc))
        else:
            validate_skill_packs(packs, findings)
            selected = sum(
                len(pack.get("include") or [])
                for pack in packs.get("packs") or []
                if isinstance(pack, dict)
            )
            findings.note(
                f"skill packs: {len(packs.get('packs') or [])} pack(s), {selected} third-party skill(s)"
            )
    for doc in REQUIRED_DOCS:
        if not (ROOT / doc).is_file():
            findings.error(f"required document missing: {doc}")
    if not os.access(str(ROOT / "bin" / "dsh"), os.X_OK):
        findings.error("bin/dsh is not executable (chmod +x bin/dsh)")
    check_secrets(findings)
    check_markdown_links(findings)
    check_inventory(manifest, findings)
    return findings.finish()


# --------------------------------------------------------------------------
# capture
# --------------------------------------------------------------------------

def credential_ref_names(path: Path) -> list[str]:
    """Return the credential *names* in a DSH store. Values are never read out."""
    names: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return names
    for index, line in enumerate(lines):
        if not re.match(r"^refs:\s*", line):
            continue
        rest = line.split(":", 1)[1].strip()
        if rest.startswith("{"):
            # Inline flow mapping, e.g. refs: {OPENCODE_API_KEY: ...}
            body = rest.strip()
            if body.startswith("{"):
                body = body[1:]
            if body.endswith("}"):
                body = body[:-1]
            for part in body.split(","):
                if ":" in part:
                    name = part.split(":", 1)[0].strip().strip("\"'")
                    if name:
                        names.append(name)
            return names
        # Block mapping: following indented `NAME:` lines until dedent.
        for follower in lines[index + 1:]:
            if not follower.strip():
                continue
            if not follower.startswith((" ", "\t")):
                break
            match = re.match(r"^\s+([A-Za-z0-9_.-]+):", follower)
            if match:
                names.append(match.group(1))
        return names
    return names


def read_profile_package(profile_path: Path) -> dict:
    package_path = profile_path / "package.json"
    if not package_path.is_file():
        return {}
    try:
        return read_json(package_path) or {}
    except ValueError:
        return {}


def build_inventory(manifest: dict) -> dict:
    dsh_home = expand(manifest["homes"]["dsh"])
    agents_home = expand(manifest["homes"]["agents"])
    primary = primary_profile(manifest)
    profiles: dict = {}
    primary_package: dict = {}
    for name in manifest_profiles(manifest):
        package = read_profile_package(dsh_home / "profiles" / name)
        if name == primary:
            primary_package = package
        profiles[name] = {
            "bundles": ((package.get("dsh") or {}).get("profile") or {}).get("bundles") or [],
            "dependencies": package.get("dependencies") or {},
        }
    primary_bundles = profiles.get(primary, {}).get("bundles") or []
    primary_dependencies = profiles.get(primary, {}).get("dependencies") or {}
    dependencies = primary_dependencies

    runtime = {}
    runtime_path = None
    runtime_root = dsh_home / "dsh-runtimes"
    if runtime_root.is_dir():
        candidates = sorted(
            runtime_root.glob("*/runtime.json"), key=lambda p: p.stat().st_mtime, reverse=True
        )
        if candidates:
            runtime_path = candidates[0]
            try:
                runtime = read_json(runtime_path)
            except ValueError:
                runtime = {}

    version = runtime.get("desktopVersion", "")
    app_path = Path(os.environ.get("DSH_APP", "/Applications/DeepSeek Harness.app"))
    if not version:
        info = app_path / "Contents" / "Info.plist"
        if info.is_file():
            try:
                with open(info, "rb") as handle:
                    version = plistlib.load(handle).get("CFBundleShortVersionString", "")
            except Exception:
                version = ""

    personal_skills = []
    skills_root = ROOT / "harness" / "skills"
    if skills_root.is_dir():
        personal_skills = sorted(
            child.name for child in skills_root.iterdir()
            if child.is_dir() and not child.name.startswith((".", "_"))
        )

    bundled = []
    asar = app_path / "Contents" / "Resources" / "app.asar"
    if asar.is_file():
        bundled = asar_skill_names(asar)

    refs = []
    credentials = dsh_home / ".credentials.yaml"
    if credentials.is_file():
        refs = credential_ref_names(credentials)

    managed = {}
    for artifact in copy_artifacts(manifest):
        path = ROOT / artifact["source"]
        if path.is_file():
            managed[artifact["source"]] = {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
    instructions = []
    for artifact in link_artifacts(manifest):
        if artifact.get("kind") != "instructions":
            continue
        path = ROOT / artifact["source"]
        if path.is_file():
            managed[artifact["source"]] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
        target = expand(artifact["target"])
        instructions.append(
            {
                "source": artifact["source"],
                "target": artifact["target"],
                "deployed": target.is_symlink() or target.exists(),
            }
        )

    workspace = manifest.get("agentWorkspace") or {}
    workspace_target = expand(workspace.get("target", "/opt/agents"))
    workspace_bin = workspace_target / "bin"
    helpers = sorted(
        path.name for path in workspace_bin.iterdir() if path.is_file()
    ) if workspace_bin.is_dir() else []
    provisioned = {}
    state_path = workspace_target / "state" / "provision.json"
    if state_path.is_file():
        try:
            provisioned = read_json(state_path)
        except ValueError:
            provisioned = {}
    if skills_root.is_dir():
        for child in sorted(skills_root.glob("*/SKILL.md")):
            rel = str(child.relative_to(ROOT))
            managed[rel] = {"sha256": sha256_file(child), "bytes": child.stat().st_size}
    if SKILL_PACKS_PATH.is_file():
        managed[str(SKILL_PACKS_PATH.relative_to(ROOT))] = {
            "sha256": sha256_file(SKILL_PACKS_PATH),
            "bytes": SKILL_PACKS_PATH.stat().st_size,
        }

    plugin_records = []
    for plugin in manifest_plugins(manifest):
        name = plugin.get("package")
        record = {
            "id": plugin.get("id"),
            "package": name,
            "enabled": bool(plugin.get("enabled")),
            "install": plugin.get("install"),
            "profile": plugin.get("profile") or primary,
        }
        if plugin.get("install") == "npm":
            live_profile = dsh_home / "profiles" / str(record["profile"])
            live_pkg = read_profile_package(live_profile)
            live_deps = live_pkg.get("dependencies") or {}
            live_bundles = ((live_pkg.get("dsh") or {}).get("profile") or {}).get("bundles") or []
            installed_version = ""
            installed_pkg = live_profile / "node_modules" / str(name) / "package.json"
            if installed_pkg.is_file():
                try:
                    installed_version = (read_json(installed_pkg) or {}).get("version", "")
                except ValueError:
                    installed_version = ""
            record.update({
                "version": plugin.get("version"),
                "declared": live_deps.get(name),
                "selected": name in live_bundles,
                "installedVersion": installed_version or None,
            })
        else:
            record.update({
                "installed": name in dependencies,
                "deployed": (expand(plugin["target"]).exists() if plugin.get("target") else False),
            })
        plugin_records.append(record)

    return {
        "schema": 1,
        "generatedBy": "bin/dsh capture",
        "capturedAt": iso_now(),
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "arch": platform.machine(),
            "model": apple_model(),
            "python": platform.python_version(),
        },
        "dsh": {
            "version": version,
            "profile": primary,
            "profiles": {name: {"bundles": info["bundles"], "dependencies": info["dependencies"]} for name, info in profiles.items()},
            "home": display(dsh_home),
            "agentsHome": display(agents_home),
            "app": str(app_path) if app_path.exists() else None,
        },
        "runtime": {
            "platform": runtime.get("platform"),
            "arch": runtime.get("arch"),
            "node": runtime.get("node"),
            "pnpm": runtime.get("pnpm"),
            "python": runtime.get("python"),
        } if runtime else None,
        "profiles": profiles,
        "profile": {
            "bundles": primary_bundles,
            "dependencies": primary_dependencies,
        },
        "plugins": {
            "installedDependencies": sorted(primary_dependencies),
            "declared": plugin_records,
            "personal": [r for r in plugin_records if r.get("install") == "link"],
            "thirdParty": sorted({str(r["package"]) for r in plugin_records if r.get("install") == "npm" and r.get("package")}),
        },
        "skills": {
            "personal": personal_skills,
            "bundled": bundled,
            "userRoot": display(agents_home / "skills"),
        },
        "instructions": instructions,
        "agentWorkspace": {
            "source": workspace.get("source"),
            "target": str(workspace_target),
            "exists": workspace_target.is_dir(),
            "helpers": helpers,
            "provisionedAt": provisioned.get("provisionedAt"),
            "sourceCommit": provisioned.get("sourceCommit"),
        },
        "credentials": {
            "store": display(credentials),
            "refs": sorted(refs),
            "note": "names only; values are never captured or committed",
        },
        "managedFiles": managed,
    }


def apple_model() -> str:
    try:
        result = subprocess.run(
            ["sysctl", "-n", "hw.model"], capture_output=True, text=True, check=False
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except OSError:
        pass
    return ""


def asar_skill_names(asar_path: Path):
    try:
        with open(asar_path, "rb") as handle:
            handle.read(4)
            handle.read(4)
            handle.read(4)
            json_size = struct.unpack("<I", handle.read(4))[0]
            header = json.loads(handle.read(json_size))
    except Exception:
        return []

    names = set()

    def walk(node, prefix):
        for name, value in node.get("files", {}).items():
            path = prefix + "/" + name
            if "files" in value:
                walk(value, path)
            elif name == "SKILL.md":
                parts = path.split("/")
                if "skills" in parts or "assets" in parts:
                    names.add(parts[-2])

    walk(header, "")
    return sorted(names)


def cmd_capture(args) -> int:
    manifest = load_manifest()
    dry = args.dry_run
    print(f"my-dsh capture — {'dry run' if dry else 'live -> repo'}")
    changes = 0
    missing = 0

    for artifact in copy_artifacts(manifest):
        live = expand(artifact["target"])
        source = ROOT / artifact["source"]
        if not live.exists():
            print(f"  MISSING   {display(live)}")
            missing += 1
            continue
        new_bytes = live.read_bytes()
        old_bytes = source.read_bytes() if source.is_file() else None
        if old_bytes == new_bytes:
            print(f"  unchanged {artifact['source']}")
            continue
        changes += 1
        if dry:
            print(f"  would update {artifact['source']}  <-  {display(live)}")
        else:
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(new_bytes)
            print(f"  updated   {artifact['source']}  <-  {display(live)}")

    for artifact in link_artifacts(manifest):
        state = link_state(artifact, expand(artifact["target"]))
        if state == "ok":
            print(f"  linked    {artifact['target']}")
        else:
            print(f"  DEPLOY?   {artifact['target']} ({state}) — run ./bin/dsh link")

    if not dry:
        write_json(INVENTORY_PATH, build_inventory(manifest))
        print(f"  written   machine/inventory.json")
    print("")
    if missing:
        print(f"  {changes} change(s), {missing} missing live file(s)")
    else:
        print(f"  {changes} change(s) captured")
    return 0


# --------------------------------------------------------------------------
# apply / link
# --------------------------------------------------------------------------

class Deployer:
    def __init__(self, manifest: dict, dry_run: bool, force: bool):
        self.manifest = manifest
        self.dry_run = dry_run
        self.force = force
        self.conflicts = 0
        self.changes = 0
        self.backup_root = expand(manifest["homes"]["dsh"]) / "backups" / f"my-dsh-{utc_stamp()}"

    def backup(self, target: Path) -> Path:
        home = Path.home()
        try:
            rel = target.relative_to(home)
        except ValueError:
            rel = Path("external") / target.name
        destination = self.backup_root / rel
        if destination.exists():
            destination = destination.with_name(destination.name + ".1")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or target.is_file():
            shutil.copy2(str(target), str(destination), follow_symlinks=False)
            target.unlink()
        else:
            shutil.move(str(target), str(destination))
        print(f"  backup    {display(target)} -> {display(destination)}")
        return destination

    def copy_artifact(self, artifact: dict) -> None:
        source = ROOT / artifact["source"]
        target = expand(artifact["target"])
        label = artifact["source"]
        if not source.is_file():
            print(f"  MISSING   {label} (run ./bin/dsh capture?)")
            self.conflicts += 1
            return
        new_bytes = source.read_bytes()
        if target.exists() and target.is_file():
            if target.read_bytes() == new_bytes:
                print(f"  unchanged {display(target)}")
                return
            if not self.force:
                print(f"  CONFLICT  {display(target)} differs — capture it or use --force")
                self.conflicts += 1
                return
            self.changes += 1
            if self.dry_run:
                print(f"  would replace {display(target)}")
                return
            self.backup(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(new_bytes)
            print(f"  updated   {display(target)}")
            return
        if target.is_symlink():
            print(f"  CONFLICT  {display(target)} is a symlink — use --force to replace")
            self.conflicts += 1
            return
        self.changes += 1
        if self.dry_run:
            print(f"  would create {display(target)}")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(new_bytes)
        print(f"  created   {display(target)}")

    def symlink(self, source: Path, target: Path, label: str) -> None:
        if target.is_symlink():
            if os.path.realpath(str(target)) == os.path.realpath(str(source)):
                print(f"  linked    {display(target)}")
                return
            if not self.force:
                print(f"  CONFLICT  {display(target)} points elsewhere — use --force")
                self.conflicts += 1
                return
            self.changes += 1
            if self.dry_run:
                print(f"  would relink {display(target)}")
                return
            target.unlink()
            target.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(str(source), str(target))
            print(f"  relinked  {display(target)}")
            return
        if target.exists():
            if not self.force:
                print(f"  CONFLICT  {display(target)} exists — use --force (it will be backed up)")
                self.conflicts += 1
                return
            self.changes += 1
            if self.dry_run:
                print(f"  would replace {display(target)} with a symlink")
                return
            self.backup(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(str(source), str(target))
            print(f"  linked    {display(target)}")
            return
        self.changes += 1
        if self.dry_run:
            print(f"  would link {display(target)} -> {label}")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(str(source), str(target))
        print(f"  linked    {display(target)} -> {label}")

    def link_artifact(self, artifact: dict) -> None:
        source = ROOT / artifact["source"]
        target = expand(artifact["target"])
        if not source.exists():
            print(f"  MISSING   {artifact['source']}")
            self.conflicts += 1
            return
        if artifact["mode"] == "symlink":
            self.symlink(source, target, artifact["source"])
            return
        if target.is_symlink() or (target.exists() and not target.is_dir()):
            if not self.force:
                print(f"  CONFLICT  {display(target)} is not a plain directory — use --force")
                self.conflicts += 1
                return
            self.changes += 1
            if self.dry_run:
                print(f"  would replace {display(target)} with a directory")
                return
            self.backup(target)
        if not target.exists():
            self.changes += 1
            if self.dry_run:
                print(f"  would create {display(target)}/")
            else:
                target.mkdir(parents=True, exist_ok=True)
                print(f"  created   {display(target)}/")
        for child in sorted(source.iterdir()):
            if child.name.startswith((".", "_")) or child.name == "README.md":
                continue
            if child.is_dir() or child.suffix == ".md":
                self.symlink(child, target / child.name, str(child.relative_to(ROOT)))

    def install_plugins(self) -> int:
        wanted = []
        for profile in manifest_profiles(self.manifest):
            package = read_profile_package(ROOT / "harness" / "profile" / profile)
            dependencies = package.get("dependencies") or {}
            if dependencies:
                wanted.append((profile, dependencies))
        if not wanted:
            print("  plugins: no npm dependencies declared in captured profiles")
            return 0
        manager = find_package_manager(self.manifest)
        if manager is None:
            print("  ERROR     pnpm not found; install Node.js + pnpm or set DSHCTL_PNPM")
            return 1
        failures = 0
        for profile, dependencies in wanted:
            target = profile_dir(self.manifest, profile)
            if not target.is_dir():
                if self.dry_run:
                    command = manager + ["install", "--frozen-lockfile"]
                    print(f"  plugins   {profile}: {', '.join(f'{name}@{spec}' for name, spec in sorted(dependencies.items()))}")
                    print(f"            would create {display(target)} and run: {' '.join(command)}")
                    continue
                print(f"  ERROR     profile directory missing: {display(target)}")
                failures += 1
                continue
            command = manager + ["install", "--frozen-lockfile"]
            print(f"  plugins   {profile}: {', '.join(f'{name}@{spec}' for name, spec in sorted(dependencies.items()))}")
            if self.dry_run:
                print(f"            would run: {' '.join(command)} (cwd {display(profile)})")
                continue
            result = run(command, cwd=target)
            if result.returncode != 0:
                print(f"  ERROR     pnpm install failed for profile {profile}")
                tail = (result.stderr or result.stdout or "").strip().splitlines()[-5:]
                for line in tail:
                    print(f"            {line}")
                failures += 1
                continue
            print("            installed; restart DSH to load the bundles")
        return failures

    def ensure_generated_files(self, manifest: dict) -> None:
        """Create DSH's generated skeleton files when missing; never overwrite them."""
        for profile in manifest_profiles(manifest):
            target = profile_dir(manifest, profile) / "cordis.yml"
            if target.exists() or target.is_symlink():
                print(f"  present   {display(target)} (generated by DSH)")
                continue
            self.changes += 1
            if self.dry_run:
                print(f"  would create {display(target)} (generated skeleton)")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(GENERATED_CORDIS_YML, encoding="utf-8")
            print(f"  created   {display(target)} (generated skeleton)")


def find_package_manager(manifest: dict):
    override = os.environ.get("DSHCTL_PNPM", "").strip()
    if override:
        return shlex.split(override)
    dsh_home = expand(manifest["homes"]["dsh"])
    runtime = dsh_home / "dsh-runtimes"
    nodes = sorted(runtime.glob("*/dependencies/node/bin/node"), key=lambda p: p.stat().st_mtime, reverse=True)
    pnpms = sorted(runtime.glob("*/dependencies/pnpm/bin/pnpm.cjs"), key=lambda p: p.stat().st_mtime, reverse=True)
    if nodes and pnpms:
        return [str(nodes[0]), str(pnpms[0])]
    pnpms_mjs = sorted(runtime.glob("*/dependencies/pnpm/bin/pnpm.mjs"), key=lambda p: p.stat().st_mtime, reverse=True)
    if nodes and pnpms_mjs:
        return [str(nodes[0]), str(pnpms_mjs[0])]
    pnpm = shutil.which("pnpm")
    if pnpm:
        return [pnpm]
    return None


def link_state(artifact: dict, target: Path) -> str:
    if artifact["mode"] == "symlink":
        if target.is_symlink():
            expected = (ROOT / artifact["source"]).resolve()
            return "ok" if Path(os.path.realpath(str(target))) == expected else "wrong-target"
        if target.exists():
            return "regular-file"
        return "missing"
    if not target.exists():
        return "missing"
    for child in sorted((ROOT / artifact["source"]).iterdir()):
        if child.name.startswith((".", "_")) or child.name == "README.md":
            continue
        if not (child.is_dir() or child.suffix == ".md"):
            continue
        link = target / child.name
        if not link.is_symlink():
            return "missing-links"
        if Path(os.path.realpath(str(link))) != child.resolve():
            return "wrong-target"
    return "ok"


def cmd_apply(args) -> int:
    manifest = load_manifest()
    print(f"my-dsh apply — {'dry run' if args.dry_run else 'repo -> machine'}")
    deployer = Deployer(manifest, args.dry_run, args.force)
    for artifact in copy_artifacts(manifest):
        deployer.copy_artifact(artifact)
    deployer.ensure_generated_files(manifest)
    if not args.no_link:
        for artifact in link_artifacts(manifest):
            deployer.link_artifact(artifact)
    pack_failures = 0
    if pack_artifacts(manifest) and not getattr(args, "no_packs", False):
        print("")
        if sync_skill_packs(manifest, dry_run=args.dry_run) != 0:
            pack_failures = 1
    plugin_failures = deployer.install_plugins() if args.with_plugins else 0
    print("")
    if deployer.conflicts:
        print(f"  {deployer.conflicts} conflict(s); conflicting files were left untouched. Re-run with --force after reviewing.")
        return 1
    if pack_failures:
        print("  skill pack sync failed; no skill links were changed")
        return 1
    if plugin_failures:
        print(f"  {plugin_failures} plugin installation failure(s)")
        return 1
    if deployer.dry_run:
        print(f"  dry run: {deployer.changes} change(s) would be made")
    else:
        print(f"  applied: {deployer.changes} change(s)")
        if not args.with_plugins:
            print("  hint: restart DSH and run ./bin/dsh doctor")
    return 0


def cmd_link(args) -> int:
    manifest = load_manifest()
    print(f"my-dsh link — {'dry run' if args.dry_run else 'symlinks'}")
    deployer = Deployer(manifest, args.dry_run, args.force)
    for artifact in link_artifacts(manifest):
        deployer.link_artifact(artifact)
    pack_failures = 0
    if pack_artifacts(manifest) and not getattr(args, "no_packs", False):
        print("")
        pack_failures = 0 if sync_skill_packs(manifest, dry_run=args.dry_run) == 0 else 1
    print("")
    if deployer.conflicts or pack_failures:
        print(f"  {deployer.conflicts} conflict(s), {pack_failures} pack failure(s)")
        return 1
    print(f"  {'would link' if args.dry_run else 'linked'}: {deployer.changes} change(s)")
    return 0


# --------------------------------------------------------------------------
# doctor
# --------------------------------------------------------------------------

def cmd_doctor(_args) -> int:
    print(f"my-dsh doctor — {ROOT}")
    warnings = 0

    def warn(message):
        nonlocal warnings
        warnings += 1
        print(f"  WARN  {message}")

    print("\nrepository")
    branch = run(["git", "-C", str(ROOT), "rev-parse", "--abbrev-ref", "HEAD"])
    remote = run(["git", "-C", str(ROOT), "remote", "get-url", "origin"])
    status = run(["git", "-C", str(ROOT), "status", "--porcelain"])
    dirty = len([line for line in status.stdout.splitlines() if line.strip()])
    print(f"  branch  {branch.stdout.strip() or 'unknown'}")
    print(f"  remote  {remote.stdout.strip() or 'none'}")
    print(f"  changes {dirty} uncommitted file(s)")
    print(f"  python  {sys.executable} ({platform.python_version()})")

    manifest = load_manifest()
    dsh_home = expand(manifest["homes"]["dsh"])
    agents_home = expand(manifest["homes"]["agents"])

    print("\ndsh")
    print(f"  home    {display(dsh_home)} {'ok' if dsh_home.is_dir() else 'MISSING'}")
    print(f"  agents  {display(agents_home)} {'ok' if agents_home.is_dir() else 'not created yet'}")
    if not dsh_home.is_dir():
        warn("DSH home is missing; install and launch DeepSeek Harness first")
    for profile in manifest_profiles(manifest):
        path = profile_dir(manifest, profile)
        print(f"  {profile:<7} {display(path)} {'ok' if path.is_dir() else 'MISSING'}")
        if not path.is_dir():
            warn(f"profile '{profile}' is missing; run apply after installing DSH")
        if not (path / "cordis.yml").is_file():
            warn(f"{display(path / 'cordis.yml')} is missing; run ./bin/dsh apply")

    version = ""
    dsh_cli = shutil.which("dsh")
    if dsh_cli:
        result = run([dsh_cli, "--version"])
        if result.returncode == 0 and result.stdout.strip():
            version = result.stdout.strip().splitlines()[0].strip()
    app_path = Path(os.environ.get("DSH_APP", "/Applications/DeepSeek Harness.app"))
    if not version:
        info = app_path / "Contents" / "Info.plist"
        if info.is_file():
            try:
                with open(info, "rb") as handle:
                    version = plistlib.load(handle).get("CFBundleShortVersionString", "")
            except Exception:
                version = ""
    if version:
        print(f"  version {version}")
    if not version:
        warn("could not determine the installed DSH version")

    print("\ndeployment")
    for artifact in copy_artifacts(manifest):
        source = ROOT / artifact["source"]
        target = expand(artifact["target"])
        if not source.is_file():
            warn(f"repo source missing: {artifact['source']}")
            continue
        if not target.is_file():
            print(f"  missing   {display(target)} — run ./bin/dsh apply")
            warn(f"{display(target)} is missing")
            continue
        same = target.read_bytes() == source.read_bytes()
        print(f"  {'in sync ' if same else 'drifted '} {display(target)}")
        if not same:
            warn(f"{display(target)} differs from {artifact['source']} — capture or apply")

    for artifact in link_artifacts(manifest):
        state = link_state(artifact, expand(artifact["target"]))
        if state != "ok":
            warn(f"{display(expand(artifact['target']))}: {state} — run ./bin/dsh link")

    for profile in manifest_profiles(manifest):
        package = read_profile_package(ROOT / "harness" / "profile" / profile)
        dependencies = package.get("dependencies") or {}
        bundles = ((package.get("dsh") or {}).get("profile") or {}).get("bundles") or []
        live_profile = profile_dir(manifest, profile)
        for name, spec in sorted(dependencies.items()):
            is_link = isinstance(spec, str) and spec.startswith("link:")
            installed_path = live_profile / "node_modules" / name / "package.json"
            installed_version = ""
            if installed_path.is_file():
                try:
                    installed_version = (read_json(installed_path) or {}).get("version", "")
                except ValueError:
                    installed_version = ""
            if not installed_version:
                print(f"  plugin    {profile}/{name}@{spec}: NOT INSTALLED — run ./bin/dsh apply --with-plugins")
                warn(f"{name} is not installed in profile {profile}")
            elif is_link and name not in bundles:
                print(f"  plugin    {profile}/{name}@{installed_version} (local link): installed but not selected")
                warn(f"{name} is not in dsh.profile.bundles for profile {profile}")
            elif is_link:
                print(f"  plugin    {profile}/{name}@{installed_version} (local link): ok")
            elif installed_version != spec:
                print(f"  plugin    {profile}/{name}: installed {installed_version}, repo pins {spec}")
                warn(f"{name} in profile {profile} is at {installed_version}, expected {spec}")
            elif name not in bundles:
                print(f"  plugin    {profile}/{name}@{spec}: installed but not selected")
                warn(f"{name} is not in dsh.profile.bundles for profile {profile}")
            else:
                print(f"  plugin    {profile}/{name}@{spec}: ok")

    skills = sorted(
        child.name for child in (ROOT / "harness" / "skills").iterdir()
        if child.is_dir() and not child.name.startswith((".", "_")) and (child / "SKILL.md").is_file()
    ) if (ROOT / "harness" / "skills").is_dir() else []
    print(f"  skills  {len(skills)} personal: {', '.join(skills) if skills else 'none'}")
    if pack_artifacts(manifest) and SKILL_PACKS_PATH.is_file():
        state = describe_pack_links(manifest)
        print(
            f"  packs   {len(state['packs'])} third-party: {len(state['linked'])} linked, "
            f"{len(state['stale'])} stale, {len(state['missing'])} missing"
        )
        for problem in state["problems"]:
            warn(f"skill packs: {problem}")
        if state["stale"] or state["missing"]:
            warn("skill pack links are out of date — run ./bin/dsh skills sync")

    workspace = manifest.get("agentWorkspace") or {}
    if workspace.get("target"):
        workspace_target = expand(workspace["target"])
        print("\nagent workspace")
        print(f"  target  {display(workspace_target)} {'ok' if workspace_target.is_dir() else 'MISSING'}")
        if not workspace_target.is_dir():
            warn("agent workspace missing; run python3 tools/provision_agents.py")
        else:
            missing_helpers = 0
            differing_helpers = 0
            source_bin = ROOT / str(workspace.get("source", "agents")) / "bin"
            for helper in sorted(source_bin.iterdir()):
                installed = workspace_target / "bin" / helper.name
                if not installed.is_file():
                    missing_helpers += 1
                elif installed.read_bytes() != helper.read_bytes():
                    differing_helpers += 1
            installed_helpers = sorted((workspace_target / "bin").iterdir()) if (workspace_target / "bin").is_dir() else []
            print(f"  helpers {len(installed_helpers)} installed")
            if missing_helpers:
                warn(f"{missing_helpers} agent helper(s) missing; run python3 tools/provision_agents.py")
            if differing_helpers:
                warn(f"{differing_helpers} agent helper(s) differ from agents/bin; run provision_agents.py after review")
            if not (workspace_target / "README.md").is_file():
                warn("agent workspace README.md missing")
            state_path = workspace_target / "state" / "provision.json"
            if state_path.is_file():
                try:
                    provisioned = read_json(state_path)
                    print(f"  record  provisioned {provisioned.get('provisionedAt', 'unknown')}")
                except ValueError:
                    warn("agent workspace state/provision.json is invalid")
            else:
                warn("agent workspace state/provision.json is missing")

    print("\ncredentials")
    credentials = dsh_home / ".credentials.yaml"
    if credentials.is_file():
        names = credential_ref_names(credentials)
        print(f"  store   {display(credentials)} ok ({len(names)} ref name(s): {', '.join(names) or 'none'})")
    else:
        print(f"  store   {display(credentials)} absent")
        warn("DSH credential store not found; OPENCODE_API_KEY must be set in DSH or the environment")

    print("\ninventory")
    if INVENTORY_PATH.is_file():
        try:
            inventory = read_json(INVENTORY_PATH)
            print(f"  captured {inventory.get('capturedAt', 'unknown')} on {inventory.get('host', {}).get('model', 'unknown')}")
            print(f"  dsh      {inventory.get('dsh', {}).get('version', 'unknown')} / profile {inventory.get('dsh', {}).get('profile', 'unknown')}")
            print(f"  refs     {', '.join(inventory.get('credentials', {}).get('refs', [])) or 'none'}")
        except ValueError:
            warn("machine/inventory.json is invalid; run capture")
    else:
        warn("machine/inventory.json is missing; run ./bin/dsh capture")

    print("\ntools")
    for name in ("git", "gh", "node", "pnpm", "python3"):
        found = shutil.which(name)
        print(f"  {name:<6} {found or 'not found'}")

    print("")
    print(f"  {'OK' if warnings == 0 else str(warnings) + ' warning(s)'}")
    return 0


# --------------------------------------------------------------------------
# entry point
# --------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="bin/dsh",
        description="Capture, deploy and validate this DeepSeek Harness configuration.",
    )
    parser.add_argument("--version", action="version", version=f"my-dsh {VERSION}")
    subparsers = parser.add_subparsers(dest="command")

    check = subparsers.add_parser("check", help="validate the repository (no machine state needed)")
    check.set_defaults(func=cmd_check)

    capture = subparsers.add_parser("capture", help="copy live profile into the repo and refresh inventory")
    capture.add_argument("--dry-run", action="store_true", help="show what would change")
    capture.set_defaults(func=cmd_capture)

    apply_parser = subparsers.add_parser("apply", help="deploy the repo to this machine")
    apply_parser.add_argument("--dry-run", action="store_true", help="show what would change")
    apply_parser.add_argument("--force", action="store_true", help="back up and replace conflicting files")
    apply_parser.add_argument("--no-link", action="store_true", help="skip instruction and skill symlinks")
    apply_parser.add_argument("--no-packs", action="store_true", help="skip third-party skill pack sync")
    apply_parser.add_argument("--with-plugins", action="store_true", help="install each profile's npm dependencies from its lockfile")
    apply_parser.set_defaults(func=cmd_apply)

    link = subparsers.add_parser("link", help="create instruction and skill symlinks")
    link.add_argument("--dry-run", action="store_true", help="show what would change")
    link.add_argument("--force", action="store_true", help="back up and replace conflicting paths")
    link.add_argument("--no-packs", action="store_true", help="skip third-party skill pack sync")
    link.set_defaults(func=cmd_link)

    skills = subparsers.add_parser("skills", help="install and inspect pinned third-party skill packs")
    skills_commands = skills.add_subparsers(dest="skills_command")
    sync = skills_commands.add_parser("sync", help="clone pinned packs and link the selected skills")
    sync.add_argument("--dry-run", action="store_true", help="show what would change")
    sync.add_argument("--offline", action="store_true", help="use existing clones; never touch the network")
    sync.add_argument("--no-prune", action="store_true", help="keep links the packs no longer select")
    sync.set_defaults(func=cmd_skills)
    status = skills_commands.add_parser("status", help="report pack checkouts and skill links")
    status.set_defaults(func=cmd_skills)
    skills.set_defaults(func=cmd_skills)

    doctor = subparsers.add_parser("doctor", help="report environment, plugin, skill and drift health")
    doctor.set_defaults(func=cmd_doctor)

    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        sys.exit(130)
