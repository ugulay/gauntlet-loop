#!/usr/bin/env python3
"""Measure whether the skill fires on the prompts it should, and stays quiet otherwise.

A skill's `description` is the only thing that decides when it activates, so
editing it is editing behavior. This runs the cases in evals/trigger-cases.json
through headless Claude Code and scores the result, which turns "this wording
reads better" into a number you can compare across edits.

    python3 scripts/trigger_eval.py

Nothing needs to be installed first. Each run builds a throwaway profile -- a
fresh CLAUDE_CONFIG_DIR plus a project directory holding only `skills/<name>`
from this repo -- so the score reflects this working tree and not whatever else
the machine has enabled. Measuring against an installed copy is the classic way
to score a stale description, or to score two near-identical skills competing.

A case fires if the skill is invoked anywhere in the turn. The run is killed the
moment it is, since we are measuring activation and not the answer; a case that
never invokes it pays for the whole turn, which is what the timeout bounds.

    --runs N        repeat each case N times; triggering is not deterministic
                    and a single pass will disagree with itself near the boundary
    --model M       model to test against (default: whatever the CLI defaults to)
    --jobs N        concurrent cases (default 4)
    --case GLOB     run only matching case ids
    --skill-dir D   score a different copy of the skill -- point it at an older
                    version extracted from git to compare two descriptions
    --keep          leave the throwaway profile on disk for debugging
"""

import argparse
import concurrent.futures
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "trigger-cases.json"
# A case that neither fires nor answers within this long has told us nothing
# useful; treat it as a failed run rather than hanging the suite.
TIMEOUT_S = 180


def build_profile(workspace: Path, skill: str, skill_dir: str | None) -> tuple[Path, Path]:
    """Lay out an isolated config dir and project dir containing only `skill`."""
    source = Path(skill_dir) if skill_dir else ROOT / "skills" / skill
    if not source.is_dir():
        sys.exit(f"no skill directory at {source}")
    config = workspace / "config"
    project = workspace / "project"
    (project / ".claude" / "skills").mkdir(parents=True)
    config.mkdir()
    shutil.copytree(source, project / ".claude" / "skills" / skill)
    return config, project


def decide(proc, skill: str) -> str:
    """Scan the turn for an invocation of `skill`, stopping as soon as one lands.

    Returns "fire" if the skill was invoked anywhere in the turn, "no-fire" if
    the turn ended without it, or "silent" if the agent never produced anything
    -- which means the run failed and is not evidence about triggering.

    Judging only the agent's *first* block looks tempting and is wrong: Claude
    routinely writes a sentence of preamble ("this matches the X skill") before
    invoking, so a first-block rule scores a skill that fired as one that didn't.
    """
    acted = False
    for line in proc.stdout:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "result":
            return "no-fire" if acted else "silent"
        if kind != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                acted = True
                invoked = (block.get("input") or {}).get("skill") or ""
                # Bare here, but a plugin install namespaces it "<plugin>:<skill>".
                if block.get("name") == "Skill" and invoked.rsplit(":", 1)[-1] == skill:
                    return "fire"
            elif block.get("type") == "text" and block.get("text", "").strip():
                acted = True
    return "no-fire" if acted else "silent"


def run_case(case: dict, skill: str, model: str | None, config: Path, project: Path) -> str:
    cmd = [
        "claude", "-p",
        "--output-format", "stream-json",
        "--verbose",
        # Keep a misfiring test run from touching anything. Comma-joined
        # deliberately: --disallowed-tools is variadic, so a space-separated
        # list swallows whatever positional argument follows it.
        "--disallowed-tools", "Write,Edit,NotebookEdit",
    ]
    if model:
        cmd += ["--model", model]

    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(config)}
    # The prompt goes on stdin for the same reason the tool list is comma-joined.
    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, cwd=str(project), env=env,
    )
    proc.stdin.write(case["prompt"])
    proc.stdin.close()

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            verdict = pool.submit(decide, proc, skill).result(timeout=TIMEOUT_S)
    except concurrent.futures.TimeoutError:
        verdict = "timeout"
    finally:
        proc.kill()
        proc.wait()

    if verdict == "silent":
        # The CLI rejected the invocation or died. Surface it rather than
        # scoring it, or a broken harness reads as a skill that never fires.
        err = (proc.stderr.read() or "").strip().splitlines()
        return f"error: {err[0][:90]}" if err else "error: no output"
    return verdict


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--model", default=None)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--case", default="*")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--skill-dir", default=None,
                    help="test an alternate copy of the skill, e.g. a version "
                         "extracted from git, instead of skills/<name>")
    args = ap.parse_args()

    spec = json.loads(CASES.read_text(encoding="utf-8"))
    skill = spec["skill"]
    cases = [c for c in spec["cases"] if fnmatch.fnmatch(c["id"], args.case)]
    if not cases:
        print(f"no cases match {args.case!r}")
        return 1

    workspace = Path(tempfile.mkdtemp(prefix="trigger-eval-"))
    config, project = build_profile(workspace, skill, args.skill_dir)
    results: dict[str, list[str]] = {c["id"]: [] for c in cases}

    try:
        work = [c for c in cases for _ in range(args.runs)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = {
                pool.submit(run_case, c, skill, args.model, config, project): c
                for c in work
            }
            for fut in concurrent.futures.as_completed(futures):
                case = futures[fut]
                try:
                    results[case["id"]].append(fut.result())
                except Exception as exc:  # a crashed run is not evidence either way
                    results[case["id"]].append(f"error: {exc}")
    finally:
        if args.keep:
            print(f"profile kept at {workspace}")
        else:
            shutil.rmtree(workspace, ignore_errors=True)

    positives = [c for c in cases if c["expect"] == "fire"]
    negatives = [c for c in cases if c["expect"] == "no-fire"]
    failed = 0

    for group, label in ((positives, "should fire"), (negatives, "should stay quiet")):
        if not group:
            continue
        print(f"\n{label}")
        for case in group:
            got = results[case["id"]]
            broken = [g for g in got if g.startswith("error") or g == "timeout"]
            hits = sum(1 for g in got if g == case["expect"])
            ok = hits == len(got)
            failed += 0 if ok else 1
            mark = "ERR " if broken else ("PASS" if ok else "FAIL")
            detail = f"  <- {broken[0]}" if broken else ""
            print(f"  {mark}  {case['id']:<32} {hits}/{len(got)}{detail}")

    recall = sum(1 for c in positives if all(g == "fire" for g in results[c["id"]]))
    quiet = sum(1 for c in negatives if all(g == "no-fire" for g in results[c["id"]]))
    print(
        f"\nfires when it should:  {recall}/{len(positives)}"
        f"\nquiet when it should:  {quiet}/{len(negatives)}"
        f"\noverall:               {len(cases) - failed}/{len(cases)} cases clean"
        f"  ({args.runs} run(s) each)"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
