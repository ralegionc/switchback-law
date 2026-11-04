"""Path length per fix (75th percentile of fix-to-fix distance) for every round 2 track."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_r2 import animals, hikers, tortoises  # noqa: E402
from r2 import path_per_fix  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    for name, loader in [("animals", animals), ("tortoises", tortoises), ("hikers", hikers)]:
        rows = [(it[0], it[1], path_per_fix(it[2].assign(individual=it[1]))) for it in loader()]
        pd.DataFrame(rows, columns=["group", "individual", "path_per_fix"]).to_csv(
            ROOT / "results" / f"r2_fixspacing_{name}.csv", index=False)
        print(name, len(rows), flush=True)
