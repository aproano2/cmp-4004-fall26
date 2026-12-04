# Homework 3: Optimization Duel

## Setup and methods

**Problems and instances.** Two continuous minimization functions, Rastrigin and Rosenbrock, were evaluated at dimensions D = 2, 10 and 30, with domains [-5.12, 5.12]^D and [-5, 10]^D, respectively. Both have a known global minimum of zero. The Traveling Salesman Problem (TSP) was also evaluated, aiming to minimize the length of a closed tour that visits each city once. Ten instances per size were generated, with cities uniformly distributed in the unit square (`instance_seed` 1000–1009). In addition to the required sizes (20, 30 and 50), we included 100 cities to meet the Duel Scorecard's four-size requirement for TSP.

**Metaheuristics.** Three algorithms were used to minimize the objective function without requiring derivatives:

- **GA (Genetic Algorithm):** maintains 30 candidate solutions and selects parents through binary tournaments. It combines their variables through arithmetic crossover and applies Gaussian mutations with probability 1/D per variable (σ = 0.1 × range). The offspring replaces the worst individual if it improves upon it, preserving the best solutions.
- **SA (Simulated Annealing):** simultaneously modifies all coordinates through Gaussian perturbations (σ = 0.1 × range). It accepts improvements and probabilistically accepts worse solutions using the Metropolis criterion, allowing it to escape local minima. It uses an initial temperature T₀ = 1 and linear cooling over evaluations.
- **PSO (Particle Swarm Optimization):** uses 30 particles that update their positions based on their previous velocity, personal best position and global best position. Parameters were set to w = 0.7, c₁ = c₂ = 1.5, with a velocity limit of 20% of the range.

SA was rewritten from scratch by Diego without AI assistance; GA and PSO were written with AI assistance.

For TSP, these metaheuristics use *random keys*: each city is assigned a continuous value between zero and one; sorting these values produces a feasible tour.

**Baselines.** These determine whether the complexity of metaheuristics provides improvements over simpler alternatives:

- **Random Search:** generates solutions through uniform sampling and retains the best one.
- **Hill Climbing with restarts:** modifies one randomly selected coordinate (σ = 0.1 × range) and accepts only improvements. After 100 consecutive attempts without improvement, it restarts from another random point.
- **Nearest Neighbour + 2-opt:** constructs a tour by visiting the nearest available city, then exchanges two edges, accepting the first improvement found. Each candidate tour consumes one evaluation. Upon reaching a local optimum, the algorithm restarts from another city.

**Experimental protocol.** We allocated 1,000 objective evaluations per decision variable using the week-11 `Budget` wrapper. All methods consumed exactly the same budget within each scenario, regardless of their iterations; `run_all.py` verifies this condition. Default hyperparameters and 10 seeds (0–9) were used, yielding 300 continuous-problem runs and 2,000 TSP runs. The best-so-far value was recorded every B/200 evaluations. The study took 4.5 minutes using 16 logical cores, Windows, Python 3.12 and NumPy.

CPU: AMD Ryzen 9 270 w/ Radeon 780M Graphics

Reproduce: `python code/run_all.py && python code/aggregate.py && python code/plots.py`; hyperparameter study and LLM arm: `python code/sa_tuning.py && python code/llm_tuner.py && python code/tuning_report.py`.

## Duel Scorecard

Classical = the best classical method per problem (GA, SA, PSO or the problem-specific baselines). LLM and Hybrid: the SA-tuning task (Rastrigin 10D / Rosenbrock 10D / TSP-30); LLM = the model's first configuration, no feedback; Hybrid = the 12-round loop scored by SA.

