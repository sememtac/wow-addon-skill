"""Starts a WoW addon from the skill's templates: the files, a placeholder icon, and a git repo with the
author identity from the settings (config.py) and a first commit.

    python -I new_addon.py --name FPSKnife --title "FPS Knife" --notes "One line for the addon list." --slash knife
        [--sv FPSKnifeDB] [--root DIR] [--trailer "Co-Authored-By: ..."] [--no-git]

Placeholders filled in the templates: {{NAME}} {{TITLE}} {{NOTES}} {{SLASH}} {{SLASHKEY}} {{SV}} {{YEAR}}
{{AUTHOR}} {{OWNER}} {{INTERFACE}} {{DONATION}}; __NAME__ / __LOWER__ in file names."""
import argparse
import datetime
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "..", "assets", "templates")
sys.path.insert(0, HERE)
import config  # noqa: E402


def placeholder_icon(path, size=64):
    """A plain icon to show in the addon list until the real art: a dark tile with a light ring. 32-bit
    uncompressed TGA, top-left origin (what the game reads for IconTexture)."""
    pixels = bytearray()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if size * 0.30 <= d <= size * 0.40:
                b, g, r = 0xE0, 0xD8, 0xC8  # the ring
            else:
                t = y / (size - 1)
                b, g, r = int(0x60 - 0x30 * t), int(0x30 - 0x18 * t), int(0x40 - 0x20 * t)
            pixels += bytes((b, g, r, 0xFF))
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, size, size, 32, 0x28)
    with open(path, "wb") as f:
        f.write(header + bytes(pixels))


def donation_html(url):
    """The description's last section when the settings have a donation page; nothing otherwise. The link
    text is the address itself, so it reads right wherever CurseForge shows it."""
    if not url:
        return ""
    shown = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
    return f'\n<h3>Buy me a coffee</h3>\n<p><a href="{url}">{shown}</a></p>\n'


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="folder / TOC / repo name, CamelCase (FPSKnife)")
    ap.add_argument("--title", required=True, help="what players see (FPS Knife)")
    ap.add_argument("--notes", required=True, help="one line for the addon list and the README")
    ap.add_argument("--slash", help="slash command without its slash: knife for /knife (default: the name in lower case)")
    ap.add_argument("--sv", help="saved variables name (default <Name>DB)")
    ap.add_argument("--root", help="where addon projects live (default: the settings' projectsDir)")
    ap.add_argument("--trailer", default="", help="a line to end the first commit's message with")
    ap.add_argument("--no-git", action="store_true", help="files only (a dry run)")
    a = ap.parse_args()
    settings = config.load()
    root = a.root or settings["projectsDir"]

    if not re.fullmatch(r"[A-Z][A-Za-z0-9]+", a.name):
        sys.exit("--name: CamelCase letters and digits only (it's the folder, TOC and repo name)")
    slash = "/" + (a.slash or a.name.lower()).lstrip("/")
    if not re.fullmatch(r"/[a-z0-9]+", slash):
        sys.exit("--slash: lower-case letters or digits, without the slash (knife for /knife) - Git Bash turns "
                 "a leading / into a Windows path")
    values = {
        "NAME": a.name, "TITLE": a.title, "NOTES": a.notes, "SLASH": slash,
        "SLASHKEY": re.sub(r"[^A-Z0-9]", "", a.name.upper()), "SV": a.sv or a.name + "DB",
        "YEAR": str(datetime.date.today().year), "AUTHOR": settings["author"], "OWNER": settings["githubOwner"],
        "INTERFACE": settings["interface"], "DONATION": donation_html(settings["donationUrl"]),
    }
    target = os.path.join(root, a.name)
    if os.path.isdir(target) and os.listdir(target):
        sys.exit(f"{target} already exists and isn't empty - pick another name, or work in that folder")

    written = []
    for folder, _, files in os.walk(TEMPLATES):
        for file in files:
            src = os.path.join(folder, file)
            rel = os.path.relpath(src, TEMPLATES).replace("__NAME__", a.name).replace("__LOWER__", a.name.lower())
            dst = os.path.join(target, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            text = open(src, encoding="utf-8").read()
            for key, value in values.items():
                text = text.replace("{{" + key + "}}", value)
            left = re.findall(r"\{\{[A-Z]+\}\}", text)
            if left:
                sys.exit(f"{rel}: unknown placeholder {left[0]}")
            with open(dst, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            written.append(rel.replace("\\", "/"))
    placeholder_icon(os.path.join(target, "media", "icon.tga"))
    written.append("media/icon.tga")

    if not a.no_git:
        git(target, "init", "-q", "-b", "main")
        git(target, "config", "user.name", settings["author"])
        git(target, "config", "user.email", settings["email"])
        git(target, "config", "core.autocrlf", "false")  # (files stay LF, as committed and as installed)
        git(target, "add", "-A")
        git(target, "update-index", "--chmod=+x", "tests/run.sh")  # (Windows doesn't record it; CI runs it)
        message = f"First files: {a.title} - skeleton, tests, release workflow"
        if a.trailer:
            message += "\n\n" + a.trailer
        git(target, "commit", "-q", "-m", message)

    print(f"Made {target}:")
    for rel in sorted(written):
        print("  " + rel)
    print("Next: bash tests/run.sh, then build the addon; install with scripts/install.py.")


if __name__ == "__main__":
    main()
