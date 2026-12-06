"""Fair re-run: OpenMP and MPI are measured alternately, rep by rep, so both
see the same thermal/background-load state (1080p runs are long enough to
make a laptop throttle, which otherwise biases whichever runs second)."""
import json
import os
import subprocess
import sys

ROOT = r"C:\Users\user\Desktop\ass\C"
BENCH = os.path.join(ROOT, "bench")
MAIN = os.path.join(ROOT, "main.exe")
MPIEXE = os.path.join(ROOT, "mpi_runtime", "mpiexec.exe")
MPI_MAIN = os.path.join(ROOT, "main_mpi.exe")
REPS = 5
THREADS_DEFAULT = 8
IMAGES = [
    (1, "320x180", 320 * 180),
    (2, "400x240", 400 * 240),
    (3, "480x270", 480 * 270),
    (4, "720x240", 720 * 240),
    (5, "1920x1080", 1920 * 1080),
]
SCALE_INDEX = 3
SCALE_RES = "480x270"
SCALE_PIXELS = 480 * 270
SCALE_CONFIGS = [4, 8, 16]

sys.path.insert(0, BENCH)
from run_bench import parse_groups, mean  # reuse the parser


def run_one(image_index, implementation, workers, procs=None):
    script = f"{image_index}\n{implementation}\n2\n{workers}\n0\n"
    env = os.environ.copy()
    if procs is None:
        cmd = [MAIN]
    else:
        env["PATH"] = os.path.join(ROOT, "mpi_runtime") + os.pathsep + env["PATH"]
        cmd = [MPIEXE, "-n", str(procs), MPI_MAIN]
    proc = subprocess.run(cmd, input=script.encode(), cwd=BENCH, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = proc.stdout.decode(errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"exit {proc.returncode}\n{out[-2000:]}")
    groups = parse_groups(out)
    if len(groups) != 1:
        raise RuntimeError(f"expected 1 metric block, got {len(groups)}\n{out[-2000:]}")
    return groups[0]


def summarize(samples):
    ts = mean([s["Ts"] for s in samples])
    tp = mean([s["Tp"] for s in samples])
    workers = samples[0]["workers"]
    return {"Ts": ts, "Tp": tp, "speedup": ts / tp,
            "efficiency": (ts / tp) / workers, "workers": workers, "runs": len(samples)}


def main():
    results = {}
    samples = {("openmp_pixels", idx): [] for idx, _, _ in IMAGES}
    samples.update({("mpi_pixels", idx): [] for idx, _, _ in IMAGES})
    scale_samples = {}
    for name in ("openmp_scaling", "mpi_scaling"):
        for c in SCALE_CONFIGS:
            scale_samples[(name, c)] = []

    total = REPS * len(IMAGES)
    done = 0
    for rep in range(REPS):
        for idx, res, _ in IMAGES:
            o = run_one(idx, 2, THREADS_DEFAULT)
            m = run_one(idx, 3, THREADS_DEFAULT, procs=8)
            samples[("openmp_pixels", idx)].append(o)
            samples[("mpi_pixels", idx)].append(m)
            done += 1
            print(f"[pixels {done}/{total}] rep {rep + 1} {res}: "
                  f"Ts {o['Ts']:.2f} Tp {o['Tp']:.2f} | MPI Tp {m['Tp']:.2f}", flush=True)

    for c in SCALE_CONFIGS:
        for rep in range(REPS):
            o = run_one(SCALE_INDEX, 2, c)
            m = run_one(SCALE_INDEX, 3, c, procs=c)
            scale_samples[("openmp_scaling", c)].append(o)
            scale_samples[("mpi_scaling", c)].append(m)
            print(f"[scale x{c}] rep {rep + 1}: OpenMP Tp {o['Tp']:.3f} | MPI Tp {m['Tp']:.3f}",
                  flush=True)

    results["openmp_pixels"] = [
        {"index": idx, "resolution": res, "pixels": px,
         **summarize(samples[("openmp_pixels", idx)])}
        for idx, res, px in IMAGES
    ]
    results["mpi_pixels"] = [
        {"index": idx, "resolution": res, "pixels": px,
         **summarize(samples[("mpi_pixels", idx)])}
        for idx, res, px in IMAGES
    ]
    results["openmp_scaling"] = [
        {"workers": c, **summarize(scale_samples[("openmp_scaling", c)])} for c in SCALE_CONFIGS
    ]
    results["mpi_scaling"] = [
        {"workers": c, **summarize(scale_samples[("mpi_scaling", c)])} for c in SCALE_CONFIGS
    ]
    results["meta"] = {
        "strength": 2, "reps": REPS, "default_workers": THREADS_DEFAULT,
        "scale_image": SCALE_RES, "scale_pixels": SCALE_PIXELS,
        "method": "OpenMP and MPI alternated per repetition",
    }
    with open(os.path.join(BENCH, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
