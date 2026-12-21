#!/usr/bin/env bash
#
# reproduce.sh -- rebuild the QRoute study from a clean clone.
#
# Runs four stages:
#   1. environment  -- build the pinned virtual environment and verify it
#                      matches requirements.lock.txt exactly
#   2. tests        -- run the full pytest suite, normally and under `python -O`
#   3. results      -- regenerate results/results.csv
#   4. figures      -- regenerate results/comparison.png and
#                      results/qiskit_comparison.png
#
# Usage:
#   ./reproduce.sh                 # all four stages
#   ./reproduce.sh env             # one stage only (env|tests|results|figures)
#   QROUTE_FIDELITY=0 ./reproduce.sh   # skip the Aer noisy simulation (faster)
#   QROUTE_PROFILE=timing ./reproduce.sh  # one untraced pass; mem_kb left empty
#
# What this script does NOT touch:
#   The tracked pilot file `results.csv` in the repository root. That is the
#   superseded single-instance pilot (see README) and is kept for the record.
#   Everything this script writes goes into `results/`, which is gitignored.
#
# Honesty notes (PROJECT_BRIEF.md ground rules 1 and 3):
#   - Every number in the report must trace to results/results.csv or to a
#     test in this suite. This script is the only sanctioned way to produce them.
#   - All fidelity and ESP numbers produced here are SIMULATION. No stage of
#     this script touches quantum hardware.

set -euo pipefail

# ---------------------------------------------------------------- settings --

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

VENV_DIR="${QROUTE_VENV:-.venv-pinned}"
LOCK_FILE="requirements.lock.txt"
EXPECTED_PY="3.12"
OUT_DIR="results"

# Benchmark parameters. These are recorded in results/run-manifest.txt so a
# later reader can tell which settings produced the CSV.
BACKEND="${QROUTE_BACKEND:-synthetic}"
BETA="${QROUTE_BETA:-10.0}"
WEIGHT="${QROUTE_WEIGHT:-1.0}"
MAX_NODES="${QROUTE_MAX_NODES:-20000}"
# QROUTE_TIME_LIMIT is accepted but has no effect: no search is clock-bounded any
# more (K-24, K-29), because a wall-clock bound makes the routing result depend on
# machine speed. max_nodes is the bound in force.
TIME_LIMIT="${QROUTE_TIME_LIMIT:-inert}"
FIDELITY="${QROUTE_FIDELITY:-1}"
# timing and memory are measured in separate passes (K-12): tracemalloc inflates
# runtime by 4-8x on the search-heavy rows, so one pass cannot report both honestly.
PROFILE="${QROUTE_PROFILE:-both}"

STAGE="${1:-all}"

# ----------------------------------------------------------------- helpers --

START_EPOCH=$(date +%s)

say()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
info() { printf '   %s\n' "$*"; }
die()  { printf '\n\033[1;31mFAILED: %s\033[0m\n' "$*" >&2; exit 1; }

elapsed() {
    local now
    now=$(date +%s)
    printf '%dm%02ds' $(( (now - START_EPOCH) / 60 )) $(( (now - START_EPOCH) % 60 ))
}

stage_time() {
    local label="$1" start="$2" end
    end=$(date +%s)
    info "stage '$label' took $(( end - start ))s"
}

# Resolve the venv's python regardless of platform layout.
venv_python() {
    if   [ -x "$VENV_DIR/Scripts/python.exe" ]; then echo "$VENV_DIR/Scripts/python.exe"
    elif [ -x "$VENV_DIR/bin/python" ];         then echo "$VENV_DIR/bin/python"
    else return 1
    fi
}

# Find a host interpreter to build the venv with.
host_python() {
    for cand in python3 python py; do
        if command -v "$cand" >/dev/null 2>&1; then
            # `py` on Windows needs a version argument to be useful; and the
            # Microsoft Store `python` shim exits non-zero on -V.
            if "$cand" -c 'import sys; sys.exit(0)' >/dev/null 2>&1; then
                echo "$cand"; return 0
            fi
        fi
    done
    return 1
}

# --------------------------------------------------------- stage 1: env -----

