# pi-pame-dev.app

This standalone Nix flake runs [Pi](https://pi.dev) with pstack, Ponytail
and ontology-first game development. It keeps the caller's working directory
and arguments. First launch creates a fresh `~/.agents-pame-dev`, **not** a
clone. It rejects `--agent-dir` and does not migrate a legacy profile.
Log in separately to use a model.

## Use pstack

Enter `/skill:poteto-mode review this change` in Pi. The text after the
command is the task. This is an explicit skill, not a startup hook. Pi
resolves its worker brief and playbooks relative to the installed skill.
`rules/35-pstack.md` maps delegation to Pi workers and reviewers, with parent
model inheritance by default. No Cursor setup or home is needed.

The profile enables 50 skills from `cursor/plugins` under `pstack/skills`.
Ten remain available only to the full library import:

- `setup-pstack`, `reflect`, `create-verification-skill` and
  `maintain-verification-skill` target Cursor rules or skill directories.
- `automate-me`, `recall` and `show-me-your-work` depend on Cursor transcripts.
- `swarm` needs cloud agents, `make-bot-ui` needs Grok routines and
  `poteto-help` expects plugin docs outside the installed skill trees.

Cursor automations, team-kit commands and in-place dependency bootstrap are
unavailable. External tools are separate: `statechart` needs a TLA+ or Lean
project toolchain, and `ketchup-video` needs a video renderer for video output.

## Run and check

Before publication, supply an absolute path to the reviewed skills-library
checkout. Do not write a local path into `flake.lock`:

```bash
export SKILLS_LIBRARY=/absolute/path/to/skills-library
flags=(--override-input skills-library "path:$SKILLS_LIBRARY" --no-write-lock-file)
nix flake check -L "${flags[@]}"
out=$(nix build --no-link --print-out-paths "${flags[@]}")
manifest=$(nix build .#pi-pame-dev.manifest --no-link --print-out-paths "${flags[@]}")
PI_LAUNCHER="$out/bin/pi-pame-dev" PI_MANIFEST="$manifest" \
  python3 -m unittest discover -s tests -p test_launch.py -k test_native -v
```

The flake checks run the CLI, Python and Node tests including a stubbed Pi in
an isolated home. The separate Linux RPC test needs Node 24, npm, Python 3.11+
and `unshare -Urn` with `ip`. Only npm fetches dependencies; Pi installs from
a temporary npm cache and runs twice with loopback only, a local fixture model
and no inference. Context7 metadata refresh can fail without network. CI accepts
the same local `SKILLS_LIBRARY` override; otherwise it requires the release lock.

Before release, publish the reviewed library and add its immutable GitHub
revision to `flake.lock`. Until then the unoverridden CI and release commands
are not ready. After locking, omit the override or use the published app:

```bash
nix run github:M4jor-Tom/pi-pame-dev.app
```

For a local launch use `nix run . "${flags[@]}"`. First use needs network for
uncached Nix inputs and Pi's five pinned npm extensions. After caching, use
`nix run . "${flags[@]}" --offline -- --offline` (the first flag is for Nix).
`nix run .#import-library "${flags[@]}"` is optional: it imports the complete
catalog without deploying to a profile.

## Ownership and recovery

- `skills.nix` selects 152 skills: the 70 from `pi-p-dev`, the gamedev
  collection (including `router`), `ontology` and `game-from-ontology`.
  Start a game with `/skill:game-from-ontology`. See `rules/40-game.md` for
  the order of work and the prototype and game-jam exceptions.
  Skills Manager installs missing trees under `~/.skills-manager/skills` and
  deploys individual symlinks for `pi-pame-dev`. Three more skills come from
  npm packages, not duplicate links. No Git skill packages are needed.
- `extensions.nix` pins Hermes memory, the MCP adapter, subagents, workspace
  history and ultra-compact. Ponytail uses its catalog pin and reads the
  managed skill. The guard, RTK, prompts, MCP config and ordered
  rules are managed files. Pi reads the base plus sorted rules as `AGENTS.md`.
- `.managed.json` records skill names, file hashes and owned settings. These are
  `theme`, `defaultThinkingLevel`, `defaultProjectTrust`, `enableSkillCommands`,
  the five package pins and just `-builtin:mcp` (the adapter owns `/mcp`). Other
  settings, packages, extension paths, auth, sessions, Hermes memories and
  learned skills stay writable and private to this profile.
- On a conflict, stop Pi and back up the named path. Compare local edits with
  the previous defaults; move conflicting files aside or restore the owned
  settings before retrying. After a crash, retry once `settings.json.lock`
  has been idle for more than 10 seconds. Only an empty, user-owned lock
  directory is reclaimed. Do not remove the whole profile or its ledger.
  For a target mismatch, check `skills-manager-cli --json agents list`. For a
  missing or changed shared install, inspect `skills-manager-cli --json skills
  list` and coordinate repairs or upgrades across all affected profiles before
  retrying. Never edit the manager database. Retry an interrupted launch with
  the same pins; missing npm dependencies need an online startup.

## Runtime tools

`pi-coding-agent`, `skills-manager-cli`, `git`, `gh`, `glab`, `nodejs`, `bun`,
`ripgrep`, `fd`, `jq`, `yq-go`, `uv`, `python3`, `rtk`, `graphify`, `markitdown`,
`pandoc`, `poppler-utils`, `yt-dlp`, and Linux-only `wl-clipboard`.
Playwright CLI and its browsers are installed on demand. Nixpkgs Graphify may
be newer than the skill's 0.8.30 reference; `uv` is available for tooling.
Game engines and task-specific tools (Pillow, Luau, `butler`, `steamcmd`)
are not bundled. Check project requirements before running skill scripts.
