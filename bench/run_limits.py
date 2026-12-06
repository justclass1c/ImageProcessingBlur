"""Recompute two tables under hardware limits:
  * OpenMP table with 4 threads
  * CUDA table with 128 CUDA cores (1 block = 1 SM)
5 runs per image, same protocol as before.
"""
import json
import os
import sys

BENCH = r"C:\Users\user\Desktop\ass\C\bench"
sys.path.insert(0, BENCH)
from run_bench import IMAGES, REPS, run_blocks, summarize

OUT = os.path.join(BENCH, "results_limits.json")


def image_major(impl, workers):
    blocks = []
    for idx, _, _ in IMAGES:
        for _ in range(REPS):
            blocks.append((idx, impl, 2, workers))
    return blocks


def chunk(groups):
    rows = []
    pos = 0
    for idx, res, px in IMAGES:
        part = groups[pos:pos + REPS]
        pos += REPS
        s = summarize(part, REPS, res)
        rows.append({"index": idx, "resolution": res, "pixels": px, **s})
    return rows


result = {}

print("OpenMP, 4 threads: 5 images x 5 runs ...", flush=True)
result["openmp_pixels"] = chunk(run_blocks(image_major(2, 4)))

print("CUDA, 128 cores (1 SM): warm-up + 5 images x 5 runs ...", flush=True)
groups = run_blocks([(IMAGES[0][0], 4, 2, 128)] + image_major(4, 128))
result["cuda_pixels"] = chunk(groups[1:])

with open(OUT, "w") as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
