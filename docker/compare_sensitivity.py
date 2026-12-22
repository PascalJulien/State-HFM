"""Compare a rebuilt parameter study with the shipped one, column by column.

    python scripts/acquire_sensitivity.py --part <parts> --out <OUT_DIR>/sensitivity
    python docker/compare_sensitivity.py
"""
import csv
import os

import numpy as np

import common

FILES = ("resolution/sweep_resolution.csv", "one_parameter/swept_1d_two_rooms.csv",
         "k1_k2_map/rows.csv", "recommended/rows.csv", "clearance_cap/rows.csv")
MACHINE = ("solve_s", "gpu_mb")


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def main():
    for name in FILES:
        new_file = os.path.join(common.OUT, "sensitivity", name)
        if not os.path.exists(new_file):
            print("%s: not rebuilt" % name)
            continue
        with open(new_file) as f:
            new = list(csv.DictReader(f))
        with open(os.path.join(common.REPO, "data", "sensitivity", name)) as f:
            old = list(csv.DictReader(f))
        print("\n%s: %d rows, %d shipped" % (name, len(new), len(old)))
        for column in old[0]:
            pairs = [(number(a[column]), number(b.get(column))) for a, b in zip(old, new)]
            pairs = [p for p in pairs if None not in p and np.all(np.isfinite(p))]
            if not pairs:
                same = sum(a[column] == b.get(column) for a, b in zip(old, new))
                print("  %-24s text, %d/%d equal" % (column, same, len(old)))
                continue
            a, b = np.array(pairs).T
            rel = np.abs(b - a) / np.maximum(np.abs(a), 1e-9)
            note = " (machine)" if any(k in column.lower() for k in MACHINE) else ""
            print("  %-24s identical %d/%d, within 1%% %d/%d, max |diff| %.4g%s"
                  % (column, np.sum(a == b), len(a), np.sum(rel <= 0.01), len(a),
                     np.abs(b - a).max(), note))


if __name__ == "__main__":
    main()
