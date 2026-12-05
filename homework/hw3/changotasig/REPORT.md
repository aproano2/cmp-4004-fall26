# Homework 3: Optimization Duel

**CMP-4004 · Inteligencia Artificial · USFQ**
**Equipo:** Diego Changotasig, Nicolas Naranjo y Andrés Vega.

## Setup and methods

**Problems and instances.** Rastrigin and Rosenbrock were minimized at dimensions D = 2, 10 and 30, with domains [-5.12, 5.12]^D and [-5, 10]^D, respectively. Both have a known global minimum of zero. The Traveling Salesman Problem (TSP) minimizes the length of a closed tour visiting each city once. We generated ten instances per size, with cities uniformly distributed in the unit square (`instance_seed` 1000–1009). We added 100 cities to the required sizes (20, 30 and 50) to meet the Duel Scorecard's four-size requirement for TSP.

**Metaheuristics.** Three derivative-free algorithms were used:

- **GA (Genetic Algorithm):** population of 30, binary tournament selection, arithmetic crossover and Gaussian mutation with probability 1/D per variable (σ = 0.1 × range). A better offspring replaces the worst individual.
- **SA (Simulated Annealing):** perturbs all coordinates (Gaussian noise, σ = 0.1 × range). It accepts improvements and sometimes worse solutions using the Metropolis criterion, with initial temperature T₀ = 1 and linear cooling over evaluations.
- **PSO (Particle Swarm Optimization):** 30 particles move using their previous velocity, personal best and global best positions, with w = 0.7, c₁ = c₂ = 1.5 and a velocity limit of 20% of the range.

GA and PSO were developed with AI assistance. SA was rewritten from scratch by Diego without AI assistance (see `AI_LOG.md`).

For TSP, all three use *random keys*: sorting a vector of continuous values in [0, 1] produces a feasible tour.

**Baselines.**

- **Random Search:** samples uniformly and retains the best value.
- **Hill Climbing with restarts:** perturbs one random coordinate (σ = 0.1 × range), accepts only improvements and restarts after 100 unsuccessful steps.
- **Nearest Neighbour + 2-opt:** constructs a tour by selecting the nearest unvisited city, then accepts the first improving 2-opt move. Each candidate tour costs one evaluation. At a local optimum it restarts from another start city, then uses random tours after exhausting those starts.

**Protocol.** The week-11 `Budget` wrapper allocates 1,000 objective evaluations per variable. `run_all.py` checks that every method consumes the full budget within each scenario. Default hyperparameters and ten seeds (0–9) yielded 300 continuous and 2,000 TSP runs. Best-so-far values were logged every B/200 evaluations. The study took 4.5 minutes on 16 logical cores (AMD Ryzen 9 270 w/ Radeon 780M Graphics; Windows, Python 3.12, NumPy).

Reproduce: `python code/run_all.py && python code/aggregate.py && python code/plots.py`; tuning: `python code/sa_tuning.py && python code/llm_tuner.py && python code/tuning_report.py`.

## Duel Scorecard

Classical = best classical method per problem; LLM = SA with the model's first configuration (no feedback); Hybrid = SA with the configuration selected through 12 proposals. Both LLM columns use SA, not direct LLM optimization. Quality values compare Rastrigin 10D, Rosenbrock 10D and TSP-30, respectively.

| Axis | Classical | LLM | Hybrid | Evidence |
|---|---|---|---|---|
| Correctness (solution quality) | 0.073 (GA) / 2.81 (PSO) / 0% gap (NN + 2-opt) | 55.4 / 276 / 119% gap | 46.0 / 9.34 / 119% gap | `results/summary.md`, `results/tuning_summary.md` |
| Guarantee | No global optimality certificate | No optimality guarantee | Best of 12 scored slots; no guarantee on test seeds | `code/llm_tuner.py` |
| Cost | 1,000 evaluations per variable | ~330 input + 33 output tokens for the first proposal | ~9,000 input + 400 output tokens per tuning repeat; nominal 60 SA runs, with memoization | `results/summary.csv`, `results/tuning_llm_calls.csv` |
| Latency | Median 0.023–7.1 s per run; p95 in CSV | Model calls: median 2.9 s, p95 3.0 s | ~35 s model time per repeat; SA slot times reported separately | `results/summary.csv`, `results/tuning_llm_calls.csv`, `results/tuning_history.csv` |
| Reproducibility | Fixed-seed reproducibility checked by unit tests | 3–4 distinct first configurations in five repeats | 3–5 distinct selected configurations in five repeats; cached replay | `code/test_*.py`, `.llm_cache/` |
| Scaling | TSP gaps grow with n (GA 17% → 89%); NN + 2-opt median below 2% | Not measured across sizes | Not measured across sizes; prompt grows with history | `fig/scaling.png`, `results/tuning_llm_calls.csv` |
| Interpretability | Objective values logged; final solutions not retained | Short reasons accompany proposals | 39% of directional claims match recorded changes; heatmap provides additional evidence | `code/optimization.py`, `fig/llm_proposals.png` |
| Failure mode | SA close to random on large TSP; PSO stagnation on Rastrigin | 1/181 calls unparsable | 37 duplicate and 25 clipped slots out of 180 | `fig/convergence_*.png`, `results/tuning_summary.md` |

