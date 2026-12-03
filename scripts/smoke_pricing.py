#!/usr/bin/env python3
"""Bench/smoke: commercial SKU prices and version stay consistent across docs."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import betterment_loop as bl  # noqa: E402


def main() -> int:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    pricing = (ROOT / "PRICING.md").read_text(encoding="utf-8")
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    ok = 1
    for needle in ("$25", "$250", "betterment-loop", "betterment-loop-year"):
        if needle not in readme or needle not in pricing:
            print(f"missing {needle}", file=sys.stderr)
            ok = 0
    ver_m = re.search(r'version\s*=\s*"([^"]+)"', pyproject)
    if not ver_m or ver_m.group(1) != bl.__version__:
        print(
            f"version mismatch pyproject={ver_m.group(1) if ver_m else None} "
            f"module={bl.__version__}",
            file=sys.stderr,
        )
        ok = 0
    # Bench contract: name value (higher_is_better: pricing_ok)
    print(f"pricing_ok {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
