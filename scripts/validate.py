#!/usr/bin/env python3
"""Validate the plugin manifest, marketplace catalog, and skill frontmatter.

Stdlib only, so it runs anywhere without a setup step. This complements
`claude plugin validate .` rather than replacing it -- it catches the mistakes
that actually break installs for other people: malformed JSON, a source path
that does not exist, a skill whose frontmatter name does not match how users
will invoke it, and a version bump applied in one manifest but not the other.

    python3 scripts/validate.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []
warnings: list[str] = []


def error(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def load_json(path: Path):
    """Parse a JSON file, recording an error instead of raising."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        error(f"{path.relative_to(ROOT)}: missing")
    except json.JSONDecodeError as exc:
        error(f"{path.relative_to(ROOT)}: invalid JSON at line {exc.lineno}: {exc.msg}")
    return None


def parse_frontmatter(path: Path) -> dict[str, str]:
    """Pull the YAML frontmatter of a SKILL.md into a flat dict.

    Only the top-level `key: value` pairs matter here (name, description), so
    this deliberately avoids a YAML dependency.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        error(f"{path.relative_to(ROOT)}: no YAML frontmatter (file must start with '---')")
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        error(f"{path.relative_to(ROOT)}: frontmatter is never closed with '---'")
        return {}

    fields: dict[str, str] = {}
    key = None
    for line in text[4:end].splitlines():
        if line[:1] in (" ", "\t") and key:  # continuation of a folded value
            fields[key] += " " + line.strip()
        elif ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            fields[key] = value.strip()
    return fields


def check_skill(skill_dir: Path) -> None:
    md = skill_dir / "SKILL.md"
    rel = md.relative_to(ROOT)
    if not md.is_file():
        error(f"{skill_dir.relative_to(ROOT)}/: no SKILL.md")
        return

    fields = parse_frontmatter(md)
    name = fields.get("name")
    description = fields.get("description")

    if not name:
        # Claude Code falls back to the directory basename, which is fragile
        # for marketplace installs where the install dir is a version string.
        error(f"{rel}: frontmatter is missing 'name'")
    elif name != skill_dir.name:
        error(f"{rel}: frontmatter name '{name}' does not match directory '{skill_dir.name}'")

    if not description:
        error(f"{rel}: frontmatter is missing 'description' -- the skill will never auto-trigger")
    elif len(description) < 40:
        warn(f"{rel}: description is only {len(description)} chars; triggering will be unreliable")

    # description and when_to_use are concatenated into the always-on skill
    # listing and truncated together at 1,536 characters, without complaint --
    # so an overlong pair silently drops whichever triggers sit at the end.
    listing = len(description or "") + len(fields.get("when_to_use") or "")
    if listing > 1536:
        error(f"{rel}: description + when_to_use is {listing} chars; the listing truncates at 1536")
    elif listing > 1400:
        warn(f"{rel}: description + when_to_use is {listing} chars, close to the 1536 cap")


def main() -> int:
    plugin = load_json(ROOT / ".claude-plugin" / "plugin.json")
    marketplace = load_json(ROOT / ".claude-plugin" / "marketplace.json")

    if plugin is not None:
        for field in ("name", "version", "description"):
            if not plugin.get(field):
                error(f".claude-plugin/plugin.json: missing '{field}'")

    if marketplace is not None:
        for field in ("name", "owner", "plugins"):
            if not marketplace.get(field):
                error(f".claude-plugin/marketplace.json: missing required field '{field}'")

        owner = marketplace.get("owner")
        if isinstance(owner, dict) and not owner.get("name"):
            error(".claude-plugin/marketplace.json: owner.name is required")

        entries = marketplace.get("plugins") or []
        if not isinstance(entries, list):
            error(".claude-plugin/marketplace.json: 'plugins' must be an array")
            entries = []

        seen: set[str] = set()
        for i, entry in enumerate(entries):
            where = f".claude-plugin/marketplace.json plugins[{i}]"
            name = entry.get("name")
            if not name:
                error(f"{where}: missing 'name'")
            elif name in seen:
                error(f"{where}: duplicate plugin name '{name}'")
            else:
                seen.add(name)

            source = entry.get("source")
            if source is None:
                error(f"{where}: missing 'source'")
            elif isinstance(source, str):
                if not source.startswith("./"):
                    error(f"{where}: relative source '{source}' must start with './'")
                elif ".." in source:
                    error(f"{where}: source '{source}' escapes the marketplace root")
                elif not (ROOT / source).is_dir():
                    error(f"{where}: source '{source}' does not resolve to a directory")

            # Users only get an update when the version string changes, so a
            # bump applied to one manifest and not the other ships silently.
            if plugin and name == plugin.get("name"):
                if entry.get("version") != plugin.get("version"):
                    error(
                        f"{where}: version '{entry.get('version')}' does not match "
                        f"plugin.json version '{plugin.get('version')}'"
                    )

    skills_dir = ROOT / "skills"
    if not skills_dir.is_dir():
        error("skills/: missing")
    else:
        found = sorted(d for d in skills_dir.iterdir() if d.is_dir())
        if not found:
            error("skills/: contains no skill directories")
        for skill_dir in found:
            check_skill(skill_dir)

    for line in warnings:
        print(f"warning: {line}")
    for line in errors:
        print(f"error: {line}")

    if errors:
        print(f"\n{len(errors)} error(s) found.")
        return 1
    print(f"OK -- manifests and {len(list((ROOT / 'skills').iterdir()))} skill(s) validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