## Results and convergence

Median final best values (lower is better). Mean, standard deviation and quartiles are in `results/summary.md`; raw convergence traces are in `results/*_trace.csv`. Figures show medians and IQR bands against objective evaluations.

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

TSP gaps measure additional distance relative to the best experimentally observed tour per instance, not a certified optimum.

![Rastrigin convergence](fig/convergence_rastrigin.png)
![Rosenbrock convergence](fig/convergence_rosenbrock.png)
![TSP convergence](fig/convergence_tsp.png)

**Random Search was competitive against SA.** On TSP-100 their median gaps were 430% and 424%, respectively. On Rastrigin 30D, SA achieved 246 versus 339 for Random Search, with little improvement after the first few thousand evaluations. The flag rule (random wins ≥25% of paired runs or has a median no worse than the method) triggered only on Rosenbrock 2D: random beat SA and Hill Climbing in 30% of paired runs each.

**Scaling.** From Rastrigin 10D to 30D, GA's median increased from 0.073 to 0.13 and PSO's approximately sixfold. TSP metaheuristic gaps increased with size, while NN + 2-opt remained below 2%, under budgets proportional to size.

![Scaling](fig/scaling.png)

## Hyperparameter study

We tuned SA, the weakest of the three metaheuristics in the main comparison: seven temperatures T₀ ∈ {10⁻³, …, 10³} × six steps ∈ {0.001, …, 0.3} (σ / range), with five tuning seeds (100–104) per cell, on Rastrigin 10D, Rosenbrock 10D and TSP-30. TSP used separate tuning instances (2000–2004). Variance shares refer to log₁₀(final value), from a two-way ANOVA with replication. Full grids: `results/tuning_summary.md`.

| Problem | T₀ | Step | Interaction | Seed noise | Best cell (T₀, step) | Test, seeds 0–9: default → best cell |
|---|---|---|---|---|---|---|
| Rastrigin 10D | 16 % | 25 % | 32 % | 26 % | (10, 0.01) | 46.0 → 25.2 |
| Rosenbrock 10D | 2 % | **85 %** | 2 % | 12 % | (1, 0.003) | 260 → **2.87** |
| TSP n = 30 | 31 % | 22 % | 8 % | 39 % | (1, 0.01) | gap 111 % → 81 % |

![SA hyperparameter heatmap](fig/hparam_heatmap_sa.png)

Step size dominated Rosenbrock (85% of variance); its best tested setting brought SA close to PSO (2.87 vs 2.81). This is consistent with smaller moves in a narrow valley. In Rastrigin, interaction was the largest factor (32%); temperatures ≤0.1 produced identical reported median rows. In TSP, temperature explained more variance than step (31% vs 22%). Tuned SA still trailed Hill Climbing on Rastrigin and GA on TSP; simultaneous coordinate perturbations are a possible limitation.

## LLM arm

**Choice: option B, LLM as SA tuner.** SA performed poorly at default settings; the full grid provides an experimental reference. The model proposes parameters rather than executable code. We used `qwen2.5:3b` on CPU through Ollama and the course harness `aicourse/`, caching responses in `.llm_cache/`. Sampling temperature was 0.7, with seed = repeat.

**Protocol and equal budget.**

- The LLM, log-uniform Random Search and cell-centred 4 × 3 Grid Search used the same bounds (T₀ ∈ [10⁻³, 10³], step ∈ [10⁻³, 0.5]).
- Each tuner received **12 configuration slots**, scored on the same five tuning seeds using full-budget SA. Repeated configurations consumed a slot but reused earlier evaluations through memoization. Thus the nominal evaluation budget is equal, not necessarily the number of new evaluations executed.
- The prompt described the problem, SA rules, bounds, previous configurations, median final values and best-so-far at 1/10/25/50/100% of the budget. Responses used JSON `{temperature, step, reason}`; out-of-range values were clipped and unusable answers retried once.
- LLM and random tuners ran five repeats; grid was deterministic. Selected configurations were tested on seeds 0–9 (TSP: ten instances).