| Axis | Classical | LLM | Hybrid | Evidence |
|---|---|---|---|---|
| Correctness | Median final value: Rastrigin 30D 0.13 (GA), Rosenbrock 30D 17.9 (PSO), TSP n = 100 gap 1.6 % (NN + 2-opt) | First configuration, test: 55.4 / 276 / 119 % gap (default SA 46 / 260 / 111 %) | 46 / 9.3 / 119 %; random tuner 45 / 4.6 / 99 % | `results/summary.md`, `results/tuning_summary.md` |
| Guarantee | None: best value found within the evaluation budget, with no optimality certificate | None; 1/181 answers unparsable, 25 clipped | Best of 12 evaluator-scored configurations; no claim on test seeds | `code/llm_tuner.py` |
| Cost | Fixed at 1 000 evaluations per variable (e.g. 100 000 for TSP n = 100) | ~330 input + 33 output tokens | ~9 000 input + 400 output tokens per run, plus the 60 SA runs every tuner pays | `results/summary.csv`, `results/tuning_llm_calls.csv` |
| Latency | Median 0.03–7.1 s per run, depending on method and size; p95 in the CSV | 2.9 s per call (p95 3.0 s) | ~35 s model time per run + 26–110 CPU-s of SA | `results/summary.csv`, `results/tuning_llm_calls.csv` |
| Reproducibility | 1 distinct answer per seed (fixed seeds, checked by unit tests) | Temperature 0.7: 3–4 distinct first answers in 5 seeds; cache replay identical | 3–5 distinct chosen configurations in 5 repeats; rerun identical | `code/test_*.py`, `.llm_cache/` |
| Scaling | Metaheuristic TSP gaps grow with n (GA 17 % → 89 %); NN + 2-opt stays below 2 % | Not measured (one size per problem) | Prompt grows ~75 tokens per tried configuration | `fig/scaling.png`, `results/tuning_llm_calls.csv` |
| Interpretability | The final tour or vector can be checked by re-evaluating it, but the search gives no explanation of why it was found | A reason per proposal; matches the change in 39 % of directional claims | Readable trajectory, but explains less than the heatmap | `fig/llm_proposals.png` |
| Failure mode | Stagnation: SA close to random search on TSP n = 100 and Rastrigin 30D; PSO stalls in a local minimum on Rastrigin | Anchoring: 45 % of temperatures are T₀ = 100 | Stagnation: 62 of 180 slots repeated or clipped | `fig/convergence_*.png`, `results/tuning_summary.md` |

## Results and convergence

The table presents the median final best objective values (lower is better). Complete statistics (mean, standard deviation, median and interquartile spread) are available in `results/summary.md`; raw convergence traces are in `results/*_trace.csv`.

| Problem | Size | GA | SA | PSO | Random | Heuristic baseline |
|---|---|---|---|---|---|---|
| Rastrigin | 2 | 4.8e-5 | 0.30 | **1.7e-6** | 1.54 | 3.3e-3 |
| Rastrigin | 10 | **0.073** | 46.0 | 8.46 | 72.1 | 0.47 |
| Rastrigin | 30 | **0.13** | 246 | 50.7 | 339 | 4.07 |
| Rosenbrock | 2 | 1.9e-3 | 0.020 | **2.5e-4** | 0.13 | 0.057 |
| Rosenbrock | 10 | 7.10 | 260 | **2.81** | 1.1e4 | 4.28 |
| Rosenbrock | 30 | 26.2 | 9 559 | 17.9 | 4.7e5 | 59.5 |
| TSP gap (%) | 20 | 16.6 | 42.8 | 35.4 | 73.4 | **0.0** |
| TSP gap (%) | 30 | 31.4 | 111 | 69.4 | 138 | **0.0** |
| TSP gap (%) | 50 | 53.0 | 221 | 125 | 241 | **0.7** |
| TSP gap (%) | 100 | 88.8 | 424 | 258 | 430 | **1.6** |

The TSP gap represents the percentage of additional distance relative to the best tour found experimentally for each instance. A zero gap does not certify global optimality.

![Rastrigin convergence](fig/convergence_rastrigin.png)
![Rosenbrock convergence](fig/convergence_rosenbrock.png)
![TSP convergence](fig/convergence_tsp.png)

**Random Search was competitive against SA.** For TSP with 100 cities, both achieved similar gaps (430% and 424%, respectively). On Rastrigin 30D, SA achieved 246 compared with 339, and its convergence curve nearly stopped improving after the first few thousand evaluations. The predefined flag rule (Random Search outperforms a method in ≥ 25% of paired runs) was triggered only on Rosenbrock 2D, where it outperformed SA and Hill Climbing in 30% of runs.

**Scaling.** GA went from 0.073 to 0.13 between Rastrigin 10D and 30D, while PSO's objective value increased approximately sixfold. In TSP, the metaheuristics' gaps increased with problem size, while NN + 2-opt maintained median gaps below 2%, under budgets proportional to dimensionality.

