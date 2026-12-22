---
venue: ICRA
year: 2026
repo: PascalJulien__State-HFM
url: https://github.com/PascalJulien/State-HFM
commit: 5d9234f
paper: "Path Planning for Four-Wheel Steering Forklifts in Constrained Spaces: A State-Embedded Hamiltonian Fast Marching Approach"
languages: Python, CUDA, C++
ros: none (SBPL taken from the ROS Noetic apt repository)
upstream_docker: none
replication_files: Dockerfile, Dockerfile.dockerignore, docker/common.py, docker/run_demo.py, docker/run_baselines.py, docker/compare_planners.py, docker/icra_settings.py, docker/compare_sensitivity.py
base_image: ubuntu:20.04 (micromamba binary from mambaorg/micromamba:1.5.10-jammy)
gpu_required: "yes"
data: bundled (maps, sampling-planner campaigns and shipped results, 27 MB)
demo: solves the 70 planning problems of the comparison again on the GPU, re-runs the 20 RRT runs of Two-Rooms, and checks both against the shipped results
run_command: docker build -t osrr/pascaljulien__state-hfm:demo . && docker run --rm --gpus all osrr/pascaljulien__state-hfm:demo
result: partial
result_detail: "Planner re-run on the GPU: 68/70 comparison paths match the shipped ones (all 48 benchmark paths within 2e-5 % in length), but 2 Narrow-Passage paths at k1=10, k2=50 change from run to run, so the demo prints FAIL; parameter study 447/447 rows identical and 352/352 within 1 %; RRT 20/20 identical; all 5 sampling planners re-run, our min clearance larger on 4/4 scenes (Two-Rooms 8.20 vs 5.85 cells, Warehouse 3.70 vs 0.89, procedural 5.26 vs 0.98, docking 13.73 vs 12.29); ICRA paper is paywalled, its own numbers were not compared"
fixes: "OMPL 1.5.2 built from source, SBPL from the ROS apt repository; packages missing from docs/install.md added (freeglut, GLU, OpenGL, PNG, expat, libccd, nlohmann-json); importlib_metadata added for nbconvert; CONDA_OVERRIDE_CUDA=11.8 so the solver picks cupy with CUDA without a GPU at build time; scripts/setup.sh capped at 3 jobs with a getconf shim; sampling planners run 3 at a time instead of 5"
image_size: 4.96 GB
build_minutes: 12
work_minutes: 105
date: "2026-12-21"
---

## Summary

`shfm` plans globally optimal paths for four-wheel-steering forklifts by solving an eikonal equation over position, heading and driving mode on the GPU. The repository ships both the code and the results behind its figures. We did not redraw the figures from the shipped files: we ran the planner and the sampling planners again and compared the new values with the shipped ones.

- **Our planner:** all 48 paths of the benchmark (24 problems, 2WS and 4WS) and the 18 paths of the steering sweeps match the shipped ones to better than 0.002 %.
- **Exception:** two paths, Narrow-Passage at the transition costs (10, 50), differ from the shipped ones and from one run to the next. They break the pass criterion, so the demo prints `FAIL`.
- **Sampling planners:** RRT reproduces its 20 runs exactly. The mean lengths of the other four are within 2.2 % of the shipped ones; their mean clearances and the number of SST runs that reach the goal vary a little more.
- **Claim of the abstract:** our minimum clearance is larger than that of every sampling planner on the four scenes, with both sides recomputed.

The result is `partial` for two reasons: the criterion failed on those two paths, and the text of the ICRA paper is not openly available, so its own tables were not compared.

## Repository

- **Which paper:** the README lists three publications. This entry is the first, ICRA 2026, pp. 6279-6286, DOI 10.1109/ICRA57385.2026.11697493. The figures and tables of this repository are those of the PhD thesis (`docs/reproducing-the-thesis.md`); no file maps them to the ICRA paper.
- **What the abstract claims:** better minimum clearance and predictability than RRT, RRT*, Informed-RRT* and SST in a standard benchmark (Bench-MR). The matching parts here are the five campaigns (`scripts/acquire_comparison.py`, `scripts/run_budget_campaigns.py`, notebooks 05, 07 and 08; thesis tables 5.4 and 5.7).
- **Earlier code:** the same author has a public repository, `PascalJulien/State-HFM-ICRA` (last push 2025-03-28), with a benchmark notebook and its plots. It uses other settings: every change of mode costs 1 (here k1 = 2, k2 = 3), and the start mode is fixed (here free). We assume it is the code of the submission; the paper could have used later settings.
- **Redrawing and recomputing:** the scripts of `generators/` read `data/` and only redraw, except `nav_function` and `state_system`. The `scripts/acquire_*.py` and campaign scripts recompute. Only the second kind counts below.

