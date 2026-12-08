"""Run the numbered analysis stages from the repository root."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STAGES = sorted((ROOT / "scripts").glob("[0-9][0-9]_*.py"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the critical-mineral risk analysis pipeline.")
    parser.add_argument("--list", action="store_true", help="List stages without running them.")
    parser.add_argument("--start", type=int, default=1, help="First numbered stage to run.")
    parser.add_argument("--end", type=int, default=23, help="Last numbered stage to run.")
    args = parser.parse_args()
    selected = [path for path in STAGES if args.start <= int(path.name[:2]) <= args.end]
    if args.list:
        for path in selected:
            print(path.relative_to(ROOT).as_posix())
        return
    for folder in ("data/processed", "outputs/figures"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    for path in selected:
        print(f"Running {path.name}", flush=True)
        subprocess.run([sys.executable, str(path)], cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
