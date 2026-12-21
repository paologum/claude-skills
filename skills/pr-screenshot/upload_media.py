#!/usr/bin/env python3
"""Upload PR media to a repo's hidden attachment releases, rolling over when one fills.

GitHub caps a release at 1000 assets, and `gh attach --strategy release-asset`
always writes to `_gh-attach-assets`, so once that release is full every upload
fails. This script writes to the first of `_gh-attach-assets`,
`_gh-attach-assets-2`, `_gh-attach-assets-3`, ... with room for the files, and
creates the next release when they are all full. Old links keep working because
nothing moves.

Usage:
  upload_media.py --repo owner/name FILE [FILE ...] [--clobber] [--format url|markdown]

Prints one line per file: the download URL (or `![name](url)` with
--format markdown). Without --clobber, a name already in the chosen release gets
a short random suffix instead of replacing the file another PR may link to.
Needs only the `gh` CLI, logged in with write access to the repo.
"""
import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile

BASE_TAG = "_gh-attach-assets"
CAP = 1000  # GitHub's per-release asset limit
NOTES = ("Hidden release used as storage for images and videos linked from issues "
         "and pull requests. Do not delete it or its assets: that breaks the links.")


def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} failed: {r.stderr.strip()}")
    return r


def tag_for(n):
    return BASE_TAG if n == 1 else f"{BASE_TAG}-{n}"


def asset_names(repo, tag):
    """Asset names in the release, or None if the release doesn't exist."""
    r = gh("release", "view", tag, "--repo", repo, "--json", "assets", check=False)
    if r.returncode != 0:
        if "not found" in r.stderr.lower() or "404" in r.stderr:
            return None
        sys.exit(f"gh release view {tag} failed: {r.stderr.strip()}")
    return {a["name"] for a in json.loads(r.stdout)["assets"]}


def pick_release(repo, need):
    n = 1
    while True:
        tag = tag_for(n)
        names = asset_names(repo, tag)
        if names is None:
            gh("release", "create", tag, "--repo", repo, "--prerelease",
               "--title", f"gh-attach attachments {n}", "--notes", NOTES)
            return tag, set()
        if len(names) + need <= CAP:
            return tag, names
        n += 1


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--clobber", action="store_true",
                   help="replace a same-named asset instead of renaming the upload")
    p.add_argument("--format", choices=["url", "markdown"], default="url")
    p.add_argument("files", nargs="+")
    a = p.parse_args()

    for f in a.files:
        if not os.path.isfile(f) or os.path.getsize(f) == 0:
            sys.exit(f"missing or empty file: {f}")

    tag, names = pick_release(a.repo, len(a.files))
    for f in a.files:
        name = os.path.basename(f)
        src = f
        renamed = name in names and not a.clobber
        if renamed:
            # gh uploads under the file's own name, so copy to the new one.
            stem, ext = os.path.splitext(name)
            name = f"{stem}-{secrets.token_hex(3)}{ext}"
            src = os.path.join(tempfile.mkdtemp(), name)
            shutil.copyfile(f, src)
        args = ["release", "upload", tag, src, "--repo", a.repo]
        if a.clobber:
            args.append("--clobber")
        gh(*args)
        if renamed:
            shutil.rmtree(os.path.dirname(src))
        names.add(name)
        url = f"https://github.com/{a.repo}/releases/download/{tag}/{name}"
        print(f"![{name}]({url})" if a.format == "markdown" else url)


if __name__ == "__main__":
    main()
