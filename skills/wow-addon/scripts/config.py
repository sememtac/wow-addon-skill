"""The skill's settings: who the addons are by and where things are on this machine. Kept outside the skill
(so updating the skill never loses them) in ~/.claude/wow-addon.json, or the file WOW_ADDON_CONFIG names.

    python -I config.py show                 the settings (and what's missing)
    python -I config.py set key=value ...    change some (author="Jane Doe" projectsDir=D:/Dev/WoW ...)
    python -I config.py path                 where the file is

Other scripts import load()."""
import json
import os
import sys

FIELDS = {
    # key: (required, default, what it is)
    "author": (True, None, "author name in the TOC, LICENSE and git commits"),
    "email": (True, None, "git commit email (a GitHub no-reply address keeps your real one private)"),
    "githubOwner": (True, None, "GitHub user or organisation the addon repos go under"),
    "projectsDir": (True, None, "folder that holds one project folder per addon"),
    "gameDir": (True, None, "the game flavour's folder, the one holding Interface and WTF (e.g. .../_forever_)"),
    "interface": (False, "16001", "the TOC's ## Interface number (16001 = WoW: Forever)"),
    "uiSourceDir": (False, "", "optional clone of Blizzard's UI source for this flavour (Gethe/wow-ui-source)"),
    "donationUrl": (False, "", "optional donation page (Ko-fi, ...) linked at the end of the CurseForge description"),
}


def path():
    return os.environ.get("WOW_ADDON_CONFIG") or os.path.join(os.path.expanduser("~"), ".claude", "wow-addon.json")


def read():
    p = path()
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def missing(values=None):
    values = read() if values is None else values
    return [k for k, (required, _, _) in FIELDS.items() if required and not values.get(k)]


def load():
    """The settings with defaults filled in; exits with a clear message if a required one isn't set."""
    values = read()
    gaps = missing(values)
    if gaps:
        sys.exit(f"wow-addon settings missing: {', '.join(gaps)}. Set them with: "
                 f"python -I {os.path.abspath(__file__)} set " + " ".join(f"{k}=..." for k in gaps))
    out = {k: (values.get(k) if values.get(k) not in (None, "") else default) for k, (_, default, _) in FIELDS.items()}
    return out


def main(argv):
    if not argv or argv[0] == "show":
        values = read()
        print(f"Settings file: {path()}" + ("" if os.path.exists(path()) else " (not made yet)"))
        for key, (required, default, about) in FIELDS.items():
            value = values.get(key)
            shown = value if value not in (None, "") else (f"(default {default})" if default else "(not set)")
            print(f"  {key:12} {shown}    - {about}{'' if required else ' [optional]'}")
        gaps = missing(values)
        print("Missing: " + ", ".join(gaps) if gaps else "All required settings are set.")
    elif argv[0] == "path":
        print(path())
    elif argv[0] == "set":
        values = read()
        for pair in argv[1:]:
            key, sep, value = pair.partition("=")
            if not sep or key not in FIELDS:
                sys.exit(f"unknown setting {key!r}: one of {', '.join(FIELDS)}")
            values[key] = value.replace("\\", "/")
        os.makedirs(os.path.dirname(path()), exist_ok=True)
        with open(path(), "w", encoding="utf-8") as f:
            json.dump(values, f, indent=2)
            f.write("\n")
        main(["show"])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
