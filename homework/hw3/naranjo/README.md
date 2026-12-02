# Homework 3: Optimization

This is the initial implementation for the optimization duel. It uses Python 3.10+ and NumPy, as in the course setup. GA, simulated annealing and PSO were written for this project with AI assistance. The `Budget` wrapper is copied from `studios/week-11/swarm.py`.

## Run

From this directory, install NumPy in your Python environment, then run:

```sh
python3 -m unittest discover -s code -v
python3 code/optimization.py --problem rastrigin --dim 2 --algorithm ga --evaluations 1000 --seed 0 --output results/example.csv
```

Select `rastrigin`, `rosenbrock`, or `tsp` and `ga`, `sa`, `pso`, or `random`. Each run writes one CSV row per objective evaluation, including its best-so-far value. Use `--log-every N` to write only every N-th evaluation (the last one is always kept) so full studies stay small; the budget itself does not change. The command refuses to overwrite an existing result. Use separate output names for each run.

Continuous bounds are [-5.12, 5.12] for Rastrigin and [-5, 10] for Rosenbrock. TSP points are uniformly generated in the unit square using `--instance-seed` (default 42), independently of the algorithm seed. A vector of random keys represents a tour: sort the keys to get the city order and include the return edge. This lets all three algorithms run on TSP, but their moves in key space differ from direct tour moves. Record and discuss that choice in the report.

## Agreed protocol

- **Budget:** 1 000 objective evaluations per decision variable, identical for every method in a configuration.
  Continuous: 2 000 (2D), 10 000 (10D), 30 000 (30D). TSP: 20 000 (20), 30 000 (30), 50 000 (50), 100 000 (100 cities).
- **Algorithm seeds:** 0–9 for all reported results. Hyperparameter tuning uses separate seeds 100–104.
- **TSP instances:** `instance_seed` 1000–1009, i.e. 10 instances per size, sizes 20, 30, 50, 100.
- **Hyperparameters:** all methods use the code defaults in the main comparison. Tuned SA is reported separately.
- **Hill climbing baseline:** Gaussian step (σ = 0.1 × range) on one random coordinate, restart after 100 non-improving steps.
- **Logging:** best-so-far every `budget / 200` evaluations (200 points per run).
- **Results:** one raw CSV per problem and size in `results/`, containing every method, seed and instance.

All values live in `code/config.py`.

## Hyperparameter study and LLM arm (option B: LLM as SA tuner)

Needs [Ollama](https://ollama.com) serving `qwen2.5:3b` (`ollama pull qwen2.5:3b`). The cached client in `aicourse/` is the course harness from homework 1; every model response is stored in `.llm_cache/`, so a rerun with a full cache needs no model at all.

```sh
python code/sa_tuning.py        # SA grid: 7 T0 x 6 steps x 5 tuning seeds -> results/hparam_sa_runs.csv   (~1 min)
python code/llm_tuner.py        # LLM vs random vs grid tuner, 12 configs each -> results/tuning_*.csv     (~15 min)
python code/tuning_report.py    # results/tuning_summary.md, fig/hparam_heatmap_sa.png, tuning_curves.png, llm_proposals.png
```

`python code/llm_tuner.py --backend echo --out results_echo` exercises the plumbing without a model (every answer fails to parse and falls back to random; never report it).

- **Problems:** Rastrigin 10D, Rosenbrock 10D, TSP 30 cities, at the main-study budget.
- **Search space:** initial temperature T0 in [1e-3, 1e3] and step in [1e-3, 0.5] (fraction of the range), both log scale.
- **Equal budget:** every tuner evaluates exactly 12 configurations, each scored by the median of 5 SA runs on the tuning seeds 100-104 (TSP: tuning instances 2000-2004). The LLM also spends tokens and wall-clock, which `results/tuning_llm_calls.csv` logs per call.
- **Test:** each tuner's chosen configuration is re-run on the reported seeds 0-9 (TSP: instances 1000-1009), as in the main comparison.
