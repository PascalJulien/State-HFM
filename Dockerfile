# syntax=docker/dockerfile:1
# shfm (State-embedded Hamiltonian Fast Marching), ICRA 2026: GPU planner and
# the vendored Bench-MR benchmark, in the configuration of docs/install.md
# (Ubuntu 20.04, GCC 9, OMPL 1.5.2 from source, SBPL 1.3.1 from ROS Noetic,
# Python 3.9 and cupy 12.0.0 from environment.yml).
#
# Build (3 compile jobs by default, --build-arg JOBS=N for more):
#   docker build -t osrr/pascaljulien__state-hfm:demo .
#
# Demo: solves again every path of the comparison (70 solves on the
# GPU, about 2 minutes), re-runs the RRT baseline, and compares both with the
# results shipped in the repository. Needs an NVIDIA GPU:
#   docker run --rm --gpus all osrr/pascaljulien__state-hfm:demo
#
# Sampling planners again, all scenes (CPU only, about 40 minutes), then the table
# of our planner against them, both sides recomputed; <out> must be writable by
# uid 1000:
#   docker run --rm --gpus all -v <out>:/out -e OUT_DIR=/out \
#     osrr/pascaljulien__state-hfm:demo python docker/run_demo.py
#   docker run --rm -v <out>:/out -e OUT_DIR=/out \
#     osrr/pascaljulien__state-hfm:demo python docker/run_baselines.py
#   docker run --rm -v <out>:/out -e OUT_DIR=/out \
#     osrr/pascaljulien__state-hfm:demo python docker/compare_planners.py
#
# Optional: our planner with the settings of the authors' notebook of March 2025
# (GPU, a minute), docker/icra_settings.py; the parameter study (GPU, about 12
# minutes), scripts/acquire_sensitivity.py then docker/compare_sensitivity.py.
FROM mambaorg/micromamba:1.5.10-jammy AS mamba

FROM ubuntu:20.04
ENV DEBIAN_FRONTEND=noninteractive
ARG JOBS=3

# The ROS repository is there for SBPL only. The key is the one ROS publishes.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg \
 && curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
    | gpg --dearmor -o /usr/share/keyrings/ros.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/ros.gpg] http://packages.ros.org/ros/ubuntu focal main" \
    > /etc/apt/sources.list.d/ros.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential cmake pkg-config git libeigen3-dev \
      libboost-serialization-dev libboost-filesystem-dev libboost-system-dev \
      libboost-program-options-dev ros-noetic-sbpl poppler-utils \
 && rm -rf /var/lib/apt/lists/*

# OMPL 1.5.2: Ubuntu 20.04 ships 1.4
RUN mkdir /tmp/ompl && cd /tmp/ompl \
 && curl -fsSL https://github.com/ompl/ompl/archive/refs/tags/1.5.2.tar.gz | tar xz --strip-components=1 \
 && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DOMPL_REGISTRATION=OFF \
      -DOMPL_BUILD_TESTS=OFF -DOMPL_BUILD_DEMOS=OFF -DOMPL_BUILD_PYBINDINGS=OFF \
 && cmake --build build -- -j"${JOBS}" \
 && cmake --install build && ldconfig && rm -rf /tmp/ompl

# The Python environment of the repository. No GPU is visible during a build:
# CONDA_OVERRIDE_CUDA tells the solver which CUDA runtime to take for cupy.
COPY --from=mamba /bin/micromamba /usr/local/bin/micromamba
COPY environment.yml /tmp/environment.yml
ENV MAMBA_ROOT_PREFIX=/opt/conda
RUN CONDA_OVERRIDE_CUDA=11.8 micromamba create -y -n shfm -f /tmp/environment.yml \
 && micromamba clean -a -y && rm -rf /root/.cache

ENV PATH=/opt/conda/envs/shfm/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    CONDA_PREFIX=/opt/conda/envs/shfm \
    CMAKE_PREFIX_PATH=/opt/ros/noetic \
    PKG_CONFIG_PATH=/opt/ros/noetic/lib/pkgconfig:/opt/ros/noetic/lib/x86_64-linux-gnu/pkgconfig \
    LD_LIBRARY_PATH=/opt/ros/noetic/lib:/opt/ros/noetic/lib/x86_64-linux-gnu \
    MPLBACKEND=Agg PYTHONUNBUFFERED=1

# nbconvert 7.2 imports importlib_metadata on Python 3.9, and the environment
# solved today no longer brings it in.
RUN pip install --no-cache-dir importlib_metadata==8.7.0

# Bench-MR and the CHOMP library inside it also need these, which docs/install.md does
# not list; without them CMake stops on EXPAT, GLUT, GLU, OPENGL and PNG, or the compiler
# on ccd/ccd.h and nlohmann/json.hpp.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      freeglut3-dev libglu1-mesa-dev libgl1-mesa-dev libpng-dev libexpat1-dev libcairo2-dev libccd-dev nlohmann-json3-dev \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 shfm && mkdir -p /opt/State-HFM && chown shfm /opt/State-HFM
USER shfm
WORKDIR /opt/State-HFM
COPY --chown=shfm . .

# scripts/setup.sh compiles with as many jobs as getconf reports cores: a
# getconf that answers JOBS, first on PATH for this step, caps it.
RUN mkdir /tmp/shim \
 && printf '#!/bin/sh\n[ "$1" = _NPROCESSORS_ONLN ] && echo %s && exit 0\nexec /usr/bin/getconf "$@"\n' "${JOBS}" > /tmp/shim/getconf \
 && chmod +x /tmp/shim/getconf \
 && PATH=/tmp/shim:$PATH ./scripts/setup.sh \
 && rm -r /tmp/shim external/bench-mr/build \
 && pip install --no-cache-dir --no-deps --user -e .

CMD ["python", "docker/run_demo.py"]