## Steps

1. **Paper:** no open copy found on HAL, arXiv, OpenAlex or Semantic Scholar (listed as closed). Only the abstract was read.
2. **Pass criterion, written before the first run:**
   - A: all 70 solves of `acquire_comparison.py` return a path; length and swept area within 1 %, minimum clearance within 0.1 cell, and the same number of cusps, for every problem.
   - B: RRT on Two-Rooms gives 20/20 runs identical, with the keys of `verify_campaigns.py`.
   - C: our minimum clearance is above the mean of every sampling planner on four scenes, everything recomputed.
   - The demo passes when A and B hold; C is printed by `docker/compare_planners.py`.
3. **Image:** the configuration of `docs/install.md` on Ubuntu 20.04, with `environment.yml` solved by micromamba (cupy 12.0.0, CUDA runtime 11.8; the authors had 10.2).
4. **Bench-MR did not build from the documented requirements.** Three attempts failed in turn:
   - `CMake Error: The following variables are used in this project, but they are set to NOTFOUND ... EXPAT_LIBRARY, GLUT_LIBRARY, GLU_LIBRARY, OPENGL_LIBRARY, PNG_LIBRARY`
   - `CCDWrapper.h:37:10: fatal error: ccd/ccd.h: No such file or directory`
   - `GridMaze.h:7:10: fatal error: nlohmann/json.hpp: No such file or directory`

   Fixed with seven apt packages. `libcairo2-dev` was added with them as a precaution; it was not tested whether it is needed.
5. **nbconvert:** `ModuleNotFoundError: No module named 'importlib_metadata'` with today's solution of `environment.yml`. Added with pip; notebook 00 then runs.
6. **Demo, three runs:** A failed each time on the same two paths, and B held each time. The criterion was not changed. Five more repeats of that part measured the spread (see Result).
7. **Sampling planners:** four scenes at the original budget (15 s, 5 s on Warehouse) and at 1 s, 40 minutes in all. Upstream runs five planners side by side; we ran three, one per CPU, so that they do not share their time budget.
8. **Parameter study:** all GPU parts except `memory` (799 rows), 12 minutes.
9. **Settings of the earlier notebook:** `docker/icra_settings.py`.

All containers ran with `--cpus=3`, builds with 3 jobs. `scripts/setup.sh` uses every core reported by `getconf`; the Dockerfile puts a `getconf` answering 3 first on the path for that step. The GPU (RTX 3090) stayed at or below 64 °C in our checks.

## Result

Default demo (third run):

```
[demo] campaigns: 48/48 paths, 0 outside the tolerance; largest gaps: length % 1.18e-05, area % 0, clearance 3.78e-06
[demo] modes: 18/18 paths, 0 outside the tolerance; largest gaps: length % 1.8e-05, area % 0, clearance 5.18e-06
[demo] reference_costs: 4/4 paths, 2 outside the tolerance; largest gaps: length % 0.696, area % 0.213, clearance 0.211
[demo]   narrow_passage__run00__2WS {'length %': 0.007, 'area %': 0.212, 'clearance': 0.014} cusps 10 -> 13
[demo]   narrow_passage__run00__4WS {'length %': 0.696, 'area %': 0.213, 'clearance': 0.211} cusps 25 -> 23
  RRT               20/20 runs identical
[demo] RESULT: FAIL
```

**Both sides recomputed (shipped value in parentheses).** Means over the runs that reached the goal; lengths in grid cells. The shipped values are those of the thesis, not of the ICRA paper. Source: output of `docker/compare_planners.py`.

