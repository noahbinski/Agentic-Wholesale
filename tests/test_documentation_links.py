"""Cross-reference integrity.

A workspace whose documents point at files that do not exist decays quickly: the
first dead link teaches the reader that paths are approximate, and after that
nobody checks any of them. This test keeps them exact.
"""
from __future__ import annotations

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}

# Backticked paths that look like workspace files. Requires a directory separator
# or a known top-level filename, so ordinary code identifiers are not treated as paths.
PATH_PATTERN = re.compile(
    r"`("
    r"(?:_config|shared|stages|engine|data_model|orchestration|integrations|app|tests|docs|setup|runs)"
    r"/[A-Za-z0-9_./*<>-]+"
    r"|CLAUDE\.md|CONTEXT\.md|README\.md|WORKSPACE_MANIFEST\.json|requirements\.txt"
    r")`"
)

# Placeholders that are intentionally unresolvable.
PLACEHOLDER_MARKERS = ("<STATE>", "*", "<actor_slug>", "<COUNTY>", "<CITY>", "<MLS_NAME>",
                       "<NAME>", "<N>", "<artifact>", "<ext>", "<id>", "<uuid>")


def markdown_files() -> list[Path]:
    return [
        p for p in ROOT.rglob("*.md")
        if not any(part in SKIP_DIRS for part in p.parts)
    ]


def referenced_paths(text: str) -> set[str]:
    found = set()
    for match in PATH_PATTERN.finditer(text):
        candidate = match.group(1)
        if any(marker in candidate for marker in PLACEHOLDER_MARKERS):
            continue
        found.add(candidate)
    return found


@pytest.mark.parametrize("doc", markdown_files(), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_referenced_workspace_paths_exist(doc: Path):
    text = doc.read_text(encoding="utf-8")
    missing = []
    for reference in sorted(referenced_paths(text)):
        target = ROOT / reference

        # A reference may point at a file, a directory, or a file:anchor form.
        if target.exists():
            continue
        base = reference.split(":", 1)[0]
        if (ROOT / base).exists():
            continue
        missing.append(reference)

    assert not missing, f"{doc.relative_to(ROOT)} references missing paths: {missing}"


def test_canonical_sources_map_points_at_real_locations():
    text = (ROOT / "shared" / "CANONICAL_SOURCES.md").read_text(encoding="utf-8")
    for reference in sorted(referenced_paths(text)):
        assert (ROOT / reference).exists(), f"canonical source {reference} does not exist"


def test_every_runbook_referenced_in_the_index_exists():
    index = (ROOT / "shared" / "runbooks" / "README.md").read_text(encoding="utf-8")
    for name in re.findall(r"`([a-z_]+\.md)`", index):
        assert (ROOT / "shared" / "runbooks" / name).exists(), f"runbook {name} is indexed but missing"


def test_every_runbook_on_disk_is_indexed():
    index = (ROOT / "shared" / "runbooks" / "README.md").read_text(encoding="utf-8")
    for path in (ROOT / "shared" / "runbooks").glob("*.md"):
        if path.name == "README.md":
            continue
        assert f"`{path.name}`" in index, f"runbook {path.name} exists but is not indexed"


def test_every_schema_is_listed_in_the_schema_readme():
    index = (ROOT / "shared" / "schemas" / "README.md").read_text(encoding="utf-8")
    for path in (ROOT / "shared" / "schemas").glob("*.schema.json"):
        assert path.name in index, f"schema {path.name} exists but is not in the index"


def test_docs_index_matches_the_docs_directory():
    index = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    for path in (ROOT / "docs").glob("*.md"):
        if path.name == "README.md":
            continue
        assert f"`{path.name}`" in index, f"{path.name} exists but is not in the docs index"


def test_config_index_covers_every_config_subdirectory():
    index = (ROOT / "_config" / "README.md").read_text(encoding="utf-8")
    for path in (ROOT / "_config").iterdir():
        if not path.is_dir():
            continue
        assert f"`{path.name}/`" in index, f"_config/{path.name}/ is not in the index"


def defined_test_names() -> set[str]:
    names: set[str] = set()
    for path in (ROOT / "tests").rglob("test_*.py"):
        names |= set(re.findall(r"^def (test_\w+)", path.read_text(encoding="utf-8"), re.M))
    return names


def test_every_test_named_in_acceptance_criteria_exists():
    """A criterion citing a test that does not exist reads as verified when it isn't.

    That is worse than a blank cell: it takes a gap and dresses it as coverage.
    """
    text = (ROOT / "docs" / "ACCEPTANCE.md").read_text(encoding="utf-8")
    defined = defined_test_names()
    missing = []
    for row in text.splitlines():
        if not row.startswith("|"):
            continue
        cells = row.split("|")
        if len(cells) < 5:
            continue
        for cited in re.findall(r"`(test_\w+)", cells[-2]):
            # The table truncates long names, so a prefix match counts.
            if cited not in defined and not any(d.startswith(cited) for d in defined):
                missing.append(cited)
    assert not missing, f"ACCEPTANCE.md cites tests that do not exist: {missing}"


def schema_tables() -> tuple[set[str], set[str]]:
    sql = (ROOT / "data_model" / "schema.sql").read_text(encoding="utf-8")
    pairs = set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)\.(\w+)", sql))
    return {f"{s}.{t}" for s, t in pairs}, {t for _, t in pairs}


