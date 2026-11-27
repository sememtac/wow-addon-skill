---
name: wow-addon
description: A workflow for making and publishing World of Warcraft addons (built around WoW Forever, works for other flavours) - from a new addon's first files to a tagged release on GitHub and CurseForge. Use it whenever the user wants to start, build, test, install, release, publish or tag one of their addons, gives a CurseForge project ID or says the API token is on the clipboard, asks for a CurseForge description, summary or listing text, or wants a new version out ("release 1.3", "push it to CurseForge", "make a new addon that..."), even if they don't say "skill". Covers the project layout, media/ assets, tests, installing into the game, in-game checks, the release pipeline, and the taint rules of Forever's controller UI.
---

# WoW addons, from first file to CurseForge

This workflow came out of shipping several WoW: Forever addons (AutoRunSteer, Gesture Commands, Gamepad
Keyboard, FPS Knife). Each step says why it's there, so you can handle what it doesn't cover.

## 0. Settings (first use)

The user's details live outside the skill, in `~/.claude/wow-addon.json` (or the file the environment
variable `WOW_ADDON_CONFIG` names). Check them first:

```
python -I <skill>/scripts/config.py show
```

If something required is missing, ask the user for it and save it with `config.py set key=value ...`:

| Setting | What it is | How to suggest a value |
|---|---|---|
| `author` | name in the TOC, LICENSE and git commits | their usual handle |
| `email` | git commit email | their GitHub no-reply address: `gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"'` |
| `githubOwner` | GitHub user or org for the repos | `gh api user --jq .login` |
| `projectsDir` | folder with one project folder per addon | ask; check it exists |
| `gameDir` | the game flavour's folder, the one holding `Interface` and `WTF` (e.g. `.../World of Warcraft/_forever_`) | ask; check `Interface/AddOns` is inside |
| `interface` | the TOC's `## Interface` (default 16001, WoW: Forever) | other flavours: the client's current Interface number |
| `uiSourceDir` | optional clone of Blizzard's UI source (github.com/Gethe/wow-ui-source, the flavour's branch) | offer to clone it outside the game folder |
| `donationUrl` | optional donation page (Ko-fi, ...), linked under "Buy me a coffee" at the end of each CurseForge description | ask whether they take donations |

Tools the workflow uses: git, the GitHub CLI `gh` (logged in), Python 3, and LuaJIT for the tests -
`luajit`, or Neovim's built-in one (`nvim -l`). The two clipboard scripts are Windows PowerShell; on macOS
or Linux, see "Other systems" at the end.

## Where things are

| What | Where |
|---|---|
| Addon projects (each its own git repo; repo root = the addon folder) | `<projectsDir>/<Name>` |
| The game's copy | `<gameDir>/Interface/AddOns/<Name>` |
| Saved variables / logs | `<gameDir>/WTF/Account/<ACCOUNT>/SavedVariables/<Name>.lua`, `<gameDir>/Logs/taint.log` |
| Blizzard's UI source (read-only reference) | `<uiSourceDir>` |
| This skill's scripts and templates | `scripts/`, `assets/templates/` next to this file |
| The user's existing addons (title, latest tag, repo, CurseForge ID) | `python -I <skill>/scripts/addons.py` |

The repo root must be the addon folder: the release packager needs `.git` at its top. WoW: Forever is the
Mainline UI family with `## Interface: 16001`, game type "camelot"; the packager maps Interface numbers to
the right CurseForge game version (16xxx to "forever").

Addons made before following this skill may differ (an icon at the root, media/ not committed, no static
test). Leave them as they are and align a convention only when you're already changing that part.

## 1. Starting an addon

Agree the folder name, the title players see and the slash command with the user first: renaming later
touches the folder, TOC, saved variables, globals, tests and the GitHub repo. Then run the scaffold - it
writes the files below, makes the git repo and the first commit:

```
python -I <skill>/scripts/new_addon.py --name FPSKnife --title "FPS Knife" --notes "One line for the addon list." --slash knife --trailer "<the commit trailer your instructions give, if any>"
```

`--name` is the folder / TOC / repo name (CamelCase); `--title` what players see; `--slash` the command
without its slash (shells like Git Bash turn a leading `/` into a path). It refuses an existing non-empty
folder. You make the git repo, not the user: `git init -b main` with the settings' `author` and `email` set
repo-locally - never anything else - and every later commit uses them too. `--no-git` writes the files only.

What it makes, and why:

- `<Name>.toc` - `## Interface`, `## Version: @project-version@` (the packager fills it in; the installer
  writes a dev version), `## Author`, `## X-License: MIT`, `## X-Website`, `## IconTexture` pointing at
  `media\icon`, `## SavedVariables`. `## X-Curse-Project-ID` comes later.
- `Core.lua` - a skeleton: settings with defaults, the saved table at ADDON_LOADED, a slash command.
- `media/` - every asset lives here. `media/icon.tga` (a placeholder until the real icon) and anything else
  the addon shows or plays are shipped; `media/listing/` holds what's only for CurseForge and GitHub and is
  never shipped (`.pkgmeta` ignores it). All of media/ is committed except videos and zips.