| Scene | Planner | Reached | Length | Min. clearance | Mean clearance | Swept area (m²) |
|---|---|---|---|---|---|---|
| Two-Rooms | RRT | 20 (20) | 429.4 (429.4) | 5.39 (5.39) | 20.31 (20.31) | 85.6 (85.6) |
| | RRT* | 20 (20) | 248.5 (248.8) | 2.71 (2.71) | 14.35 (14.38) | 54.1 (54.0) |
| | Informed-RRT* | 20 (20) | 247.2 (247.7) | 2.58 (2.68) | 14.14 (14.29) | 53.6 (53.6) |
| | SST | 10 (10) | 329.7 (329.7) | 3.12 (3.12) | 18.48 (18.48) | 80.8 (80.8) |
| | SPARS | 20 (20) | 402.1 (401.6) | 5.85 (5.78) | 21.49 (21.49) | 89.2 (88.3) |
| | **Ours 2WS / 4WS** | 1 / 1 | 327.4 / 323.6 (same) | 8.20 / 8.24 (same) | 25.01 / 25.19 (same) | 54.7 / 53.5 (same) |
| Warehouse | RRT | 20 (20) | 262.5 (262.5) | 0.62 (0.62) | 5.28 (5.28) | 154.6 (154.6) |
| | RRT* | 20 (20) | 189.9 (190.4) | 0.45 (0.30) | 4.49 (4.49) | 93.0 (92.9) |
| | Informed-RRT* | 20 (20) | 183.6 (185.6) | 0.06 (0.17) | 3.78 (3.96) | 93.5 (94.8) |
| | SST | 8 (7) | 247.5 (242.3) | 0.85 (0.84) | 5.01 (5.00) | 204.6 (196.8) |
| | SPARS | 20 (20) | 252.8 (253.5) | 0.89 (0.89) | 5.35 (5.44) | 144.4 (144.6) |
| | **Ours 2WS = 4WS** | 1 / 1 | 201.5 (same) | 3.70 (same) | 6.37 (same) | 101.9 (same) |
| Procedural (20 maps) | RRT | 20 (20) | 358.4 (358.4) | 0.98 (0.98) | 6.41 (6.41) | 207.4 (207.4) |
| | RRT* | 20 (20) | 263.5 (264.3) | 0.53 (0.56) | 5.22 (5.28) | 132.6 (135.0) |
| | Informed-RRT* | 20 (20) | 267.8 (268.1) | 0.30 (0.31) | 5.33 (5.43) | 144.8 (145.5) |
| | SST | 11 (9) | 354.0 (354.2) | 0.60 (0.62) | 5.90 (5.91) | 296.4 (294.7) |
| | SPARS | 20 (20) | 356.7 (356.8) | 0.72 (0.72) | 6.35 (6.35) | 211.9 (212.0) |
| | **Ours 2WS = 4WS** | 20 / 20 | 288.9 (same) | 5.26 (same) | 7.44 (same) | 151.8 (same) |
| Docking | RRT | 20 (20) | 166.4 (166.4) | 11.42 (11.42) | 21.55 (21.55) | 19.3 (19.3) |
| | RRT* | 20 (20) | 97.5 (97.5) | 10.32 (10.32) | 18.70 (18.70) | 16.4 (16.4) |
| | Informed-RRT* | 20 (20) | 96.7 (96.7) | 9.99 (9.99) | 18.66 (18.66) | 16.1 (16.1) |
| | SST | 13 (13) | 128.6 (128.6) | 12.29 (12.29) | 20.06 (20.06) | 18.7 (18.7) |
| | SPARS | 20 (20) | 137.8 (135.3) | 12.20 (12.46) | 21.98 (22.09) | 19.2 (19.2) |
| | **Ours 2WS / 4WS** | 1 / 1 | 114.5 / 86.2 (same) | 13.73 / 15.00 (same) | 21.75 / 20.24 (same) | 12.7 / 11.8 (same) |

`[compare] CLAIM larger minimum clearance on every scene: PASS`. The price is length: on the three navigation scenes RRT* and Informed-RRT* return shorter paths than ours.

**Narrow-Passage at (10, 50), not repeatable.** Shipped value, then the first demo run and five more repeats of `scripts/acquire_comparison.py --part reference_costs`. At the recommended costs (2, 3) the same scene repeats.

| Vehicle | Shipped length | Our lengths | Shipped cusps | Our cusps |
|---|---|---|---|---|
| 2WS | 790.4 | 788.3, 787.7, 790.2, 784.7, 787.6, 784.8 | 10 | 12, 9, 14, 5, 11, 5 |
| 4WS | 752.5 | 739.7, 739.2, 748.1, 742.5, 737.2, 738.2 | 25 | 17, 15, 24, 17, 15, 15 |

The documentation says that single-precision solves depend on the order in which the GPU updates the blocks, with differences below 1e-3 cell on most problems. Is this the same effect, amplified? Not confirmed.

**Multiprecision test (2026-12-21).** The same page says that the solves of the parameter study, which use agd's multiprecision option (`ROBUST` in `scripts/acquisition.py`), come back identical to the last bit. We solved the two Narrow-Passage (10, 50) problems exactly as `part_reference_costs` does, once with `robust=True` (five runs) and once with the default setting (three runs, as a control), in the same image, with a small script mounted at run time that is not part of the repository. Length in cells and number of cusps, measured as in the demo:

| Vehicle | Shipped | ROBUST, 5 runs | Default, 3 runs |
|---|---|---|---|
| 2WS | 790.42, 10 cusps | 785.85, 8 cusps in all 5 | 789.90 / 10, 787.75 / 11, 797.88 / 15 |
| 4WS | 752.53, 25 cusps | 743.87, 21 cusps in all 5 | 745.37 / 21, 741.24 / 19, 748.13 / 23 |

