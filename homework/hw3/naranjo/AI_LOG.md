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
