# claude-skills

A personal collection of [Claude Code](https://claude.com/claude-code) skills and subagents, packaged as an installable plugin.

## What's in here

| Type | Name | What it does |
|------|------|--------------|
| Skill | `/pr-description` | Generates a concise PR description for the current branch (Why / What / Tested / Demo). Auto-triggers when you ask Claude to draft / write / open a PR. |
| Skill | `/unity-local-multiplayer` | Sets up Unity Multiplayer Play Mode (MPPM) in the current project for up to 4 local virtual players. Adds the package, writes a Player-Tag-aware bootstrap that auto-starts Host vs Client (Mirror or Netcode), documents the Editor steps. |
| Skill | `/unity-test` | Runs Unity Test Framework tests (EditMode/PlayMode) via batch CLI. Auto-detects Unity version, parses NUnit XML, reports pass/fail with failure details. |
| Skill | `/unity-build` | Builds the Unity project for Windows / Mac / WebGL / iOS / Android / Linux. Creates `Assets/Editor/BuildScript.cs` if missing. |
| Skill | `/unity-new-project` | Scaffolds a new empty Unity project, patches `Packages/manifest.json` with URP/HDRP/2D + Input System + Test Framework, writes a Unity `.gitignore`. |
| Skill | `/coding-principles` | Reference card of C# / Unity / general engineering principles. Auto-loaded into the `coder` agent; also invokable directly as a style-guide lookup. |
| Skill | `/harden-permissions` | Applies a vetted `deny`/`ask` permission block to `settings.json` (hard-blocks destructive commands, always confirms `git push`, denies secret-file reads) and recommends Auto mode so safe piped/read-only commands stop prompting. |
| Skill | `/start-task` | Starts a task in an isolated git worktree on a fresh branch off the default branch (from an issue # or description), so work never lands on the wrong branch. Pulls issue context via `gh`. Manual-invoke only. |
| Skill | `/dev-loop` | Runs the enforced implementation loop: Explore → Plan → Implement small → Verify with a real check (tests/build/lint) → adversarial `/code-review` → iterate until green → commit → PR. Correctness must be proven, not asserted. |
| Skill | `/ship-issue` | Takes a GitHub issue to a review-ready PR with proof: worktree off the default branch (or `--stack-on <PR>`), implementation, local tests, screenshots at every supported resolution + video for animations, a human-readable body with an acceptance-criteria → evidence table, an adversarial self-review with fixes, then opens the PR, requests CODEOWNERS reviewers, and stops its Unity Editor. Replaces restating the definition of done in every `/goal`. |
| Skill | `/address-review` | Closes one reviewer-feedback round on an open PR: collects review bodies, threads and comments since your last round, triages each (fix / issue / already done / disagree), merges the base branch and resolves conflicts, runs tests locally (never waits on CI), pushes a new commit, posts one point → resolution reply, re-requests the reviewers. `--merge` merges once approved and green locally. |
| Skill | `/pr-sweep` | One routing pass over a repo's open PRs, meant for a scheduled task. It sends new review feedback on your PRs to the thread that shipped them (`/address-review`). It sends new commits on others' PRs to their review thread (`/pr-review`). It lists PRs with no thread. It tracks what it has handled, so nothing is routed twice. It never edits, posts or merges itself; it's a safety net behind the app's per-PR monitor, which `/ship-issue` now turns on. |
| Skill | `/dispatch` | Starts the next queued issues as `/ship-issue` threads, paced by what you can afford. One pass, for a scheduled task. Only issues you labelled `queue` are started, and nothing claimed (`status:in-progress`), blocked (`blocked:decision`) or already in flight. It starts nothing when the 5-hour token window is 60% used or the week is ahead of pace, and Unity work only when an Editor slot is free. It also clears stale claims and lists the decisions waiting on you. Replaces hand-run orchestrator sessions. |
| Skill | `/elevenlabs-voice` | Game voice lines and sound effects with ElevenLabs: key kept out of every repo (with a check that proves it), voice auditions from the account and the Voice Library, a `script.json` for the cast and lines, credit estimates, and the settings and writing that made lines sound human (v3, stability 0.5, normal speed, sparse tags, few voiced lines). Bundles `eleven.py`, a standard-library CLI. |
| Agent | `coder` | Executes a coding plan from a planner. Strictly follows the principles, refuses to expand scope or add abstractions the plan didn't ask for. Unity-aware: writes C# and Editor builder scripts for scene/UI changes; refuses to hand-edit `.unity` / `.prefab` YAML hierarchies. |
| Agent | `researcher` | Performs disciplined web research with source-cited reporting. Prefers primary sources, tags every claim with `[Source]` / `[Inference]` / `[Conflict]` / `[Gap]`, and refuses to assert facts it cannot cite. |
| Skill | `/unity-mcp-setup` | Diagnoses the Coplay Unity MCP setup (uv, Coplay package, the Editor's stdio bridge socket, Claude Code registration) and walks the user through fixing anything missing. See "Unity MCP" section below. |
| Skill | `/pr-screenshot` | Captures a Unity Play-mode screenshot via MCP and embeds it in the current PR's Demo section. Falls back to batchmode capture when MCP isn't available. |
| Skill | `/pr-video` | Records a Unity Editor clip (Unity Recorder → H.264 MP4, no ffmpeg) and embeds it as an **inline playable video** in the current PR — uploads via `gh attach` (browser-session auth) to the `user-attachments` CDN, the only URL scheme GitHub renders as a real `<video>` element. Auto-falls back to a committed GIF (via `gifski`) if the MP4 exceeds 10 MB or upload fails. Verifies every step end-to-end. |
| Skill | `/unity-smart-merge` | Configures git in the current Unity project to use `UnityYAMLMerge` for `.unity` / `.prefab` / `.asset` / `.mat` merges — writes `.gitattributes`, registers the driver in `.git/config`, adds a `git smerge` alias. |
| Skill | `/mppm-reset` | Resets MPPM virtual player clones — kills clone processes, clears per-clone `Library` caches, tells the user how to bring them back in the Editor. Fixes stale-code / Missing-Type errors after Assets changes. |
| Skill | `/netcode-check` | Read-only audit of Netcode-for-GameObjects or Mirror wiring — unregistered spawn prefabs, empty / duplicate `GlobalObjectIdHash`, orphan NetworkObjects, multi-NetworkManager scenes. Reports findings, does not mutate. |
| Skill | `/run-playmode` | Runs Unity PlayMode tests filtered by class / namespace / method, via the warm MCP Editor (~2s) when available, else falls back to `/unity-test`. Parses failures into copy-paste-friendly form. |
| Skill | `/scene-wire` | Drives Unity MCP (`manage_gameobject`, `manage_ui`, `manage_components`) from a natural-language wiring description — reads current scene, plans the smallest call sequence, applies, saves. Refuses to hand-edit scene / prefab YAML. |
| Skill | `/mermaid-check` | Audits Mermaid diagrams in a PR body / file / snippet for the silent-render-fail bugs GitHub swallows without an error (literal `;` in labels, unescaped `\|` in flowchart edges, `<br>` vs `<br/>`, HTML stripped by strict security level, unbalanced `activate`/`deactivate`, node IDs with reserved chars). Preserves diagram semantics — only rewrites what would block the render. |
| Skill | `/unity-iterate` | Playbook for the tight iteration loop inside a Unity + Coplay MCP session — the runtime gotchas that keep re-biting mid-session (MCP session orphaned vs first-time-setup broken, `ReadMcpResourceTool` vs `curl` for bridge readiness, screenshot-every-iteration cadence for UI PRs, `gh attach` image URLs that render on private repos, force-push blocked by the classifier, "just rebased and got superseded upstream", don't-ship-speculation, task list discipline). Sibling to `/unity-mcp-setup` (first-time install) and `/unity-switch-worktree` (target-project change) — this one is the running-loop playbook. |
| Skill | `/unity-editor-up` | Brings up this worktree's own Editor without stalling the session. It launches the Editor and waits in the background (`unity_editor_up.py`, run with `run_in_background`). The wait exits once with `READY` / `COMPILE_ERRORS` / `EXITED` / `TIMEOUT`, so the harness wakes the session instead of a `ScheduleWakeup` guess. It recovers from compile errors and Safe Mode by fixing them, then restarting only its own Editor (`--restart`). It also checks for an existing fix first when the base branch is what's broken. `--stop` closes only this worktree's Editor when the work is done, so idle Editors don't use up the licensing client's ~21 connections. Launches wait for a free **Editor slot** (cap 3 by default, plus a free-memory check), so parallel sessions queue instead of overloading the machine; `--slots` prints usage. |
| Skill | `/blender-mcp` | Drives a running Blender from any project through the user-scope `mcp-for-blender` server: Python modelling, viewport looks from any angle, Poly Haven / Sketchfab assets. Optionally hands the result to Unity, via the Unity MCP's `blender_bridge` (export → import → place → scale) or an FBX and `import_model_file`. Covers setup (Blender, a persistently enabled addon, server registration with telemetry off), keeping memory down (headless builds at ~140 MB instead of a 1–3.6 GB GUI, solid-shaded viewports, quitting when done), and a Unity package too old for the bridge. |
| Hook | `enforce-safety` | `PreToolUse` hook that hard-blocks irreversible/destructive Bash commands (`rm -rf`, force-push, `git reset --hard`, `git clean -f`, `sudo`, `chmod -R 777`, `dd`) whenever the plugin is enabled. Complements the `deny`/`ask` rules applied by `/harden-permissions`. Fails open if it can't parse input. |
| Hook | `after-push-rerequest` | `PostToolUse` hook: after a successful `git push` to a branch whose open PR already has reviews from others, reminds Claude to post a point → fix summary comment and re-request those reviewers. Silent for dry runs, rejected pushes, unreviewed or closed PRs; fails open without `gh`/`jq`. |

## Install

Inside any Claude Code session, run:

```
/plugin marketplace add paologum/claude-skills
/plugin install claude-skills@claude-skills
/reload-plugins
```

That's it. Plugins persist across new sessions on the same machine.

To update later:

```
/plugin marketplace update claude-skills
/reload-plugins
```

## Unity MCP (optional but powerful)

When set up, Coplay's Unity MCP gives Claude live access to your open Unity Editor: create GameObjects in the scene, read the Editor console, run tests against the warm Editor (~2s instead of 30s cold batchmode), manage packages, execute menu items, enter/exit Play mode, and more.

These skills assume the **stdio** transport. That choice matters, because it decides who
owns the server process:

- **Claude Code spawns the MCP server** as a child of the session. The Unity Editor is
  just a TCP listener on port 6400 (6401, 6402… for additional Editors), publishing
  `~/.unity-mcp/unity-mcp-status-<hash>.json` with its port and project path.
- **Tools stay bound for the whole session, with or without Unity.** The server starts and
  binds its tools even when no Editor is running; calls simply return
  `"No Unity Editor instances found"` until one appears. Closing, restarting, or
  reopening the Editor on another worktree is a non-event for MCP.
- **No auth token, no shared bridge, no port contention.** Multiple Editors coexist as
  separate instances; route between them with `set_active_instance` or a per-call
  `unity_instance`.

The stdio command line is identical for every project and every Editor, so the config is
just a file you can check in. The canonical one ships here as
[`templates/unity-mcp.mcp.json`](templates/unity-mcp.mcp.json).

### The short version

1. **Once per machine:** `brew install uv`.
2. **Once per Unity project:** In Unity, Window → Package Manager → `+` → Add package from git URL: `https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity`.
3. **Set the transport:** Open the project, press **`Cmd+Shift+M`**, set the **Transport** dropdown to **Stdio**.
4. **Register Claude Code:** copy `templates/unity-mcp.mcp.json` to the Unity project's `.mcp.json`, or run:
   ```
   claude mcp add UnityMCP --scope user -- "$(which uvx)" --from mcpforunityserver mcp-for-unity --transport stdio
   ```
   The server must be named `UnityMCP` — the skills call `mcp__UnityMCP__*` by that name.
   Use the absolute path to `uvx`: MCP servers are spawned from the client's environment,
   which a GUI-launched client doesn't inherit from your shell profile.
5. **Fresh session:** Exit any running Claude session and start `claude` in the Unity project directory (no `/resume`) — MCP tools only bind at session start.

Run `/unity-mcp-setup` to diagnose any of the above.

> **Why the plugin doesn't bundle the server itself.** A plugin-provided MCP server gets
> plugin-scoped tool names (`mcp__plugin_claude_skills_UnityMCP__*`), which would break
> every `mcp__UnityMCP__*` reference in these skills and in user projects that already
> configure Unity MCP themselves. Shipping the config as a template keeps one tool
> namespace for everyone.

### Using it once set up

- *"Add a Pass button under LobbyCanvas at anchor (1, 0)"*
- *"Run the SetValidator tests"*
- *"What's in the Editor console?"*
- *"Enter Play mode, wait 3 seconds, read the console"*

If the Editor isn't open or the bridge isn't running, MCP calls fail — the plain skills (`/unity-test`, `/unity-build`) still work via CLI batchmode as a fallback.

### Unity version support

- Unity 2021.3 LTS through 6.x (the Guandan project's 6000.3.11f1 is covered).
- Requires Python 3.10 or later on the client machine.

## How to use

Skills are auto-invoked when Claude recognizes your request — no slash needed:

> *"Write a PR description for this branch"* → auto-triggers `/pr-description`

Or invoke manually:

```
/pr-description           # uses the default base branch
/pr-description develop   # against a specific base branch
```

---

## Adding a new skill

### 1. Create the file

```
skills/<your-skill-name>/SKILL.md
```

The directory name becomes the slash command (`/your-skill-name`).

### 2. Write the frontmatter

```yaml
---
name: your-skill-name
description: One sentence on what it does + when Claude should auto-invoke it. Include phrases the user would naturally say.
allowed-tools: "Read Bash(git *) Grep"
argument-hint: "[optional-arg]"
---
```

**The `description` is the single most important field.** It's how Claude decides whether to auto-invoke. Write it so it includes the natural trigger phrases — e.g., "Use when the user asks to X, Y, or Z."

Common frontmatter fields:

| Field | Purpose |
|-------|---------|
| `name` | Defaults to directory name. |
| `description` | When Claude should use this skill. Required for auto-invocation. |
| `allowed-tools` | Pre-approves tools — `"Read Bash(git *) Grep"` etc. |
| `argument-hint` | Autocomplete hint shown in the `/` menu. |
| `model` | `sonnet`, `opus`, `haiku`, or `inherit`. |
| `disable-model-invocation` | `true` = manual-only (no auto-trigger). |

### 3. Write the body

The markdown below the frontmatter is the instructions Claude follows when the skill runs.

Use the `` !`shell command` `` syntax to inject live context that runs *before* Claude sees the skill:

```markdown
## Current diff

!`git diff HEAD`

## Task

Summarize the diff above...
```

See [`skills/pr-description/SKILL.md`](skills/pr-description/SKILL.md) for a complete example.

### 4. Test it locally

Without committing, you can test against a live session:

```bash
claude --plugin-dir /Users/paologum/github
```

This loads your in-progress changes for that one session. Edit `SKILL.md`, then in the session run `/reload-plugins` to pick up changes.

### 5. Commit and push

```bash
git add skills/<your-skill-name>
git commit -m "Add /<your-skill-name> skill"
git push
```

Anyone with the plugin installed will get it after running `/plugin marketplace update claude-skills` + `/reload-plugins`.

---

## Adding a new agent

Agents are subagents Claude delegates to via the `Agent` tool — useful for parallel work, isolated context, or specialized behavior.

### 1. Create the file

```
agents/<your-agent-name>.md
```

(Single file, not a directory.)

### 2. Write the frontmatter

```yaml
---
name: your-agent-name
description: When Claude should delegate to this agent.
tools: Read, Grep, Glob, Bash
model: sonnet
---
```

Common fields:

| Field | Purpose |
|-------|---------|
| `name` | Required. Lowercase, hyphens. |
| `description` | Required. When Claude should delegate. |
| `tools` | Allowed tools. Omit to inherit all. |
| `model` | `sonnet`, `opus`, `haiku`, `inherit`. |
| `permissionMode` | `default`, `acceptEdits`, `plan`, etc. |

### 3. Write the system prompt

The markdown body is the agent's system prompt. Be explicit about behavior, output format, and constraints.

### 4. Document, commit, push

Add a row to the table at the top of this README, then commit and push.

---

## Releasing changes (author side)

Every push that changes a skill or agent **must bump the plugin version** — otherwise installed clients silently miss the update (their cache is keyed by version).

```bash
# 1. Edit the skill / agent / docs
$EDITOR skills/your-thing/SKILL.md

# 2. Bump the version in .claude-plugin/plugin.json
#    - patch (0.2.0 → 0.2.1): edits to existing files
#    - minor (0.2.0 → 0.3.0): new skill/agent or behavior change
#    - major (0.2.0 → 1.0.0): breaking change to an existing skill

# 3. Update the catalog table at the top of this README (only when adding/removing)

# 4. Commit and push
git add -A
git commit -m "Describe the change"
git push
```

That's it from the author side. No tag, no release process, no marketplace submission — the marketplace.json in this repo points at `main`.

## Pulling updates (user side)

In any Claude Code session:

```
/plugin marketplace update claude-skills
/reload-plugins
```

That should be enough — the marketplace catalog refresh sees the new version, and reload pulls the matching cache.

**If the new content doesn't show up** (the cache is stuck at the old version), do a forced reinstall:

```
/plugin uninstall claude-skills
/plugin install claude-skills@claude-skills
/reload-plugins
```

## Verifying an update worked

The reload counter (`Reloaded: 1 plugin · 0 skills · 7 agents`) is misleading — don't trust it. Use one of these instead:

**Shell — authoritative ground truth:**

```bash
ls ~/.claude/plugins/cache/claude-skills/claude-skills/*/{skills,agents} 2>/dev/null
```

Shows the version directory and every skill / agent the cache contains. If it matches what's on `main`, you're up to date.

**In-session:**

The skill picker (`/` menu) and the `<system-reminder>` available-skills list include every loaded skill, namespaced as `claude-skills:<name>`. Six of those = all skills loaded. The `coder` agent shows up when you ask Claude to delegate to it.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Skill doesn't auto-trigger | Rephrase the request to match the `description`. If it still doesn't trigger, broaden the description with more trigger phrases. |
| Edits to a `SKILL.md` not taking effect | Run `/reload-plugins`. New skill *directories* may require a session restart. |
| `/plugin install` says "not found" | Run `/plugin marketplace update claude-skills` first to refresh the catalog. |
| Skill runs but a tool is blocked | Add it to `allowed-tools` in the frontmatter. |

---

## Repo layout

```
.claude-plugin/
├── plugin.json         # plugin manifest
└── marketplace.json    # makes this repo its own marketplace
skills/
└── <name>/SKILL.md     # one directory per skill
agents/
└── <name>.md           # one file per agent
CLAUDE.md               # context for Claude when working in this repo
README.md               # this file
```
