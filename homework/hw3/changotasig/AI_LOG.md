# AI use log

## Homework 3: assignment review and report skeleton

**Tool:** Autolith with GTP 6.1 terra.

**What I asked:** Explain the homework and metaheuristics, then start the project and prepare a report skeleton using the repository rules.

**What I got:** An overview of the assignment and metaheuristics, a report skeleton, and initial Python code and tests for GA, simulated annealing, PSO, random search, the benchmark problems, TSP and the week-11 `Budget` wrapper.

**What I did with it:** Read the code, completed the skeletons and ran tests to verify that the code worked.

**Did I understand it?** Yes. I guided the model using the homework requirements, reviewed the code and filled in the necessary information.

## Homework 3: classical experiments, baselines and report sections (Diego, Persona 2)

**Tool:** Claude (Opus 5.5)

**What I asked:** Help define the experimental protocol (budget, seeds, TSP instances and sizes, logging), implement the baselines, batch runner, aggregation and plots, and draft my report sections from the results.

**What I got:**

- A protocol recorded in `code/config.py` and the README, including 100 cities as the fourth TSP size.
- `code/baselines.py`: Hill Climbing with restarts and Nearest Neighbour + 2-opt, both using `Budget`.
- `code/test_baselines.py`, `code/run_all.py`, `code/aggregate.py` and `code/plots.py`.


During a pilot, Claude found that Hill Climbing with all-coordinate perturbations was barely better than random search. It changed the baseline to single-coordinate moves before the full study.

**What I did with it:**

- Reviewed and agreed on the protocol with the team.
- I implement `simulated annealing` from scratch in `code/optimization.py`
- Reviewed the code, added it to the repository, ran the 12 passing unit tests, a reduced smoke study and the full study (2,300 runs in 4.5 min on 16 logical cores).
- Checked the summary tables and the figures.
- Edited the report sections and checked that the numbers and claims match `results/summary.md` and the figures.

**Did I understand it?** Yes. `Budget` controls the number of objective evaluations. We changed Hill Climbing to single-coordinate moves because Rastrigin is separable. NN + 2-opt performs better on TSP because it directly exploits connections between cities. SA performs close to Random Search in some scenarios, possibly due to its temperature and perturbation settings.

## Homework 3: SA hyperparameter study and LLM arm, option B (Andrés Vega, Persona 3)

**Tool:** Claude Code (Opus 5.5) in VS Code. The LLM under test (`qwen2.5:3b` through Ollama) is part of the experiment and is reported in `REPORT.md`.

**What I asked:** Review the assignment against the team's progress and build the missing AI component. I chose option B (LLM as hyperparameter tuner) and the local `qwen2.5:3b` model, as in homework 1.

**What I got:**

- `aicourse/`, copied from homework 1, with a cached Ollama client and responses in `.llm_cache/`.
- `code/sa_tuning.py`: SA grid study (7 temperatures × 6 steps × 5 tuning seeds) on Rastrigin 10D, Rosenbrock 10D and TSP-30, using the team's SA implementation.
- `code/llm_tuner.py`: LLM, random and grid tuners with 12 configuration slots each. It logs model calls, tokens, wall-clock and parse status, and tests selected configurations on the reported seeds. Memoization reuses SA results for repeated configurations without giving extra slots.
- `code/tuning_report.py`: summary tables and three figures (heatmap, tuning curves and proposals).
- Protocol settings in `code/config.py`, README updates and drafts of the hyperparameter study, LLM arm, Scorecard, limitations and conclusion.

During the work, Claude changed cost accounting to use client wall-clock (8.7 min) rather than Ollama's internal timer (2.5 min), added a distinct-configuration count to account for clipped repeats, and shortened my report sections.

**What I did with it:**

- Chose option B over A because it runs no generated code and uses the SA grid as an experimental reference.
- Chose `qwen2.5:3b` instead of `qwen2.5:7b` for consistency with homework 1 and the course setup. I pulled the model and ran the experiments locally (Ryzen 9 270, CPU only).
- Checked that default SA (T0 = 1, step = 0.1) reproduced the main study's results on seeds 0–9 for all three tuning problems.
- Ran the full tuning experiment again from `.llm_cache/`; `tuning_history.csv` was reproduced except for timing. The 12 unit tests still passed.
- Reviewed the heatmap and tuning curves; a cut-off axis label was fixed.
- Kept the negative result: Random Search achieved lower test medians than the LLM on all three problems. The original prompt and protocol were retained, with no extra configuration slots for the LLM.

**Did I understand it?** Yes. Equal tuning budget means 12 configuration slots scored on the same five seeds. Memoization avoids rerunning identical configurations, so actual new evaluations can differ. The LLM's token costs and response times are reported separately. Random Search explored the parameter space more broadly; the LLM often favored round temperatures, and 37 of its 180 slots were flagged duplicate and 25 clipped. Its Rosenbrock median tuning score improved from 258 to 8.8, but Random Search achieved a lower test median.