![Scaling](fig/scaling.png)

## Hyperparameter study

We tuned SA, the weakest metaheuristic: 7 initial temperatures T₀ ∈ {10⁻³, …, 10³} × 6 steps ∈ {0.001, …, 0.3} (σ / range), 5 tuning seeds (100–104) per cell, on Rastrigin 10D, Rosenbrock 10D and TSP n = 30. TSP used separate tuning instances (2000–2004). The variance shares are of log₁₀(final value), from a two-way ANOVA with replication. Full grids are in `results/tuning_summary.md`.

| Problem | T₀ | Step | Interaction | Seed noise | Best cell (T₀, step) | Test, seeds 0–9: default → best cell |
|---|---|---|---|---|---|---|
| Rastrigin 10D | 16 % | 25 % | 32 % | 26 % | (10, 0.01) | 46.0 → 25.2 |
| Rosenbrock 10D | 2 % | **85 %** | 2 % | 12 % | (1, 0.003) | 260 → **2.87** |
| TSP n = 30 | 31 % | 22 % | 8 % | 39 % | (1, 0.01) | gap 111 % → 81 % |

![SA hyperparameter heatmap](fig/hparam_heatmap_sa.png)

**Step mattered most. Temperature mattered only through its interaction with step.**

- **Rosenbrock:** step explains 85 % of the variance. Shrinking it from 0.1 to 0.003 takes SA from 260 to 2.87, level with PSO (2.81), because large moves leave the narrow valley.
- **Rastrigin:** every T₀ ≤ 0.1 gives identical rows, because SA rejects all uphill moves and becomes greedy. The best cell needs T₀ ≈ 10 (the cosine amplitude) *and* a small step (32 % interaction).
- **Limits of tuning:** tuned SA still trails hill climbing on Rastrigin (25.2 vs 0.47) and GA on TSP (81 % vs 31 % gap). Perturbing every coordinate at once is the handicap, and no (T₀, step) removes it.

## LLM arm

**Choice: option B, the LLM as SA tuner.** SA was our clear loser, and the grid above is a ground truth to judge tuners against. Option B runs no generated code, so it measures the model's judgement alone. Model: `qwen2.5:3b` on CPU through Ollama, using the course harness `aicourse/`, with answers cached in `.llm_cache/`. Sampling temperature 0.7, seed = repeat.

**Protocol and equal budget.**

- **Tuners:** the LLM, log-uniform random search and a cell-centred 4 × 3 grid search the same box (T₀ ∈ [10⁻³, 10³], step ∈ [10⁻³, 0.5]).
- **Equal budget:** each tuner evaluates **exactly 12 configurations**, each scored by the median of 5 full-budget SA runs, so all spend the same objective evaluations. The LLM's tokens and time come on top.
- **Prompt:** the problem, SA's update rule, the bounds and, for each configuration tried, its median final value and best-so-far at 1/10/25/50/100 % of the budget.
- **Answers:** JSON `{temperature, step, reason}`. Out-of-range values are clipped and unparsable answers retried once.
- **Repeats and test:** LLM and random run 5 times. Each chosen configuration is re-run on the reported seeds.

| Test median of the chosen configuration | Rastrigin 10D | Rosenbrock 10D | TSP-30 gap % |
|---|---|---|---|
| Default SA | 46.0 | 260 | 111 |
| LLM, first answer (no feedback) | 55.4 | 276 | 119 |
| LLM tuner | 46.0 [41.5, 52.9] | 9.34 [7.78, 163] | 119 [95, 137] |
| Random search | 45.4 [44.4, 53.6] | **4.64** [2.94, 7.21] | 98.9 [71, 104] |
| Grid 4 × 3 | 53.9 | 4.33 | **78.9** |
| Reference: full 7 × 6 grid (42 configurations) | 25.2 | 2.87 | 81.1 |

Brackets show the min–max over 5 tuner repeats.

![Tuning curves](fig/tuning_curves.png)

**Random search beat the LLM tuner on all three problems, and the 12-point grid beat it on two.** The model did use the feedback: on Rosenbrock it shrank the step every round (tuning score 258 → 8.8). It lost for three reasons (`fig/llm_proposals.png`):

