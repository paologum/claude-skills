---
name: blender-mcp
description: Drives a running Blender from Claude in any project through the `mcp-for-blender` MCP server and its addon: model with Python, look at the viewport from any angle, pull assets from Poly Haven and Sketchfab. Optionally hands the result to Unity, via the Unity MCP's `blender_bridge` (export → import → place → scale in one call) or an exported FBX and `import_model_file`. Covers first-time setup: install Blender, enable the addon persistently, register the server at user scope with telemetry off. Also covers the failure modes: no `mcp__blender__*` tools, Blender killed with the session that launched it, addon not listening, a Unity package that predates the bridge, GLB without glTFast. Use when the user asks "is there a Blender MCP", "connect Claude to Blender", "model this in Blender", "bring this Blender model into Unity", "export from Blender to Unity", "import the .blend", "screenshot Blender", "run this script in Blender", "make a 3D asset for the game", or "set up Blender MCP".
allowed-tools: "Bash(lsof *) Bash(ls *) Bash(git *) Bash(grep *) Bash(uvx *) Bash(which *) Read Grep Glob"
argument-hint: "[status | setup | <what to model or import>]"
---

## Two routes to one Blender

Both talk to the **BlenderMCP addon**: a socket server inside Blender at `127.0.0.1:9876`. It takes one JSON command per connection (`get_scene_info`, `get_object_info`, `get_viewport_screenshot`, `execute_code`).

| Route | Tools | Use it for |
|---|---|---|
| **Blender server** (default, any project) | `mcp__blender__*` from `mcp-for-blender` (formerly `blender-mcp`, ahujasid), registered at user scope | All Blender work: modelling via `execute_blender_code`, `look` from any angle, `get_scene_info`, Poly Haven / Sketchfab / Poly Pizza asset search, AI model generation. Works in every project, Unity or not. |
| **Unity bridge** (add-on, Unity projects only) | `mcp__UnityMCP__blender_bridge` | The last step into Unity: one-call export → import → place → scale, and Blender-vs-Unity comparison shots. Needs the project's own Unity MCP package to be new enough. |

Model with the Blender server. Use the bridge only for the handoff into a Unity scene, and only when its preflight passes. Without it, export a file from Blender and use `import_model_file`. The bridge opens a fresh connection per command, so both routes share one Blender.

## Preflight — run in order, stop at the first failure

1. **Blender tools are loaded.** Look for `mcp__blender__*` in your toolset, deferred tools included; search for them with `ToolSearch` before concluding they're missing. If they are absent, the server isn't registered for this user. Tell the user the one command under **Setup → Blender server** and that Claude Code must restart after it. Don't run `uvx mcp-for-blender` yourself to stand in for the tools.
2. **Blender is running with the addon listening.** `lsof -nP -iTCP:9876 -sTCP:LISTEN`. If nothing is listening, launch Blender **detached**, so it outlives this session's turn: `open -a Blender` on macOS, or `nohup blender >/dev/null 2>&1 &` on Linux. **Never** start Blender as a `run_in_background` task or a foreground Bash call: an interrupt or the end of the task kills it, along with any unsaved work. An addon enabled persistently (see Setup) starts its server when Blender opens. If the port still isn't listening after ~20 s, ask the user to press **Start MCP Server** in the N panel's **MCP for Blender** tab. Don't script Blender's UI with osascript or synthetic input.
3. **Probe.** `mcp__blender__get_scene_info`. Note the object names; later calls take them verbatim.
4. **Unity handoff only (skip otherwise):**
   - Run the session from the Unity project's own folder, so its Unity MCP server talks to that project's Editor. A session started in another repo's worktree routes to that repo's Editors.
   - Check that `mcp__UnityMCP__blender_bridge` is loaded. If not, `mcp__UnityMCP__manage_tools({ action: "activate", group: "asset_gen" })`.
   - `blender_bridge` takes no `unity_instance` argument. Pin the right Editor with `set_active_instance`, matching by project `path`.
   - `blender_bridge({ action: "status" })`. An *Unknown or unsupported command type* error means that project's `com.coplaydev.unity-mcp` predates the bridge (upstream added `Editor/Tools/Blender/BlenderBridgeTool.cs` on 2026-09-02). Fall back to export + `import_model_file`, and propose the package bump as its own change: it moves every tool in the package.

