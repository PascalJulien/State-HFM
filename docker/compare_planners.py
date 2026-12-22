"""Our planner against the sampling planners, both sides recomputed.

Reads the paths of ``run_demo.py`` and the campaigns of ``run_baselines.py``
from ``OUT_DIR`` and prints, per scene, the metrics of every planner, with the
values of the shipped files in parentheses. Then checks the claim of the paper
on the minimum clearance. CPU only.
"""
import gzip
import json
import os
import sys

import numpy as np

import common

from shfm import DEFAULT_VEHICLE, benchmark as B, metrics as M
import acquisition as Q

SCENES = common.SCENES[:4]
PLANNERS = ("RRT", "RRTstar", "InformedRRTstar", "SST", "SPARS")
COLUMNS = (("path_length", "%.1f"), ("min_clearing_distance", "%.2f"),
           ("mean_clearing_distance", "%.2f"), ("aol", "%.3f"), ("swept", "%.1f"),
           ("ahe", "%.2f"))
OURS = {"min_clearing_distance": "min_clearing", "mean_clearing_distance": "mean_clearing",
        "swept": "swept_area_m2"}


def planner_means(data, zoom):
    """``{planner: means}`` over the runs that reached the goal."""
    out = {}
    for name in PLANNERS:
        values, reached = [], 0
        for run in data["runs"]:
            plan = run["plans"].get(name)
            if not plan or not B.reached_goal(plan):
                continue
            reached += 1
            path = np.asarray(plan["trajectory"], dtype=float)[:, :3]
            goal = B.endpoints_of(run)[1]
            row = {k: plan["stats"].get(k) for k, _ in COLUMNS[:4]}
            with M.quiet():
                row["swept"] = M.swept_area(path, DEFAULT_VEHICLE, zoom)
            row["ahe"] = M.approach_heading_error(path, goal[2], DEFAULT_VEHICLE.length * zoom)
            values.append(row)
        out[name] = {k: np.mean([v[k] for v in values]) if values else np.nan
                     for k, _ in COLUMNS}
        out[name]["ok"] = "%d/%d" % (reached, len(data["runs"]))
    return out


def our_means(metrics, scene):
    out = {}
    for method in ("2WS", "4WS"):
        rows = [m for m in metrics.values() if (m["scene"], m["method"]) == (scene, method)]
        out["SHFM " + method] = {k: np.mean([r[OURS.get(k, k)] for r in rows])
                                 for k, _ in COLUMNS}
        out["SHFM " + method]["ok"] = "%d/%d" % (len(rows), len(rows))
    return out


def main():
    ours_new = common.our_metrics(common.REBUILT)
    ours_old = common.our_metrics(common.SHIPPED)
    claim = True
    for scene in SCENES:
        zoom = Q.CAMPAIGN_SCENES[scene][0]
        with gzip.open(os.path.join(common.REBUILT, "budget", scene + "_original.json.gz"),
                       "rt") as f:
            new = planner_means(json.load(f), zoom)
        old = planner_means(B.load_campaign(scene), zoom)
        new.update(our_means(ours_new, scene))
        old.update(our_means(ours_old, scene))
        print("\n%s: recomputed (shipped), means over the runs that reached the goal" % scene)
        print("%-16s %15s" % ("planner", "reached") + "".join(
            "%18s" % c for c in ("length", "min clear.", "mean clear.", "AOL", "swept m2",
                                 "AHE rad")))
        for name in new:
            print("%-16s %15s" % (name, "%s (%s)" % (new[name]["ok"], old[name]["ok"]))
                  + "".join("%18s" % ("%s (%s)" % (fmt % new[name][k], fmt % old[name][k]))
                            for k, fmt in COLUMNS))
        key = "min_clearing_distance"
        best = max(PLANNERS, key=lambda p: new[p][key])
        worst = min(new["SHFM 2WS"][key], new["SHFM 4WS"][key])
        good = worst > new[best][key]
        claim = claim and good
        print("minimum clearance: ours %.2f cells, best sampling planner %.2f (%s): %s"
              % (worst, new[best][key], best, "larger" if good else "NOT larger"))
    print("\n[compare] CLAIM larger minimum clearance on every scene: %s"
          % ("PASS" if claim else "FAIL"))
    return 0 if claim else 1


if __name__ == "__main__":
    sys.exit(main())
