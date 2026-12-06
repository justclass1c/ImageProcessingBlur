import json, os, sys
BENCH = r"C:\Users\user\Desktop\ass\C\bench"
sys.path.insert(0, BENCH)
from run_bench import bench_pixels
out = {"openmp_pixels": bench_pixels(2)}
json.dump(out, open(os.path.join(BENCH, "results_openmp_final.json"), "w"), indent=2)
print(json.dumps(out, indent=2))
