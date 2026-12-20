#!/usr/bin/env python3
"""ElevenLabs voice lines and sound effects for a game. Standard library only.

The API key is read from $ELEVENLABS_API_KEY or ~/.config/elevenlabs/api_key. It never goes in a repo,
a command line, a log or a chat.

  eleven.py voices                          list the voices on the account
  eleven.py library <search terms>          search the public Voice Library (usable by id, no need to add first)
  eleven.py audition <out_dir> <voice_id>…  the audition lines in each voice (v3, stability 0.5)
  eleven.py try <out_dir> <voice_id> <model> <stability> [speed]   the plain lines with one model setting
  eleven.py say <out.mp3> <voice_id> <model> <stability> <speed|-> <text>   one take of one line
  eleven.py sfx <out.mp3> <seconds> <description>   one sound effect from a text description
  eleven.py lines <script.json> <out_dir> [id_prefix]   the script's lines, every take; skips files that exist
  eleven.py effects <script.json> <out_dir>  the script's sound effects; skips files that exist
  eleven.py count <script.json>             characters and seconds a full run would spend

script.json:
  {"model": "eleven_v3",
   "voices": {"hero": "<voice_id>", "ghost": "<voice_id>"},
   "lines": [{"id": "hero/locked", "voice": "hero", "text": "Locked.", "takes": 2, "stability": 0.5}],
   "sfx": [{"id": "sfx/door-slam", "text": "a heavy wooden door slams in an empty house", "seconds": 2}]}
An id's slashes become folders under out_dir. Delete a file to retake it.
"""
import json, os, sys, urllib.parse, urllib.request, urllib.error

API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_v3"  # v3 acts bracketed cues like [sighs], [whispers]; v2 takes a speed setting instead

# Tagged lines: how a voice takes v3's acting cues.
AUDITION = [
    ("tired", "[tired] It's locked. [sighs] Of course it's locked."),
    ("quiet", "[quietly] Something's behind this wall. Something old."),
    ("whisper", "[whispers] Someone's on the stairs. [breathing] Don't move."),
]

# Plain lines: punctuation and tags each add a pause, so these keep both sparse.
TRY = [
    ("tired", "It's locked. Right, of course it's locked."),
    ("quiet", "Something's behind this wall, something old."),
    ("whisper", "Someone's on the stairs. Okay, don't move, don't make a sound."),
]


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        p = os.path.expanduser("~/.config/elevenlabs/api_key")
        if not os.path.exists(p):
            sys.exit("No API key. Ask the user to save one to ~/.config/elevenlabs/api_key (chmod 600).")
        k = open(p).read().strip()
    return k


def call(path, body=None):
    req = urllib.request.Request(API + path, method="POST" if body else "GET",
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"{e.code} {path}: {e.read().decode(errors='replace')[:400]}")


def save(out, audio):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(audio)


def speak(voice_id, text, out, stability=0.5, model=MODEL, speed=None):
    settings = {"stability": stability}
    if speed and model != "eleven_v3":
        settings.update(speed=speed, similarity_boost=0.75, style=0.0)
    save(out, call(f"/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                   {"text": text, "model_id": model, "voice_settings": settings}))
    print(f"{os.path.basename(out)}  {len(text)} chars", flush=True)


def effect(out, text, seconds):
    save(out, call("/sound-generation", {"text": text, "duration_seconds": seconds, "prompt_influence": 0.6}))
    print(f"{os.path.basename(out)}  {seconds}s", flush=True)


def main(a):
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "voices":
        for v in json.loads(call("/voices"))["voices"]:
            lab = v.get("labels") or {}
            print(f"{v['voice_id']}  {v['name']:<28} {lab.get('gender','')}, {lab.get('age','')}, "
                  f"{lab.get('accent','')}, {lab.get('description') or lab.get('descriptive','')}")
    elif cmd == "library":
        q = urllib.parse.quote(" ".join(a[1:]))
        for v in json.loads(call(f"/shared-voices?page_size=20&search={q}")).get("voices", []):
            print(f"{v['voice_id']}  {v['name']:<28} {v.get('gender','')}, {v.get('age','')}, "
                  f"{v.get('accent','')}, {v.get('descriptive') or v.get('description','')[:60]}")
    elif cmd == "audition":
        for vid in a[2:]:
            for name, text in AUDITION:
                speak(vid, text, os.path.join(a[1], f"{vid[:8]}-{name}.mp3"))
    elif cmd == "try":
        model, stab = a[3], float(a[4])
        speed = float(a[5]) if len(a) > 5 else None
        tag = f"{model.replace('eleven_', '')}-s{stab}" + (f"-x{speed}" if speed else "")
        for name, text in TRY:
            speak(a[2], text, os.path.join(a[1], f"{tag}-{name}.mp3"), stab, model, speed)
    elif cmd == "say":
        speak(a[2], a[6], a[1], float(a[4]), a[3], None if a[5] == "-" else float(a[5]))
    elif cmd == "sfx":
        effect(a[1], a[3], float(a[2]))
    elif cmd == "lines":
        script = json.load(open(a[1]))
        for ln in script["lines"]:
            if len(a) > 3 and not ln["id"].startswith(a[3]):
                continue
            n = ln.get("takes", 1)
            for t in range(1, n + 1):
                out = os.path.join(a[2], ln["id"] + (f".take{t}" if n > 1 else "") + ".mp3")
                if not os.path.exists(out):
                    speak(script["voices"][ln["voice"]], ln["text"], out, ln.get("stability", 0.5),
                          script.get("model", MODEL), script.get("speed"))
    elif cmd == "effects":
        for fx in json.load(open(a[1])).get("sfx", []):
            out = os.path.join(a[2], fx["id"] + ".mp3")
            if not os.path.exists(out):
                effect(out, fx["text"], fx["seconds"])
    elif cmd == "count":
        script = json.load(open(a[1]))
        chars = sum(len(ln["text"]) * ln.get("takes", 1) for ln in script["lines"])
        secs = sum(fx["seconds"] for fx in script.get("sfx", []))
        print(f"{len(script['lines'])} lines, {chars} characters with takes; "
              f"{len(script.get('sfx', []))} effects, {secs:.0f}s")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