## Setup (once per machine)

Ask the user before installing anything. Then:

1. **Blender 3.0+**: `brew install --cask blender` on macOS, or blender.org on Windows/Linux.
2. **Addon**: `uvx mcp-for-blender install-addon` copies it into Blender's addons folder as `blender_mcp.py`. Or download `addon.py` from github.com/ahujasid/blender-mcp and use *Edit → Preferences → Add-ons → Install…*. Then enable it persistently, so every Blender launch starts the socket with no clicks. Use a headless run, which exits by itself:
   ```
   /Applications/Blender.app/Contents/MacOS/Blender --background --python-expr "import bpy, addon_utils; addon_utils.enable('blender_mcp', default_set=True, persistent=True); bpy.ops.wm.save_userpref()"
   ```
   Drop `--background` and the GUI stays open, tied to whatever started it.
3. **Blender server**: register it once at **user** scope, so every project gets it. Use the absolute `uvx` path, because MCP servers don't inherit your shell `PATH`. Telemetry and the daily update check go off:
   ```
   claude mcp add blender --scope user -e DISABLE_TELEMETRY=true -e BLENDERMCP_NO_UPDATE_CHECK=1 -- /opt/homebrew/bin/uvx mcp-for-blender
   ```
   Get the path from `which uvx`. Don't put it in a project `.mcp.json`: that reaches only sessions started in that repo. Tools bind at session start, so restart Claude Code (or open a new session) after adding it.
4. **Unity panel (optional, bridge only)**: *Window → MCP for Unity → Generative → Blender Bridge* sets host/port (default `127.0.0.1:9876`). It also takes a blender-mcp git checkout, which only `check_updates` / `sync_addon` need. `sync_addon` compares a file named `addon.py`, so after `install-addon` (`blender_mcp.py`) `addon_in_sync: false` is expected, not a fault.

## Workflows

### Inspect
- `mcp__blender__get_scene_info` for structure.
- `mcp__blender__look` to see the result: viewport, camera or set angles; solid, material or rendered shading. Look at the image before describing it.

### Author in Blender
- **Save first.** `execute_blender_code` (and the bridge's `run_python`) run arbitrary Python with no undo checkpoint. Before the first mutation, run `bpy.ops.wm.save_mainfile()` (or `save_as_mainfile(filepath=...)` for an unsaved file).
- **Keep the build in a script file in the repo.** Have each `execute_blender_code` call run or extend that file, so the models can be rebuilt if Blender dies or the scene is lost.
- Work in small steps: one object or modifier stack per call, then `look` to check it. Long scripts time out and leave half-built scenes.
- Name every object you create. Exports and the handoff select by name.
- Print what you need back: the code tools return only stdout.

### Hand off to Unity
**Without the bridge** (any Unity project): export from Blender with `execute_blender_code`. Use `bpy.ops.export_scene.fbx(filepath=..., use_selection=True)`, or `export_scene.gltf` when the project has glTFast. Then `mcp__UnityMCP__import_model_file({ source_path, output_folder, target_size })`.

**With the bridge** (preflight step 4 passed), one call:
```
blender_bridge({
  action: "import_model",
  object_names: ["CardTable"],          // children come along; omit + selection_only for the selection, omit both for the whole scene
  format: "fbx",                          // "glb" needs com.unity.cloud.gltfast in Packages/manifest.json
  output_folder: "Assets/Art/Models/CardTable",
  target_size: 1.2,                       // metres on the largest axis; 0 keeps Blender's scale
  position: [0, 0, 0],
  save_prefab: true
})
```
- **Format.** GLB is the default and keeps PBR, emission and animation, but it needs glTFast. Check `Packages/manifest.json` for `com.unity.cloud.gltfast`. Without glTFast, pass `fbx` and don't add the package unasked.
- **Always pass `output_folder`.** It must sit under the project's art folder (read the project's CLAUDE.md for its `Assets/` layout). Otherwise the import lands in the package's generic generated-assets folder.
- **Rigs and shape keys:** `apply_modifiers: false`. For a rigged FBX, pass `animation_type: "generic"` or `"humanoid"`; with the default `none`, Unity imports no clips.
- `ensure_bloom` / `setup_bloom` change the camera and the global volume. Use them only when the user wants emissive glow, never as a side effect.
- A file already exported, such as a `.fbx` the user dropped in, goes through `mcp__UnityMCP__import_model_file({ source_path, output_folder, target_size })`, which needs no Blender.

