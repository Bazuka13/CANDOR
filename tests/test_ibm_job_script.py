"""The IBM job script must never handle a credential (Week 3 requirement).

Credentials may be loaded ONLY by calling QiskitRuntimeService() with no arguments.
These tests read the script's source and AST, so they run without an IBM account and
fail if any future edit passes a token, reads one from the environment, saves an
account, prints the service or its account, or writes anything secret-shaped.
"""

from __future__ import annotations

import ast
import os
import re

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "ibm_test_job.py")


@pytest.fixture(scope="module")
def src() -> str:
    with open(SCRIPT, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def tree(src) -> ast.AST:
    return ast.parse(src)


def _code_only(src: str) -> str:
    """Source with docstrings and comments removed, so prose can explain the rules."""
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                node.body[0] = ast.Pass()
    return ast.unparse(tree)


def test_service_is_constructed_only_with_no_arguments(tree):
    calls = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "QiskitRuntimeService"]
    assert calls, "the script no longer loads a live backend through QiskitRuntimeService()"
    for c in calls:
        assert not c.args and not c.keywords, "QiskitRuntimeService() must be called with no arguments"


@pytest.mark.parametrize("forbidden", [
    r"\btoken\b", r"api_key", r"\bapikey\b", r"save_account", r"active_account",
    r"os\.environ", r"getenv", r"QISKIT_IBM_TOKEN", r"\bpassword\b", r"\bsecret\b",
])
def test_no_credential_handling_in_code(src, forbidden):
    code = _code_only(src)
    assert not re.search(forbidden, code, re.IGNORECASE), f"credential-shaped code found: {forbidden}"


def test_the_service_object_is_never_printed_or_recorded(tree):
    """`service` may be used to fetch a backend and nothing else."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "print":
            names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            assert "service" not in names, "the service object is printed"
    uses = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "service"]
    attrs = [n for n in ast.walk(tree)
             if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "service"]
    assert {a.attr for a in attrs} <= {"backend"}, f"service used for more than .backend(): {[a.attr for a in attrs]}"
    assert len(uses) <= 2


def test_default_is_a_dry_run(tree, src):
    """--submit must be an opt-in store_true flag; without it a fake backend is used."""
    submit = [n for n in ast.walk(tree)
              if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_argument"
              and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == "--submit"]
    assert len(submit) == 1
    kw = {k.arg: k.value for k in submit[0].keywords}
    assert isinstance(kw.get("action"), ast.Constant) and kw["action"].value == "store_true"
    assert "default" not in kw
    assert "FakeBrisbane" in _code_only(src)


def test_job_record_fields_contain_nothing_secret(src):
    code = _code_only(src)
    start = code.index("record = dict(")
    block = code[start:code.index(")", code.index("kind="))]
    keys = set(re.findall(r"(\w+)=", block))
    assert {"job_id", "backend", "shots", "submitted_utc", "calibration_timestamp"} <= keys
    assert not {k for k in keys if re.search(r"token|key|secret|password|account|instance|channel", k)}
