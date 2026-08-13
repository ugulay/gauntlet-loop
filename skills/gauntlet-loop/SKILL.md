---
name: gauntlet-loop
description: Turns a quality-sensitive goal into a short prompt that makes an agent iterate against a concrete bar — builder/critic subagent pairs, blind A/B against a named reference, looping until the output wins. Delivers the prompt, not the work.
when_to_use: Any request where quality, not completion, is the point. Trigger phrases - "gauntlet loop"; "make this as good as X", naming a competitor or a product; "AAA quality"; "beat the competition"; "keep iterating until it's perfect"; "good enough isn't the goal". Also whenever the user wants a prompt to hand Claude Code, Codex, or another agent to build, write, design, or research something to a high standard. Prefer this over writing a long spec yourself.
effort: medium
disallowed-tools: Write, Edit, NotebookEdit
---

# Gauntlet Loop

A Gauntlet Loop is an agent-orchestration pattern from Matt Shumer's Claude-of-Duty prompt: instead of specifying *how* to build something, you give an agent a goal plus a **concrete quality bar it can look at**, and let critic subagents hammer the work until it wins a blind comparison against that bar.

The insight worth protecting: the bar does the work, not the instructions. "Make it beautiful" produces nothing. "Compare it side by side with a real Call of Duty screenshot and tell me which looks better" produces relentless iteration, because the agent now has something external to lose against.

Your job when this skill triggers is **not** to do the task. It is to produce a short prompt the user can paste into Claude Code, Codex, or a similar agent. Resist the urge to solve the problem yourself or to pad the prompt with architecture.

## Step 1 — Pin the goal

Restate the user's goal in one sentence, concrete enough that someone could tell whether it was achieved. If the goal is genuinely ambiguous in a way that changes the bar, ask one question. Otherwise proceed — the loop is meant to absorb ambiguity, not eliminate it upfront.

## Step 2 — Choose the bar (the hard part)

The bar is the single highest-leverage decision. A good bar is:

- **Inspectable** — the agent can actually open it, render it, read it, or run it. Real Call of Duty screenshots work because a vision-capable subagent can look at them.
- **Comparable** — the agent's output and the bar are the same *kind* of artifact, so an A/B is meaningful. A landing page vs. a landing page. A doc vs. a doc.
- **Above target** — set it slightly out of reach. A bar you'd comfortably clear teaches the loop nothing.
- **Singular** — one strong comp beats a rubric of twelve criteria. Rubrics get gamed; artifacts don't.

If the user supplied references, use the strongest one and say why in one sentence. If they didn't, **propose one** rather than asking. Some patterns that play the Call-of-Duty role in other domains:

| Goal | Bar that works |
|---|---|
| Web app / landing page | Screenshots of a best-in-class competitor's live page |
| Game feel / visuals | Video or stills from the reference game |
| Technical docs | Stripe / Twilio docs for the equivalent endpoint |
| Design doc, spec, GDD | A published doc from a shipped product in the same genre |
| Data visualisation | A specific FT, Economist, or NYT chart on similar data |
| Copy / marketing | The competitor page that actually converts, or a top-voted example |
| Code quality | A well-regarded open-source repo solving the same problem |
| Research / analysis | A named analyst report or paper on the same question |

When no artifact exists to compare against, fall back to a **measurement** that plays the same role: a test suite that must pass, a benchmark score to beat, logged traces compared against documented constants, a blind preference test against the user's current version. Never fall back to "make it high quality."

State the bar in one sentence before writing the prompt, so the user can veto it.

## Step 3 — Write the prompt

Keep it short. Matt's original is eleven lines and prescribes nothing about architecture. Length is a failure mode here: every detail you add is a decision you've taken away from the agent.

The prompt must carry these elements and little else:

1. The goal, stated ambitiously
2. The bar, named specifically, with where to find it
3. Decompose into the smallest independently judgeable pieces — agent's choice how
4. Per piece, a **builder that stays alive across rounds** and a **separate critic with fresh context every round**
5. Critic inspects the real output, compares directly against the bar, blind A/B where possible, names the single biggest remaining gap, sends it back
6. Loop until the output wins, with one stopping condition the agent can evaluate without the user watching
7. After each wave, one agent passes over the whole and reconciles the separately-improved pieces
8. A live progress page showing the work evolving
9. A closing line on subagents and reasoning budget (see below)

Element 4's asymmetry is deliberate, and it decides most of what the run costs. A builder that survives the round keeps what it already tried, so it stops re-reading the same files and re-deriving the same context every time — the documented advantage of long-lived agents over spawn-and-block. A critic must not survive: one carrying its own previous verdict anchors to it, which is the friendly-critic failure arriving by a different road. Two mechanics follow from wanting the same brief read many times. Keep the front of every brief identical — bar, comparison protocol, report format — with only the piece-specific task at the end, so agents share a prefix instead of each paying for their own. And start one agent of a wave before launching the rest: a shared context becomes reusable only once the first agent has begun, so simultaneous starts all pay full price for the same thing.

Element 6 is where the rest of the cost lives. The loop has no natural end — a critic can always name a next-biggest gap — so left alone it runs until the user notices. Give it one condition it can check itself. Convergence is the better default: *stop when two consecutive rounds fail to close a gap the critic scores as material*. A round budget also works but is blunter, since it cuts off work that was still improving and keeps going on work that stopped. Either way the condition belongs in the prompt, not only in your hand-off.