| Test median of the chosen configuration | Rastrigin 10D | Rosenbrock 10D | TSP-30 gap % |
|---|---|---|---|
| Default SA | 46.0 | 260 | 111 |
| LLM, first answer (no feedback) | 55.4 | 276 | 119 |
| LLM tuner | 46.0 [41.5, 52.9] | 9.34 [7.78, 163] | 119 [95, 137] |
| Random search | 45.4 [44.4, 53.6] | **4.64** [2.94, 7.21] | 98.9 [71, 104] |
| Grid 4 × 3 | 53.9 | 4.33 | **78.9** |
| Reference: full 7 × 6 grid (42 configurations) | 25.2 | 2.87 | 81.1 |

Brackets show min–max across five repeats. The full grid has a larger budget and is not an equal-budget competitor.

![Tuning curves](fig/tuning_curves.png)

**Random search achieved lower test medians than the LLM on all three problems; the 12-point grid did so on two.** On Rosenbrock, the LLM's median tuning score improved from 258 to 8.8. Nevertheless, 91% of proposed temperatures were powers of ten and 45% were T₀ = 100. Several repeats mainly varied step size. Of 180 slots, 37 were flagged duplicate and 25 clipped, with 4–12 distinct configurations per repeat.

![LLM proposals](fig/llm_proposals.png)

**Cost.** 181 calls, one unparsable response (0.6%), 134,904 input and 6,160 output tokens, and 8.7 min accumulated client wall-clock (2.9 s per call on average; Ollama's timer: 2.5 min). This is about 35 s of model time per tuning repeat. SA times in `tuning_history.csv` are sums of elapsed run times, reused for memoized slots; they are not actual total execution time or CPU time.

**Interpretability.** The model provided reasons, e.g. "slightly lower step size to potentially improve exploration in narrow valley". A keyword heuristic evaluated 160 directional claims: 62 (39%) matched the parameter change, 21 contradicted it and 77 described a change when the value was unchanged. This is not a complete semantic evaluation. The logged trajectories and heatmap provide clearer evidence of how the parameters affected performance.

## No Free Lunch

No algorithm dominated all scenarios. Problem structure offers possible explanations:

- **Rastrigin:** separable and multimodal. Independent coordinate improvements favor GA's crossover and mutation and coordinate-wise Hill Climbing. PSO may converge prematurely, while SA's simultaneous perturbations can make improvements harder in high dimensions.
- **Rosenbrock:** coupled variables form a narrow, curved valley. PSO's coordinated moves may help navigate it, unlike coordinate-wise search. PSO had the lowest medians; at 30D its quartile interval [4.6, 57.4] overlaps GA's [14.2, 74.6], so we do not claim a conclusive winner.
- **TSP:** NN + 2-opt modifies edges directly. Random-key perturbations may alter many connections at once. GA had the lowest median gap among metaheuristics at every size, but the specialized baseline outperformed it.

## Where we may have been unfair

- **Budget:** equal objective evaluations do not imply equal information or time. Nearest Neighbour reads distances without charging objective evaluations during construction. On TSP-100, GA took 2.7 times as long as Random Search (median).
- **Baselines:** after a pilot, we strengthened Hill Climbing by changing all-coordinate perturbations to single-coordinate moves (Rastrigin 30D median near 305 in the pilot versus 4.07 in the final study).
- **Representation:** random keys may disadvantage TSP metaheuristics; we did not test permutation GA or SA with 2-opt moves.
- **Bias:** arithmetic crossover may favor GA on Rastrigin because its optimum is at the domain center. No shifted version was tested.
- **Tuning:** only SA was tuned; GA, PSO and baselines retained defaults. Tuned SA is reported separately.
- **LLM arm:** equal configuration slots do not imply equal actual evaluations (memoization), tokens or runtime. We tested one 3B model with one prompt and sampling temperature, limiting generalization.

## Conclusion: biological metaphors

The experiments suggest that memory and move operators matter more than biological metaphors. GA performed well on separable Rastrigin, PSO on coupled Rosenbrock, and NN + 2-opt on discrete TSP. SA tuning showed the importance of step size, especially on Rosenbrock. Biological metaphors offer design intuition, but do not explain performance independently of these mechanisms. We did not evaluate ACO or ABC. Similarly, the LLM's explanations did not reliably describe its parameter changes.
