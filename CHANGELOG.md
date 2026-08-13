# Changelog

All notable changes to this plugin are documented here. The version numbers
below match `version` in `.claude-plugin/plugin.json` and the marketplace entry —
users only receive an update when that string changes.

## 1.1.0

Corrects two factual claims about reasoning budget and adds a reconcile step.

- **`ultracode` is real.** 1.0.0 stated flatly that it "is not a real command."
  It is a session-only Claude Code effort level, set with `/effort ultracode`,
  `claude --effort ultracode`, or `--settings '{"ultracode": true}'` (v2.1.203+).
  It sends `xhigh` reasoning to the model and has the lead agent orchestrate
  dynamic workflows for substantive tasks — the same builder/critic fan-out this
  pattern produces by hand, so the skill now recommends turning it on before a
  run. The practical advice from 1.0.0 survives: it is a setting, not a prompt
  keyword, so writing the word into the prompt still does nothing.
- **No think/think-hard/ultrathink ladder.** 1.0.0 described an escalation from
  "think" through "think hard" to "ultrathink". Claude Code recognises only
  `ultrathink`; the other phrases pass through as ordinary prompt text.
  `ultrathink` adds an in-context instruction and does not change the effort
  level sent to the API.
- **Reconcile pass added** as a required prompt element. Pieces improved in
  parallel drift apart, and per-piece critics are structurally blind to it, so
  the generated prompt now asks for one agent to pass over the whole after each
  wave. Added to the worked example and to the anti-patterns.

## 1.0.0

Initial release.

- `gauntlet-loop` skill: turns a quality-sensitive goal into a short prompt
  that fans out builder/critic subagent pairs and loops against a concrete,
  inspectable quality bar.
- Distributed as a Claude Code plugin via a marketplace at the repository root,
  so `/plugin marketplace add ugulay/gauntlet-loop` is enough to install it.