Element 7 is the one people leave out. Pieces improved in parallel drift apart — a gun that got better and lighting that got better can still look like they came from different games. A single agent taking in the whole after each wave costs one pass and catches exactly what per-piece critics are structurally blind to.

Do **not** specify: number of rounds, number of subagents, file structure, tech stack (unless the user named one), or the decomposition itself.

Deliver the prompt in a fenced code block so it's one click to copy. Add at most two sentences after it.

### Reasoning budget — get the words right

Matt's prompt ends with "use subagents and ultracode." Both words are real; both are routinely misused.

**`ultracode` is a setting, not a prompt keyword.** In Claude Code it is a session-only effort level that sends `xhigh` reasoning to the model *and* has the lead agent orchestrate dynamic workflows for substantive tasks — which is the builder/critic fan-out this pattern is trying to produce, so it is worth turning on for a Gauntlet run. It is turned on with `/effort ultracode`, `claude --effort ultracode`, or `--settings '{"ultracode": true}'`, and requires Claude Code v2.1.203 or later. Writing the word into the prompt does not turn it on, so Matt's line does nothing where it sits. Tell the user to flip the setting before they paste, rather than copying the word into the prompt.

**`ultrathink` is a prompt keyword and does work.** Include it anywhere in a prompt and Claude Code adds an in-context instruction to reason harder on that turn; the effort level sent to the API is unchanged. There is no escalation ladder — `think`, `think hard`, and `think more` are passed through as ordinary text and are not recognised as keywords.

Spend the budget where it pays. The loop's work is carried by the builder/critic split and the comparison against the bar, not by deep thinking on every build step. Blanket `ultrathink` burns tokens on routine turns. Default closing line:

```
Use subagents. Ultrathink when planning the decomposition and when a critic
reports a gap you have already failed to close twice.
```

The second condition is deliberate: repeated failure to close the same gap is the signal that the current framing is too narrow, and that is exactly where extra reasoning earns its cost.

For Codex or other agents, neither keyword means anything — the equivalent is a reasoning-effort flag whose name varies by model and version. Say so rather than guessing a flag.

### Unattended runs need two more lines

A loop nobody is watching fails in two ways a watched one doesn't, and both are cheap to prevent.

**It reports work it didn't do.** Long autonomous runs drift toward optimistic status, and you come back to "all pieces converged" that no critic ever said. Requiring every claim to point at a tool result from the run nearly eliminates it — and a Gauntlet Loop has the evidence sitting right there, in the verdicts.

**It stops without stopping.** Deep into a long session an agent can end a turn describing the step it is about to take instead of taking it, or ask permission nobody is there to give. The expensive variant is delegation: it fans the work out, announces it will report back once the subagents finish, and ends the turn there. The harness records that turn as a success, so nothing anywhere says the files were never written.

Add these lines to the prompt only when the run is unattended:

```
Nobody is watching this run. Before reporting a piece as converged, point to the
critic verdict that says so. If your next step is a tool call, make it — don't
end a turn describing what you are about to do, and don't ask permission for
work the goal already covers. Work you handed to a subagent is not finished
until you have collected its result and confirmed the files changed; never end
a turn waiting on it.
```

### Example

Goal: *a browser-based synth that sounds professional.*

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

Nobody is watching this run. Before reporting a piece as converged, point to the
critic verdict that says so. If your next step is a tool call, make it — don't
end a turn describing what you are about to do. Work you handed to a subagent is
not finished until you have collected its result and confirmed the files
changed; never end a turn waiting on it.

Use subagents. Ultrathink when planning the decomposition and when a critic
reports a gap you have already failed to close twice.
```

## Step 4 — Hand off

Tell the user three things and stop: what the bar is, to run `/effort ultracode` before pasting if they are in Claude Code, and where the loop stops — the condition you wrote into the prompt, plus the fact that they can halt it earlier. If they will run it unattended, a wall-clock cap on their side is worth setting on top of that condition, since a converging loop can still be an expensive one, and a single turn on a hard piece can run for many minutes — a long silence is usually work, not a stall.

## Anti-patterns

- **Writing a spec instead of a bar.** If your prompt describes features, you've reverted to normal prompting. The bar replaces the spec.
- **A vague bar.** "Compare it to good AAA games" gives the critic nothing to open. Name the game, the page, the doc.
- **A rubric.** Ten weighted criteria produce an agent optimising the rubric. One artifact produces an agent optimising the artifact.
- **Prescribing the decomposition.** The agent sees the work; you don't.
- **A friendly critic.** The critic must be a separate agent with fresh context and an adversarial brief, or it will rubber-stamp its own work. A critic reused across rounds fails the same way, defending the verdict it gave last time.
- **Rebuilding the builder every round.** A builder spawned fresh each round re-reads what it already knew and re-tries what it already ruled out. Persistence is the cheaper and the better-informed option; only the critic needs amnesia.
- **Trusting an unwatched status report.** A long run left alone drifts optimistic. Make every convergence claim cite the verdict behind it, or you will read a summary rather than a result.
- **Never reconciling.** Parallel improvement drifts. Without a pass over the whole, you ship pieces that are individually excellent and collectively incoherent.
- **A loop with no floor.** "Keep going until it wins" with nothing the agent can check itself means it stops when the user notices, which is a budget decision made by accident.
- **Blanket ultrathink.** Budget goes to planning and to repeated failures, not to every turn.
- **Doing the task yourself.** The deliverable is the prompt.
