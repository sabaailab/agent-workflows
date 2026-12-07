"""Integration tests run the real installer against isolated client folders."""

import errno
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
import urllib.error
from unittest import mock
from pathlib import Path

import install as installer_module


REPOSITORY = Path(__file__).resolve().parents[1]
INSTRUCTIONS = "# Shared agent instructions\n\n## Authority and scope\n\nFollow the user's task.\n"
MANAGED_INSTRUCTIONS = ("<!-- agent-workflows:start -->\n" + INSTRUCTIONS.rstrip()
                        + "\n<!-- agent-workflows:end -->\n")
SKILLS = (
    "beads-coordination",
    "dispatching-parallel-agents",
    "engineering-review",
    "systematic-debugging",
    "test-driven-development",
    "verification-before-completion",
)


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="agent-workflows-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "user with spaces"
        self.codex = self.root / "codex profile"
        self.claude = self.root / "claude profile"
        self.state = self.root / "workflow data"
        self.shared = self.root / "shared skills"
        self.instructions = Path(self.temporary.name) / "reviewed instructions.md"
        self.instructions.write_text(INSTRUCTIONS, encoding="utf-8")

    def command(self, *extra):
        return [
            sys.executable,
            str(REPOSITORY / "install.py"),
            "--codex-dir", str(self.codex),
            "--claude-dir", str(self.claude),
            "--state-dir", str(self.state),
            "--shared-skills-dir", str(self.shared),
            "--instructions-file", str(self.instructions),
            *extra,
        ]

    def run_install(self, *extra, expected=0):
        result = subprocess.run(self.command(*extra), text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def snapshot(self):
        if not self.root.exists():
            return {}
        return {
            str(path.relative_to(self.root)): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file()
        }

    def test_fresh_install_exposes_all_skills_and_the_instructions(self):
        self.run_install()
        for client in (self.codex, self.claude):
            for name in SKILLS:
                self.assertTrue((client / "skills" / name / "SKILL.md").is_file())
        for path in (self.codex / "AGENTS.md", self.claude / "CLAUDE.md"):
            self.assertEqual(path.read_text(encoding="utf-8"), MANAGED_INSTRUCTIONS)
        self.assertFalse((self.claude / "settings.json").exists())

    def test_unmarked_copy_of_the_instructions_is_adopted_without_a_duplicate(self):
        for path in (self.codex / "AGENTS.md", self.claude / "CLAUDE.md"):
            self.write(path, INSTRUCTIONS + "\n")
        self.run_install()
        for path in (self.codex / "AGENTS.md", self.claude / "CLAUDE.md"):
            self.assertEqual(path.read_text(encoding="utf-8"), MANAGED_INSTRUCTIONS)
        self.run_install("--check")

    def test_downloaded_instructions_must_match_the_pinned_hash(self):
        content = INSTRUCTIONS.encode("utf-8")
        with mock.patch.object(installer_module.urllib.request, "urlopen", return_value=io.BytesIO(content)):
            with self.assertRaisesRegex(installer_module.InstallError, "do not match the pinned SHA-256"):
                installer_module.global_instructions(None)
        with mock.patch.object(installer_module.urllib.request, "urlopen", return_value=io.BytesIO(content)), \
             mock.patch.object(installer_module, "INSTRUCTIONS_SHA256", hashlib.sha256(content).hexdigest()):
            self.assertEqual(installer_module.global_instructions(None), content)

    def test_failed_download_names_the_local_file_option(self):
        offline = urllib.error.URLError("network unreachable")
        with mock.patch.object(installer_module.urllib.request, "urlopen", side_effect=offline):
            with self.assertRaisesRegex(installer_module.InstallError, "--instructions-file"):
                installer_module.global_instructions(None)

    def test_dry_run_creates_nothing(self):
        self.run_install("--dry-run")
        self.assertFalse(self.root.exists())

    def test_repeat_install_is_a_no_op_and_check_detects_missing_files(self):
        self.run_install()
        before = self.snapshot()
        self.run_install()
        self.assertEqual(self.snapshot(), before)
        self.run_install("--check")
        (self.codex / "skills" / "engineering-review" / "SKILL.md").unlink()
        self.run_install("--check", expected=1)

    def test_existing_instructions_and_unrelated_plugins_remain_intact(self):
        original = b"# Existing preferences\r\nKeep my editor settings.\r\n"
        self.codex.mkdir(parents=True)
        (self.codex / "AGENTS.md").write_bytes(original)
        config = '[plugins."personal@example"]\nenabled = true\n'
        self.write(self.codex / "config.toml", config)
        self.write(self.claude / "settings.json", '{"enabledPlugins":{"mine@local":true}}')
        self.write(self.claude / "skills" / "unrelated" / "SKILL.md", "user-owned")
        self.run_install()
        self.assertTrue((self.codex / "AGENTS.md").read_bytes().startswith(original))
        self.assertEqual((self.codex / "config.toml").read_text(), config)
        self.assertEqual((self.claude / "settings.json").read_text(), '{"enabledPlugins":{"mine@local":true}}')
        self.assertEqual((self.claude / "skills" / "unrelated" / "SKILL.md").read_text(), "user-owned")

    def test_collision_refuses_before_installing_any_payload(self):
        path = self.claude / "skills" / "engineering-review" / "SKILL.md"
        self.write(path, "my different review skill")
        before = self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.codex.exists())

    def test_replacement_backs_up_the_entire_conflicting_skill(self):
        folder = self.claude / "skills" / "engineering-review"
        self.write(folder / "SKILL.md", "my different review skill")
        self.write(folder / "custom.txt", "important supporting file")
        self.run_install("--replace-existing")
        self.assertFalse((folder / "custom.txt").exists())
        backups = list((self.state / "backups").rglob("custom.txt"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "important supporting file")

    def test_user_edits_in_managed_skills_are_not_overwritten(self):
        self.run_install()
        path = self.codex / "skills" / "systematic-debugging" / "SKILL.md"
        self.write(path, "local customization")
        before = self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_unmanaged_instruction_edits_survive_reinstallation(self):
        self.run_install()
        path = self.codex / "AGENTS.md"
        path.write_bytes(b"Personal prefix\n" + path.read_bytes() + b"\nPersonal suffix\n")
        self.run_install()
        self.assertTrue(path.read_text().startswith("Personal prefix\n"))
        self.assertTrue(path.read_text().endswith("Personal suffix\n"))

    def test_edited_managed_instruction_block_is_protected(self):
        self.run_install()
        path = self.codex / "AGENTS.md"
        text = path.read_text().replace("## Authority and scope", "## Custom authority")
        path.write_text(text)
        self.run_install(expected=1)
        self.assertEqual(path.read_text(), text)

    def test_malformed_managed_markers_are_not_overwritten(self):
        self.write(self.codex / "AGENTS.md", "before\n<!-- agent-workflows:start -->\nbroken")
        before = self.snapshot()
        self.run_install("--replace-existing", expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_selected_client_does_not_create_the_other_client(self):
        self.run_install("--target", "claude")
        self.assertTrue((self.claude / "CLAUDE.md").is_file())
        self.assertFalse(self.codex.exists())

    def test_teams_are_opt_in_and_preserve_other_settings(self):
        settings = {"model": "user-selected-model", "permissions": {"defaultMode": "manual"},
                    "env": {"USER_SETTING": "unchanged"}, "enabledPlugins": {"mine@local": True}}
        self.write(self.claude / "settings.json", json.dumps(settings))
        self.run_install("--enable-claude-teams")
        expected = {**settings, "env": {**settings["env"], "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}}
        self.assertEqual(json.loads((self.claude / "settings.json").read_text()), expected)
        self.run_install("--enable-claude-teams", "--check")

    def test_invalid_team_settings_fail_before_other_changes(self):
        self.write(self.claude / "settings.json", '{"env": ["invalid"]}')
        before = self.snapshot()
        self.run_install("--enable-claude-teams", expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_codex_override_requires_skills_only_or_explicit_user_resolution(self):
        self.write(self.codex / "AGENTS.override.md", "temporary override")
        self.run_install(expected=1)
        self.run_install("--skills-only")
        self.assertFalse((self.codex / "AGENTS.md").exists())
        self.assertTrue((self.codex / "skills" / "engineering-review" / "SKILL.md").is_file())

    def test_skill_symlink_target_is_never_modified(self):
        external = self.root / "my original skill"
        self.write(external / "SKILL.md", "keep the original")
        link = self.claude / "skills" / "engineering-review"
        link.parent.mkdir(parents=True)
        try:
            link.symlink_to(external, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Creating symlinks requires platform privileges: {error}")
        self.run_install(expected=1)
        self.run_install("--replace-existing")
        self.assertFalse(link.is_symlink())
        self.assertEqual((external / "SKILL.md").read_text(), "keep the original")

    def test_parent_symlink_is_refused_even_for_replacement(self):
        external = self.root / "other skills"
        external.mkdir(parents=True)
        self.codex.mkdir(parents=True)
        try:
            (self.codex / "skills").symlink_to(external, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Creating symlinks requires platform privileges: {error}")
        self.run_install("--replace-existing", expected=1)
        self.assertEqual(list(external.iterdir()), [])

    def test_overlap_between_install_roots_is_refused(self):
        self.run_install("--state-dir", str(self.codex), expected=1)
        self.assertFalse(self.root.exists())

    def test_clean_removes_old_local_extensions_and_preserves_private_settings(self):
        codex_config = '''# Personal settings stay intact.
model = "selected-model"
approval_policy = "on-request"
[features]
multi_agent = true
plugins = true
[plugins."old@market"]
enabled = true
[marketplaces.old]
source = "https://example.com/market.git"
[[skills.config]]
path = "/old/skill"
enabled = false
[mcp_servers.custom]
command = "my-server"
'''
        self.write(self.codex / "config.toml", codex_config)
        claude_config = {"model": "my-model", "permissions": {"allow": ["Read"]},
                         "enabledPlugins": {"old@market": True},
                         "extraKnownMarketplaces": {"old": {"source": {"source": "github", "repo": "a/b"}}},
                         "hooks": {"SessionStart": []}}
        self.write(self.claude / "settings.json", json.dumps(claude_config))
        old_paths = [self.codex / "skills" / "old" / "SKILL.md",
                     self.claude / "skills" / "old" / "SKILL.md",
                     self.codex / "agents" / "old.toml", self.codex / "prompts" / "old.md",
                     self.claude / "commands" / "old.md", self.claude / "agents" / "old.md",
                     self.claude / "rules" / "old.md", self.codex / "AGENTS.override.md",
                     self.codex / "plugins" / "cache" / "old" / "SKILL.md",
                     self.codex / ".tmp" / "marketplaces" / "old.json",
                     self.claude / "plugins" / "installed_plugins.json",
                     self.claude / "plugins" / "data" / "old" / "private.txt"]
        for path in old_paths:
            self.write(path, "old content")
        preserved = [self.codex / "auth.json", self.claude / ".credentials.json",
                     self.codex / "skills" / ".system" / "native" / "SKILL.md",
                     self.codex / "plugins" / ".plugin-appserver" / "runtime"]
        for path in preserved:
            self.write(path, "preserve exactly")
        self.write(self.codex / "AGENTS.md", "old Codex instructions")
        self.write(self.claude / "CLAUDE.md", "old Claude instructions")
        before = self.snapshot()
        self.run_install("--clean", "--dry-run")
        self.assertEqual(self.snapshot(), before)
        self.run_install("--clean")
        for path in old_paths:
            self.assertFalse(path.exists(), path)
        for path in preserved:
            self.assertEqual(path.read_text(), "preserve exactly")
        config = tomllib.loads((self.codex / "config.toml").read_text())
        self.assertEqual(config, {"model": "selected-model", "approval_policy": "on-request",
                                 "features": {"multi_agent": True, "plugins": False, "remote_plugin": False},
                                 "mcp_servers": {"custom": {"command": "my-server"}}})
        self.assertIn("# Personal settings stay intact.", (self.codex / "config.toml").read_text())
        self.assertEqual(json.loads((self.claude / "settings.json").read_text()),
                         {k: v for k, v in claude_config.items() if k not in ("enabledPlugins", "extraKnownMarketplaces")})
        self.assertNotIn("old Codex instructions", (self.codex / "AGENTS.md").read_text())
        self.assertNotIn("old Claude instructions", (self.claude / "CLAUDE.md").read_text())
        self.assertTrue(list((self.state / "backups").rglob("private.txt")))
        self.run_install("--clean", "--check")
        self.write(self.codex / "skills" / "returned" / "SKILL.md", "returned")
        self.run_install("--clean", "--check", expected=1)

    def test_clean_shared_skills_needs_separate_explicit_choice(self):
        self.write(self.shared / "third-party" / "SKILL.md", "shared with another tool")
        before = self.snapshot()
        self.run_install("--clean", expected=1)
        self.assertEqual(self.snapshot(), before)
        self.run_install("--clean", "--clean-shared-skills")
        self.assertFalse(self.shared.exists())
        copies = list((self.state / "backups").rglob("third-party/SKILL.md"))
        self.assertEqual(len(copies), 1)

    def test_clean_conflicting_options_are_rejected_before_writes(self):
        self.run_install("--clean", "--skills-only", expected=1)
        self.run_install("--clean-shared-skills", expected=1)
        self.assertFalse(self.root.exists())

    def test_unusual_toml_fails_closed_without_losing_other_settings(self):
        self.write(self.codex / "config.toml", 'features = { multi_agent = true, plugins = true }\nplugins = { old = { enabled = true } }\n')
        before = self.snapshot()
        result = self.run_install("--clean", expected=1)
        self.assertIn("TOML", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_clean_removes_top_level_plugin_configuration(self):
        self.write(self.codex / "config.toml", 'model = "mine"\nplugins = {}\nmarketplaces = {}\n')
        self.run_install("--clean")
        config = tomllib.loads((self.codex / "config.toml").read_text())
        self.assertEqual(config["model"], "mine")
        self.assertNotIn("plugins", config)
        self.assertNotIn("marketplaces", config)

    def test_existing_lock_prevents_changes(self):
        self.write(self.state / ".install.lock", "another process")
        before = self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_known_previous_release_can_be_updated_with_backups(self):
        self.run_install()
        path = self.codex / "skills" / "engineering-review"
        self.write(path / "SKILL.md", "previous released content")
        registry_path = self.state / "install-state.json"
        registry = json.loads(registry_path.read_text())
        registry["units"][str(path.resolve())] = installer_module.fingerprint(path)
        self.write(registry_path, json.dumps(registry))
        self.run_install()
        self.assertEqual((path / "SKILL.md").read_bytes(),
                         (REPOSITORY / "skills" / "engineering-review" / "SKILL.md").read_bytes())
        self.assertTrue(any(p.read_text() == "previous released content"
                            for p in (self.state / "backups").rglob("SKILL.md")))
        self.run_install("--check")

    def test_partial_copy_failure_restores_all_applied_profile_changes(self):
        self.write(self.codex / "AGENTS.md", "original instructions")
        self.write(self.codex / "skills" / "old" / "SKILL.md", "old skill to recover")
        self.write(self.claude / "settings.json", '{"enabledPlugins":{"old@local":true}}')
        originals = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        args = installer_module.parse_args(self.command("--clean")[2:])
        installer = installer_module.Installer(args)
        installer.plan()
        real_copytree = installer_module.shutil.copytree
        failing_target = (self.claude / "skills" / "engineering-review").resolve()

        def fail_after_partial_copy(source, target, *args, **kwargs):
            if Path(target) == failing_target:
                Path(target).mkdir(parents=True)
                (Path(target) / "partial.txt").write_text("incomplete new payload")
                raise OSError("simulated disk write failure")
            return real_copytree(source, target, *args, **kwargs)

        with mock.patch.object(installer_module.shutil, "copytree", side_effect=fail_after_partial_copy):
            with self.assertRaisesRegex(installer_module.InstallError, "rolled back.*simulated disk write failure"):
                installer.apply()
        for path, content in originals.items():
            self.assertEqual(path.read_bytes(), content)
        actual_profile_files = {p: p.read_bytes() for root in (self.codex, self.claude)
                                for p in root.rglob("*") if p.is_file()}
        self.assertEqual(actual_profile_files, originals)
        self.assertFalse((self.state / ".install.lock").exists())
        self.assertFalse((self.state / "install-state.json").exists())
        journal = next((self.state / "backups").rglob("restore.json"))
        self.assertEqual(json.loads(journal.read_text())["status"], "rolled_back")

    def test_clean_preserves_agent_limits_but_removes_old_agent_registrations(self):
        self.write(self.codex / "config.toml", '''[agents]
max_threads = 4
[agents.reviewer]
description = "old agent"
config_file = "/external/reviewer.toml"
''')
        self.run_install("--clean")
        value = tomllib.loads((self.codex / "config.toml").read_text())
        self.assertEqual(value["agents"], {"max_threads": 4})

    def test_clean_rejects_settings_that_restore_external_plugins(self):
        for key in ("CLAUDE_CODE_PLUGIN_CACHE_DIR", "CLAUDE_CODE_PLUGIN_SEED_DIR", "CLAUDE_CODE_SYNC_SKILLS"):
            with self.subTest(key=key):
                self.write(self.claude / "settings.json", json.dumps({"env": {key: "1"}}))
                before = self.snapshot()
                self.run_install("--clean", expected=1)
                self.assertEqual(self.snapshot(), before)

    def test_clean_is_idempotent(self):
        self.run_install("--clean")
        before = self.snapshot()
        self.run_install("--clean")
        self.assertEqual(self.snapshot(), before)

    def test_partial_removal_after_cross_device_backup_is_recoverable(self):
        old = self.codex / "skills" / "old"
        self.write(old / "SKILL.md", "recover this skill")
        self.write(old / "reference.txt", "recover this reference")
        installer = installer_module.Installer(installer_module.parse_args(self.command("--clean")[2:]))
        installer.plan()
        real_rename = installer_module.os.rename
        real_rmtree = installer_module.shutil.rmtree
        failed = False

        def cross_device_move(source, target, *args, **kwargs):
            if Path(source) == old.resolve():
                raise OSError(errno.EXDEV, "simulated cross-device move")
            return real_rename(source, target, *args, **kwargs)

        def fail_mid_removal(path, *args, **kwargs):
            nonlocal failed
            if Path(path) == old.resolve() and not failed:
                failed = True
                (Path(path) / "SKILL.md").unlink()
                raise OSError("simulated partial source removal")
            return real_rmtree(path, *args, **kwargs)

        with mock.patch.object(installer_module.os, "rename", side_effect=cross_device_move), \
             mock.patch.object(installer_module.shutil, "rmtree", side_effect=fail_mid_removal):
            with self.assertRaises(installer_module.InstallError):
                installer.apply()
        self.assertTrue(failed, "The failure injection must actually run")
        self.assertEqual((old / "SKILL.md").read_text(), "recover this skill")
        self.assertEqual((old / "reference.txt").read_text(), "recover this reference")

    def test_invalid_manifest_units_fail_with_a_clear_preflight_error(self):
        for units in (None, 1, "invalid", []):
            with self.subTest(units=units):
                self.write(self.state / "install-state.json", json.dumps({"schema": 1, "units": units}))
                before = self.snapshot()
                result = self.run_install(expected=1)
                self.assertIn("Invalid managed-unit hashes", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.snapshot(), before)

    @unittest.skipUnless(sys.platform == "win32", "Windows junction safety")
    def test_windows_junction_parent_is_refused_on_all_supported_python_versions(self):
        external = self.root / "external skills"
        self.write(external / "old" / "SKILL.md", "do not remove")
        self.codex.mkdir(parents=True)
        result = subprocess.run(["cmd", "/c", "mklink", "/J", str(self.codex / "skills"), str(external)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.run_install("--clean", expected=1)
        self.assertEqual((external / "old" / "SKILL.md").read_text(), "do not remove")

    def test_clean_rejects_disabled_native_skill_discovery(self):
        self.write(self.codex / "config.toml", '[features]\nskip_host_skill_discovery = true\n')
        before = self.snapshot()
        result = self.run_install("--clean", expected=1)
        self.assertIn("skip_host_skill_discovery", result.stderr)
        self.assertEqual(self.snapshot(), before)

    @unittest.skipUnless(sys.platform == "win32", "Windows directory symlink type")
    def test_windows_dangling_directory_symlink_type_survives_rollback(self):
        link = self.codex / "skills" / "old-directory-link"
        link.parent.mkdir(parents=True)
        try:
            link.symlink_to("missing-directory", target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Creating symlinks requires platform privileges: {error}")
        original_attributes = link.lstat().st_file_attributes
        installer = installer_module.Installer(installer_module.parse_args(self.command("--clean")[2:]))
        installer.plan()
        real_copytree = installer_module.shutil.copytree
        failing_target = (self.claude / "skills" / "engineering-review").resolve()

        def fail_later(source, target, *args, **kwargs):
            if Path(target) == failing_target:
                raise OSError("simulated payload failure")
            return real_copytree(source, target, *args, **kwargs)

        with mock.patch.object(installer_module.shutil, "copytree", side_effect=fail_later):
            with self.assertRaises(installer_module.InstallError):
                installer.apply()
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.lstat().st_file_attributes & 0x10, original_attributes & 0x10)
        self.assertEqual(installer_module.os.readlink(link), "missing-directory")


if __name__ == "__main__":
    unittest.main()
