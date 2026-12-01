"""Micro-benchmark template for the betterment loop.

Copy into the target repo, fill in your hot paths, keep the output
format: one ``name value`` line per metric (microseconds per op,
best of 5 repeats). The harness parses these lines automatically.

Lower is better by default. If a metric should grow (throughput,
score), list its name in ``.betterment.json`` → ``higher_is_better``.
"""
import sys
import timeit

sys.path.insert(0, "src")  # adjust to your layout

CASES = [
    # (name, statement, iterations per repeat)
    # ("parse", "parse('1.2.3')", 20000),
]

GLOBALS: dict = {
    # "parse": ...,
}


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "run"
    print(f"== {label} ==")
    for name, stmt, number in CASES:
        best = min(timeit.repeat(stmt, globals=GLOBALS, number=number, repeat=5))
        print(f"{name} {best / number * 1e6:.3f}")


if __name__ == "__main__":
    main()
