#!/usr/bin/env python3
"""Smoke test Grafeo embedded mode without system-wide installs.

Installs `grafeo` into .deps/python if missing, then performs a minimal insert/query.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPS = ROOT / ".deps" / "python"


def ensure_grafeo() -> None:
    if str(DEPS) not in sys.path:
        sys.path.insert(0, str(DEPS))

    if importlib.util.find_spec("grafeo") is not None:
        return

    DEPS.mkdir(parents=True, exist_ok=True)
    print(f"Installing grafeo into {DEPS} ...")
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--quiet", "--target", str(DEPS), "grafeo"]
    )
    importlib.invalidate_caches()


def main() -> None:
    ensure_grafeo()

    from grafeo import GrafeoDB  # type: ignore

    db = GrafeoDB()
    db.execute("INSERT (:Person {name: 'Alice', age: 30})")
    result = db.execute("MATCH (p:Person) RETURN p.name, p.age")

    print(result)
    rows = result.to_list()
    assert rows, "Expected at least one row"
    assert rows[0]["p.name"] == "Alice", rows
    print("✅ Grafeo embedded smoke test passed")


if __name__ == "__main__":
    main()
