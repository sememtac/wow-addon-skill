"""Installs an addon from its project folder into the game, the way the packager would ship it: every file
but dotfiles and what .pkgmeta ignores, the TOC's @project-version@ filled in. Files the package no longer
has are removed from the installed copy. Says whether the game needs /reload or a full client restart.

    python -I install.py <project folder> [--version v1.2.0] [--target DIR] [--dry-run]

The version defaults to CHANGELOG.md's top "## X.Y.Z" + "-dev"; the target to the settings' gameDir
(config.py) + Interface/AddOns/<Name>."""
import argparse
import fnmatch
import os
import re
import shutil
import sys

ALWAYS_SKIPPED = {"__pycache__", ".venv", "build", ".release"}


def pkgmeta_ignores(repo):
    path = os.path.join(repo, ".pkgmeta")
    if not os.path.exists(path):
        return []
    out, inside = [], False
    for line in open(path, encoding="utf-8"):
        if re.match(r"^ignore:\s*$", line):
            inside = True
        elif inside and re.match(r"^\s+-\s+", line):
            out.append(re.sub(r"^\s+-\s+", "", line).strip().strip("\"'").rstrip("/"))
        elif inside and line.strip() and not line.startswith((" ", "\t")):
            inside = False
    return out


def ignored(rel, ignores):
    for pattern in ignores:
        if rel == pattern or rel.startswith(pattern + "/") or fnmatch.fnmatch(rel, pattern):
            return True
    return False


def shipped_files(repo, ignores):
    files = []
    for folder, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ALWAYS_SKIPPED]
        for name in names:
            rel = os.path.relpath(os.path.join(folder, name), repo).replace("\\", "/")
            if name.startswith(".") or any(p.startswith(".") for p in rel.split("/")):
                continue
            if not ignored(rel, ignores):
                files.append(rel)
    return sorted(files)


def without_version(toc_bytes):
    return re.sub(rb"(?m)^## Version:.*$", b"", toc_bytes)


def changelog_version(repo):
    path = os.path.join(repo, "CHANGELOG.md")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            m = re.match(r"^##\s+v?(\d+\.\d+\.\d+)", line)
            if m:
                return m.group(1) + "-dev"
    return "dev"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--version", help="the TOC version to write (a release: vX.Y.Z)")
    ap.add_argument("--target", help="install folder (default the game's AddOns/<Name>)")
    ap.add_argument("--dry-run", action="store_true", help="say what would change, change nothing")
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    name = os.path.basename(repo.rstrip("/\\"))
    toc = os.path.join(repo, name + ".toc")
    if not os.path.exists(toc):
        sys.exit(f"no {name}.toc in {repo}: point at the addon's project folder")
    if not a.target:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import config
        a.target = os.path.join(config.load()["gameDir"], "Interface", "AddOns", name)
    target = os.path.abspath(a.target)
    if os.path.basename(target.rstrip("/\\")) != name:
        sys.exit(f"the target folder must be named {name} (the game loads an addon by its folder name)")
    version = a.version or changelog_version(repo)

    files = shipped_files(repo, pkgmeta_ignores(repo))
    existing = set()
    if os.path.isdir(target):
        if os.listdir(target) and not os.path.exists(os.path.join(target, name + ".toc")):
            sys.exit(f"{target} isn't this addon's install (no {name}.toc) - not touching it")
        for folder, _, names in os.walk(target):
            for n in names:
                existing.add(os.path.relpath(os.path.join(folder, n), target).replace("\\", "/"))

    added = [f for f in files if f not in existing]
    removed = sorted(existing - set(files))
    toc_changed = False
    changed = 0
    for rel in files:
        src, dst = os.path.join(repo, rel), os.path.join(target, rel)
        if rel.endswith(".toc"):
            data = open(src, encoding="utf-8").read().replace("@project-version@", version).encode("utf-8")
            old = open(dst, "rb").read() if os.path.exists(dst) else None
            if old is not None and without_version(old) != without_version(data):
                toc_changed = True  # (only the version differing doesn't need a restart)
        else:
            data = open(src, "rb").read()
            old = open(dst, "rb").read() if os.path.exists(dst) else None
        if old == data:
            continue
        changed += 1
        if not a.dry_run:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(data)
    for rel in removed:
        if not a.dry_run:
            os.remove(os.path.join(target, rel))

    verb = "Would install" if a.dry_run else "Installed"
    print(f"{verb} {name} {version} -> {target}: {changed} file(s) written, {len(added)} new, {len(removed)} removed")
    for rel in added:
        print("  + " + rel)
    for rel in removed:
        print("  - " + rel)
    if added or removed or toc_changed:
        print("The game needs a FULL CLIENT RESTART (new / removed files or a changed TOC aren't seen by /reload).")
    elif changed:
        print("In the game: /reload")
    else:
        print("Nothing changed.")


if __name__ == "__main__":
    main()
