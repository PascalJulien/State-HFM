"""Paths and measurements shared by the scripts of docker/."""
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ("scripts", "generators", ""):
    sys.path.insert(0, os.path.join(REPO, folder))

os.environ["OUT_DIR"] = os.environ.get("OUT_DIR") or tempfile.mkdtemp(prefix="shfm-")
OUT = os.path.abspath(os.environ["OUT_DIR"])
SHIPPED = os.path.join(REPO, "data", "comparison")
REBUILT = os.path.join(OUT, "comparison")
SCENES = ("two_rooms", "warehouse", "procedural", "docking", "narrow_passage")


def our_metrics(root, part="campaigns"):
    """``{key: metrics}`` of the paths of one acquisition part, cleaned and
    measured as the figure scripts of the repository do."""
    import study_tools as S
    from shfm import metrics as M

    S.DATA = os.path.dirname(root)
    rows, paths = S.load_part(os.path.basename(root), part)
    out = {}
    for row in rows or []:
        key = row["key"]
        if key not in paths:
            continue
        scene, run, method = row["scene"], int(row.get("run") or 0), row["method"]
        path, _ = S.clean_path(paths[key], scene, run, method)
        env, goal = S.scene_env(scene, run), S.endpoints(scene, run)[1]
        m = S.measure(path, env, goal)
        m["ahe"] = M.approach_heading_error(path, goal[2], env.vehicle.length * env.zoom)
        m["man"] = S.frac_man(path)
        out[key] = dict(m, scene=scene, method=method, solve_s=float(row["solve_s"]))
    return out
