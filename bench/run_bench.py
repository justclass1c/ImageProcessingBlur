import json
import os
import re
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
SCALE_IMAGE_INDEX = 3          # 480x270
SCALE_IMAGE_RES = "480x270"
SCALE_IMAGE_PIXELS = 480 * 270

TX = re.compile(r"Sequential Time, Ts = ([0-9.]+)")
TP = re.compile(r"Parallel Time, Tp = ([0-9.]+)")
SP = re.compile(r"Speedup: ([0-9.]+)")
EF = re.compile(r"Efficiency: ([0-9.]+)")
WK = re.compile(r"Workers Count: (\d+)")


def parse_groups(text):
    """Split the repeated metrics blocks and return one dict per run."""
    groups = []
    for chunk in text.split("Sequential Time, Ts = ")[1:]:
        ts = float(chunk.split()[0])
        tp_m = TP.search(chunk)
        sp_m = SP.search(chunk)
        ef_m = EF.search(chunk)
        wk_m = WK.search(chunk)
        groups.append({
            "Ts": ts,
            "Tp": float(tp_m.group(1)) if tp_m else None,
            "speedup": float(sp_m.group(1)) if sp_m else None,
            "efficiency": float(ef_m.group(1)) if ef_m else None,
            "workers": int(wk_m.group(1)) if wk_m else None,
        })
    return groups


def mean(values):
    return sum(values) / len(values)


def summarize(groups, expected, label):
    if len(groups) != expected:
        raise RuntimeError(f"{label}: expected {expected} metric blocks, got {len(groups)}\n")
    ts = mean([g["Ts"] for g in groups])
    tp = mean([g["Tp"] for g in groups])
    return {"Ts": ts, "Tp": tp, "speedup": ts / tp, "efficiency": (ts / tp) / groups[0]["workers"],
            "workers": groups[0]["workers"], "runs": expected}


def run_blocks(blocks, procs=None):
    """blocks: list of (image_index, implementation, strength, workers)."""
    script = "".join(f"{b[0]}\n{b[1]}\n{b[2]}\n{b[3]}\n" for b in blocks) + "0\n"
    env = os.environ.copy()
    if procs is None:
        cmd = [MAIN]
    else:
        env["PATH"] = os.path.join(ROOT, "mpi_runtime") + os.pathsep + env["PATH"]
        cmd = [MPIEXE, "-n", str(procs), MPI_MAIN]
    proc = subprocess.run(cmd, input=script.encode(), cwd=BENCH, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=None)
    out = proc.stdout.decode(errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"exit {proc.returncode}\n{out[-3000:]}")
    return parse_groups(out)


def bench_pixels(implementation, procs=None):
    blocks = []
    # image-major: the 5 repeated runs of one image stay together in the output
    for idx, _, _ in IMAGES:
        for _ in range(REPS):
            blocks.append((idx, implementation, 2, THREADS_DEFAULT))
    groups = run_blocks(blocks, procs=procs)
    rows = []
    pos = 0
    for idx, res, pixels in IMAGES:
        chunk = groups[pos:pos + REPS]
        pos += REPS
        s = summarize(chunk, REPS, f"image {idx} {res}")
        rows.append({"index": idx, "resolution": res, "pixels": pixels, **s})
    return rows


def bench_scaling(implementation, configs, procs_per_config=None):
    rows = []
    for config in configs:
        blocks = [(SCALE_IMAGE_INDEX, implementation, 2, config) for _ in range(REPS)]
        procs = config if procs_per_config else None
        groups = run_blocks(blocks, procs=procs)
        s = summarize(groups, REPS, f"scaling {config}")
        rows.append({"workers": config, **s})
    return rows


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    results_path = os.path.join(BENCH, "results.json")
    results = {}
    if mode != "all" and os.path.exists(results_path):
        with open(results_path) as f:
            results = json.load(f)

    if mode in ("all", "pixels"):
        print("OpenMP: 5 images x 5 runs, 8 threads ...", flush=True)
        results["openmp_pixels"] = bench_pixels(2)
        print("MPI: 5 images x 5 runs, 8 processes ...", flush=True)
        results["mpi_pixels"] = bench_pixels(3, procs=8)

    if mode in ("all", "scaling"):
        print("OpenMP: scaling image 480x270, threads 4/8/16 x 5 runs ...", flush=True)
        results["openmp_scaling"] = bench_scaling(2, [4, 8, 16])
        print("MPI: scaling image 480x270, processes 4/8/16 x 5 runs ...", flush=True)
        results["mpi_scaling"] = bench_scaling(3, [4, 8, 16], procs_per_config=True)

    results["meta"] = {
        "strength": 2,
        "reps": REPS,
        "default_workers": THREADS_DEFAULT,
        "scale_image": SCALE_IMAGE_RES,
        "scale_pixels": SCALE_IMAGE_PIXELS,
    }
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)

    for key in ("openmp_pixels", "mpi_pixels", "openmp_scaling", "mpi_scaling"):
        print("\n" + key)
        for row in results[key]:
            print(json.dumps(row))


if __name__ == "__main__":
    sys.exit(main())
