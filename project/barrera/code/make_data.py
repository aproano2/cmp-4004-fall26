"""Generate the benchmark instances into data/instances.jsonl (deterministic).

Difficulty levels (20 instances each, 120 total):
  L1  4x4 classic, 6 givens
  L2  6x6 classic, 14 givens
  L3  9x9 classic, 36 givens
  L4  9x9 classic, 26 givens   (generator stops earlier if uniqueness forbids it)
  K6  6x6 Killer,  4 givens
  K9  9x9 Killer, 10 givens
The difficulty knob is (grid size, number of empty cells); Killer adds cage arithmetic.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sudoku import make_puzzle  # noqa: E402

LEVELS = [
    ("L1", 4, 6, False),
    ("L2", 6, 14, False),
    ("L3", 9, 36, False),
    ("L4", 9, 26, False),
    ("K6", 6, 4, True),
    ("K9", 9, 10, True),
]
PER_LEVEL = 20

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "instances.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("w") as f:
        for li, (name, n, clues, killer) in enumerate(LEVELS):
            for i in range(PER_LEVEL):
                p = make_puzzle(n, clues, seed=1000 * li + i, killer=killer, level=name)
                p["id"] = f"{name}-{i:02d}"
                f.write(json.dumps(p) + "\n")
    print(f"wrote {len(LEVELS) * PER_LEVEL} instances to {out}")