stage_env() {
    local t0; t0=$(date +%s)
    say "Stage 1/4  environment"

    [ -f "$LOCK_FILE" ] || die "$LOCK_FILE not found. Run from the repository root."

    local hostpy
    hostpy="$(host_python)" || die "no usable Python interpreter found on PATH"
    local hostver
    hostver="$("$hostpy" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
    info "host interpreter: $hostpy ($hostver)"

    case "$hostver" in
        "$EXPECTED_PY".*) : ;;
        *) printf '\n\033[1;33m   WARNING: requirements.lock.txt was frozen on Python %s.x;\n   this interpreter is %s. Pinned wheels may not resolve, and results\n   may differ. See docs/KNOWN_ISSUES.md (E-1).\033[0m\n' \
             "$EXPECTED_PY" "$hostver" ;;
    esac

    if ! venv_python >/dev/null 2>&1; then
        info "creating $VENV_DIR"
        "$hostpy" -m venv "$VENV_DIR" || die "could not create $VENV_DIR"
    else
        info "$VENV_DIR already exists, reusing it"
    fi

    local py
    py="$(venv_python)" || die "$VENV_DIR has no python after creation"

    # `uv venv` and some `python -m venv` invocations omit pip.
    if ! "$py" -m pip --version >/dev/null 2>&1; then
        info "bootstrapping pip"
        "$py" -m ensurepip --upgrade >/dev/null 2>&1 || die "ensurepip failed"
    fi

    info "installing $LOCK_FILE (this is the slow step on a cold cache)"
    "$py" -m pip install --quiet --disable-pip-version-check -r "$LOCK_FILE" \
        || die "pip install -r $LOCK_FILE failed"

    # Verify the environment matches the lock EXACTLY. A study whose
    # environment drifts from its lock file is not reproducible.
    info "verifying installed packages against the lock file"
    "$py" - "$LOCK_FILE" <<'PYEOF' || die "environment does not match $LOCK_FILE"
import sys, re
from importlib.metadata import distributions

lock_path = sys.argv[1]
want = {}
with open(lock_path, encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, ver = line.partition("==")
        if not ver:
            print(f"  unpinned line in lock file: {line!r}")
            sys.exit(1)
        want[re.sub(r"[-_.]+", "-", name).lower()] = ver

have = {}
for dist in distributions():
    nm = dist.metadata["Name"]
    if nm:
        have[re.sub(r"[-_.]+", "-", nm).lower()] = dist.version

# pip itself is deliberately not pinned (see docs/DECISIONS.md D-1).
have.pop("pip", None)
have.pop("setuptools", None)
have.pop("wheel", None)

missing  = sorted(k for k in want if k not in have)
extra    = sorted(k for k in have if k not in want)
mismatch = sorted(k for k in want if k in have and have[k] != want[k])

for k in missing:
    print(f"  MISSING : {k}=={want[k]}")
for k in extra:
    print(f"  EXTRA   : {k}=={have[k]}")
for k in mismatch:
    print(f"  VERSION : {k} want {want[k]}, have {have[k]}")

if missing or extra or mismatch:
    print(f"  {len(want)} packages expected; {len(missing)} missing, "
          f"{len(extra)} extra, {len(mismatch)} mismatched")
    sys.exit(1)

print(f"  OK: {len(want)} packages match requirements.lock.txt exactly")
PYEOF

    stage_time env "$t0"
}

# -------------------------------------------------------- stage 2: tests ----

stage_tests() {
    local t0; t0=$(date +%s)
    say "Stage 2/4  tests"

    local py
    py="$(venv_python)" || die "no virtual environment; run './reproduce.sh env' first"

    info "pytest (normal mode)"
    "$py" -m pytest -q || die "test suite failed"

    # K-1 was that `python -O` strips asserts, turning the verification checks
    # into no-ops. The suite must therefore also pass with asserts stripped.
    # pytest rewrites its own assertions at the AST level, so they survive -O.
    info "pytest (python -O, asserts stripped -- guards against K-1 regressing)"
    "$py" -O -m pytest -q || die "test suite failed under python -O"

    stage_time tests "$t0"
}

# ------------------------------------------------------ stage 3: results ----

