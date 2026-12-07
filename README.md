# Agent workflows

Global engineering instructions and six portable skills for Codex and Claude Code. The workflows cover debugging, tests, verification, independent review, parallel agents, and task coordination with Beads. The instructions also require detailed Git notes on every commit an agent creates.

The installer uses the Python standard library and supports Python 3.11 or later on macOS, Linux, and Windows. It downloads the global instructions from GitHub, so installation needs network access unless you pass a local copy with `--instructions-file`. Install Codex or Claude Code separately. Beads is optional and user-installed; this package does not create or migrate a Beads store.

## Install

Clone the public source:

```sh
git clone https://github.com/sabaailab/agent-workflows.git
cd agent-workflows
```

The commands below use `python`. Use `python3` on systems where that selects Python 3.11 or later, or `py -3.11` on Windows if needed.

### Mac setup for both clients

Have Codex, Claude Code, Git, and Python 3.11 or later installed. Check with `codex --version`, `claude --version`, `git --version`, and `python3 --version`. If Python is missing or too old, install a current version from [python.org](https://www.python.org/downloads/macos/).

After cloning, close Codex and Claude Code. Preview this clean installation for both, including Claude's experimental native team setting:

```sh
python3 install.py --target both --clean --enable-claude-teams --dry-run
```

Review the paths, then apply and check:

```sh
python3 install.py --target both --clean --enable-claude-teams
python3 install.py --target both --clean --enable-claude-teams --check
codex features enable multi_agent
```

If preflight reports shared skills, review the shared directory and add `--clean-shared-skills` to each installer command only if you want to remove those too. Restart both clients into fresh sessions. The Codex feature command changes its native multi-agent setting through the installed CLI; it does not choose a model or bypass approvals.

### Other installation choices

For a fresh local workflow setup, close both Codex and Claude Code, preview the cleanup, then apply it:

```sh
python install.py --clean --dry-run
python install.py --clean
python install.py --clean --check
```

Read the preview before the second command. `--clean` backs up and removes existing user skills, plugin files and registrations, custom agents, commands, rules, and global instructions in the selected local profiles. It then installs this package. The exact scope and preserved settings are described below.

If cleanup finds a nonempty shared skills directory, it stops before writing. Cleaning that directory can affect other tools, so it requires a separate explicit choice:

```sh
python install.py --clean --clean-shared-skills --dry-run
python install.py --clean --clean-shared-skills
python install.py --clean --clean-shared-skills --check
```

To keep your existing setup, use the default installation mode:

```sh
python install.py --dry-run
python install.py
python install.py --check
```

The default mode preserves existing plugin configuration and unrelated skills. It adds a managed block to each selected client's global instruction file and preserves text outside that block. A global instruction file that already holds exactly the installed instructions, without the managed-block markers, becomes the managed block instead of receiving a second copy. An existing skill with one of this package's names, or a locally edited managed file, causes installation to stop unless you pass `--replace-existing`. That option backs up the replaced content first.

Restart the selected clients after installation. Check their skill and plugin inventory and confirm that the six skills below are available. `--check` verifies files and supported configuration; it does not prove what a running client loaded. Codex can discover skills from other locations, and duplicate names can both appear in its selectors. See the [official skill-discovery guidance](https://learn.chatgpt.com/docs/build-skills).

## What gets installed

Both clients receive copies of the same six skill directories:

- `systematic-debugging`: reproduce a failure and test a specific cause.
- `test-driven-development`: establish a meaningful failing test and verify the fix.
- `verification-before-completion`: match completion claims to checks on the final state.
- `dispatching-parallel-agents`: assign independent work with explicit ownership and one lead.
- `engineering-review`: report concrete defects and verification gaps.
- `beads-coordination`: use an existing Beads task store with version-aware commands and handoffs.

The global instructions are the [`AGENTS.md` file of abatilo/vimrc at revision `5b999cfa8fcd1505b1279842a6bd71bded84df13`](https://github.com/abatilo/vimrc/blob/5b999cfa8fcd1505b1279842a6bd71bded84df13/AGENTS.md). That file has no license, so this repository does not redistribute it. The installer downloads that exact revision and stops before writing when the download's SHA-256 differs from the pinned value. Read the instructions and [source provenance](UPSTREAM.md) before adopting them. The skills use the client's native agent tools and do not install an orchestration framework.

The installer writes skills under each selected profile's `skills` directory and places the global instructions in Codex's `AGENTS.md` or Claude Code's `CLAUDE.md`. Installed files do not depend on the clone, so the source checkout can be moved or removed after installation. Keep the state directory for updates, checks, and recovery.

Codex's profile-local `skills` location is deprecated but remains explicitly supported for compatibility in its [current source](https://github.com/openai/codex/blob/c4017a87aacc7558002b7cb510025e967c1d765e/codex-rs/ext/skills/src/host_roots.rs#L95). This installer uses that location to keep selected profiles separate. Host skill discovery must remain enabled; clean preflight rejects `features.skip_host_skill_discovery = true` instead of claiming an unusable installation is ready.

The optional debugging shell helper requires Bash and an appropriate npm test command. On Windows it needs a compatible environment such as Git Bash or WSL. Installing or using the other skills does not require Bash, Node.js, or npm.

## Clean-install scope

`--clean` resets supported user-level extension and instruction locations in the selected profiles. It backs up removed files and changed configuration. This includes previous skills, plugin caches and registrations, custom agent definitions, prompt/command files, rules, and the old global instructions, including a Codex global override when present.

For Codex, cleanup removes plugin, marketplace, and skill configuration and sets `features.plugins = false` and `features.remote_plugin = false`. It preserves bundled skills under `skills/.system` and the runtime under `plugins/.plugin-appserver`. For Claude Code, cleanup removes `enabledPlugins` and `extraKnownMarketplaces` from user settings along with the local extension files.

Cleanup preserves authentication, model choices, permissions, root-level hooks, and standalone MCP configuration. It makes no account changes and does not disconnect account integrations. It also preserves unrelated settings in the supported configuration files. If the installer cannot safely interpret configuration it needs to change, preflight fails before applying the plan.

The shared skills directory defaults to `~/.agents/skills`. A nonempty directory requires `--clean-shared-skills` together with `--clean`; this authorizes backing up and removing those shared skills even if other tools use them. `--shared-skills-dir` selects a different directory to inspect or clean.

An external Claude plugin-cache, seed, or skill-sync environment setting causes clean preflight to stop. Resolve the reported setting before retrying so another location does not immediately repopulate the local profile. The installer does not change your shell environment or external stores.

This is a cleanup of selected local profiles. Repository-local instructions and plugins, managed configuration, launch flags, other profiles, account-provided capabilities, and settings reapplied by another process are outside that guarantee. Close both apps before cleanup and confirm the effective inventory after restarting. Codex's [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference) describes additional configuration layers.

## Options and locations

Run `python install.py --help` for the complete command syntax.

- `--target both`, `--target codex`, or `--target claude` selects clients. The default is `both`.
- `--codex-dir PATH` selects the Codex profile. The default is `CODEX_HOME` when set, otherwise `~/.codex`.
- `--claude-dir PATH` selects the Claude profile. The default is `CLAUDE_CONFIG_DIR` when set, otherwise `~/.claude`.
- `--state-dir PATH` selects installer state and backups. The default is `~/.agent-workflows`.
- `--shared-skills-dir PATH` selects the shared skills directory considered by cleanup. The default is `~/.agents/skills`.
- `--dry-run` prints the proposed work without changing files.
- `--check` checks the selected installation without applying changes. Combine it with `--clean` to check the supported clean-profile conditions, and retain other options used for that installation.
- `--replace-existing` permits backed-up replacement of conflicting or locally changed package files in a normal installation.
- `--clean` performs the local cleanup described above. `--clean-shared-skills` separately includes the shared skills directory and requires `--clean`.
- `--skills-only` installs the skills without editing global instructions. It cannot be combined with `--clean`.
- `--instructions-file PATH` installs a local copy of the global instructions instead of downloading the pinned file. The installer does not check this copy against the pinned hash, so review it first.
- `--enable-claude-teams` opts into Claude's experimental teams setting by adding `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` to the settings environment. It preserves other settings and requires Claude to be selected; runtime support depends on the installed Claude version.

Quote paths that contain spaces. Use separate, non-overlapping directories for the client profiles and installer state. Path overrides choose where this installer writes; launch the client with the corresponding profile configuration so it reads those files.

For a default installation, review any existing instructions or similarly named skills for conflicting behavior. Preserving text does not reconcile its meaning. A Codex `AGENTS.override.md` may take precedence over the ordinary global instructions; resolve it explicitly or use `--skills-only` if you want to retain that override. Clean mode handles the selected profile's override as part of its backed-up cleanup.

## Updates and recovery

Update from the source checkout, then rerun installation with the same target and path options:

```sh
git pull --ff-only
python install.py --dry-run
python install.py
python install.py --check
```

An ordinary update preserves unrelated configuration and protects local edits. Repeating an unchanged installation is a no-op. Use `--clean` again only when you intend another cleanup of the selected profiles. If the clone was removed, clone it again and use the same installer state directory.

Backups live at `<state-dir>/backups/<id>`. Each backup includes `restore.json` with the original paths and saved content needed for manual restoration. Backups can contain private configuration and plugin data. Keep them private and do not commit or publish them.

If applying a plan fails, the installer attempts to roll back changes it already applied and reports any recovery problem. Abrupt process termination or power loss may prevent automatic rollback. Close the clients, inspect the affected backup's `restore.json`, and restore only the intended paths after accounting for any newer edits. There is no uninstall command; use the backup records for a deliberate manual restoration.

## Development and license

Run the integration suite against temporary profiles:

```sh
python -m unittest discover -s tests -v
```

CI runs that command on macOS, Linux, and Windows with Python 3.11 and 3.14. The official checkout and Python setup actions are pinned to verified commit revisions in [the workflow](.github/workflows/test.yml). Tests must never target a developer's live agent configuration.

Original code and skills use the [MIT license](LICENSE). Adapted Superpowers skills retain their own MIT notices. The global instructions are not part of this repository and are not covered by its license. [UPSTREAM.md](UPSTREAM.md) records source pins and distinguishes distributed adaptations from review and handoff influences.
