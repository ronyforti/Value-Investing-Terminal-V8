#!/usr/bin/env python3
"""
Cross-Repo Valuation Kernel Parity & Static Invariant Gate (`check_kernel_sync.py`)
Verifies:
  1. Pure Python 3 standard-library imports only (zero third-party deps).
  2. Zero hardcoded company ticker literals in production math kernel.
  3. Zero banned academic terms / creator names in production math kernel.
  4. Byte-for-byte SHA-256 parity between Value-Investing-Terminal-V8 and
     sibling Value-Investing-Screener when both repos are present locally.
"""

import ast
import hashlib
import os
import sys
from pathlib import Path

BANNED_ACADEMIC_TERMS = (
    "sloan", "beneish", "greenwald", "schilit", "thorndike",
    "mauboussin", "gurley", "dso", "dpo", "ebitda",
)

SAMPLE_TICKERS = (
    "BKNG", "MELI", "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META",
    "TSLA", "ADBE", "PLTR", "FMX", "NVO", "GRBK", "CALM", "STLD", "KNSL", "NU",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_static_invariants(kernel_path: Path) -> list[str]:
    errors: list[str] = []
    text = kernel_path.read_text(encoding="utf-8")
    lower = text.lower()

    for term in BANNED_ACADEMIC_TERMS:
        if term in lower:
            errors.append(f"Banned academic term '{term}' found in {kernel_path}")

    for ticker in SAMPLE_TICKERS:
        if f'"{ticker}"' in text or f"'{ticker}'" in text:
            errors.append(f"Hardcoded ticker literal '{ticker}' found in {kernel_path}")

    tree = ast.parse(text, filename=str(kernel_path))
    stdlib_names = getattr(sys, "stdlib_module_names", set())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if stdlib_names and root not in stdlib_names:
                    errors.append(f"Non-stdlib import '{alias.name}' found in {kernel_path}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if stdlib_names and root not in stdlib_names:
                errors.append(f"Non-stdlib import '{node.module}' found in {kernel_path}")

    return errors


def main() -> int:
    v8_kernel = Path(__file__).resolve().parent / "valuation_kernel.py"
    if not v8_kernel.exists():
        print(f"FAIL: Missing V8 kernel at {v8_kernel}")
        return 1

    errors = check_static_invariants(v8_kernel)

    # Locate sibling Value-Investing-Screener repo if mounted alongside V8
    v8_root = v8_kernel.parents[1]
    screener_env = os.environ.get("SCREENER_REPO_ROOT")
    candidates = []
    if screener_env:
        candidates.append(Path(screener_env) / "src" / "valuation" / "valuation_kernel.py")
    candidates.append(v8_root.parent / "Value-Investing-Screener" / "src" / "valuation" / "valuation_kernel.py")

    screener_kernel = next((p for p in candidates if p.exists()), None)
    v8_hash = sha256_file(v8_kernel)

    if screener_kernel:
        sc_hash = sha256_file(screener_kernel)
        if v8_hash != sc_hash:
            errors.append(
                f"Kernel drift detected!\n  V8:       {v8_hash} ({v8_kernel})\n  Screener: {sc_hash} ({screener_kernel})"
            )
        else:
            print(f"PASS: Byte-for-byte SHA-256 kernel parity verified ({v8_hash[:12]}...)")
    else:
        print(f"INFO: Sibling Screener repo not present locally; verified V8 kernel static invariants ({v8_hash[:12]}...).")

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print("PASS: Pure stdlib, zero hardcoded tickers, and zero banned academic terms verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