1. *Anchoring.* 91 % of its temperatures are powers of ten and 45 % are T₀ = 100, which it never revised.
2. *One-factor line search.* It changes only the step.
3. *Wasted slots.* 37 of 180 slots repeat an earlier configuration and 25 are clipped, leaving 4–12 distinct configurations per run.

![LLM proposals](fig/llm_proposals.png)

**Cost.** 181 calls, **1 unparsable answer (0.6 %)**, 134 904 input + 6 160 output tokens, 8.7 min of wall-clock (2.9 s per call; Ollama's own timer reports 2.5 min). That is about 35 s of model time per tuning run, similar to the run's 26–110 CPU-seconds of SA.

**Interpretability.** Each proposal carries a reason ("slightly lower step size to potentially improve exploration in narrow valley"). That is the explanation a tuned parameter vector never gives, but checked against the numbers it mostly is not one. Of 160 reasons that state a direction, 62 (39 %) match the change made, 21 contradict it and 77 claim a change that never happened (keyword heuristic). The reasons are generic exploration/exploitation phrases, the same across problems, and never cite the convergence curves. What is interpretable is the logged trajectory (fixed T₀, shrinking step), which also shows why it fails. The heatmap explains why step matters better than all 180 reasons. This 3B model produced plausible text, not a model of the landscape.

## No Free Lunch

No algorithm dominated all scenarios. The differences can be explained by the mathematical structure of each problem:

- **Rastrigin:** is separable and multimodal. Improving one coordinate does not worsen the others, which favors GA's per-variable crossover and mutation and explains Hill Climbing's competitiveness. PSO may converge prematurely to local minima, while SA's simultaneous perturbations make improvements harder to find in higher dimensions.
- **Rosenbrock:** its variables are coupled in a narrow, curved valley. PSO's coordinated movements may help it navigate this valley, whereas Hill Climbing moves along individual coordinates. PSO achieved the best medians; in 30D, its interquartile interval [4.6, 57.4] overlaps substantially with GA's [14.2, 74.6], leaving no conclusive winner.
- **TSP:** NN + 2-opt directly exploits the discrete structure of the problem by modifying the edges that determine tour length. In contrast, small changes in multiple *random keys* can alter numerous connections. GA achieved the lowest gap among the metaheuristics at every size, but did not outperform the specialized baseline.

## Where we may have been unfair

- **Budget:** equal evaluations do not imply equal information or time. Nearest Neighbour accesses distances without consuming evaluations during construction; for TSP with 100 cities, GA takes 2.7 times as long as Random Search (`results/summary.csv`).
- **Baselines:** we strengthened Hill Climbing after the pilot study: modifying all coordinates produced a median near 305 on Rastrigin 30D; modifying only one reduced the result to 4.07 in the final study.
- **Representation:** random keys may disadvantage the metaheuristics on TSP. We did not evaluate a permutation-based GA or SA with 2-opt moves.
- **Bias:** arithmetic crossover may favor GA because Rastrigin's optimum lies at the center of the domain. We did not evaluate a shifted version.
- **Tuning:** only SA was tuned (42 grid cells plus 36 tuner runs). GA, PSO and the baselines ran at their defaults and might gain as much from the same effort. Tuned SA is reported separately and would change one ranking: it ties PSO on Rosenbrock 10D.
- **LLM arm:** equal configurations is not equal cost (141 k tokens, 8.7 min). In the other direction, a 3B model is a weak tuner, the prompt was written once and never tuned, and sampling at 0.7 adds variance.

## Conclusion: biological metaphors

We ran no ACO or ABC, so we cannot rank ants against bees. For our three algorithms the answer is **memory structure and move operators, not the metaphor.**

- **GA won Rastrigin at 10D and 30D:** its population of 30 with per-coordinate crossover suits a separable function, and elitism never loses the best solution.
- **PSO won Rosenbrock:** personal and global bests give a correlated move that can follow a curved valley.
- **SA came last:** it keeps one point and no memory. Tuning showed that its results depend on the step size relative to the valley's width (a factor of 90 on Rosenbrock), not on "annealing".
- **On TSP, NN + 2-opt beat all three:** it moves in the space of edges.

The metaphors earned their keep as names and as design intuition, not as explanations. The LLM arm says the same about language: the model's explanations sounded right and were mostly unrelated to what it did.