stage_results() {
    local t0; t0=$(date +%s)
    say "Stage 3/4  results"

    local py
    py="$(venv_python)" || die "no virtual environment; run './reproduce.sh env' first"

    mkdir -p "$OUT_DIR"

    local fidelity_flag=()
    if [ "$FIDELITY" = "1" ]; then
        fidelity_flag=(--fidelity)
        info "Aer noisy simulation ENABLED (set QROUTE_FIDELITY=0 to skip)"
    else
        info "Aer noisy simulation SKIPPED (QROUTE_FIDELITY=0); sim_fidelity will be empty"
    fi

    info "running benchmarks: backend=$BACKEND beta=$BETA weight=$WEIGHT max_nodes=$MAX_NODES"
    info "profile=$PROFILE (timing and memory come from separate passes; K-12)"
    "$py" run_benchmarks.py \
        --backend "$BACKEND" \
        --beta "$BETA" \
        --weight "$WEIGHT" \
        --max-nodes "$MAX_NODES" \
        --profile "$PROFILE" \
        --out "$OUT_DIR" \
        "${fidelity_flag[@]}" \
        || die "run_benchmarks.py failed"

    [ -f "$OUT_DIR/results.csv" ] || die "$OUT_DIR/results.csv was not written"

    # Record exactly what produced this CSV, so a number in the report can be
    # traced back to a commit, an environment and a set of flags.
    {
        echo "QRoute results manifest"
        echo "generated_utc   : $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
        echo "git_commit      : $(git rev-parse HEAD 2>/dev/null || echo 'not a git checkout')"
        echo "git_describe    : $(git describe --tags --always --dirty 2>/dev/null || echo 'n/a')"
        echo "git_dirty       : $(test -n "$(git status --porcelain 2>/dev/null)" && echo yes || echo no)"
        # List what was uncommitted, so a reader can tell whether the dirt touched the
        # routing code or only documentation. "dirty: yes" alone does not say that.
        dirty_files="$(git status --porcelain 2>/dev/null | awk '{print $NF}' | tr '\n' ' ')"
        echo "git_dirty_files : ${dirty_files:-none}"
        echo "python          : $("$py" -c 'import sys; print(sys.version.replace(chr(10), " "))')"
        echo "qiskit          : $("$py" -c 'import qiskit; print(qiskit.__version__)')"
        echo "qiskit_aer      : $("$py" -c 'import qiskit_aer; print(qiskit_aer.__version__)')"
        echo "backend         : $BACKEND"
        echo "beta            : $BETA"
        echo "weight          : $WEIGHT"
        echo "max_nodes       : $MAX_NODES"
        # No search is clock-bounded any more (K-24, K-29); recorded as a reminder
        # that the bound in force is max_nodes, not a timeout.
        echo "time_limit_s    : inert (searches are bounded by max_nodes)"
        echo "fidelity        : $FIDELITY"
        # Which costs were measured and under what instrumentation. Without this a
        # reader cannot tell whether runtime_s was traced (K-12).
        echo "profile         : $PROFILE"
        echo "rows            : $(( $(wc -l < "$OUT_DIR/results.csv") - 1 ))"
        echo
        echo "All fidelity and ESP values in results.csv are SIMULATION, not hardware."
    } > "$OUT_DIR/run-manifest.txt"
    info "wrote $OUT_DIR/run-manifest.txt"

    # Surface rows that must not be read as completed A* results.
    "$py" - "$OUT_DIR/results.csv" <<'PYEOF'
import sys, pandas as pd
df = pd.read_csv(sys.argv[1])
print(f"   rows: {len(df)}")
if "fallback" in df:
    fb = df[df["fallback"] == True]
    print(f"   greedy-fallback rows (NOT completed A* results): {len(fb)}")
    for _, r in fb.iterrows():
        print(f"     - {r['circuit']:8s} {r['method']}")
if "unitary_check" in df:
    print("   unitary_check:", dict(df["unitary_check"].value_counts()))
if "sim_fidelity" in df:
    print(f"   rows with a fidelity value: {int(df['sim_fidelity'].notna().sum())}/{len(df)}")
PYEOF

    stage_time results "$t0"
}

# ------------------------------------------------------ stage 4: figures ----

stage_figures() {
    local t0; t0=$(date +%s)
    say "Stage 4/4  figures"

    # run_benchmarks.py emits both figures as part of stage 3. Verify rather
    # than regenerate, so the figures always come from the same run as the CSV.
    local missing=0
    for f in comparison.png qiskit_comparison.png; do
        if [ -f "$OUT_DIR/$f" ]; then
            info "$OUT_DIR/$f  ($(wc -c < "$OUT_DIR/$f") bytes)"
        else
            printf '   MISSING: %s\n' "$OUT_DIR/$f"
            missing=1
        fi
    done
    [ "$missing" -eq 0 ] || die "expected figures were not produced; re-run stage 'results'"

    stage_time figures "$t0"
}

# -------------------------------------------------------------- dispatch ----

case "$STAGE" in
    all)     stage_env; stage_tests; stage_results; stage_figures ;;
    env)     stage_env ;;
    tests)   stage_tests ;;
    results) stage_results ;;
    figures) stage_figures ;;
    *)       die "unknown stage '$STAGE' (expected: all|env|tests|results|figures)" ;;
esac

say "Done in $(elapsed)"
if [ "$STAGE" = "all" ] || [ "$STAGE" = "results" ]; then
    info "results:  $OUT_DIR/results.csv"
    info "manifest: $OUT_DIR/run-manifest.txt"
    info "figures:  $OUT_DIR/comparison.png, $OUT_DIR/qiskit_comparison.png"
    info "Reminder: these are simulation results. The tracked results.csv in the"
    info "repository root is the superseded pilot and was not modified."
fi
