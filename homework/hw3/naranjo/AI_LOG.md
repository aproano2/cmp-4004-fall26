# AI use log

Append an entry whenever an AI assistant materially shapes submitted work. Each student must complete their own reflection honestly.

## Homework 3: assignment review and report skeleton

**Tool:** Autolith with GTP 6.1 terra.

**What I asked:** Explain the homework and metaheuristics, then start the project and prepare a report skeleton using the repository rules.

**What I got:** An assignment overview, a brief explanation of metaheuristics, the report skeleton, and initial Python code and tests. The code includes GA, simulated annealing, PSO, random search, benchmark problems, TSP, and a copy of the week 11 Budget wrapper.

**What I did with it:** Read the code, understand what its doing, complete the skeletons and run tests to verify code is correct and functional.

**Did I understand it?** Yes, i told the model what to do based on the structure of the homework, read the code, and filled in all necessary data.

## Homework 3: classical experiments, baselines and report sections (Diego, Persona 2)

**Tool:** Claude (Opus 5.5), claude.ai.

**What I asked:** Help agree on the experimental protocol (budget, seeds, TSP instances and sizes, logging), then write the code for the problem-specific baselines, the batch runner, the aggregation and the plots. Finally, draft my report sections from the results.

**What I got:**
- A proposed protocol, which we recorded in `code/config.py` and the README. I kept 100 cities as the fourth TSP size.
- `code/baselines.py`: hill climbing with restarts, and nearest neighbour + 2-opt. Both run under the `Budget` wrapper.
- `code/test_baselines.py`, `code/run_all.py`, `code/aggregate.py` and `code/plots.py`.
- Drafts of Setup, Results, No Free Lunch, "Where we may have been unfair" and the Classical column of the Scorecard.

During a pilot run, Claude found that a hill climber perturbing all coordinates was barely better than random search. It changed the baseline to one-coordinate moves before the full study.

**What I did with it:**
- Reviewed and agreed on the protocol parameters with the team.
- Reviewed the code, placed it in the repository, ran the unit tests (12 passing) and a reduced smoke study, then the full study: 2 300 runs in 4.5 min on 16 cores.
- Checked the summary tables and the figures.
- Edited the report sections and checked that the numbers and claims match `results/summary.md` and the figures.

**Did I understand it?** The Budget ensures a fair comparison by giving all algorithms the same number of evaluations. We changed Hill Climbing to one-coordinate moves because Rastrigin is separable. NN + 2-opt performs better on TSP because it directly exploits connections between cities. SA performs close to Random Search, possibly due to its temperature and perturbation settings.

## Homework 3: SA hyperparameter study and LLM arm, option B (Andrés Vega, Persona 3)

**Tool:** Claude Code (Opus 5.5) in VS Code. The LLM *under test* (`qwen2.5:3b` through Ollama) is part of the experiment and is reported in `REPORT.md`, not here.

**What I asked:** Review the assignment against what the team had done, then build what was missing for the AI part. I chose option B (LLM as hyperparameter tuner) and the local `qwen2.5:3b` model, as in homework 1.

**What I got:**
- `aicourse/`, copied from our homework 1 (cached Ollama client; responses stored in `.llm_cache/`).
- `code/sa_tuning.py`: the SA grid study (7 T0 x 6 steps x 5 tuning seeds on Rastrigin 10D, Rosenbrock 10D, TSP 30). It calls the team's `simulated_annealing` unchanged.
- `code/llm_tuner.py`: LLM, random and grid tuners with 12 configurations each. Every model call is logged with tokens, wall-clock and parse status, and every chosen configuration is re-run on the reported seeds.
- `code/tuning_report.py`: the tables in `results/tuning_summary.md` and three figures (heatmap, tuning curves, proposals).
- The protocol values in `code/config.py`, the README section, and drafts of the Hyperparameter study, LLM arm, scorecard LLM/Hybrid columns, two "unfair" bullets and the conclusion.

During the work Claude:
- found that Ollama's own timer (2.5 min) under-reports the client wall-clock (8.7 min), and changed the cost accounting to use the wall-clock;
- added a "distinct configurations" count, because clipped repeats were not being counted as duplicates;
- cut the sections to fit the word limit.

**What I did with it:**
- Chose option B over option A, following Claude's recommendation: B runs no generated code and reuses the SA grid as ground truth.
- Chose `qwen2.5:3b` over the `qwen2.5:7b` I already had, to stay consistent with homework 1 and the course setup. I pulled it and ran every experiment locally on my laptop (Ryzen 9 270, CPU only).
- Checks run on my machine before trusting the numbers:
  - the default configuration (T0 = 1, step = 0.1) re-run on seeds 0-9 reproduces the main study's SA results exactly on all three problems (`results/tuning_summary.md`);
  - a second full run, served from `.llm_cache/`, reproduced every row of `tuning_history.csv` except the timing column;
  - the 12 unit tests still pass;
  - I looked at the heatmap and the tuning-curve figures. A cut-off axis label was fixed.
- Kept the negative result: random search beat the LLM on all three problems, and it is stated prominently in the report instead of being tuned away. Prompt and protocol stayed as first written, so the LLM was not given extra attempts the other tuners did not get.
- To fit the word limit, only my own report sections were shortened; Diego's sections are untouched.

**Did I understand it?** Yes, I understand that equal budget means evaluating the same 12 configurations across the same 5 seeds reporting the LLM's 141k tokens and 8.7 minutes separately. Also, random search beat the LLM by sampling broadly on a log scale and hitting small step sizes (which drive most of the gain), while the LLM anchored on round values like initial temperature 100, moved slowly one factor at a time, and wasted 62 of 180 proposals despite cutting Rosenbrock error from 258 to 8.8.
