"""Lists the addon projects in the settings' projectsDir: folder, title, latest release tag, GitHub repo and
CurseForge project ID (from the TOC's ## X-Curse-Project-ID).

    python -I addons.py"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def main():
    root = config.load()["projectsDir"]
    rows = []
    for name in sorted(os.listdir(root)):
        folder = os.path.join(root, name)
        toc = os.path.join(folder, name + ".toc")
        if not os.path.exists(toc):
            continue
        text = open(toc, encoding="utf-8", errors="replace").read()
        title = (re.search(r"(?m)^## Title:\s*(.+)$", text) or [None, ""])[1].strip()
        cf = (re.search(r"(?m)^## X-Curse-Project-ID:\s*(\d+)", text) or [None, "-"])[1]
        tag = git(folder, "describe", "--tags", "--abbrev=0") or "-"
        remote = git(folder, "remote", "get-url", "origin")
        repo = re.sub(r"^.*github\.com[:/](.+?)(\.git)?$", r"\1", remote) if remote else "(no remote)"
        rows.append((name, title, tag, repo, cf))
    if not rows:
        print(f"No addon projects in {root} (a project folder holds <Name>/<Name>.toc).")
        return
    widths = [max(len(r[i]) for r in rows + [("Folder", "Title", "Release", "GitHub", "CurseForge")]) for i in range(5)]
    for r in [("Folder", "Title", "Release", "GitHub", "CurseForge")] + rows:
        print("  ".join(v.ljust(w) for v, w in zip(r, widths)))


if __name__ == "__main__":
    main()