- `LICENSE` (MIT), `README.md`, `CHANGELOG.md` (uploaded as the release's changelog - `manual-changelog`).
- `.pkgmeta`, `.gitignore`, `.gitattributes` (binary assets, LF shell scripts).
- `.github/workflows/release.yml` - the tests on every push; on a `v*` tag the BigWigs packager builds
  `<Name>-vX.Y.Z-<flavour>.zip`, makes the GitHub release, and uploads to CurseForge when the repo has a
  `CF_API_KEY` secret.
- `tests/` - `run.sh` / `run.ps1` (each suite in its own process), `lib/harness.lua` (checks, loads the
  TOC's files like the game, catches stray globals), `lib/widgets.lua` (mocks of the game's widgets),
  `static_test.lua` (TOC, package, Lua 5.1 syntax, the globals each file reads) and a starter suite.

## 2. Developing

- **Read `references/gamepad-taint.md` before touching anything of Blizzard's** in a Forever addon. In
  Forever's controller UI a single addon write in the wrong place makes the game block the interact button
  or targeting for the whole session; that file lists the safe entry points and the traps.
- **Check Blizzard's source** (`uiSourceDir`) for a frame, template or API before relying on it: a flavour
  loads some files only for its game type (each `.toc`'s `AllowLoadGameType` / `ExcludeLoadGameType`), and
  Lua errors are hidden in game by default.
- **Tests:** `bash tests/run.sh` (or `tests/run.ps1`). Add behaviour checks as you build; model the game's
  behaviour faithfully in the mocks (a lenient mock makes the test lie); add every global the code reads to
  `static_test.lua`'s known list - a name it flags is usually a typo or a local left in another file. For
  risky logic, prove a test catches its removal: change the line, see a suite fail, restore it, and check
  `git diff` afterwards (on Windows a file can be held for a moment and the restore missed).
- **More than one file:** share state through the addon table (`local ADDON_NAME, ns = ...`), import what a
  file uses as locals at its top, and never copy changeable state into a file-level local (it keeps the old
  value). Lua 5.1 allows 200 locals per function, the file's main chunk included, and 60 upvalues per
  function - split before getting near them.
- **Install** into the game: `python -I <skill>/scripts/install.py <projectsDir>/<Name>`. It copies what the
  packager would ship, writes `## Version: X.Y.Z-dev` (from CHANGELOG's top section), removes files the
  package no longer has, and says whether the game needs `/reload` (Lua changes) or a **full client
  restart** (new or removed files, or a TOC change beyond its version - `/reload` doesn't see those).
- **Before an in-game test**, have the user type `/console scriptErrors 1` (Lua errors are hidden
  otherwise), and `/console taintLog 1` when it touches Blizzard's UI. Both reset when the client restarts.
  `taint.log` starts over on every UI load, so read it before anyone types `/reload`. "Interface action
  failed because of an AddOn" shows once per session and doesn't name the addon.
- Give the user a short in-game checklist of what changed, riskiest first; keep a test plan in the README.

## 3. Publishing for the first time

Only when the user asks to publish. In order:

1. **GitHub** - you make it:
   `gh repo create <githubOwner>/<Name> --public --source . --push --description "<one line>"`,
   then check the first workflow run passed (`gh run list`, `gh run view <id> --json conclusion` - the exit
   code of `gh run watch` isn't reliable).
2. **Listing material in `media/listing/`**, committed (the description shows images from GitHub):
   - `logo-512.png` (the CurseForge avatar) and the icon's source art; `media/icon.tga` is made from it
     (64x64 or 128x128, uncompressed 32-bit TGA - Pillow in a virtual environment if needed).
   - screenshots `01-....jpg`... - CurseForge refuses images over 2 MB; blur other players' names and chat.
   - an optional banner (`banner-1280x640.png`); a demo video stays local (.gitignore'd) - link it instead.
   - `curseforge.md` - name, 2-3 summaries under 120 characters, categories, license, links, images.
   - `curseforge-description.html` - the description (see "Texts for CurseForge").
3. **The user makes the CurseForge project** (only they can) and gives you its **project ID**. Ask them
   not to upload a file there: the tag pipeline uploads the first file, and an upload by hand becomes a
   duplicate (if they did upload, don't tag the same version). Don't ask whether the Files tab is empty -
   its default filters hide files still under review.
4. Add `## X-Curse-Project-ID: <id>` to the TOC; commit; push.
5. **The token:** the user copies their CurseForge API token (curseforge.com, account settings, API tokens)
   to the clipboard. Run
   `powershell -NoProfile -ExecutionPolicy Bypass -File <skill>/scripts/set_cf_token.ps1 -Repo <owner>/<Name>`.
   It checks the clipboard holds a token-shaped value, hands it to `gh secret set CF_API_KEY` on stdin -
   never printed, never on a command line, never in a file - clears the clipboard and lists the repo's
   secrets. Don't read, show or log the token any other way.
6. Release v1.0.0 as in section 4.

## 4. Releasing a version

Only with the user's go-ahead (after their in-game check, or their explicit OK).

1. `CHANGELOG.md`: a `## X.Y.Z` section at the top, written for players - what changed, fixes as
   "Fixed: ...". Semver: fixes bump the patch, features the minor.
2. Tests pass; commit; `git push origin main`; wait for that run to pass.
3. **Dry-run the packager** before the first tag, and whenever `.pkgmeta` or the files changed - the same
   script CI runs, without the upload or the zip (Git Bash has no `zip`), from the repo root:
   `gh api -H "Accept: application/vnd.github.raw" "repos/BigWigsMods/packager/contents/release.sh?ref=v2" > <temp>/release.sh`,
   then `bash <temp>/release.sh -d -z -l -t "$PWD" -r "$PWD/.release"`. Its "Copying / Ignoring" lines and
   `.release/<Name>/` show exactly what will ship; delete `.release/` afterwards. It leaves out files git
   doesn't track yet (CI never sees them either), so commit or `git add` new files first.
4. `git tag -a vX.Y.Z -m "<Title> X.Y.Z"` and `git push origin vX.Y.Z`. The tag name sets the release type:
   one containing `beta` (`v1.1.0-beta1`) becomes a Beta file on CurseForge and a GitHub pre-release, `alpha`
   likewise; anything else is a Release. GitHub's `/releases/latest` link skips pre-releases.
5. Watch the release run: its log shows the zip and CurseForge's "Success!"
   (`gh run view <id> --log | grep -E "Uploading|Success"`), and `gh release view vX.Y.Z` lists the zip.
   Skim the packager's "Copying / Ignoring" lines: tests, README and `media/listing` must be ignored.
6. Install the release into the game (`install.py <projectsDir>/<Name> --version vX.Y.Z`) so the user runs
   what players get.
7. If features changed, update `media/listing/curseforge-description.html` and put it on the clipboard
   (below) - the pipeline uploads files and the changelog, never the description.
8. New CurseForge files are "Under Review" for a while before players see them. A new project isn't public
   until a moderator approves it (its page shows 404 until then); the URL's slug, for the README, is in the
   author console's Project Page link (`https://authors.curseforge.com/#/projects/<id>`).

## Texts for CurseForge (rich text)

CurseForge's API token can upload files but has no way to edit a project's description, so the description
reaches CurseForge by paste:

- Write `media/listing/curseforge-description.html`: an HTML fragment (`<p>`, `<h3>`, `<ul>`, `<strong>`,
  `<code>`, `<table>`, `<img>`, `<a>`), no `<html>`/`<body>`, styles or scripts. Shape: a screenshot or
  banner (`https://raw.githubusercontent.com/<owner>/<Name>/main/media/listing/<file>`, pushed first), a bold
  one-line pitch and two sentences, the video link if any, then **What it does**, **How to use it**,
  **Options**, **Notes** (limits, what it won't do and why), **Links** (source, issues), and last
  **Buy me a coffee** with the `donationUrl` link when the settings have one - the address as the link's
  text, the same footer on every addon.
- Saving in CurseForge's editor adds `rel="nofollow"` to links (they open through its "leave CurseForge"
  page) and drops table attributes such as `border`; its own styles draw the tables, so they look the same.
- Put it on the clipboard as rich text:
  `powershell -NoProfile -ExecutionPolicy Bypass -File <skill>/scripts/clip_html.ps1 -Path media/listing/curseforge-description.html`
  and tell the user: in the project's Description editor, select all, Ctrl+V.
- Short fields (summary, categories) go in `curseforge.md` as plain lines to copy.
- Voice: plain and concrete, for players - what it does and how to use it; no hype, no internals. Don't
  name trademarks the addon doesn't use.

## Keeping it consistent

- Every asset in `media/`; listing-only ones in `media/listing/`.
- The released zip holds the TOC's files, `media/` (minus `listing`), LICENSE, CHANGELOG and any CREDITS -
  nothing else. Check after each release.
- Third-party art and sounds: only CC0 or permissive licenses, read at the source; credit them in
  `CREDITS.txt`; never commit or publish anything whose license forbids it, even for the listing (offer a
  lookalike instead).
- When a convention here changes for the user, update the skill so the next addon starts from it.

## Other systems (macOS, Linux)

The scripts are Python except the two clipboard ones:

- **Token:** macOS `printf %s "$(pbpaste)" | gh secret set CF_API_KEY --repo <owner>/<Name>` then
  `pbcopy < /dev/null`; Linux the same with `xclip -o -selection clipboard` (or `wl-paste`). Check the
  value is token-shaped without printing it, and never put it on a command line.
- **Description:** open `curseforge-description.html` in a browser, select all, copy - the browser copies
  it as rich text - and paste into CurseForge.
