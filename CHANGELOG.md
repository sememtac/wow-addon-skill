# WoW Addon Workflow

## 1.1.0

- Releasing: dry-run the packager locally before the first tag (and after changing `.pkgmeta` or the
  files) to see exactly what the zip will hold; it leaves out files git doesn't track yet.
- Releasing: the tag name sets the release type (`beta` or `alpha` in it, otherwise Release), and GitHub's
  latest-release link skips pre-releases.
- A new CurseForge project's page shows 404 until a moderator approves it; where to find its URL meanwhile.

## 1.0.0

- First release: the `wow-addon` skill - settings, a new-addon scaffold (TOC, skeleton, tests, release
  workflow, CurseForge texts), an installer, the CurseForge token and rich-text description scripts, and
  the controller-UI taint guide for WoW: Forever.
