import json, os, sys
BENCH = r"C:\Users\user\Desktop\ass\C\bench"
sys.path.insert(0, BENCH)
from run_bench import IMAGES, REPS, THREADS_DEFAULT, run_blocks, summarize

# one warm-up run creates the CUDA context, then the 5 timed runs per image
blocks = [(IMAGES[0][0], 4, 2, THREADS_DEFAULT)]
for idx, _, _ in IMAGES:
    for _ in range(REPS):
        blocks.append((idx, 4, 2, THREADS_DEFAULT))
groups = run_blocks(blocks)[1:]          # drop the warm-up
rows = []
pos = 0
for idx, res, px in IMAGES:
    s = summarize(groups[pos:pos + REPS], REPS, f"cuda {res}")
    pos += REPS
    rows.append({"index": idx, "resolution": res, "pixels": px, **s})
out = {"cuda_pixels": rows}
json.dump(out, open(os.path.join(BENCH, "results_cuda_final.json"), "w"), indent=2)
print(json.dumps(out, indent=2))