def test_every_table_named_in_a_surface_contract_exists():
    """The UI renders canonical data. A surface sourcing a table nobody built
    cannot render anything, and the contract is fiction until someone tries it."""
    text = (ROOT / "app" / "SURFACES.md").read_text(encoding="utf-8")
    qualified, bare = schema_tables()
    named: set[str] = set()
    for block in re.findall(r"\*\*Sources\.\*\*(.+?)(?:\n\n)", text, re.S):
        named |= set(re.findall(r"`([\w.]+)`", block))
    missing = sorted(n for n in named if n not in qualified and n.split(".")[-1] not in bare)
    assert not missing, f"SURFACES.md sources tables that do not exist: {missing}"
    assert named, "no source tables were found; the extraction pattern has drifted"


def test_the_surface_index_matches_the_surface_contracts():
    contracts = (ROOT / "app" / "SURFACES.md").read_text(encoding="utf-8")
    index = (ROOT / "app" / "README.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## \d+\. (.+)$", contracts, re.M)
    assert headings, "no surface headings found"
    for name in headings:
        assert name in index, f"surface {name!r} is contracted but not in the index"
    assert len(headings) == len(re.findall(r"^\| *\d+ \|", index, re.M))


def test_every_stage_has_a_populated_references_readme():
    for stage in sorted((ROOT / "stages").iterdir()):
        if not stage.is_dir():
            continue
        readme = stage / "references" / "README.md"
        assert readme.exists(), f"{stage.name} has no references README"
        text = readme.read_text(encoding="utf-8")
        assert len(text) > 500, f"{stage.name} references README is a stub"
        assert "## Loads from" in text
        assert "## Stage-local aids" in text


# --- The ICM layer split ----------------------------------------------------
#
# Layer 3 is the factory: reference material stable across runs. Layer 4 is the
# product: artifacts unique to this run. A `_config/` policy file listed under
# Layer 4 tells an agent to treat a standing rule as this run's input, which is
# how a stage ends up re-deciding policy per deal.

STAGE_CONTEXTS = sorted((ROOT / "stages").glob("*/CONTEXT.md"))

# Relative references, which the repo-rooted PATH_PATTERN above does not see.
RELATIVE_PATH = re.compile(r"`((?:\.\./|\./)[A-Za-z0-9_./*<>-]+)`")


def layer_block(text: str, heading: str, until: str) -> str:
    assert heading in text, f"missing {heading!r}"
    start = text.index(heading)
    end = text.index(until, start) if until in text[start:] else len(text)
    return text[start:end]


@pytest.mark.parametrize("context", STAGE_CONTEXTS,
                         ids=lambda p: p.parent.name)
def test_layer_3_references_resolve(context: Path):
    """Layer 3 is named paths, not a description of where to look."""
    block = layer_block(context.read_text(encoding="utf-8"),
                        "### Layer 3", "### Layer 4")
    references = RELATIVE_PATH.findall(block)
    assert references, f"{context.parent.name} names no Layer 3 paths"
    for reference in references:
        # The certified market pack is per-state; `_template` is the shipped form.
        probe = reference.replace("<STATE>", "_template")
        assert (context.parent / probe).exists(), (
            f"{context.parent.name} Layer 3 points at {reference}, which does not exist"
        )


@pytest.mark.parametrize("context", STAGE_CONTEXTS,
                         ids=lambda p: p.parent.name)
def test_layer_4_holds_only_per_run_artifacts(context: Path):
    """A stable policy file under Layer 4 is a layer violation, not a shortcut."""
    text = context.read_text(encoding="utf-8")
    block = layer_block(text, "### Layer 4", "## Deterministic Process")
    leaked = [
        token for token in re.findall(r"`([^`]+)`", block)
        if "_config/" in token or "shared/" in token
    ]
    assert not leaked, (
        f"{context.parent.name} lists stable policy under Layer 4: {leaked}"
    )


@pytest.mark.parametrize("context", STAGE_CONTEXTS,
                         ids=lambda p: p.parent.name)
def test_no_input_is_listed_under_both_layers(context: Path):
    """Stage 12 once listed the approval matrix as reference and as working
    material at the same time. One fact, one home, applies to layers too."""
    text = context.read_text(encoding="utf-8")
    reference = layer_block(text, "### Layer 3", "### Layer 4").lower()
    working = layer_block(text, "### Layer 4", "## Deterministic Process").lower()
    for item in re.findall(r"^- (.+)$", working, re.M):
        stem = item.split(" — ")[0].strip().strip("`")
        assert stem and stem not in reference, (
            f"{context.parent.name} lists {stem!r} under both layers"
        )


def test_no_stage_keeps_the_vague_layer_3_placeholder():
    """`Additional files explicitly required by this stage` named nothing, so it
    constrained nothing. Every stage now points at its own references index."""
    for context in STAGE_CONTEXTS:
        text = context.read_text(encoding="utf-8")
        assert "Additional files explicitly required" not in text, context.parent.name
        assert "./references/README.md" in layer_block(text, "### Layer 3", "### Layer 4"), (
            f"{context.parent.name} Layer 3 does not point at its references index"
        )
