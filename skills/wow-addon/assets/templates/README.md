# {{TITLE}}

{{NOTES}}

For World of Warcraft (Interface {{INTERFACE}}).

## Using it

`{{SLASH}}` - says whether it's on; `{{SLASH}} on` / `{{SLASH}} off`.

## How it works

(What it hooks or listens to, and why it's safe to - the Blizzard code it relies on, and what it never
touches.)

## Tests

`tests/run.sh` (or `tests/run.ps1`; luajit, or Neovim's `nvim -l`) from the repo root runs each suite in its
own process. `static`: the TOC, the package, every file valid Lua 5.1 and reading only the globals it means
to. The other suites: the addon's behaviour against mocks of the game's widgets. Only the game can confirm:

- [ ] It loads with no Lua error (`/console scriptErrors 1` first).
- [ ] `{{SLASH}}` answers; `{{SLASH}} off` / `on` stick across `/reload`.
