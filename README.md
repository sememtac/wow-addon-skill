# WoW Addon Workflow for Claude Code

A Claude Code skill for making World of Warcraft addons and putting them out: it starts a new addon with
tests and a release pipeline, installs it into your game while you work on it, and publishes releases to
GitHub and CurseForge with one tag. It writes the CurseForge description for you to paste, too.

It's the workflow behind four WoW: Forever addons - [AutoRunSteer](https://github.com/sememtac/AutoRunSteer),
[Gesture Commands](https://github.com/sememtac/GestureCommands),
[Gamepad Keyboard](https://github.com/sememtac/GamepadKeyboard) and
[FPS Knife](https://github.com/sememtac/FPSKnife) - written down so Claude follows it the same way every
time. It's built around WoW: Forever and works for other flavours by changing one setting.

## What it does

- **Starts an addon:** the TOC, a code skeleton with saved settings and a slash command, MIT license,
  README, changelog, a `media/` folder for every asset, the packager settings, a GitHub Actions workflow
  (tests on every push, a release on every `v*` tag), and a test kit: Lua 5.1 tests against mocks of the
  game's widgets, plus static checks of the TOC, the package and the globals each file reads.
- **Installs into the game** exactly what a release would contain, and tells you whether `/reload` is
  enough or the client needs a restart.
- **Publishes:** makes the GitHub repo, stores your CurseForge API token as the repo's secret straight from
  your clipboard (never shown), and releases by tag - the
  [BigWigs packager](https://github.com/BigWigsMods/packager) builds the zip, makes the GitHub release and
  uploads it to CurseForge.
- **Writes the CurseForge texts:** the description as rich text put on your clipboard (one Ctrl+V in
  CurseForge's editor), plus the summary, categories and links.
- **Knows the traps:** a guide to taint in WoW: Forever's controller UI - the calls that are safe from an
  addon, and the ones that get an addon blocked for the whole session.

## Install

In Claude Code:

```
/plugin marketplace add sememtac/wow-addon-skill
/plugin install wow-addon@wow-addon-skill
```

Or copy `skills/wow-addon` into `~/.claude/skills/`.

## First use

The first time, Claude asks for a few details and saves them in `~/.claude/wow-addon.json` (or wherever
the `WOW_ADDON_CONFIG` environment variable points):

| Setting | Example |
|---|---|
| author | the name in your TOCs and commits |
| email | your GitHub no-reply address, so your real email stays private |
| githubOwner | your GitHub user name |
| projectsDir | where your addon projects live |
| gameDir | the game flavour's folder, e.g. `C:/Program Files (x86)/World of Warcraft/_forever_` |
| interface | `16001` for WoW: Forever; your flavour's number otherwise |
| donationUrl | optional, e.g. your Ko-fi page: new CurseForge descriptions end with "Buy me a coffee" and the link |

## Using it

Just ask, for example:

- "Make a new addon called Mount Roulette that summons a random favourite mount, /mr"
- "Install it so I can try it"
- "Publish it" - then, once you've created the CurseForge project: "The project ID is 1234567, the token's on my clipboard"
- "Write the CurseForge description"
- "Release 1.1.0"

You create the CurseForge project yourself (CurseForge has no way for a tool to do that), and you paste
the description: CurseForge's API token can upload files, but nothing can set a project's description
through it.

## Needs

- [Claude Code](https://code.claude.com), git, the [GitHub CLI](https://cli.github.com) logged in, Python 3
- LuaJIT for the tests, or Neovim (its `nvim -l` runs Lua the same way)
- Windows PowerShell for the two clipboard scripts (token, description). On macOS or Linux the skill
  tells Claude the equivalent commands.

## Checking the skill itself

`python tests/selftest.py` makes a throwaway addon in a temporary folder with throwaway settings, runs
its tests, installs it into a fake game folder, and checks the clipboard script's output - nothing is
pushed anywhere. The same runs on every push to this repository.

## License

MIT
