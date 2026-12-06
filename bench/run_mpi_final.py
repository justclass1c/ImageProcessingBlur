"""Final MPI measurements, run on a cool machine (the 1080p part still heats
it up, which is unavoidable). OpenMP pixel data is reused from
results_previous.json, which was measured at the same healthy state."""
import json
import os
import sys

BENCH = r"C:\Users\user\Desktop\ass\C\bench"
sys.path.insert(0, BENCH)
from run_bench import bench_pixels, bench_scaling

out = {
    "openmp_scaling": bench_scaling(2, [4, 8, 16]),
    "mpi_scaling": bench_scaling(3, [4, 8, 16], procs_per_config=True),
    "mpi_pixels": bench_pixels(3, procs=8),
}
with open(os.path.join(BENCH, "results_mpi_final.json"), "w") as f:
    json.dump(out, f, indent=2)
print(json.dumps(out, indent=2))
