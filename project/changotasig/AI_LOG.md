# AI log

## Project plan and initial implementation

**Author:** Nicolás Naranjo

**Tool:** Autolith with GPT 6.1 terra

**What I asked:** Read the capstone instructions, proposal, course resources, and homework examples. Plan the project, then start the project skeleton and direct LLM approach.

**What I got:** A project plan, shared file structure and input format, and initial code and documentation for the direct approach.

**What I did with it:** Review the plan to make sure it aligns with the project ideals, look at the structure to make sure its correct, verify the functionality of the code and the results to verify they make sense.

**Did I understand it?** Yes, i understood the scope of the project and its design. I also verified the code looked correct and worked properly.


## Classical arm: breadth-first search

**Author:** Andres Vega

**Tool:** Claude Code (Claude Opus 5.5) in VS Code

**What I asked:** Implement the recommended classical arm.

**What I got:** `code/classical.py` (BFS over truck and package positions, with expansion and time limits, output in the same JSONL format as the direct arm), `code/test_classical.py` (6 tests, including a brute-force optimality check on a small instance), `data/direct-eval-optimal.json` (optimal plan length per instance), and results in `results/classical-*`. The AI initially wrote a wrong expected optimum (9) in one test; the correct value is 8, and the test was fixed before running.

**What I did with it:** Ran all unit tests (29 passing), ran BFS on the 100 provisional instances with 3 timing repeats, checked all 300 plans with the team's independent verifier (all valid), and compared the 8 valid LLM plans against the optimum (6 optimal, 2 one step longer). Added the reproduction commands to `README.md`.

**Did I understand it?** Yes, I understand how BFS can help to solve this problem also with the limitations of the algorithm.

## Classical variant: PDDL + pyperplan

**Author:** Andres Vega

**Tool:** Claude Code (Claude Opus 5.5) in VS Code

**What I asked:** Also implement PDDL + pyperplan in the classical arm.

**What I got:** `data/logistics-domain.pddl` (capacity encoded with level objects because STRIPS has no numbers), `code/pddl.py` (JSON → PDDL problem and pyperplan plan → JSON), `code/pyperplan_arm.py` (runs each search in a separate process with a time limit and records expansions and timing), `code/test_pyperplan_arm.py` (6 tests, including A* + LM-cut matching the BFS optimum), and `requirements.txt` pinning `pyperplan==2.1`. The AI also fixed a possible deadlock (reading the result queue before joining the process).

**What I did with it:** Installed pyperplan 2.1, ran A* + LM-cut and greedy best-first + hFF on the 100 instances with 3 repeats, and checked every plan with the independent verifier. A* + LM-cut matched the BFS length on all 284 runs it finished but hit the 60 s limit on 16 level-4 runs; greedy + hFF solved all 300 runs, but 103 plans were longer than optimal. Added the commands and results to `README.md`.

**Did I understand it?** Yes, I understand how can PDDL + pyperplan fits in this part to solve in a classical way the problem.

## Instances, PDDL model and classical arm (BFS over PDDL)

**Author:** Diego Changotasig

**Tool:** Claude (Claude Opus 5.5) in claude.ai

**What I asked:** Help to build the data and classical parts: the official instance generator, the PDDL domain and converter,
our own BFS over PDDL, and the reference-plan script. Also how to run the final direct-LLM run.

**What I got:** `code/generate_instances.py` (per-instance seeds, 2/4/6/7 packages),
`data/pddl/domain.pddl` (capacity as level objects), `code/to_pddl.py`, `code/classical_pddl.py`
(own BFS, pyperplan only for parsing/grounding, goal test at generation, bit-encoded states),
`code/reference_plans.py`, their tests, and a BFS feasibility pilot that showed 8 packages
was too slow (about 327 s and 3.6 GB per instance), so level 8 became 7.
The AI reported a cross-check: plans from the PDDL model matched the optimal length of an
independent BFS over JSON on 53 instances, and removing the capacity constraint broke 21/25.

Later, the AI also wrote `code/crosscheck_optimal.py`, `code/export_jsonl_csv.py` and
`code/classical_scaling.py` (with tests), and updated the classical sections of `README.md`
and `TEAM_NOTES.md` after the team decision.

**What I did with it:** Ran all tests on my machine (including the real-pyperplan tests),
regenerated `data/instances.json` and confirmed the same sha256 as the AI's run, ran the final
direct-LLM Run (300 calls) and the level-7 BFS pilot (25/25 within 120 s).

