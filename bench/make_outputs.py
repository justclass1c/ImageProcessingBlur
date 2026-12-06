"""Generate one blurred output per image and implementation into
C:\\Users\\user\\Desktop\\ass\\C\\output.

Runs from bench/final_run, whose images/ folder holds the five benchmark
images, so the program writes its PNGs into bench/final_run/output first.
Those files are then moved to the project's output/ folder.
"""
import glob
import os
import shutil
import subprocess
import sys

BASE = r"C:\Users\user\Desktop\ass\C"
BENCH = os.path.join(BASE, "bench")
WORK = os.path.join(BENCH, "final_run")
IMAGES = os.path.join(WORK, "images")
OUT = os.path.join(WORK, "output")
DEST = os.path.join(BASE, "output")

os.makedirs(IMAGES, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
os.makedirs(DEST, exist_ok=True)

for src in sorted(glob.glob(os.path.join(BENCH, "images", "*.png"))):
    shutil.copy2(src, IMAGES)

env = os.environ.copy()
env["PATH"] = os.path.join(BASE, "mpi_runtime") + os.pathsep + env["PATH"]

for impl, label in ((1, "sequential"), (2, "openmp"), (3, "mpi"), (4, "cuda")):
    script = "".join(f"{i}\n{impl}\n2\n8\n" for i in range(1, 6)) + "0\n"
    if impl == 3:
        cmd = [os.path.join(BASE, "mpi_runtime", "mpiexec.exe"), "-n", "8",
               os.path.join(BASE, "main_mpi.exe")]
    else:
        cmd = [os.path.join(BASE, "main.exe")]
    print(f"running {label} ...", flush=True)
    proc = subprocess.run(cmd, input=script.encode(), cwd=WORK, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = proc.stdout.decode(errors="replace")
    if proc.returncode != 0:
        print(out[-2000:])
        print(f"{label} failed with exit {proc.returncode}")
        sys.exit(1)

files = sorted(glob.glob(os.path.join(OUT, "*.png")))
for f in files:
    shutil.move(f, os.path.join(DEST, os.path.basename(f)))
print(f"moved {len(files)} files to {DEST}")
for f in sorted(os.listdir(DEST)):
    print(" ", f)
