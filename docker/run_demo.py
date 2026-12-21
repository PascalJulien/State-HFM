"""Demo: recompute our side of the comparison and the RRT baseline, and check
both against the results shipped in the repository.

1. ``scripts/acquire_comparison.py`` solves 70 planning problems on the GPU:
   the 24 problems of the five benchmark scenes for the 2WS and the 4WS
   vehicle, the sweeps of the steering saturation and of a speed ratio, and
   two scenes at other transition costs.
2. The new and the shipped paths are measured by the same Bench-MR metrics.
3. The RRT campaign on Two-Rooms is run again (20 seeds, CPU).

Pass criterion: every solve returns a path; length and swept area within 1 %,
minimum clearance within 0.1 cell and the same number of cusps on every
problem; 20/20 RRT runs identical to the shipped ones.
"""
import os
import subprocess
import sys

import numpy as np

import common

PARTS = {"campaigns": 48, "modes": 18, "reference_costs": 4}


def compare(part, expected):
    """Compare one part, problem by problem. Returns (all good, new metrics)."""
    old = common.our_metrics(common.SHIPPED, part)
    new = common.our_metrics(common.REBUILT, part)
    bad, worst = [], {"length %": 0.0, "area %": 0.0, "clearance": 0.0}
    for key, a in old.items():
        b = new.get(key)
        if b is None:
            bad.append(key + " (no path)")
            continue
        gap = {"length %": 100 * abs(b["path_length"] / a["path_length"] - 1),
               "area %": 100 * abs(b["swept_area_m2"] / a["swept_area_m2"] - 1),
               "clearance": abs(b["min_clearing"] - a["min_clearing"])}
        worst = {k: max(worst[k], v) for k, v in gap.items()}
        if (gap["length %"] > 1 or gap["area %"] > 1 or gap["clearance"] > 0.1
                or a["n_cusps"] != b["n_cusps"]):
            bad.append("%s %s cusps %d -> %d" % (
                key, {k: round(v, 3) for k, v in gap.items()}, a["n_cusps"], b["n_cusps"]))
    print("[demo] %s: %d/%d paths, %d outside the tolerance; largest gaps: %s"
          % (part, len(new), expected, len(bad),
             ", ".join("%s %.3g" % kv for kv in worst.items())))
    for line in bad:
        print("[demo]   " + line)
    return len(new) == expected and not bad, old, new


def show(old, new):
    """Means per scene and vehicle: recomputed (shipped)."""
    print("\n[demo] our planner, recomputed (shipped); lengths in cells")
    print("%-15s %-4s %17s %15s %15s %17s %15s %8s" % (
        "scene", "", "length", "min clear.", "mean clear.", "swept m2", "AHE rad", "solve s"))
    for scene in common.SCENES:
        for method in ("2WS", "4WS"):
            keys = [k for k, m in old.items() if (m["scene"], m["method"]) == (scene, method)]
            keys = [k for k in keys if k in new]
            if not keys:
                continue
            cells = []
            for name, fmt in (("path_length", "%.1f"), ("min_clearing", "%.2f"),
                              ("mean_clearing", "%.2f"), ("swept_area_m2", "%.1f"),
                              ("ahe", "%.3f")):
                cells.append("%s (%s)" % tuple(
                    fmt % np.mean([d[k][name] for k in keys]) for d in (new, old)))
            print("%-15s %-4s %17s %15s %15s %17s %15s %8.2f" % (
                (scene, method) + tuple(cells) + (np.mean([new[k]["solve_s"] for k in keys]),)))


def main():
    print("[demo] outputs in", common.OUT, flush=True)
    script = os.path.join(common.REPO, "scripts", "acquire_comparison.py")
    subprocess.run([sys.executable, script, "--out", common.REBUILT], check=True)
    ok = True
    for part, expected in PARTS.items():
        good, old, new = compare(part, expected)
        ok = ok and good
        if part == "campaigns":
            tables = old, new
    show(*tables)

    print("\n[demo] RRT on Two-Rooms, 20 runs", flush=True)
    import verify_campaigns
    keys = dict(verify_campaigns.PLANNER_KEY)
    verify_campaigns.PLANNER_KEY.clear()
    verify_campaigns.PLANNER_KEY["RRT"] = keys["RRT"]
    reference = verify_campaigns.B.load_campaign("two_rooms")
    for run in reference["runs"]:
        run["plans"] = {"RRT": run["plans"]["RRT"]}
    verify_campaigns.B.load_campaign = lambda name: reference
    ok = verify_campaigns.main("two_rooms") == 0 and ok

    print("[demo] RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
