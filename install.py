#!/usr/bin/env python3
"""Install reviewed workflows, optionally quarantining old local extensions.

All target changes are planned before writing. Backups are local and private;
neither credentials nor configuration files belong in the source repository.
"""

import argparse
import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import urllib.request
import uuid

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11 or later is required (for safe TOML validation).")
import tomllib


SOURCE = Path(__file__).resolve().parent
SKILLS = (
    "beads-coordination", "dispatching-parallel-agents", "engineering-review",
    "systematic-debugging", "test-driven-development", "verification-before-completion",
)
START = b"<!-- agent-workflows:start -->"
END = b"<!-- agent-workflows:end -->"
# The upstream file has no license, so this public repository must not redistribute it.
INSTRUCTIONS_URL = ("https://raw.githubusercontent.com/abatilo/vimrc/"
                    "5b999cfa8fcd1505b1279842a6bd71bded84df13/AGENTS.md")
INSTRUCTIONS_SHA256 = "22ba08f44864555384b432bb228834abcc8636a027ffa84a29c6d087ee86d7d7"


class InstallError(Exception):
    """An actionable preflight or transaction failure."""


def exists(path):
    return os.path.lexists(path)


def linked(path):
    return path.is_symlink() or junction(path)


def junction(path):
    # Path.is_junction is absent on Python 3.11. Never traverse Windows mounts.
    if not exists(path):
        return False
    return getattr(path.lstat(), "st_reparse_tag", None) == 0xA0000003


def fingerprint(path):
    """Hash a unit without following links, including all supporting files."""
    if not exists(path):
        return None
    digest = hashlib.sha256()

    def visit(item, relative):
        digest.update(relative.encode("utf-8", errors="surrogateescape") + b"\0")
        mode = item.lstat().st_mode
        if junction(item):
            raise InstallError(f"Refusing a Windows directory junction: {item}")
        if linked(item):
            directory_flag = bool(getattr(item.lstat(), "st_file_attributes", 0) & 0x10)
            digest.update(b"directory-link\0" if directory_flag else b"link\0")
            digest.update(os.fsencode(os.readlink(item)))
        elif stat.S_ISDIR(mode):
            digest.update(b"directory\0")
            for child in sorted(item.iterdir(), key=lambda p: p.name):
                visit(child, f"{relative}/{child.name}")
        elif stat.S_ISREG(mode):
            digest.update(b"file\0")
            with item.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        else:
            raise InstallError(f"Unsupported special file: {item}")
        digest.update(b"\0end\0")

    visit(path, "")
    return digest.hexdigest()


def byte_hash(content):
    return hashlib.sha256(content).hexdigest()


def safe_target(path, root, allow_root=False):
    if not path.is_relative_to(root) or (path == root and not allow_root):
        raise InstallError(f"Target is outside its permitted scope: {path}")
    current = path.parent
    while current.is_relative_to(root):
        if linked(current):
            raise InstallError(f"Refusing a symlink/junction parent: {current}")
        if exists(current) and not current.is_dir():
            raise InstallError(f"Expected a directory: {current}")
        if current == root:
            break
        current = current.parent


def read_file(path):
    if linked(path) or (exists(path) and not path.is_file()):
        raise InstallError(f"Expected a regular file, not a link or directory: {path}")
    return path.read_bytes() if exists(path) else b""


def global_instructions(local_file: str | None) -> bytes:
    if local_file:
        path = Path(local_file).expanduser()
        content = read_file(path)
        if not content.strip():
            raise InstallError(f"Instructions file is missing or empty: {path}")
        return content
    try:
        with urllib.request.urlopen(INSTRUCTIONS_URL, timeout=60) as response:
            content = response.read()
    except OSError as error:
        raise InstallError(f"Cannot download the global instructions from {INSTRUCTIONS_URL}: {error}. "
                           "Download and review that file, then pass it with --instructions-file.") from error
    if byte_hash(content) != INSTRUCTIONS_SHA256:
        raise InstallError(f"Downloaded instructions do not match the pinned SHA-256 {INSTRUCTIONS_SHA256}. "
                           "No files changed.")
    return content


def json_object(raw, label):
    try:
        value = json.loads(raw) if raw.strip() else {}
    except (ValueError, UnicodeError) as error:
        raise InstallError(f"Invalid JSON in {label}: {error}") from error
    if not isinstance(value, dict):
        raise InstallError(f"Expected a JSON object in {label}")
    return value


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def toml_key_path(expression, header=False):
    """Let the TOML parser interpret quoted/dotted keys instead of splitting dots."""
    sample = expression + "\n__aw_marker__ = 1\n" if header else expression + " = 1\n"
    value = tomllib.loads(sample)
    keys = []
    while isinstance(value, (dict, list)):
        if isinstance(value, list):
            value = value[0]
            continue
        key, value = next(iter(value.items()))
        if header and key == "__aw_marker__":
            break
        keys.append(key)
    return tuple(keys)


