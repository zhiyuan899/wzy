"""Compile the C11 sorter and record four synthetic checks in a JSON receipt."""

import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


CASES = [
    ("unique_order", 4, [(0, 2), (2, 1), (1, 3)], 0),
    ("multiple_orders", 4, [(0, 2), (1, 2), (2, 3)], 0),
    ("disconnected", 6, [(0, 1), (2, 3), (3, 4)], 0),
    ("cycle", 4, [(0, 1), (1, 2), (2, 0)], 1),
]


def main(receipt_path):
    source = Path(__file__).resolve().with_name("toposort.c")
    receipt = {
        "probe": "CX-003",
        "commit_sha": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "system": platform.platform(),
        "compiler": subprocess.check_output(["gcc", "--version"], text=True).splitlines()[0],
        "cases": [],
    }
    with TemporaryDirectory(prefix="cx003-build-") as temp:
        binary = Path(temp) / "toposort"
        compile_result = subprocess.run(
            ["gcc", "-std=c11", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
             "-Wconversion", "-Wshadow", "-O2", str(source), "-o", str(binary)],
            text=True, capture_output=True, check=False,
        )
        receipt["compile"] = {
            "exit_status": compile_result.returncode,
            "stderr": compile_result.stderr,
        }
        if compile_result.returncode == 0:
            for name, vertices, edges, expected in CASES:
                data = f"{vertices} {len(edges)}\n"
                data += "".join(f"{a} {b}\n" for a, b in edges)
                result = subprocess.run(
                    [str(binary)], input=data, text=True, capture_output=True,
                    timeout=5, check=False,
                )
                passed = result.returncode == expected
                if expected == 1:
                    passed = passed and not result.stdout and result.stderr == "cycle detected\n"
                else:
                    try:
                        order = [int(value) for value in result.stdout.split()]
                    except ValueError:
                        order = []
                    positions = {vertex: i for i, vertex in enumerate(order)}
                    passed = (passed and not result.stderr and sorted(order) == list(range(vertices))
                              and all(positions[a] < positions[b] for a, b in edges))
                receipt["cases"].append({
                    "name": name, "vertices": vertices, "edges": edges,
                    "input_sha256": hashlib.sha256(data.encode()).hexdigest(),
                    "expected_exit_status": expected, "exit_status": result.returncode,
                    "stdout": result.stdout, "stderr": result.stderr, "passed": passed,
                })
    receipt["passed"] = len(receipt["cases"]) == len(CASES) and all(
        case["passed"] for case in receipt["cases"]
    )
    output = json.dumps(receipt, indent=2)
    Path(receipt_path).write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