With ROBUST the five stored paths are bit-for-bit identical for both vehicles, so these solves become repeatable. They do not match the shipped paths: against the demo criterion, 2WS differs by -0.58 % in length and in the number of cusps, 4WS by -1.15 % in length and in the number of cusps. The default setting again gave three different paths per vehicle. The demo, its criterion and its `FAIL` are unchanged.

**Parameter study, recomputed** (`docker/compare_sensitivity.py`). In `resolution` (18 rows), `one_parameter` (265), `k1_k2_map` (154) and `recommended` (10), every path metric is identical to the shipped digits; in `clearance_cap` (352 rows) every length is within 0.06 cell.

**Settings of the earlier notebook** (`docker/icra_settings.py`). Recomputed mean, then the value read by eye off the violin plots saved in `State-HFM-ICRA`.

| Scene | Vehicle | Length | Min. clearance | Mean clearance | AOL |
|---|---|---|---|---|---|
| Two-Rooms | 2WS | 342.6 (343) | 8.20 (8.2) | 25.30 (25.3) | 0.585 (0.585) |
| Two-Rooms | 4WS | 324.0 (324) | 8.23 (8.3) | 25.30 (25.5) | 0.042 (0.04) |
| Warehouse | 2WS | 200.9 (201) | 3.70 (3.7) | 6.40 (6.4) | 0.036 (0.036) |
| Warehouse | 4WS | 200.9 (201) | 3.70 (3.7) | 6.40 (6.4) | 0.024 (0.032) |
| Procedural | 2WS | 288.6 (289) | 5.28 (5.3) | 7.44 (7.45) | 0.025 (0.025) |
| Procedural | 4WS | 288.6 (289) | 5.28 (5.3) | 7.44 (7.45) | 0.025 (0.023) |

The Warehouse 4WS angle over length (AOL) differs; the present code adds a `cos(δ_R)` factor to the 4WS rotation rate, among other changes.

**Solve time:** Two-Rooms on 200x200x100 takes 0.63 s here and 3.28 s in the shipped file (NVIDIA T1200). Not a reproduction, the machines differ.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/PascalJulien__State-HFM.git
cd PascalJulien__State-HFM
docker build -t osrr/pascaljulien__state-hfm:demo .
docker run --rm --gpus all osrr/pascaljulien__state-hfm:demo          # about 3 minutes
```

Both sides recomputed; `<out>` is a folder writable by uid 1000 (for example `mkdir out && chmod a+w out`):

```bash
D="docker run --rm -v <out>:/out -e OUT_DIR=/out"
I=osrr/pascaljulien__state-hfm:demo
$D --gpus all $I python docker/run_demo.py
$D $I python docker/run_baselines.py        # about 40 minutes, CPU
$D $I python docker/compare_planners.py     # about 4 minutes, CPU
$D --gpus all $I python docker/icra_settings.py
$D --gpus all $I python scripts/acquire_sensitivity.py --out /out/sensitivity \
   --part envs resolution recommended one_parameter k1_k2_map clearance_cap
$D $I python docker/compare_sensitivity.py
```

The default run ends with `RESULT: FAIL` because of the two Narrow-Passage paths described above.

## Limitations / notes

- The ICRA paper itself was not read beyond its abstract. "Shipped" means the data of the thesis in this repository.
- On the fixed scenes our planner is one path per vehicle, compared with the mean of 20 runs.
- The sampling planners planned with a longer vehicle envelope (4.133 m) than ours (3.649 m) on the navigation scenes, and a shorter one (3.306 m) at docking. The authors document it (`docs/notes.md`); it slightly affects the comparison of clearances.
- The sampling planners use Reeds-Shepp steering, that is a 2WS vehicle; our 4WS paths have no 4WS competitor.
- Four of the five sampling planners have a wall-clock budget, so their values change a little with the machine.
- Not run: the `memory` part, Narrow-Passage for the sampling planners (two runs in the shipped campaign), nine of the ten notebooks, and most figure scripts, which only redraw.
- There is no CPU path for the planner.
- The conda package `cudatoolkit` prints that using it means accepting the NVIDIA CUDA licence. It is a dependency of the authors' `environment.yml`; nothing was clicked or registered.

## Reviewer note (2026-12-21)

- Checked against our raw logs: the criterion file predates the first demo run (21:10 vs 21:32) and was not changed; the three demo runs, the comparison table, the parameter study and the repeats agree with the numbers above.
- The result stays `partial`: the demo prints `FAIL` on two of 70 paths, and the reference values are the thesis data shipped in the repository, not the tables of the ICRA paper.
- The image in use differs from the one of demo run 3 only by the docstring of `docker/icra_settings.py`.