Then I ran the full classical experiment (300/300 valid), the cross-check against the JSON BFS
(100/100 matching optimal lengths) and the scaling table.

**Did I understand it?** Yes, I also understand that our BFS over PDDL and Andrés's BFS over JSON are independent
implementations, so matching optimal lengths on all 100 instances supports that the PDDL model
is correct, including the capacity constraint. Since BFS is deterministic, the expanded states
and plans are identical across seeds and only the time varies. The optimality guarantee only
holds for the PDDL model, so every plan is still checked by the independent verifier.


## Integration of official results

**Author:** Nicolás Naranjo

**Tool:** Autolith with GPT 6.1 terra

**Request:** Prepare the comparison, figures, documentation and presentation using the completed official direct and classical runs, leaving the hybrid and ablation for later.

**What I got:** AI-assisted analysis and documentation of the existing results, including the distinction between the official dataset and the earlier pilot. The generated analysis and documentation are subject to team review.

**What I did with it:** Check that the information and figures created where correct. Finally, made some changes to make sure the wording on the documentation that was created was correct.

**Did I understand it?** Yes. It just helped me save time, but i confirmed manually that the information created was correct.

## Hybrid arm and ablation

**Author:** Andres Vega

**Tool:** Claude Code (Claude Opus 5.5) in VS Code

**What I asked:** Check what my teammates had added and finish my part from `TEAM_NOTES.md`: the hybrid arm and its ablation.

**What I got:** `code/hybrid.py` (the LLM writes only the PDDL problem, our BFS `solve()` solves it, `evaluate_plan` checks the plan against the original JSON, and failures go back to the LLM once), `code/translation_diff.py` (`lint()`, a checker that uses only the PDDL and the domain rules, plus a diff against the reference PDDL used only for analysis), `code/hybrid_ablation.py` (rebuilds the ablation variants from the logged attempts without new LLM calls), 13 tests, figures 06–08, and the hybrid parts of README, REPORT, slides and TEAM_NOTES. The prompt went through five versions on six development instances, never on the official set: without an example the model invented names; a comment in the domain ("outside any truck") made it write `not` in the goal; and it kept writing each road in only one direction. A clear limitation: the 3B model almost never fixes its PDDL when given the error message (15 of 160 retries).

**What I did with it:** Ran the official experiment (100 instances × 3 seeds, same model and settings as the direct arm): 152/300 valid plans and no wrong plan delivered. Checked every plan with the shared verifier. Investigated why seed 1 scored lower (it declared capacity 3 in 38 translations). Reviewed the ablation: the solver adds about 50 points, repair adds 5, and the verifier adds almost no valid plans but prevents 85 silently wrong answers.

**Did I understand it?** Yes, I understand how can we mix both concepts to try to give a better use to the LLM and achive better results.


## Final integration review

**Author:** Nicolás Naranjo

**Tool:** Autolith with GPT 6.1 terra

**What I asked:** Finish the report and presentation, integrate the hybrid into the comparison, and check reproducibility.

**What I got:** An updated three-arm comparison, figures, report, slides, and Python script for the uncertainty intervals.

**What I did with it:** Check the changes, verify they are correct, and change the wording of some parts.

**Did I understand it?** Yes, the changes where simple, i just made sure they were correct.

## Final corrections and reproducibility review

**Author:** Diego Changotasig

**Tool:** ChatGPT

**What I asked:** help me improve the failure analysis, Scorecard evidence, and reproducibility documentation without repeating the official experiments.

**What I got:** Suggestions for the classical and direct LLM failure taxonomies, a Scorecard with references to the supporting files, reproducibility statistics across seeds, updated dependency requirements, and instructions to reproduce the main results using the stored data and cached LLM responses.

**What I did with it:** Updated `REPORT.md`, added matplotlib to `requirements.txt`, improved the reproducibility instructions in `README.md`, and removed eight outdated figures while preserving the eight official figures. I also completed the LLM description and checked the changes in Git.

I verified the dependencies and ran all unit tests successfully.
I reproduced the 300 direct LLM responses from the cache and
confirmed the original result of 1 valid plan out of 300.
I regenerated the official comparison, ablation tables, figures,
and bootstrap confidence intervals. The numerical results matched
the original results within floating-point precision. Finally,
I removed the temporary reproduction files.

**Did I understand it?** Yes, I understand why the Scorecard requires supporting evidence, how the independent verifier detects invalid plans, and why storing dependencies, experimental results, and cached responses improves reproducibility. I also understand that reproducing an analysis from stored results is different from running a new experiment.