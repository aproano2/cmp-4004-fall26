# Homework 3: Optimization Duel

> Draft skeleton. Replace every TODO with the team's choices, evidence, and analysis. Maximum 2,500 words.

## Setup and methods

**Problems and instances.** Two continuous minimization functions, Rastrigin and Rosenbrock, were evaluated at dimensions D = 2, 10 and 30, with domains [-5.12, 5.12]^D and [-5, 10]^D, respectively. Both have a known global minimum of zero. The Traveling Salesman Problem (TSP) was also evaluated, aiming to minimize the length of a closed tour that visits each city once. Ten instances per size were generated, with cities uniformly distributed in the unit square (`instance_seed` 1000–1009). In addition to the required sizes (20, 30 and 50), we included 100 cities to meet the Duel Scorecard's four-size requirement for TSP.

**Metaheuristics.** Three algorithms were used to minimize the objective function without requiring derivatives:

- **GA (Genetic Algorithm):** maintains 30 candidate solutions and selects parents through binary tournaments. It combines their variables through arithmetic crossover and applies Gaussian mutations with probability 1/D per variable (σ = 0.1 × range). The offspring replaces the worst individual if it improves upon it, preserving the best solutions.
- **SA (Simulated Annealing):** simultaneously modifies all coordinates through Gaussian perturbations (σ = 0.1 × range). It accepts improvements and probabilistically accepts worse solutions using the Metropolis criterion, allowing it to escape local minima. It uses an initial temperature T₀ = 1 and linear cooling over evaluations.
- **PSO (Particle Swarm Optimization):** uses 30 particles that update their positions based on their previous velocity, personal best position and global best position. Parameters were set to w = 0.7, c₁ = c₂ = 1.5, with a velocity limit of 20% of the range.

TODO: identify the algorithm written from scratch and its author.

For TSP, these metaheuristics use *random keys*: each city is assigned a continuous value between zero and one; sorting these values produces a feasible tour.

**Baselines.** These determine whether the complexity of metaheuristics provides improvements over simpler alternatives:

- **Random Search:** generates solutions through uniform sampling and retains the best one.
- **Hill Climbing with restarts:** modifies one randomly selected coordinate (σ = 0.1 × range) and accepts only improvements. After 100 consecutive attempts without improvement, it restarts from another random point.
- **Nearest Neighbour + 2-opt:** constructs a tour by visiting the nearest available city, then exchanges two edges, accepting the first improvement found. Each candidate tour consumes one evaluation. Upon reaching a local optimum, the algorithm restarts from another city.

**Experimental protocol.** We allocated 1,000 objective evaluations per decision variable using the week-11 `Budget` wrapper. All methods consumed exactly the same budget within each scenario, regardless of their iterations; `run_all.py` verifies this condition. Default hyperparameters and 10 seeds (0–9) were used, yielding 300 continuous-problem runs and 2,000 TSP runs. The best-so-far value was recorded every B/200 evaluations. The study took 4.5 minutes using 16 logical cores, Windows, Python 3.12 and NumPy.

CPU: AMD Ryzen 9 270 w/ Radeon 780M Graphics

Reproduce: `python code/run_all.py && python code/aggregate.py && python code/plots.py`.

## Duel Scorecard

Classical = the best classical method per problem (GA, SA, PSO or the problem-specific baselines). LLM and Hybrid are defined in the LLM arm section.

| Axis | Classical | LLM | Hybrid | Evidence |
|---|---|---|---|---|
| Correctness | Median final value: Rastrigin 30D 0.13 (GA), Rosenbrock 30D 17.9 (PSO), TSP n = 100 gap 1.6 % (NN + 2-opt) | TODO | TODO | `results/summary.md` |
| Guarantee | None: best value found within the evaluation budget, with no optimality certificate | TODO | TODO | — |
| Cost | Fixed at 1 000 evaluations per variable (e.g. 100 000 for TSP n = 100) | TODO | TODO | `results/summary.csv` |
| Latency | Median 0.03–7.1 s per run, depending on method and size; p95 in the CSV | TODO | TODO | `results/summary.csv` |
| Reproducibility | 1 distinct answer per seed (fixed seeds, checked by unit tests) | TODO | TODO | `code/test_*.py` |
| Scaling | Metaheuristic TSP gaps grow with n (GA 17 % → 89 %); NN + 2-opt stays below 2 % | TODO | TODO | `fig/scaling.png` |
| Interpretability | The final tour or vector can be checked by re-evaluating it, but the search gives no explanation of why it was found | TODO | TODO | — |
| Failure mode | Stagnation: SA close to random search on TSP n = 100 and Rastrigin 30D; PSO stalls in a local minimum on Rastrigin | TODO | TODO | `fig/convergence_*.png` |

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

TODO: identify one algorithm, a grid over at least two parameters, and at least five seeds per setting. Include a results table and heatmap, and discuss which parameters mattered.

## LLM arm

TODO: choose and justify option A or B. Option C alone is not sufficient. Describe inputs, model, prompt, configuration and comparison protocol, and link cached artifacts.

TODO: report token and wall-clock costs, and assess interpretability. For option A, report compile/crash rate and define and defend equal budget against the GA comparison. For option B, compare LLM proposals against random and grid search using the same number of configurations.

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
- **Tuning:** SA's default parameters are not adapted to the scales of the objective functions. Its poor performance may depend on the configuration rather than the algorithm itself.

## Conclusion: biological metaphors

TODO: use the results to assess whether the biological metaphors helped explain performance, rather than attributing results to metaphor alone.
