"""Checks the skill end to end without publishing anything: throwaway settings, a throwaway addon from the
scaffold, its own tests, the installer against a fake game folder, the addon list, and (on Windows) the
clipboard script's output. Run from anywhere: python tests/selftest.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, "..", "skills", "wow-addon"))
SCRIPTS = os.path.join(SKILL, "scripts")
WINDOWS = os.name == "nt"
failures = 0


def check(cond, message):
    global failures
    print(("PASS " if cond else "FAIL ") + message)
    if not cond:
        failures += 1
    return cond


def run(args, cwd=None, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


def lua_runner():
    if shutil.which("luajit"):
        return ["luajit"]
    if shutil.which("nvim"):
        return ["nvim", "-l"]
    dev = os.environ.get("DEV_ROOT")
    if dev and os.path.exists(os.path.join(dev, "Editors", "Neovim", "bin", "nvim.exe")):
        return [os.path.join(dev, "Editors", "Neovim", "bin", "nvim.exe"), "-l"]
    return None


def main():
    tmp = tempfile.mkdtemp(prefix="wow-addon-selftest-")
    try:
        projects, game = os.path.join(tmp, "projects"), os.path.join(tmp, "game", "_forever_")
        os.makedirs(projects)
        os.makedirs(os.path.join(game, "Interface", "AddOns"))
        env = dict(os.environ, WOW_ADDON_CONFIG=os.path.join(tmp, "settings.json"))
        py = [sys.executable, "-I"]

        # Settings: missing at first, then set.
        r = run(py + [os.path.join(SCRIPTS, "new_addon.py"), "--name", "SelfTest", "--title", "x", "--notes", "x"], env=env)
        check(r.returncode != 0 and "settings missing" in (r.stdout + r.stderr), "without settings, the scaffold says what's missing")
        r = run(py + [os.path.join(SCRIPTS, "config.py"), "set", "author=Test Author", "email=test@example.invalid",
                      "githubOwner=test-owner", "projectsDir=" + projects, "gameDir=" + game], env=env)
        check(r.returncode == 0 and "All required settings are set." in r.stdout, "config.py set: all required settings set")
        saved = json.load(open(env["WOW_ADDON_CONFIG"], encoding="utf-8"))
        check(saved.get("author") == "Test Author", "the settings file holds them")

        # The scaffold.
        r = run(py + [os.path.join(SCRIPTS, "new_addon.py"), "--name", "SelfTest", "--title", "Self Test",
                      "--notes", "A throwaway addon.", "--slash", "selftest", "--trailer", "Trailer: yes"], env=env)
        addon = os.path.join(projects, "SelfTest")
        check(r.returncode == 0 and os.path.exists(os.path.join(addon, "SelfTest.toc")), "the scaffold made the addon: " + (r.stderr.strip()[-200:] or "ok"))
        leftovers = []
        for folder, _, files in os.walk(addon):
            if ".git" in folder.split(os.sep):
                continue
            for f in files:
                p = os.path.join(folder, f)
                if p.endswith(".tga"):
                    continue
                import re
                if re.search(r"\{\{[A-Z]+\}\}", open(p, encoding="utf-8").read()):  # (not GitHub's ${{ ... }})
                    leftovers.append(os.path.relpath(p, addon))
        check(not leftovers, "no placeholder left in any file " + str(leftovers))
        toc = open(os.path.join(addon, "SelfTest.toc"), encoding="utf-8").read()
        check("## Author: Test Author" in toc and "## Interface: 16001" in toc and "github.com/test-owner/SelfTest" in toc,
              "the TOC carries the settings (author, interface, owner)")
        log = run(["git", "log", "--format=%an <%ae>%n%B", "-1"], cwd=addon).stdout
        check("Test Author <test@example.invalid>" in log and "Trailer: yes" in log, "first commit: the settings' identity and the trailer")
        mode = run(["git", "ls-files", "-s", "tests/run.sh"], cwd=addon).stdout
        check(mode.startswith("100755"), "tests/run.sh committed executable")
        r = run(py + [os.path.join(SCRIPTS, "new_addon.py"), "--name", "SelfTest", "--title", "x", "--notes", "x"], env=env)
        check(r.returncode != 0 and "already exists" in (r.stdout + r.stderr), "an existing folder is refused")
        listing = os.path.join("media", "listing", "curseforge-description.html")
        plain = open(os.path.join(addon, listing), encoding="utf-8").read()
        run(py + [os.path.join(SCRIPTS, "config.py"), "set", "donationUrl=https://ko-fi.com/test"], env=env)
        r = run(py + [os.path.join(SCRIPTS, "new_addon.py"), "--name", "SelfTestTip", "--title", "x", "--notes", "x",
                      "--no-git"], env=env)
        tip = open(os.path.join(projects, "SelfTestTip", listing), encoding="utf-8").read()
        check("Buy me a coffee" not in plain and plain.endswith("</ul>\n")
              and tip.endswith('<h3>Buy me a coffee</h3>\n<p><a href="https://ko-fi.com/test">ko-fi.com/test</a></p>\n'),
              "the description ends with the donation link only when the settings have one")

        # The addon's own tests.
        lua = lua_runner()
        if lua is None:
            print("SKIP the addon's own tests: no luajit or nvim")
        else:
            for suite in sorted(f for f in os.listdir(os.path.join(addon, "tests")) if f.endswith("_test.lua")):
                r = run(lua + ["tests/" + suite], cwd=addon)
                out = (r.stdout + r.stderr).strip().splitlines()
                check(r.returncode == 0 and out and out[-1].startswith("ALL PASSED"), f"the addon's {suite}: {out[-1] if out else '(no output)'}")

        # The installer.
        target = os.path.join(game, "Interface", "AddOns", "SelfTest")
        r = run(py + [os.path.join(SCRIPTS, "install.py"), addon], env=env)
        installed = sorted(os.path.relpath(os.path.join(f, n), target).replace("\\", "/") for f, _, ns in os.walk(target) for n in ns)
        check(installed == ["CHANGELOG.md", "Core.lua", "LICENSE", "SelfTest.toc", "media/icon.tga"],
              "install: what the package ships, into gameDir/Interface/AddOns " + str(installed))
        check("## Version: 0.1.0-dev" in open(os.path.join(target, "SelfTest.toc"), encoding="utf-8").read(), "install: the dev version in the TOC")
        check("FULL CLIENT RESTART" in r.stdout, "install: a first install needs a restart")
        r = run(py + [os.path.join(SCRIPTS, "install.py"), addon], env=env)
        check("Nothing changed." in r.stdout, "install again: nothing changed")
        with open(os.path.join(addon, "Core.lua"), "a", encoding="utf-8") as f:
            f.write("-- edited\n")
        r = run(py + [os.path.join(SCRIPTS, "install.py"), addon], env=env)
        check("/reload" in r.stdout and "RESTART" not in r.stdout, "a Lua edit: /reload is enough")
        r = run(py + [os.path.join(SCRIPTS, "install.py"), addon, "--version", "v0.1.0"], env=env)
        check("/reload" in r.stdout and "RESTART" not in r.stdout, "only the version changed: /reload is enough")
        open(os.path.join(addon, "Extra.lua"), "w").close()
        r = run(py + [os.path.join(SCRIPTS, "install.py"), addon], env=env)
        os.remove(os.path.join(addon, "Extra.lua"))
        r2 = run(py + [os.path.join(SCRIPTS, "install.py"), addon], env=env)
        check("+ Extra.lua" in r.stdout and "- Extra.lua" in r2.stdout and "RESTART" in r2.stdout,
              "a file added then removed: installed, then removed again (restart both times)")

        # The addon list.
        r = run(py + [os.path.join(SCRIPTS, "addons.py")], env=env)
        check("SelfTest" in r.stdout and "Self Test" in r.stdout, "addons.py lists the addon")

        # The clipboard script (Windows): its data, written to a file instead of the clipboard.
        if WINDOWS and shutil.which("powershell"):
            html = os.path.join(tmp, "desc.html")
            with open(html, "w", encoding="utf-8") as f:
                f.write("<!-- note -->\n<p><strong>Café — naïve</strong> &amp; more</p>\n<ul><li>One</li></ul>\n")
            out = os.path.join(tmp, "cf.bin")
            r = run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(SCRIPTS, "clip_html.ps1"),
                     "-Path", html, "-OutFile", out])
            data = open(out, "rb").read() if os.path.exists(out) else b""
            import re
            nums = {k: int(v) for k, v in re.findall(rb"(StartHTML|EndHTML|StartFragment|EndFragment):(\d+)", data[:200])}
            frag = data[nums.get(b"StartFragment", 0):nums.get(b"EndFragment", 0)].decode("utf-8", "replace")
            check(r.returncode == 0 and nums.get(b"EndHTML") == len(data) and frag.startswith("<p>")
                  and "Café — naïve" in frag and "note" not in frag,
                  "clip_html: HTML Format with right byte offsets, non-ASCII intact, the top comment left out")
            for script in ("clip_html.ps1", "set_cf_token.ps1"):
                r = run(["powershell", "-NoProfile", "-Command",
                         "$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$null,[ref]$e); $e.Count"
                         % os.path.join(SCRIPTS, script)])
                check(r.stdout.strip() == "0", f"{script} parses")
        else:
            print("SKIP the clipboard scripts: Windows PowerShell only")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("ALL PASSED" if failures == 0 else f"{failures} FAILURE(S)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
