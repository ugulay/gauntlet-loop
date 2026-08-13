# Gauntlet Loop

A Claude Code skill that turns a quality-sensitive goal into a **Gauntlet Loop**: instead of writing a long spec, you give an agent a goal plus a *concrete quality bar it can actually inspect*, and let critic subagents hammer the work until it wins a blind comparison against that bar.

The pattern comes from [Matt Shumer's](https://x.com/mattshumer_) "Claude-of-Duty" prompt. The insight worth protecting:

> The bar does the work, not the instructions. "Make it beautiful" produces nothing. "Compare it side by side with a real Call of Duty screenshot and tell me which looks better" produces relentless iteration, because the agent now has something external to lose against.

This skill does **not** do your task. It produces a short, paste-ready prompt for Claude Code, Codex, or a similar agent.

---

## Install

### Option 1 — As a plugin (recommended)

In Claude Code:

```
/plugin marketplace add ugulay/gauntlet-loop
/plugin install gauntlet-loop@gauntlet-loop
```

If the install summary says `Run /reload-plugins to activate.`, run that too.

To update later:

```
/plugin marketplace update gauntlet-loop
```

### Option 2 — Drop the skill in by hand

Personal (available in every project):

```bash
git clone https://github.com/ugulay/gauntlet-loop.git /tmp/gauntlet-loop
mkdir -p ~/.claude/skills
cp -r /tmp/gauntlet-loop/skills/gauntlet-loop ~/.claude/skills/
```

Project-scoped (checked in, shared with your team):

```bash
mkdir -p .claude/skills
cp -r /tmp/gauntlet-loop/skills/gauntlet-loop .claude/skills/
```

Restart Claude Code, or run `/reload-plugins`, and the skill is live.

---

## Use it

The skill triggers on its own when you say **"gauntlet loop"**, or when you ask for a prompt to build, write, design, or research something to a high standard — including phrasings like *"make this as good as Linear"*, *"AAA quality"*, *"beat the competition"*, or *"keep iterating until it's perfect"*.

You can also invoke it directly:

```
/gauntlet-loop:gauntlet-loop          # installed as a plugin
/gauntlet-loop                        # installed by hand into ~/.claude/skills
```

### What you get back

A short prompt — usually 10–15 lines — in a code block, ready to paste into a fresh agent session. For example, from the goal *"a browser-based synth that sounds professional"*:

```
Build a browser synthesiser that sounds as good as Serum. Web Audio, single page.

The bar: Serum's factory presets. Render your output to audio and compare
against real Serum renders of the same patch — spectrum, envelope, and by ear.

Break this into the smallest pieces that can be improved and judged
independently. You decide what those are. For each one, fan out a builder and
a separate critic with fresh context. The critic must inspect the actual output,
compare it directly with the Serum reference — blind A/B where possible — name
the single biggest remaining gap, and send it back for another round.

Keep looping until our output wins. After each round, have one agent play the
whole instrument end to end and reconcile anything that stopped fitting
together. Maintain a live progress page showing how each piece is evolving.

Use subagents. Ultrathink when planning the decomposition and when a critic
reports a gap you have already failed to close twice.
```

---

## How it works

The skill walks four steps:

1. **Pin the goal** — restate it in one sentence concrete enough to be checkable.
2. **Choose the bar** — the highest-leverage decision. A good bar is *inspectable* (the agent can open, render, read, or run it), *comparable* (same kind of artifact as your output), *above target* (slightly out of reach), and *singular* (one strong comp beats a twelve-criterion rubric — rubrics get gamed, artifacts don't).
3. **Write the prompt** — short. Every detail added is a decision taken away from the agent. It carries the goal, the bar and where to find it, a fan-out into builder/critic pairs with fresh context, a reconcile pass over the whole after each wave, and the loop condition. It deliberately does *not* specify round count, subagent count, file structure, tech stack, or the decomposition.
4. **Hand off** — name the bar so you can veto it, and note that the loop has no natural termination.

Step 3's reconcile pass is the one people leave out. Pieces improved in parallel drift apart — a gun that got better and lighting that got better can still look like they came from different games. One agent taking in the whole after each wave catches what per-piece critics are structurally blind to.

Bars that play the Call-of-Duty role in other domains:

| Goal | Bar that works |
|---|---|
| Web app / landing page | Screenshots of a best-in-class competitor's live page |
| Game feel / visuals | Video or stills from the reference game |
| Technical docs | Stripe / Twilio docs for the equivalent endpoint |
| Design doc, spec, GDD | A published doc from a shipped product in the same genre |
| Data visualisation | A specific FT, Economist, or NYT chart on similar data |
| Copy / marketing | The competitor page that actually converts |
| Code quality | A well-regarded open-source repo solving the same problem |
| Research / analysis | A named analyst report or paper on the same question |

When no artifact exists to compare against, the skill falls back to a *measurement* that plays the same role — a test suite that must pass, a benchmark to beat, a blind preference test against your current version. Never "make it high quality."

### Getting `ultracode` and `ultrathink` right

Matt's prompt ends with "use subagents and ultracode." Both words are real, and both are routinely misused.

`ultracode` is a **setting, not a prompt keyword**. It's a session-only Claude Code effort level that sends `xhigh` reasoning to the model *and* has the lead agent orchestrate dynamic workflows for substantive tasks — which is precisely the builder/critic fan-out a Gauntlet Loop wants, so it's worth turning on before a run:

```
/effort ultracode
```

(also `claude --effort ultracode` at launch, or `--settings '{"ultracode": true}'`; needs Claude Code v2.1.203+). Typing the word into the prompt does *not* turn it on, so the word does nothing where Matt's original puts it. Flip the setting, then paste the prompt.

`ultrathink` **is** a prompt keyword and does work: include it anywhere in a prompt and Claude Code adds an in-context instruction to reason harder on that turn, though the effort level sent to the API is unchanged. There's no escalation ladder — `think`, `think hard`, and `think more` are passed through as ordinary text and aren't recognised as keywords.

The skill spends that budget selectively rather than blanket-applying it — on planning the decomposition, and on gaps a critic has reported after you've already failed to close them twice. Repeated failure to close the same gap is the signal that the framing is too narrow, which is exactly where extra reasoning earns its cost.

---

## Anti-patterns the skill guards against

- **Writing a spec instead of a bar.** If the prompt describes features, it has reverted to normal prompting.
- **A vague bar.** "Compare it to good AAA games" gives the critic nothing to open. Name the game, the page, the doc.
- **A rubric.** Ten weighted criteria produce an agent optimising the rubric.
- **Prescribing the decomposition.** The agent sees the work; you don't.
- **A friendly critic.** The critic must be a separate agent with fresh context and an adversarial brief, or it rubber-stamps its own work.
- **Blanket `ultrathink`.** Budget goes to planning and to repeated failures, not every turn.
- **Doing the task yourself.** The deliverable is the prompt.

---

## Repository layout

```
.claude-plugin/
  marketplace.json     # catalog — lets anyone /plugin marketplace add this repo
  plugin.json          # plugin manifest
skills/
  gauntlet-loop/
    SKILL.md           # the skill itself
scripts/
  validate.py          # manifest + skill frontmatter checks (stdlib only)
```

Run the checks locally with `python3 scripts/validate.py`. They also run on every push via GitHub Actions. If you have the Claude Code CLI, `claude plugin validate .` gives you the official validator on top.

## Contributing

Issues and PRs welcome. If you change `SKILL.md`, bump `version` in **both** `.claude-plugin/plugin.json` and the entry in `.claude-plugin/marketplace.json` — users only receive an update when that string changes, and `scripts/validate.py` fails if the two drift apart.

## Credits

Pattern by [Matt Shumer](https://x.com/mattshumer_), from the Claude-of-Duty prompt. Packaged as a skill here.

## License

[MIT](LICENSE)
