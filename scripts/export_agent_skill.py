#!/usr/bin/env python3
"""Derive an Agent Skills spec version of the skill, for uploading to claude.ai.

The skill in `skills/` targets Claude Code and uses fields the Agent Skills spec
does not define -- `when_to_use`, `effort`, `disallowed-tools`. Uploading it
unchanged is rejected, so anywhere outside Claude Code needs a reduced variant:

  when_to_use        folded into `description`, which is where Claude Code
                     concatenates it anyway, so triggering is unaffected
  effort             dropped; no spec equivalent
  disallowed-tools   dropped; the spec has `allowed-tools`, not its inverse, and
                     an allowlist here would have to enumerate every tool

The body is copied verbatim. Generating this rather than hand-maintaining a
second copy is the point: the two would otherwise drift, which is how the
uploaded version ends up teaching something the repo already corrected.

    python3 scripts/export_agent_skill.py [outdir]     # default: dist/
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = "gauntlet-loop"
# Everything the Agent Skills spec allows. Anything else must be folded in or
# dropped, or the upload is refused.
SPEC_FIELDS = {"name", "description", "allowed-tools", "compatibility", "license", "metadata"}


def main() -> int:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    source = ROOT / "skills" / SKILL / "SKILL.md"
    text = source.read_text(encoding="utf-8")

    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        sys.exit(f"{source}: no frontmatter")
    raw, body = match.group(1), match.group(2)

    fields: dict[str, str] = {}
    key = None
    for line in raw.splitlines():
        if line[:1] in (" ", "\t") and key:
            fields[key] += " " + line.strip()
        elif ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            fields[key] = value.strip()

    description = fields.get("description", "").strip()
    when = fields.get("when_to_use", "").strip()
    if when:
        description = f"{description} {when}".strip()

    dropped = sorted(set(fields) - SPEC_FIELDS - {"when_to_use"})
    kept = {k: v for k, v in fields.items() if k in SPEC_FIELDS}
    kept["description"] = description

    # Order deliberately: name first, then description, then anything else.
    order = ["name", "description"] + [k for k in kept if k not in ("name", "description")]
    front = "\n".join(f"{k}: {kept[k]}" for k in order if k in kept)

    target = outdir / SKILL
    target.mkdir(parents=True, exist_ok=True)
    (target / "SKILL.md").write_text(f"---\n{front}\n---\n{body}", encoding="utf-8")

    print(f"wrote {(target / 'SKILL.md')}")
    print(f"  folded into description: when_to_use ({len(when)} chars)")
    print(f"  dropped (Claude Code only): {', '.join(dropped) or 'none'}")
    print(f"  description now {len(description)} chars")
    if len(description) > 1024:
        print("  WARNING: over 1024 chars; some surfaces truncate there")
    return 0


if __name__ == "__main__":
    sys.exit(main())
