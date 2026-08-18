"""Deterministic engine for the Wholesaling OS.

Everything in this package is deterministic: the same inputs produce the same
outputs, byte for byte, and no module here calls a model. The orchestrating
agent explains what these modules compute; it never supplies a value to them.

Module map
----------
config      Loading and caching of the Layer 3 YAML configuration.
provenance  Fact wrapper, hashing, and evidence tiers.
errors      Reason codes and the exception hierarchy.
policy      Market, source, and tool-allowlist gates.
resolution  Address normalization and entity resolution.
underwriting Comp selection, repair scoping, exit economics.
scoring     Deal score and buyer liquidity.
compliance  Contact eligibility.
validation  JSON Schema validation and Actor contract tests.
"""

__version__ = "1.0.0"

CALCULATION_VERSION = f"wholesaling-os-engine@{__version__}"
