"""The Claude skill in skills/blocky-lipsync/ must stay installable and true to the tool.

These do not test whether the skill is any good (evals/skill/ does that). They catch the
cheap ways it rots: a broken link, a command or flag the command line no longer has, a
manifest pointing at nothing, development files left inside the folder that ships.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "blocky-lipsync"
DOCS = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
SUBCOMMANDS = ["fetch-rhubarb", "timeline", "words", "check", "measure", "render", "demo", "sheet"]

# What Claude Code shows in its skill listing: description is cut off past this.
DESCRIPTION_LIMIT = 1536


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "the opening --- must be the first line"
    block = text.split("---\n", 2)[1]
    return dict(line.split(": ", 1) for line in block.strip().splitlines())


def _help(*sub: str) -> str:
    run = subprocess.run([sys.executable, "-m", "blocky_lipsync.cli", *sub, "--help"],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0, run.stderr
    return run.stdout


def test_frontmatter_names_the_skill_and_fits_the_listing():
    meta = _frontmatter((SKILL / "SKILL.md").read_text())
    assert meta["name"] == SKILL.name
    assert 100 < len(meta["description"]) <= DESCRIPTION_LIMIT


def test_description_is_a_safe_plain_yaml_value():
    # An unquoted YAML value breaks on ": " or " #", and a broken description means the skill never loads.
    description = _frontmatter((SKILL / "SKILL.md").read_text())["description"]
    assert ": " not in description and " #" not in description
    assert not description.startswith(("'", '"', "[", "{", ">", "|", "*", "&", "!", "%", "@", "`"))


def test_skill_md_stays_lean():
    assert len((SKILL / "SKILL.md").read_text().splitlines()) < 500


def test_the_folder_that_ships_holds_only_the_skill():
    # dev/ is a gitignored scratch folder that may exist in a working copy.
    names = {p.name for p in SKILL.iterdir()} - {"dev", ".DS_Store"}
    assert names == {"SKILL.md", "references"}
    assert "skills/blocky-lipsync/dev/" in (ROOT / ".gitignore").read_text()


def test_every_relative_link_resolves():
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text()):
            if target.startswith(("http://", "https://")):
                continue
            assert (doc.parent / target).exists(), f"{doc.name} links to missing {target}"


def test_every_reference_file_is_linked_from_skill_md():
    text = (SKILL / "SKILL.md").read_text()
    for ref in (SKILL / "references").glob("*.md"):
        assert f"references/{ref.name}" in text, f"{ref.name} is never mentioned in SKILL.md"


def test_every_command_the_skill_names_exists():
    # Commands appear at the start of a line in a code block, or right after a backtick in prose.
    top = _help()
    named = set()
    for doc in DOCS:
        named |= set(re.findall(r"(?m)^\s*blocky-lipsync ([a-z][a-z-]+)|`blocky-lipsync ([a-z][a-z-]+)", doc.read_text()))
    subs = {a or b for a, b in named}
    assert subs, "the skill names no commands at all"
    for sub in subs:
        assert sub in SUBCOMMANDS and sub in top, f"the skill names a command the tool lacks: {sub}"


def test_every_flag_the_skill_names_exists():
    helps = _help() + "".join(_help(sub) for sub in SUBCOMMANDS)
    named = set()
    for doc in DOCS:
        named |= set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", doc.read_text()))
    missing = sorted(flag for flag in named if flag not in helps)
    assert not missing, f"the skill names flags the command line does not have: {missing}"


def test_no_dashes_used_as_punctuation():
    for doc in DOCS:
        text = doc.read_text()
        assert chr(0x2014) not in text and chr(0x2013) not in text, doc.name
        assert "&mdash;" not in text and "&ndash;" not in text, doc.name
        assert not re.search(r"\w - \w", text), doc.name


def test_marketplace_manifest_points_at_the_skill():
    manifest = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert manifest["name"] and manifest["owner"]["name"]
    (entry,) = manifest["plugins"]
    assert entry["name"] == "blocky-lipsync"
    assert entry["source"].startswith("./")
    assert (ROOT / entry["source"] / "SKILL.md").exists()


def test_the_skill_refuses_songs_and_backing_tracks_and_says_why():
    text = (SKILL / "SKILL.md").read_text()
    flat = " ".join(text.split())
    description = _frontmatter(text)["description"]
    assert "including a backing track or instrumental (do not render a clip for it)" in description
    assert "Stop here if there is not" in flat
    assert "a voice over a backing track, do not run `render`" in flat
    assert "the lip-sync engine reads speech" in flat
    assert "random mouth shapes" in flat
