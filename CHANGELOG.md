# Changelog

All notable changes to this plugin are documented here. The version numbers
below match `version` in `.claude-plugin/plugin.json` and the marketplace entry —
users only receive an update when that string changes.

## 1.7.0

Closes a hole in the unattended guards that a three-arm probe found.

- **Delegated work must be collected.** 1.6.0's guard says not to end a turn
  describing the next step. An agent can satisfy that and still fail the same
  way: fan the work out, announce it will report back when the subagents finish,
  and end the turn there. That is not describing a next step — it is waiting —
  so the wording did not catch it. The unattended block and the worked example
  now add: *work you handed to a subagent is not finished until you have
  collected its result and confirmed the files changed; never end a turn waiting
  on it.* The matching anti-pattern gained the delegation variant, including the
  detail that makes it expensive — the harness records that turn as a success.
- **Measured, not reasoned.** Three arms against the same target and bar, each
  capped at five minutes: `ultracode` plus the Gauntlet prompt, default effort
  plus the same prompt, and `ultracode` plus a one-line goal. `Task` and
  `Workflow` were available to all three, confirmed from each session's init
  event, so fan-out was possible everywhere.
  - The bare arm orchestrated on its own — a draft/critique/revise/verify
    workflow with three critic lenses — then ended `subtype: success`,
    `is_error: false`, with the target file untouched and a closing line of "I'll
    wait for the workflow to complete before reporting results." That single
    result is what this release is built on, and it is not a small-sample
    inference: the transcript is unambiguous.
  - So `ultracode`'s orchestration claim in `SKILL.md` and the README holds. It
    is real, and it arrives without being asked for. What it does not bring is
    the discipline to finish, which is the part this skill supplies.
- **What the probe did not settle**, recorded so it isn't mistaken for settled.
  No arm produced output inside the cap — grounding alone ran 150–200 seconds —
  so the run says nothing about final quality, and the effort sweep is still
  untested. The two prompted arms had not fanned out when time ran out, but both
  were still grounding and the default-effort arm's own narration named the
  builder/critic fan-out as its next move, so this is a slower runway, not
  suppression. Deeper grounding is what the prompt asks for: the prompted arms
  fetched 10–11 pages against the bare arm's 7.

## 1.6.1

- **README: a "Running on Opus 5 and Fable 5" section.** Documents the subset
  of these models' behavior that actually bites a long unattended tool-heavy
  run: disabling thinking silently turns tool calls into plain text that never
  execute, `ultracode` versus a deliberate step down, self-verification
  instructions now causing over-verification, delegation running hot rather than
  cold, longer written output, and Opus 5's separate rate-limit bucket. Plus the
  two Fable 5 findings that independently justify the skill's existing shape —
  long-lived async subagents beating spawn-and-block, and over-prescriptive
  prompts reducing quality.
- Deliberately README-only. Model-specific guidance in `SKILL.md` would be baked
  into every generated prompt and would date silently; documentation is
  versioned and easy to correct.

## 1.6.0

Guards the two ways an unattended loop fails on current frontier models.

- **Progress claims must cite their evidence.** A long autonomous run drifts
  toward optimistic status: you return to "all pieces converged" that no critic
  ever said. Requiring every claim to point at a tool result from the run nearly
  eliminates it, and a Gauntlet Loop already has that evidence sitting in the
  verdicts. Added as an anti-pattern too.
- **Don't end a turn describing the next step.** Deep into a long session an
  agent can state its intent instead of acting on it, or ask permission nobody
  is there to give — either way the run is over with nothing announcing it.
- Both lines go in the prompt **only when the run is unattended**, and the
  hand-off now notes that a long silence on a hard piece is usually work rather
  than a stall.
- A prompt audit of the skill body found nothing else worth removing: no
  pressure-language density, no scaffolds the API has since replaced, no word
  caps, no pinned model names outside the `ultracode` version requirement, and
  every prohibition carrying its reason. Left as-is rather than cut for length.

## 1.5.0

Removes the supervised shape added in 1.4.0. It was a mistake.

- **The supervised shape is gone.** It cut cost by putting the user back in the
  seat the loop exists to empty. The pattern's whole claim is that a critic with
  fresh context and a concrete bar iterates harder than a person will: it does
  not tire, does not rationalise, and never decides the current version is good
  enough. A user who has been looking at the work for three hours is the
  friendly critic this skill already warns about, arriving with a different job
  title. Framing them as a cheaper filter than a critic had it backwards —
  cheaper, yes, and more forgiving, which is the thing being paid to avoid.
