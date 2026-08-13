# Changelog

All notable changes to this plugin are documented here. The version numbers
below match `version` in `.claude-plugin/plugin.json` and the marketplace entry —
users only receive an update when that string changes.

## 1.0.0

Initial release.

- `gauntlet-loop` skill: turns a quality-sensitive goal into a short prompt
  that fans out builder/critic subagent pairs and loops against a concrete,
  inspectable quality bar.
- Distributed as a Claude Code plugin via a marketplace at the repository root,
  so `/plugin marketplace add ugulay/gauntlet-loop` is enough to install it.