def clean_codex_config(raw):
    """Make narrow textual edits, then prove all other TOML values survived.

    This intentionally rejects unusual layouts it cannot safely rewrite. It is
    not a general TOML serializer and does not discard comments wholesale.
    """
    try:
        original = tomllib.loads(raw.decode("utf-8"))
        expected = copy.deepcopy(original)
        removed = [("plugins",), ("marketplaces",), ("skills", "config")]
        expected.pop("plugins", None)
        expected.pop("marketplaces", None)
        if "skills" in expected:
            if not isinstance(expected["skills"], dict):
                raise ValueError("skills must be a table")
            expected["skills"].pop("config", None)
            if not expected["skills"]:
                expected.pop("skills")
                removed.append(("skills",))
        if "agents" in expected:
            if not isinstance(expected["agents"], dict):
                raise ValueError("agents must be a table")
            for name, value in list(expected["agents"].items()):
                if isinstance(value, dict):
                    removed.append(("agents", name))
                    del expected["agents"][name]
            if not expected["agents"]:
                expected.pop("agents")
                removed.append(("agents",))
        features = expected.setdefault("features", {})
        if not isinstance(features, dict):
            raise ValueError("features must be a table")
        if features.get("skip_host_skill_discovery") is True:
            raise InstallError("Codex features.skip_host_skill_discovery is true. Enable native skill discovery before installing these skills; no files changed.")
        features.update(plugins=False, remote_plugin=False)
        if original == expected:
            return raw

        def discarded(path):
            return any(path[:len(prefix)] == prefix for prefix in removed)

        lines = []
        section = ()
        features_written = False
        for line in raw.decode("utf-8").splitlines(keepends=True):
            match = re.match(r"^\s*(\[\[?.*?\]\]?)\s*(?:#.*)?$", line.rstrip("\r\n"))
            if match:
                section = toml_key_path(match.group(1), header=True)
                if discarded(section):
                    continue
                lines.append(line if line.endswith("\n") else line + "\n")
                if section == ("features",):
                    lines.extend(["plugins = false\n", "remote_plugin = false\n"])
                    features_written = True
                continue
            if discarded(section):
                continue
            assignment = re.match(r"^\s*([^#=]+?)\s*=", line)
            if assignment:
                key = section + toml_key_path(assignment.group(1))
                if discarded(key) or key in (("features", "plugins"), ("features", "remote_plugin")):
                    continue
            lines.append(line)
        if not features_written:
            lines.append("\n[features]\nplugins = false\nremote_plugin = false\n")
        result = "".join(lines).encode("utf-8")
        if tomllib.loads(result.decode("utf-8")) != expected:
            raise ValueError("rewriting would change unrelated values")
        return result
    except (ValueError, UnicodeError, StopIteration) as error:
        raise InstallError(
            "Cannot safely clean Codex TOML. Use ordinary table sections for plugin, "
            "marketplace, skill, agent, and feature settings, or select a fresh profile. "
            f"No profile files were changed. Detail: {error}"
        ) from error


@dataclass
class Change:
    path: Path
    root: Path
    before: str | None
    content: bytes | Path | None
    label: str
    mode: int = 0o644