### Verify
- `compare_screenshot({ game_object: "<placed name>" })` writes Blender on the left and Unity on the right into one PNG. Read it, and say plainly what differs: materials, scale, orientation (Blender is Z-up, Unity is Y-up, so look for a 90° X tilt), missing textures.
- `mcp__UnityMCP__read_console` for import warnings, e.g. missing textures or a shader that fell back to an error material.
- Save the scene (`manage_scene({ action: "save" })`) and report every new asset path. Commit each new asset **with its `.meta`**.

## Rules

- **Assets need a licence on record.** Poly Haven is CC0. Sketchfab and Poly Pizza models are often CC-BY and need attribution. Before an imported third-party asset ships, record its source URL, author and licence wherever the project keeps art licences. AI-generated models (Hyper3D, Tripo, Meshy, Hunyuan3D) carry each service's own terms. Name the service in the commit.
- **Paid generation needs a yes.** The generators and RenderBoy spend the user's credits. Ask before the first call in a session, with the service and roughly how many calls.
- **Keys stay out of the repo and the chat.** API keys belong in the addon preferences or `BLENDERMCP_*` env vars on the user's machine. Never write one into a project file or echo it back.
- **Keep the socket local.** The addon socket has no authentication, and anyone who can reach it can run Python as the user. Never enable *Allow Remote Connections* or bind it beyond `127.0.0.1` unless the user asks, and then only over an SSH tunnel.
- **Don't fake it.** If Blender isn't reachable, say so and stop. Don't hand-write a `.fbx`/`.obj` or substitute a primitive and call it the model.

## Troubleshooting

| Symptom | Cause → fix |
|---|---|
| No `mcp__blender__*` tools, even after `ToolSearch` | Server not registered at user scope → **Setup → Blender server**, then restart Claude Code. A project `.mcp.json` entry only reaches sessions started in that repo. |
| Blender vanished mid-task (exit 143) | It was launched as a background task or Bash call of a session, and an interrupt killed it → relaunch detached with `open -a Blender`. Rebuild from the repo's build script if the scene was unsaved. |
| `Blender addon not reachable at 127.0.0.1:9876` / connection refused | Blender is closed, or the addon isn't enabled persistently → Setup step 2, or have the user press Start in the N panel. Port mismatch → compare the addon panel's port with `BLENDER_PORT` / the Unity Blender Bridge panel. |
| `blender_bridge` absent from tools | `asset_gen` group inactive → `manage_tools activate asset_gen`. |
| `Unknown or unsupported command type: blender_bridge` | That project's Unity package is older than the bridge → export + `import_model_file` now; bump `com.coplaydev.unity-mcp` in its own change. |
| `Multiple Unity instances are connected` | `set_active_instance` with the full `Name@hash`. |
| Import succeeds, model invisible or huge | Pass `target_size`. Blender exports are often 100× off. |
| GLB import fails or yields an empty asset | No glTFast → re-run with `format: "fbx"`. |
| Timeout on `run_python` | Split the script, or raise `timeout_seconds` for one known-slow op. Check Blender's state with `scene_info` before retrying, because the first attempt may have half-run. |
| Blender UI freezes | A Poly Haven download or heavy op is running on Blender's main thread. Wait, and ask for 1k/2k textures, not 4k+. |
