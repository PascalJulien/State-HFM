"""Re-run the campaigns of the sampling planners, three planners at a time.

``scripts/run_budget_campaigns.py`` runs the five planners side by side. They
have a wall-clock budget, so on a container with fewer than five CPUs they
would starve each other: this uses the same functions with a pool of three
(``PLANNER_JOBS``). CPU only.

    python docker/run_baselines.py [budget ...]     # default: original 1
"""
import functools
import os
import sys
from concurrent import futures

import common

import run_budget_campaigns as R


def main(budgets):
    jobs = int(os.environ.get("PLANNER_JOBS", "3"))
    pool = futures.ThreadPoolExecutor
    R.cf.ThreadPoolExecutor = functools.partial(lambda n, asked: pool(min(n, asked)), jobs)
    R.OUT = os.path.join(common.REBUILT, "budget")
    for budget in budgets:
        for scene in R.SCENES:
            R.run_scene(scene, None if budget == "original" else float(budget))


if __name__ == "__main__":
    main(sys.argv[1:] or ["original", "1"])
