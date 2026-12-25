"""Write a corrected companion beside every committed file that holds SABRE SWAP counts from
before the scorer fix (KNOWN_ISSUES K-32, commit 7cb7928). The originals are only read.

  X.csv -> X.corrected.csv: the same rows and columns, with SABRE's SWAPs reduced by the circuit's
  own SWAP gates. In results/sabre_matrix/ the noise-weighted cost changes too; it depends on the
  couplers, so both values are taken from the same routes scored after the fix, in
  results/expanded_matrix/, once every other cell is confirmed equal.
  Summaries are recomputed from the corrected rows by the scripts that made the originals.

Usage: python scripts/write_corrected_files.py      (about 1 min)
"""
from __future__ import annotations

import contextlib, csv, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import analyse_structure, structure_benchmark_set, summarise_benchmark_set, summarise_scaling  # noqa: E402
from scripts.analyse_sabre_matrix import analyse, apply_criterion, load  # noqa: E402
from scripts.correct_sabre_swaps import program_swaps  # noqa: E402

W, M, H = "results/week3", "results/sabre_matrix", "results/hardware"


def companion(path):
    stem, ext = os.path.splitext(path)
    return f"{stem}.corrected{ext}"


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(companion(path), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def minus(value, n):
    """`value` less n, in the number format the file already uses."""
    return value if value in ("", "None") or not n else (str(float(value) - n) if "." in value else str(int(value) - n))


def raw_files():
    for path in (f"{W}/benchmark_set.csv", f"{W}/scaling.csv", f"{W}/noisy_simulation.csv"):
        rows = read(path)
        for r in rows:
            name = r.get("circuit") or f"{r['family']}_{r['n_qubits']}_s{r['circuit_seed']}"
            if r["method"].startswith("Qiskit"):
                r["swaps"] = minus(r["swaps"], program_swaps(name))
        write(path, rows)

    same = ("esp", "depth", "depth_2q", "depth_2q_cx", "n_2q_routed", "layout", "unitary_check")
    for config in ("a", "b", "b-decay", "c"):
        path = f"{M}/config_{config}.csv"
        fixed = {(r["circuit"], r["calibration"]): r for r in read(f"results/expanded_matrix/config_{config}.csv")}
        rows = read(path)
        for r in rows:
            new = fixed[r["circuit"], r["calibration"]]
            assert all(r[c] == new[c] for c in same), (config, r["circuit"])
            assert int(new["swaps"]) == int(r["swaps"]) - program_swaps(r["circuit"]), (config, r["circuit"])
            r["swaps"], r["noise_cost"] = new["swaps"], new["noise_cost"]
        write(path, rows)

    path = f"{H}/plan_candidates.csv"
    rows = read(path)
    for r in rows:
        r["sabre_swaps"] = minus(r["sabre_swaps"], program_swaps(r["circuit"]))
    write(path, rows)

    with open(f"{H}/jobs.jsonl", encoding="utf-8") as f:
        jobs = [json.loads(line) for line in f]
    for job in jobs:
        for pub in job.get("pubs", []):
            if pub["router"].startswith("Qiskit"):
                pub["swaps"] -= program_swaps(pub["circuit"])
        for name, router in job.get("routers", {}).items():
            if name.startswith("Qiskit"):
                router["swaps"] -= program_swaps(job["circuit"])
    with open(companion(f"{H}/jobs.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(job) + "\n" for job in jobs)


def summaries():
    """The original scripts, pointed at the corrected inputs."""
    bench = f"{W}/benchmark_set.csv"
    for module, names in ((summarise_benchmark_set, ("IN", "OUT")), (summarise_scaling, ("IN", "OUT")),
                          (structure_benchmark_set, ("SRC", "OUT_CIRC", "OUT_CORR"))):
        for name in names:
            setattr(module, name, companion(getattr(module, name)))
        module.main()
    sys.argv = ["analyse_structure.py", "--benchmark", companion(bench), "--out", companion(f"{W}/structure_summary.csv")]
    analyse_structure.main()

    data = load(M, corrected=True)
    report = analyse(data)
    report["verdict"] = apply_criterion(data, report)
    with open(companion(f"{M}/analysis.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, default=str)


def changed_cells(path):
    """(changed cells, columns they are in) between an original CSV and its companion."""
    a, b = read(path), read(companion(path))
    assert len(a) == len(b) and list(a[0]) == list(b[0]), path
    cells = [c for x, y in zip(a, b) for c in x if x[c] != y[c]]
    return len(cells), sorted(set(cells))


def main():
    raw_files()
    with contextlib.redirect_stdout(io.StringIO()):
        summaries()
    for folder in (W, M, H):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".corrected.csv"):
                n, cols = changed_cells(f"{folder}/{name.replace('.corrected', '')}")
                print(f"{folder}/{name}: {n} cells changed, in {', '.join(cols)}")


if __name__ == "__main__":
    main()
