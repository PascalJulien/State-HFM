"""Our planner with the settings of the notebook of March 2025.

An earlier repository of the first author,
https://github.com/PascalJulien/State-HFM-ICRA, holds a first version of the
code with its results. Its benchmark notebook uses a cost of 1 for every change
of mode (k1 = k2 = 1) and a start in the forward navigation mode, where the present repository uses k1 = 2, k2 = 3 and a free
start mode. This solves the three navigation scenes with those settings and
prints the metrics next to the values read off the violin plots saved in that
notebook (read by eye, so good to about half a percent of the axis). GPU.
"""
import numpy as np

import common  # noqa: F401  (import paths)

import acquisition as Q

PLOTS = {  # length, minimum clearance, mean clearance, AOL
    ("two_rooms", "2WS"): (343, 8.2, 25.3, 0.585),
    ("two_rooms", "4WS"): (324, 8.3, 25.5, 0.04),
    ("warehouse", "2WS"): (201, 3.7, 6.4, 0.036),
    ("warehouse", "4WS"): (201, 3.7, 6.4, 0.032),
    ("procedural", "2WS"): (289, 5.3, 7.45, 0.025),
    ("procedural", "4WS"): (289, 5.3, 7.45, 0.023),
}
METRICS = ("path_length", "min_clearing", "mean_clearing", "aol")


def main():
    transitions = np.ones((4, 4)) - np.eye(4)
    print("means, recomputed (read off the plots of the notebook)")
    print("%-11s %-4s %16s %14s %14s %16s" % (
        "scene", "", "length", "min clear.", "mean clear.", "AOL"))
    for (scene, method), plot in PLOTS.items():
        delta = Q.CAMPAIGN_SCENES[scene][1]
        rows = []
        for run in Q.distinct_runs(scene) if scene == "procedural" else [0]:
            env, seed, tip = Q.campaign_problem(scene, run)
            driven, raw, _ = Q.solve(env, seed, tip, method, delta, transitions=transitions)
            m = Q.path_metrics(driven, raw, env, seed, tip)
            rows.append([m[k] for k in METRICS])
        mean = np.mean(rows, axis=0)
        print("%-11s %-4s %9.1f (%d) %8.2f (%.1f) %8.2f (%.4g) %9.3f (%.3g)" % (
            (scene, method) + tuple(v for pair in zip(mean, plot) for v in pair)), flush=True)


if __name__ == "__main__":
    main()
