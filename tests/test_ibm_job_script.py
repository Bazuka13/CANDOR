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

_SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts")
SCRIPT = os.path.join(_SCRIPTS_DIR, "ibm_test_job.py")

# Every script that talks to IBM, and the ONE service method each may call.
IBM_SCRIPTS = {
    "ibm_test_job.py": {"backend"},     # fetch a backend to submit to
    "analyse_ibm_job.py": {"job"},      # fetch an existing job by ID; submits nothing
    "plan_hardware_runs.py": {"backend", "usage", "job"},   # read-only planning
    "ibm_day_run.py": {"backend"},      # one planned day; submits only with --submit
    "compare_calibrations.py": {"backend"},   # read-only calibration comparison
    "router_resources.py": {"job"},     # read-only: qubits and couplers each router used
    "hw3_devices.py": {"backends", "usage"},   # read-only: queues and calibrations of the available devices
    "hw3_run.py": {"backend", "job"},   # third series; sends only with --owner-approves-submission
    "hw3_standing.py": {"backend"},     # read-only: stored calibrations
    "hw3_job3_check.py": {"backend"},   # read-only: the conditions for job 3
    "hw3_regions.py": {"backend"},      # read-only: stored calibrations
    "hw3_diagnostics.py": {"backend"},  # read-only: the calibration of job 1
    "hw4_power.py": {"backend"},        # read-only: one calibration
    "hw4_run.py": {"backend", "job"},   # experiment 2; sends only with --owner-approves-submission
    "hw4_repeat.py": {"backend", "job"},   # experiment 2 with SABRE at 20 trials; sends only with --owner-approves-submission
    "hw4_place.py": {"backend"},        # read-only: stored calibrations
    "sabre_trials.py": {"backend"},     # read-only: stored calibrations
}


def _read(name: str) -> str:
    with open(os.path.join(_SCRIPTS_DIR, name), encoding="utf-8") as f:
        return f.read()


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


# ---------------------------------------------------------------------------
# The same credential rules, applied to every script that talks to IBM
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(IBM_SCRIPTS))
def test_every_ibm_script_builds_the_service_with_no_arguments(name):
    tree = ast.parse(_read(name))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", "")) == "QiskitRuntimeService"]
    assert calls, f"{name} does not use QiskitRuntimeService()"
    for c in calls:
        assert not c.args and not c.keywords, f"{name}: QiskitRuntimeService() must take no arguments"


@pytest.mark.parametrize("name", sorted(IBM_SCRIPTS))
@pytest.mark.parametrize("forbidden", [
    r"\btoken\b", r"api_key", r"\bapikey\b", r"save_account", r"active_account",
    r"os\.environ", r"getenv", r"QISKIT_IBM_TOKEN", r"\bpassword\b", r"\bsecret\b", r"crn:",
])
def test_no_ibm_script_handles_credentials(name, forbidden):
    assert not re.search(forbidden, _code_only(_read(name)), re.IGNORECASE), (
        f"{name}: credential-shaped code found: {forbidden}")


@pytest.mark.parametrize("name", sorted(IBM_SCRIPTS))
def test_service_is_used_only_for_its_one_purpose(name):
    """A chained call QiskitRuntimeService().job(...) is checked too, not just a variable."""
    tree = ast.parse(_read(name))
    used = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            v = n.value
            if isinstance(v, ast.Name) and v.id == "service":
                used.add(n.attr)
            if isinstance(v, ast.Call) and getattr(v.func, "id", "") == "QiskitRuntimeService":
                used.add(n.attr)
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print":
            names = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
            assert "service" not in names, f"{name} prints the service object"
    assert used == IBM_SCRIPTS[name], f"{name}: service used for {used}, allowed {IBM_SCRIPTS[name]}"


@pytest.mark.parametrize("name", ["analyse_ibm_job.py", "plan_hardware_runs.py", "hw3_devices.py"])
def test_read_only_scripts_cannot_submit(name):
    code = _code_only(_read(name))
    for forbidden in ("SamplerV2", "EstimatorV2", "Sampler(", ".run(", "Session(", "Batch("):
        assert forbidden not in code, f"{name} contains {forbidden!r}"


def test_planner_reads_only_named_quota_numbers():
    """service.usage() also returns instance and plan identifiers; they must never be read."""
    for name, raw in (("plan_hardware_runs.py", "quota_raw"), ("hw3_devices.py", "raw")):
        code = _code_only(_read(name))
        for ident in ("instance_id", "plan_id", "usage_consumed_ru", "usage_limit_ru"):
            assert ident not in code, f"{name} references {ident}"
        assert f"for k in QUOTA_FIELDS if k in {raw}" in code, "quota must be read through the allowlist"


def test_planner_identity_ignores_emission_order_and_global_phase():
    """D-33 rule 2: zero-SWAP circuits that differ only in gate interleaving or global
    phase are the same physical circuit; a moved SWAP is not."""
    import importlib, sys as _sys
    from qiskit import QuantumCircuit
    _sys.path.insert(0, _SCRIPTS_DIR)
    _sys.path.insert(0, os.path.dirname(os.path.abspath(_SCRIPTS_DIR)))
    same = importlib.import_module("plan_hardware_runs")._same_physical_circuit
    a = QuantumCircuit(3); a.h(0); a.x(1); a.global_phase = 0.0
    b = QuantumCircuit(3); b.x(1); b.h(0); b.global_phase = 1.144
    assert same(a, b)
    c = QuantumCircuit(3); c.swap(0, 1); c.cx(1, 2)
    d = QuantumCircuit(3); d.swap(1, 2); d.cx(1, 2)
    assert not same(c, d)
