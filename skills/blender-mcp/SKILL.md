---
name: blender-mcp
description: Drives a running Blender from Claude through the BlenderMCP addon, and hands Blender models to Unity in one call — inspect the Blender scene, screenshot the viewport, run Python in Blender, then export → import → place → scale the result into the open Unity scene via the Unity MCP's `blender_bridge` tool (FBX or GLB), and compare Blender vs Unity side by side. Also covers first-time setup (install Blender and the addon, enable the `asset_gen` tool group, optional standalone `mcp-for-blender` server) and the failure modes (addon not listening, `blender_bridge` missing because the Unity package predates it, GLB without glTFast, wrong Editor pinned). Use when the user asks "is there a Blender MCP", "connect Claude to Blender", "model this in Blender", "bring this Blender model into Unity", "export from Blender to Unity", "import the .blend", "screenshot Blender", "run this script in Blender", "make a 3D asset for the game", or "set up Blender MCP".
allowed-tools: "Bash(lsof *) Bash(ls *) Bash(git *) Bash(grep *) Bash(uvx *) Bash(which *) Read Grep Glob"
argument-hint: "[status | setup | <what to model or import>]"
---

## Two routes to one Blender

Both talk to the **BlenderMCP addon**: a socket server inside Blender at `127.0.0.1:9876`. It takes one JSON command per connection (`get_scene_info`, `get_object_info`, `get_viewport_screenshot`, `execute_code`).

| Route | Tools | Use it for |
|---|---|---|
| **Unity bridge** (default in a Unity project) | `mcp__UnityMCP__blender_bridge` | Anything that ends up in Unity: one-call export → import → place → scale, side-by-side fidelity shots, plus scene info, viewport screenshots and Python in Blender. No extra MCP server needed. |
| **Standalone Blender server** (optional) | `mcp__blender__*` from `mcp-for-blender` (formerly `blender-mcp`, ahujasid) | Blender-native authoring the bridge lacks: multi-angle `look`, Poly Haven / Sketchfab / Poly Pizza asset search, AI model generation (Hyper3D, Hunyuan3D, Tripo, Meshy). |

The bridge opens a fresh connection per command, so both routes can share one Blender. Default to the bridge. Reach for the standalone server only when the task needs one of its extras.

## Preflight — run in order, stop at the first failure

1. **Unity side has the tool.** Check that `mcp__UnityMCP__blender_bridge` is in your toolset. If it isn't, call `mcp__UnityMCP__manage_tools({ action: "activate", group: "asset_gen" })`. The tool is registered with `AutoRegister = false` in that group.
2. **Route to the right Editor.** `blender_bridge` takes no `unity_instance` argument. If several Editors are connected, pin yours with `mcp__UnityMCP__set_active_instance`, matching by project `path`, not name.
3. **Probe.** Call `blender_bridge({ action: "status" })` and read `data`:
   - `blender_installed: false` → go to **Setup**.
   - `blender_reachable: false` → Blender is closed or the addon isn't listening. Check `lsof -nP -iTCP:9876 -sTCP:LISTEN`. If nothing is listening, ask the user to open Blender, press **N** in the 3D viewport, open the **MCP for Blender** tab (or **BlenderMCP** on older addons) and press **Start MCP Server** / **Connect to MCP server**. That button is the one step only the user can do. Don't script Blender's UI with osascript or synthetic input.
   - An error like *unknown command* or *no handler* means the server advertises `blender_bridge` but the Unity package predates it. The handler lives at `Editor/Tools/Blender/BlenderBridgeTool.cs`. Check with `ls Library/PackageCache/com.coplaydev.unity-mcp@*/Editor/Tools/Blender`. Upstream added it in Sep 2026, so bump the package's lock hash (Package Manager, or `manage_packages`). Ship that bump as its own change: it moves every tool in the package, not just this one.
4. **Scene sanity.** `blender_bridge({ action: "scene_info" })`. Note the object names: `import_model` and `object_info` take them verbatim.

## Setup (once per machine)

Ask the user before installing anything. Then:

1. **Blender 3.0+**: `brew install --cask blender` on macOS, or blender.org on Windows/Linux.
2. **Addon**: `uvx mcp-for-blender install-addon`, which copies it into Blender's addons folder. Or download `addon.py` from github.com/ahujasid/blender-mcp and use *Edit → Preferences → Add-ons → Install…*. Enable **Interface: MCP for Blender**, then start the server from the N panel.
3. **Unity panel (optional)**: *Window → MCP for Unity → Generative → Blender Bridge* sets host/port (default `127.0.0.1:9876`). It also takes the path of a local blender-mcp git checkout. That path unlocks only `check_updates` and `sync_addon`; no other action needs it. `sync_addon` compares an installed file named `addon.py`. An addon installed by `uvx mcp-for-blender install-addon` lands as `blender_mcp.py`, so `addon_in_sync: false` is expected there and not a fault.
4. **Standalone server (optional)**: register it at **user** scope with telemetry off:
   ```
   claude mcp add blender --scope user -e DISABLE_TELEMETRY=true -- uvx mcp-for-blender
   ```
   Don't add it to a project `.mcp.json` that many worktrees and background agents load. Each session would spawn it and see its tools even when Blender is closed. The server binds its tools at session start, so restart Claude Code after adding it.

## Workflows

### Inspect
- `scene_info` and `object_info({ object_name })` for structure.
- `screenshot({ max_size: 1000 })` writes a PNG under `Library/BlenderBridge/` and returns the path. Read the image before describing it. Pass `output_folder` only when the image should become a project asset.

### Author in Blender
- **Save first.** `run_python` and `execute_blender_code` run arbitrary Python with no undo checkpoint. Before the first mutation, run `bpy.ops.wm.save_mainfile()` (or `save_as_mainfile(filepath=...)` for an unsaved file).
- Work in small steps: one object or modifier stack per call, then `screenshot` to check it. Long scripts hit the default 180 s timeout and leave half-built scenes. Raise `timeout_seconds` only for known-slow operations such as boolean modifiers or bakes.
- Name every object you create. The handoff selects by name.
- Print what you need back: `run_python` returns only stdout.

### Hand off to Unity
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
| `Blender addon not reachable at 127.0.0.1:9876` | Blender is closed or the server isn't started → have the user press Start in the N panel. Port mismatch → compare the addon panel's port with the Unity Blender Bridge panel. |
| `blender_bridge` absent from tools | `asset_gen` group inactive → `manage_tools activate asset_gen`. |
| Advertised but every call errors as unknown | Unity package older than the bridge → bump the `com.coplaydev.unity-mcp` lock hash in its own change. |
| `Multiple Unity instances are connected` | `set_active_instance` with the full `Name@hash`. |
| Import succeeds, model invisible or huge | Pass `target_size`. Blender exports are often 100× off. |
| GLB import fails or yields an empty asset | No glTFast → re-run with `format: "fbx"`. |
| Timeout on `run_python` | Split the script, or raise `timeout_seconds` for one known-slow op. Check Blender's state with `scene_info` before retrying, because the first attempt may have half-run. |
| Blender UI freezes | A Poly Haven download or heavy op is running on Blender's main thread. Wait, and ask for 1k/2k textures, not 4k+. |
