---
name: elevenlabs-voice
description: Makes game voice lines and sound effects with ElevenLabs, the way it was worked out on The Vale House. Covers key setup with the key kept out of every repo, picking voices (account voices and the public Voice Library by id), model and stability settings, a script.json that holds the cast and every line, auditions the user picks from, credit estimates before a full run, and getting the files into Unity. Also covers the direction feedback that made lines sound human, not AI-read, and how few lines to voice. Bundles eleven.py, a standard-library CLI. Use when the user says "use ElevenLabs", "generate voice lines", "voice this character", "audition voices", "make a scream / creak / door slam sound", "the voices sound too AI", "add voice acting", or "set up the ElevenLabs key".
allowed-tools: "Bash(python3 *) Bash(ls *) Bash(ffmpeg *) Bash(afplay *) Bash(git *) Bash(grep *) Read Write Edit"
argument-hint: "[setup | audition <voices> | lines <script.json> | sfx <description>]"
---

## The tool

`eleven.py` sits beside this file: `python3 <this skill's base directory>/eleven.py`. It needs no packages and has no state. Run it with no arguments for its commands. Copy it into a project only if the project wants to own it (`Tools/Voice/` in The Vale House).

## The key: never in a repo, a command, a log or a chat

- The tool reads `$ELEVENLABS_API_KEY`, else `~/.config/elevenlabs/api_key`.
- **The user makes and saves the key, not Claude.** If it's missing, tell them to:
  1. create one at elevenlabs.io → Developers → API keys (text-to-speech, sound effects and voices read are enough);
  2. save it with their editor to `~/.config/elevenlabs/api_key`;
  3. run `chmod 600 ~/.config/elevenlabs/api_key`.
- Never `cat`, `echo`, print or paste the key. Never pass it as an argument. Never write it into `.env`, `script.json`, CI or a commit. One file on one machine serves every repo there.
- To prove a repo is clean without showing the key, list matching files only:
  ```
  grep -rlF -f ~/.config/elevenlabs/api_key <repo>
  git -C <repo> log -p --all | grep -cF -f ~/.config/elevenlabs/api_key
  ```
  Both must find nothing, and the second must print 0. Also run `grep -rIlE 'sk_[0-9a-f]{40,}' <repo>` for any ElevenLabs-shaped key.
- **Commercial use needs a paid plan.** Free-tier audio needs attribution and can't be used commercially. Check the plan with the user before shipping generated audio in a game; don't assume it.

## Choosing voices

1. `eleven.py voices` lists the account's voices. `eleven.py library old woman british` searches the public Voice Library. Library voices work straight from their id, with no need to add them to the account first.
2. `eleven.py audition <dir> <id> <id> …` says three short lines in each voice. Send the files to the user (SendUserFile) and let them pick. Never pick the cast for them.
3. For a voice they like but whose delivery is off, try settings with `eleven.py try <dir> <id> <model> <stability> [speed]`, then `say` for one exact line.
4. A monster or ghost that speaks works best in a **stolen voice**: the other player's character's voice, or a family member's, with plain text. A "creepy voice" from the library sounds like a cartoon.

## Settings that sounded human

These were reached over several rounds of the user's feedback. Start here, not at the defaults.

| Setting | Use | Why |
|---|---|---|
| Model | `eleven_v3` | The most natural, and it acts cues like `[whispers]`, `[sighs]`, `[tired]` |
| Stability | 0.5 | 0.0 drifts and overacts; 1.0 goes flat and robotic |
| Speed | 1.0, normal | Slowed lines read as AI. v3 has no speed setting; `eleven_multilingual_v2` does, but sounds flatter |
| Takes | 2 per line | v3 sometimes gives an odd take; pick the better one rather than re-prompting |
| Post-processing | None, beyond what the game's audio does | Reverb, pitch or slow-down made it worse ("too post-processed") |

**How to write lines**
- Write them the way people mutter: short, flat, a little tired. Use contractions, and leave out speechy openers like "Okay, so…".
- Each `[tag]`, comma, ellipsis and full stop adds a pause. Keep them sparse. A wall of tags is what sounds AI-read.
- Nonchalant or sad beats cheerful. Every first draft came out "too happy".

**How many lines to voice**
- Voice only the turning points, such as first arrival, the first scare, a death or the ending. Keep everything else as captions; too many voices ruined the atmosphere.
- Background speech (NPCs talking in another room) should be few, short and muffled, never on top of each other.
- Keep the captions even when a line is spoken.

## script.json, the single source

Keep the cast and every line in one file (format in `eleven.py`'s header). Each line carries:
- `id`: its file path;
- `voice`: a key into `voices`;
- `text`;
- optionally `takes` and `stability`;
- for the game, the caption or trigger it plays on (any extra fields are ignored by the tool).

1. **Estimate first:** run `eleven.py count script.json`, and tell the user the character total against their plan's monthly credits before a full run. One character is about one credit on v3. Sound effects bill by length.
2. **Generate:** run `eleven.py lines script.json <out>` (an `id_prefix` limits it to one voice or scene). It skips files that already exist, so re-runs only fill gaps. Delete a file to retake it.
3. **Effects:** run `eleven.py effects script.json <out>`. Describe the sound physically, e.g. "a heavy oak door slams in an empty stone hallway, short tail". Name no game or film. Usual lengths are 1–4 s.
4. Run long batches in the background. Each line takes a few seconds.

## Into Unity

- Commit the generated `.mp3`s under the project, e.g. `Assets/Audio/Voice/<voice>/<line>.mp3`, with `script.json` beside the tool. Unity imports MP3 as-is; set long lines to Streaming and short ones to Decompress On Load.
- Load them through one bank, a ScriptableObject or Resources folder built from `script.json`, keyed by line id. Don't hand-wire clips to components.
- Play a spoken line through the same path as its caption, so the two can't drift apart.
- A PR that adds or changes audio needs a clip **with sound** in its description, if the repo asks for video proof.

## Don't

- Don't clone a real person's voice, or a voice-clone of anyone who hasn't agreed.
- Don't generate a recognisable copy of a known character, actor or game's voice.
- Don't regenerate the whole script to fix one line. Delete that file and re-run `lines`.
- Don't keep audition and test takes in the repo: they live in the session scratchpad.