class Installer:
    def __init__(self, args):
        self.args = args
        self.clients = {}
        for name in ("codex", "claude"):
            if args.target in ("both", name):
                self.clients[name] = self.root_path(getattr(args, f"{name}_dir"))
        self.state = self.root_path(args.state_dir)
        # Do not resolve a shared skill symlink: quarantine the link, not its target.
        shared = Path(args.shared_skills_dir).expanduser().absolute()
        self.shared = shared.parent.resolve() / shared.name
        roots = [*self.clients.values(), self.state, self.shared]
        for index, root in enumerate(roots):
            if root == Path(root.anchor) or root == Path.home().resolve():
                raise InstallError(f"Refusing a broad home/filesystem root: {root}")
            if root.is_relative_to(SOURCE) or SOURCE.is_relative_to(root):
                raise InstallError("Installation paths must not overlap the source repository.")
            for other in roots[index + 1:]:
                if root.is_relative_to(other) or other.is_relative_to(root):
                    raise InstallError(f"Installation roots overlap: {root} and {other}")
        self.registry = self.state / "install-state.json"
        safe_target(self.registry, self.state)
        self.registry_before = fingerprint(self.registry)
        self.previous = json_object(read_file(self.registry), self.registry)
        if self.previous and self.previous.get("schema") != 1:
            raise InstallError("Unsupported install-state schema; preserve it and inspect before continuing.")
        units = self.previous.get("units", {})
        if not isinstance(units, dict) or any(
            not isinstance(key, str) or not isinstance(value, str)
            or not re.fullmatch(r"[0-9a-f]{64}", value) for key, value in units.items()
        ):
            raise InstallError("Invalid managed-unit hashes in install-state.json")
        self.units = units.copy()
        self.changes = []

    @staticmethod
    def root_path(value):
        path = Path(value).expanduser().absolute()
        if any(character in str(path) for character in ("\n", "\r", "\0", "`")):
            raise InstallError("Profile paths must not contain control characters or backticks.")
        if linked(path):
            raise InstallError(f"Select the actual profile directory, not a link: {path}")
        return path.resolve()

    def add(self, path, root, content, label, mode=0o644):
        safe_target(path, root, allow_root=path == self.shared)
        before = fingerprint(path)
        if content is None and before is None:
            return
        if isinstance(content, bytes) and exists(path) and not linked(path) and path.is_file():
            if path.read_bytes() == content:
                return
            mode = stat.S_IMODE(path.stat().st_mode)
        if isinstance(content, Path) and before == fingerprint(content):
            return
        self.changes.append(Change(path, root, before, content, label, mode))

    def payload(self, source, path, root):
        safe_target(path, root)
        wanted = fingerprint(source)
        if wanted is None:
            raise InstallError(f"Missing distribution payload: {source.relative_to(SOURCE)}")
        if linked(source) or any(linked(item) for item in source.rglob("*")):
            raise InstallError(f"Distribution payload must not contain links: {source}")
        before = fingerprint(path)
        managed = self.units.get(str(path))
        if before not in (None, wanted, managed) and not (self.args.replace_existing or self.args.clean):
            raise InstallError(f"Existing or modified content at {path}. Back it up with --replace-existing, or use --clean.")
        self.add(path, root, source, "install payload")
        self.units[str(path)] = wanted

    def instructions(self, name, root, rendered):
        path = root / ("AGENTS.md" if name == "codex" else "CLAUDE.md")
        safe_target(path, root)
        block = START + b"\n" + rendered.rstrip() + b"\n" + END
        old = b"" if self.args.clean else read_file(path)
        if old.count(START) != old.count(END) or old.count(START) > 1:
            raise InstallError(f"Malformed managed instruction markers: {path}")
        if START in old:
            start = old.index(START)
            end = old.index(END) + len(END)
            if end < start:
                raise InstallError(f"Malformed managed instruction markers: {path}")
            previous_block = old[start:end]
            if previous_block != block and byte_hash(previous_block) != self.units.get(str(path)) and not self.args.replace_existing:
                raise InstallError(f"Managed instructions were edited: {path}. Use --replace-existing after review.")
            result = old[:start] + block + old[end:]
        else:
            if old.rstrip() == rendered.rstrip():
                old = b""
            separator = b"\n\n" if old and not old.endswith(b"\n") else b"\n" if old else b""
            result = old + separator + block + b"\n"
        self.add(path, root, result, "install instructions")
        self.units[str(path)] = byte_hash(block)

    def clean_profile(self, name, root):
        skills = root / "skills"
        safe_target(skills / "__preflight__", root)
        if skills.exists():
            for item in sorted(skills.iterdir()):
                if item.name not in SKILLS and not (name == "codex" and item.name == ".system"):
                    self.add(item, root, None, "quarantine previous skill")
        old_directories = ("agents", "prompts", "rules", "AGENTS.override.md") if name == "codex" else ("agents", "commands", "rules", "plugins")
        for relative in old_directories:
            self.add(root / relative, root, None, "quarantine previous profile extension")
        if name == "codex":
            plugins = root / "plugins"
            safe_target(plugins / "__preflight__", root)
            if plugins.exists():
                for item in sorted(plugins.iterdir()):
                    if item.name != ".plugin-appserver":
                        self.add(item, root, None, "quarantine previous plugin")
            for relative in (".tmp/plugins", ".tmp/marketplaces", ".tmp/bundled-marketplaces"):
                self.add(root / relative, root, None, "quarantine marketplace cache")
            config = root / "config.toml"
            safe_target(config, root)
            self.add(config, root, clean_codex_config(read_file(config)), "clean local plugin configuration", 0o600)

    def claude_settings(self, root):
        path = root / "settings.json"
        safe_target(path, root)
        raw = read_file(path)
        original = json_object(raw, path)
        settings = copy.deepcopy(original)
        env = settings.get("env", {})
        if not isinstance(env, dict):
            raise InstallError(f"Expected an env object in {path}")
        if self.args.clean:
            for key in ("CLAUDE_CODE_PLUGIN_CACHE_DIR", "CLAUDE_CODE_PLUGIN_SEED_DIR", "CLAUDE_CODE_SYNC_SKILLS"):
                values = (os.environ.get(key), env.get(key))
                active = any(value not in (None, "", "0", "false", False) for value in values)
                if active:
                    raise InstallError(f"{key} can restore plugins/skills outside this profile. Unset it before --clean; no files changed.")
            settings.pop("enabledPlugins", None)
            settings.pop("extraKnownMarketplaces", None)
        if self.args.enable_claude_teams:
            settings.setdefault("env", {})["CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"] = "1"
        if settings != original:
            self.add(path, root, json_bytes(settings), "update explicit Claude settings", 0o600)

    def plan(self):
        args = self.args
        if args.clean and args.skills_only:
            raise InstallError("--clean and --skills-only cannot be combined.")
        if args.clean_shared_skills and not args.clean:
            raise InstallError("--clean-shared-skills requires --clean.")
        if args.enable_claude_teams and "claude" not in self.clients:
            raise InstallError("--enable-claude-teams requires a Claude target.")
        if args.clean and "codex" in self.clients and exists(self.shared):
            populated = linked(self.shared) or not self.shared.is_dir() or any(self.shared.iterdir())
            if populated and not args.clean_shared_skills:
                raise InstallError(f"Shared skills remain at {self.shared}. Review them and add --clean-shared-skills to quarantine this separate, shared location.")
        if args.clean_shared_skills:
            self.add(self.shared, self.shared, None, "quarantine explicitly selected shared skills")
        rendered = None if args.skills_only else global_instructions(args.instructions_file)
        for name, root in self.clients.items():
            if args.clean:
                self.clean_profile(name, root)
            elif name == "codex" and not args.skills_only:
                override = root / "AGENTS.override.md"
                safe_target(override, root)
                if read_file(override).strip():
                    raise InstallError(f"{override} overrides AGENTS.md. Resolve it explicitly, use --clean, or use --skills-only.")
            for skill in SKILLS:
                self.payload(SOURCE / "skills" / skill, root / "skills" / skill, root)
            if not args.skills_only:
                self.instructions(name, root, rendered)
            if name == "claude" and (args.clean or args.enable_claude_teams):
                self.claude_settings(root)
        self.add(self.registry, self.state, json_bytes({"schema": 1, "units": self.units}), "record installed hashes", 0o600)
        return self.changes

    def apply(self):
        if not self.changes:
            print("No changes needed.")
            return
        created = []

        def mkdir(path, mode=0o755):
            missing = []
            parent = path
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for directory in reversed(missing):
                directory.mkdir(mode=mode)
                created.append(directory)

        def copy_unit(source, target):
            if linked(source):
                # Relative links may be broken in the backup location. On
                # Windows preserve their recorded type without following them.
                directory_flag = bool(getattr(source.lstat(), "st_file_attributes", 0) & 0x10)
                target.symlink_to(os.readlink(source), target_is_directory=directory_flag)
            elif source.is_dir():
                shutil.copytree(source, target, symlinks=True)
            else:
                shutil.copy2(source, target)

        def remove_unit(path):
            if linked(path) or path.is_file():
                path.unlink()
            else:
                shutil.rmtree(path)

        mkdir(self.state, 0o700)
        lock = self.state / ".install.lock"
        safe_target(lock, self.state)
        try:
            stream = lock.open("x", encoding="utf-8")
        except FileExistsError as error:
            raise InstallError(f"Installation lock exists: {lock}. Close the other installer; inspect before removing a stale lock.") from error
        with stream:
            stream.write(str(os.getpid()) + "\n")
        backup = None
        applied = []
        try:
            if fingerprint(self.registry) != self.registry_before:
                raise InstallError("Install state changed during preflight; rerun after the other installer finishes.")
            if any(change.before is not None for change in self.changes):
                identifier = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8]
                backup = self.state / "backups" / identifier
                safe_target(backup, self.state)
                mkdir(backup, 0o700)
                journal = {"schema": 1, "status": "in_progress", "changes": [
                    {"target": str(change.path), "backup": f"{index:03d}/{change.path.name}" if change.before is not None else None,
                     "action": change.label} for index, change in enumerate(self.changes)
                ]}
                (backup / "restore.json").write_bytes(json_bytes(journal))
                (backup / "restore.json").chmod(0o600)
            for index, change in enumerate(self.changes):
                safe_target(change.path, change.root, allow_root=change.path == self.shared)
                if fingerprint(change.path) != change.before:
                    raise InstallError(f"Content changed during installation: {change.path}. Close the clients and retry.")
                saved = None
                if change.before is not None:
                    saved = backup / f"{index:03d}" / change.path.name
                    mkdir(saved.parent, 0o700)
                    # A cross-device move can fail after partially deleting its
                    # source. Verify a full copy before any source removal.
                    copy_unit(change.path, saved)
                    if fingerprint(saved) != change.before or fingerprint(change.path) != change.before:
                        raise InstallError(f"Backup verification failed: {change.path}. Original not removed.")
                applied.append((change, saved))
                if change.before is not None:
                    remove_unit(change.path)
                if isinstance(change.content, Path):
                    mkdir(change.path.parent)
                    shutil.copytree(change.content, change.path)
                    if fingerprint(change.path) != self.units[str(change.path)]:
                        raise InstallError(f"Installed payload verification failed: {change.path}")
                elif isinstance(change.content, bytes):
                    mkdir(change.path.parent)
                    change.path.write_bytes(change.content)
                    change.path.chmod(change.mode)
                    if change.path.read_bytes() != change.content:
                        raise InstallError(f"Installed file verification failed: {change.path}")
            if backup:
                journal["status"] = "completed"
                (backup / "restore.json").write_bytes(json_bytes(journal))
                print(f"Recoverable backups: {backup}")
        except BaseException as error:
            rollback_errors = []
            for change, saved in reversed(applied):
                try:
                    safe_target(change.path, change.root, allow_root=change.path == self.shared)
                    if exists(change.path):
                        remove_unit(change.path)
                    if saved is not None:
                        copy_unit(saved, change.path)
                        if fingerprint(change.path) != change.before:
                            raise InstallError(f"Restoration verification failed: {change.path}")
                except (OSError, InstallError) as rollback_error:
                    rollback_errors.append(str(rollback_error))
            if backup:
                journal["status"] = "rollback_incomplete" if rollback_errors else "rolled_back"
                try:
                    (backup / "restore.json").write_bytes(json_bytes(journal))
                except OSError as journal_error:
                    rollback_errors.append(str(journal_error))
            if rollback_errors:
                raise InstallError(f"Installation failed: {error}. Manual recovery required from {backup}: {rollback_errors}") from error
            raise InstallError(f"Installation failed; applied profile changes were rolled back: {error}") from error
        finally:
            lock.unlink()
            for directory in reversed(created):
                try:
                    directory.rmdir()
                except OSError:
                    pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("both", "codex", "claude"), default="both")
    parser.add_argument("--codex-dir", default=os.environ.get("CODEX_HOME") or str(Path.home() / ".codex"))
    parser.add_argument("--claude-dir", default=os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude"))
    parser.add_argument("--state-dir", default=str(Path.home() / ".agent-workflows"))
    parser.add_argument("--shared-skills-dir", default=str(Path.home() / ".agents" / "skills"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Print the plan without writing any files.")
    mode.add_argument("--check", action="store_true", help="Exit 1 if selected filesystem/configuration state differs.")
    parser.add_argument("--replace-existing", action="store_true", help="Back up and replace conflicting owned paths.")
    parser.add_argument("--clean", action="store_true", help="Back up and remove previous extensions in selected LOCAL profiles.")
    parser.add_argument("--clean-shared-skills", action="store_true", help="Also quarantine the separate shared skill root; requires --clean.")
    parser.add_argument("--skills-only", action="store_true", help="Skip global instructions; incompatible with --clean.")
    parser.add_argument("--instructions-file", help="Install this reviewed local copy of the global instructions instead of downloading the pinned file.")
    parser.add_argument("--enable-claude-teams", action="store_true", help="Explicitly enable Claude's experimental native agent-team flag.")
    return parser.parse_args(argv)


def main(argv=None):
    try:
        installer = Installer(parse_args(argv))
        changes = installer.plan()
        for change in changes:
            print(f"{change.label}: {change.path}")
        if installer.args.check:
            if changes:
                print("Selected profile state differs. No files changed.")
                return 1
            print("Selected profile files and configuration match. Runtime inventory is not verified.")
        elif installer.args.dry_run:
            print(f"Dry run: {len(changes)} planned changes; no files written.")
        else:
            installer.apply()
            print("Installed file contents verified. Restart the clients and inspect their skill/plugin inventories.")
            if installer.args.clean:
                print("Local profile cleanup only. Account connections, built-ins, and project/managed configuration were not changed.")
        return 0
    except (InstallError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
