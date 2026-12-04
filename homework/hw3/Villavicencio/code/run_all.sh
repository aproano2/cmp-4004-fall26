#!/usr/bin/env bash
# Reproduces every number and figure. About 10-15 minutes on 2 CPU cores.
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python test_core.py
for suite in tsp_exact continuous tsp hparam pso_tuned posthoc tsp_robust; do
  python run_experiments.py "$suite"
done
python analyze.py
python plots.py
