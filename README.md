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
independently. You decide what those are. For each one, keep a builder alive
across rounds and spawn a fresh critic every round. The critic must inspect the
actual output, compare it directly with the Serum reference — blind A/B where
possible — name the single biggest remaining gap, and send it back to its
builder for another round. Keep the front of every brief identical and start one
agent of a wave before the rest, so they share context instead of each rebuilding it.

Keep looping until our output wins, or until two consecutive rounds fail to
close a gap the critic scores as material. After each round, have one agent play
the whole instrument end to end and reconcile anything that stopped fitting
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

Three elements of step 3 are easy to get wrong and expensive to skip.

The **builder/critic asymmetry**: the builder stays alive across rounds, the critic is fresh every round. A builder that persists stops re-reading the same files and re-deriving the same context each time — the documented advantage of long-lived agents over spawn-and-block, and it also remembers what it already ruled out. A critic that persists defends the verdict it gave last time, which is the friendly-critic failure by another route. Two mechanics follow from wanting one brief read many times: keep the front of every brief identical (bar, protocol, report format) with only the piece-specific task at the end, and start one agent of a wave before launching the rest — shared context becomes reusable only once the first agent has begun, so simultaneous starts all pay full price for the same thing.

The **reconcile pass**: pieces improved in parallel drift apart — a gun that got better and lighting that got better can still look like they came from different games. One agent taking in the whole after each wave catches what per-piece critics are structurally blind to.

The **stopping condition**: a critic can always name a next-biggest gap, so a loop told only to "keep going until it wins" stops when you notice it, which makes your budget an accident. The generated prompt carries a condition the agent can check itself — by default, *stop when two consecutive rounds fail to close a gap the critic scores as material*. Convergence beats a fixed round budget, which cuts off work that was still improving and keeps paying for work that stopped.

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

### Why the frontmatter looks like that

Two fields in `SKILL.md` are deliberate:

`effort: medium` — the skill's own job is to write a dozen lines. The one hard judgement in it, picking the bar, is a selection rather than a long derivation, so the turn that writes the prompt doesn't need the reasoning budget the *run* does. Verified rather than assumed: a turn with the skill active reports `CLAUDE_EFFORT=medium` where the same turn without it reports `high`. The deep thinking belongs to the loop the prompt starts, which is why the hand-off tells you to turn on `ultracode` for that.

`disallowed-tools: Write, Edit, NotebookEdit` — the skill's top anti-pattern is doing the task instead of writing the prompt. As prose that is a suggestion; as frontmatter the tools are simply gone for the turn, and the restriction lifts on your next message. The tradeoff is real: "run a gauntlet loop and save it to `brief.md`" won't write the file. Ask for the file in a follow-up message.

---

## Two shapes: autonomous and supervised

Most of the elements above exist because nobody is watching. If you'll be at the keyboard anyway, you are a better stopping condition than any rule the prompt can carry, and a cheaper filter than a critic that judges every piece every round.

The supervised shape keeps only the bar and the critic — one piece at a time, the builder works, a fresh critic inspects and names the gap, you call the next round. No lead, no fan-out, no reconcile pass, no progress page, no stopping condition. It costs roughly half an autonomous run, and the half it drops is critics grading work you'd have waved through.

It isn't the lesser version — it's the same loop with a person in the seat the stopping condition was invented to fill. Pick the autonomous shape when the run happens overnight, or when there are more pieces than you'll sit through; pick supervised when you'd be watching regardless. The skill asks which you want when it isn't obvious.

## Anti-patterns the skill guards against

- **Writing a spec instead of a bar.** If the prompt describes features, it has reverted to normal prompting.
- **A vague bar.** "Compare it to good AAA games" gives the critic nothing to open. Name the game, the page, the doc.
- **A rubric.** Ten weighted criteria produce an agent optimising the rubric.
- **Prescribing the decomposition.** The agent sees the work; you don't.
- **A friendly critic.** The critic must be a separate agent with fresh context and an adversarial brief, or it rubber-stamps its own work — and a critic reused across rounds fails the same way, defending last round's verdict.
- **Rebuilding the builder every round.** A builder spawned fresh each round re-reads what it already knew and re-tries what it already ruled out. Only the critic needs amnesia.
- **A loop with no floor.** "Keep going until it wins" with nothing the agent can check itself means it stops when you notice, which is a budget decision made by accident.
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
evals/
  trigger-cases.json   # prompts the skill must fire on, and must not
scripts/
  validate.py            # manifest + skill frontmatter checks (stdlib only)
  trigger_eval.py        # scores trigger accuracy against the cases
  export_agent_skill.py  # derives the claude.ai-uploadable variant
```

Run the static checks with `python3 scripts/validate.py`. They also run on every push via GitHub Actions. If you have the Claude Code CLI, `claude plugin validate .` gives you the official validator on top.

## Measuring trigger accuracy

A skill's `description` is the only thing that decides when it activates, so editing it is editing behavior. `scripts/trigger_eval.py` scores that behavior instead of guessing at it:

```bash
python3 scripts/trigger_eval.py            # score the working tree
python3 scripts/trigger_eval.py --runs 3   # triggering is not deterministic
```

Nothing needs to be installed first — each run builds a throwaway profile (a fresh `CLAUDE_CONFIG_DIR` plus a project holding only this skill), so the score reflects the working tree rather than whatever else the machine has enabled. `--skill-dir` points it at another copy, which is how you compare two descriptions:

```bash
mkdir -p /tmp/old/gauntlet-loop
git show v1.1.0:skills/gauntlet-loop/SKILL.md > /tmp/old/gauntlet-loop/SKILL.md
python3 scripts/trigger_eval.py --skill-dir /tmp/old/gauntlet-loop
```

The negative cases are the half that matters. A description that fires on everything is worse than one that fires on nothing, because it hijacks turns that were never about quality.

Each run costs real tokens — one headless agent turn per case, per repetition — so it is a pre-release check, not something to wire into CI.

## Using it outside Claude Code

The skill in `skills/` targets Claude Code and uses three frontmatter fields the [Agent Skills](https://agentskills.io) spec doesn't define — `when_to_use`, `effort`, and `disallowed-tools`. Uploading it unchanged to claude.ai is rejected. Generate the reduced variant instead:

```bash
python3 scripts/export_agent_skill.py        # writes dist/gauntlet-loop/SKILL.md
```

It folds `when_to_use` into `description` (which is where Claude Code concatenates it anyway, so triggering is unaffected) and drops the other two, copying the body verbatim. Package the result with the [skill-creator](https://github.com/anthropics/skills) packager and upload the `.skill` file at [claude.ai skill settings](https://claude.ai/settings/capabilities).

Generating this rather than keeping a second copy by hand is the point — the two drift, and the uploaded version ends up teaching something the repo already corrected.

## Contributing

Issues and PRs welcome. Two things to keep in mind:

- If you change `SKILL.md`, bump `version` in **both** `.claude-plugin/plugin.json` and the entry in `.claude-plugin/marketplace.json`. Users only receive an update when that string changes, and `scripts/validate.py` fails if the two drift apart.
- If you touch the `description` or `when_to_use` frontmatter, run `scripts/trigger_eval.py` before and after. Those two fields are the skill's activation logic.

## Credits

Pattern by [Matt Shumer](https://x.com/mattshumer_), from the Claude-of-Duty prompt. Packaged as a skill here.

## License

[MIT](LICENSE)
