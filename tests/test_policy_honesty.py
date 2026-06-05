"""Enforce the no-cheat boundary structurally on the agent-edited policy file.

Uses AST (not raw substring scanning) so the policy's own docstring -- which
legitimately *names* the forbidden modules to warn against them -- doesn't trip
the check. We assert on actual imports and calls.
"""

import ast
import os

import policy.policy as policy
from harness.view import assert_scalar_knobs

_POLICY_SRC = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "policy", "policy.py"
)

# The policy may not reach the dataset, the engine, OR the scoring system --
# a real Classic-mode player sees stats but does not know the OVR/wins formula.
_FORBIDDEN_MODULES = ("harness.data", "harness.engine", "harness.scoring")
_FORBIDDEN_CALLS = (
    "open", "load_players", "build_valid_pairs",
    "team_ovr", "wins_from_ovr", "adj_defensive", "score_roster", "wins",
)
# The distinctive §4 denominators -- if these literals appear, someone pasted the
# formula in. The loop must DISCOVER good weights from win outcomes, not copy them.
_FORMULA_LITERALS = ("133.4", "39.7", "29.3")


def _src():
    return open(_POLICY_SRC, encoding="utf-8").read()


def _tree():
    return ast.parse(_src())


def test_policy_imports_no_dataset_modules():
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not any(alias.name.startswith(m) for m in _FORBIDDEN_MODULES), \
                    f"policy.py must not import {alias.name!r}"
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            assert not any(mod.startswith(m) for m in _FORBIDDEN_MODULES), \
                f"policy.py must not import from {mod!r}"


def test_policy_makes_no_dataset_calls():
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Call):
            fn = node.func
            name = getattr(fn, "id", None) or getattr(fn, "attr", None)
            assert name not in _FORBIDDEN_CALLS, \
                f"policy.py must not call {name!r} (no reading the full dataset)"


def test_policy_does_not_hardcode_the_formula():
    src = _src()
    for lit in _FORMULA_LITERALS:
        assert lit not in src, (
            f"policy.py contains {lit!r} -- that looks like a pasted scoring "
            "denominator. Discover weights from win outcomes, don't copy the formula."
        )


def test_policy_has_no_configure_hook():
    # configure() is the oracle-baseline data hook; the strict policy must not
    # define it (that would be a back door to the full dataset).
    assert not hasattr(policy, "configure")


def test_knobs_are_scalars_only():
    assert_scalar_knobs(policy.KNOBS)  # raises if any knob is a list/dict/array