- **The legitimate cost levers are the ones that leave the judgement loop
  intact** and are already in 1.2 and 1.3: convergence as a stopping condition
  the agent checks itself, persistent builders so nothing is re-derived, a
  shared brief prefix, and a staggered launch. Those cut spend without touching
  what the loop is for.

## 1.4.0

Adds a supervised shape for runs the user will be watching anyway.

- **Supervised prompts.** Most of the prompt's elements — decomposition, fan-out,
  reconcile pass, progress page, stopping condition — exist because nobody is
  watching. A user at the keyboard is a better stopping condition than any rule
  the prompt can carry, and a cheaper filter than a critic that judges every
  piece every round. The supervised shape keeps only the bar and the critic:
  one piece at a time, builder works, fresh critic names the gap, the user calls
  the next round. Roughly half the cost of an autonomous run, and the half it
  drops is critics grading work the user would have waved through.
- **The skill now asks which shape** when it isn't obvious, since the answer
  changes the prompt more than the bar does. Step 4 skips the `ultracode`
  hand-off for a supervised prompt, which does not fan out.

## 1.3.0

Splits builder and critic lifetimes, and stops the fan-out paying repeatedly
for context it could share.

- **Builders persist across rounds; critics stay fresh.** 1.2.x read as though
  both were respawned each round, which makes the builder re-read files it had
  already read and re-try approaches it had already ruled out. Long-lived agents
  keep their context instead of re-establishing it per subtask. The critic keeps
  the opposite rule for the reason the skill already gives: one that carries its
  previous verdict anchors to it, which is the friendly-critic failure by another
  route. Added to the element list, the worked example, and the anti-patterns.
- **Shared prefix and staggered launch.** Two mechanics follow from wanting one
  brief read many times: keep the front of every brief identical (bar, protocol,
  report format) with only the piece-specific task at the end, and start one
  agent of a wave before launching the rest, since shared context becomes
  reusable only once the first agent has begun. Simultaneous starts all pay full
  price for the same thing.

## 1.2.1

Makes the skill portable outside Claude Code.

- **`scripts/export_agent_skill.py`** added. The Agent Skills spec allows only
  `name`, `description`, `allowed-tools`, `compatibility`, `license`, and
  `metadata`, so the 1.2.0 frontmatter -- which adds `when_to_use`, `effort`,
  and `disallowed-tools` -- is rejected on upload to claude.ai. The script
  derives the reduced variant, folding `when_to_use` into `description` and
  copying the body verbatim, so the uploadable copy cannot drift from this one.
- **Angle brackets removed from `when_to_use`.** The spec forbids `<` and `>`
  in a description; `"as good as <competitor>"` is now `"make this as good as
  X", naming a competitor or a product`. Re-scored at 11/12, unchanged.

## 1.2.0

Gives the generated loop a floor, cuts the skill's own reasoning cost, and adds
a way to measure trigger accuracy instead of guessing at it.

- **Stopping condition** added as a required prompt element. The loop has no
  natural end -- a critic can always name a next-biggest gap -- so a prompt that
  says only "keep going until it wins" stops when the user notices, making the
  budget an accident. The generated prompt now carries a condition the agent can
  evaluate itself, defaulting to convergence: stop when two consecutive rounds
  fail to close a gap the critic scores as material. Added to the worked example
  and the anti-patterns, and the hand-off now names where the loop stops.
- **`effort: medium`** in frontmatter. Writing a dozen-line prompt does not need
  the reasoning budget the resulting run does. Confirmed at runtime: a turn with
  the skill active reports `CLAUDE_EFFORT=medium` against `high` without it.
- **`disallowed-tools: Write, Edit, NotebookEdit`** in frontmatter, so the
  skill's top anti-pattern -- doing the task instead of writing the prompt -- is
  enforced by the harness rather than asked for in prose. The restriction covers
  only the turn that invokes the skill.
- **`when_to_use` split out of `description`**, with the trigger phrases listed
  rather than buried in a run-on sentence. Scored 11/12 on the new trigger suite
  against 11/12 for the previous wording, so this is a structural change with no
  measured accuracy cost, and 48 characters shorter.
- **`evals/trigger-cases.json` and `scripts/trigger_eval.py`** added. Seven
  prompts the skill must fire on, five it must stay quiet for, scored in an
  isolated throwaway profile so the result reflects the working tree. `--runs`
  for variance, `--skill-dir` to score an older version for comparison.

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
