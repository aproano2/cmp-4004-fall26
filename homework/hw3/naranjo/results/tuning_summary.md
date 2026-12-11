# SA hyperparameter study and LLM-tuner arm

## Hyperparameter study (SA, 7 temperatures x 6 steps, 5 tuning seeds)

Share of the variance of log10(final value) explained by each factor (two-way ANOVA with replication).

| Problem | Temperature | Step | Interaction | Seed noise | Best cell (T0, step) -> median | Default (1, 0.1) -> median |
|---|---|---|---|---|---|---|
| rastrigin_d10 | 16% | 25% | 32% | 26% | (10, 0.01) -> 23.1 | 43.8 |
| rosenbrock_d10 | 2% | 85% | 2% | 12% | (1, 0.003) -> 2.9 | 213 |
| tsp_n30 | 31% | 22% | 8% | 39% | (1, 0.01) -> 7.34 | 9.79 |

### rastrigin_d10: median final value (rows T0, columns step)

| T0 \ step | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 | 0.3 |
|---|---|---|---|---|---|---|
| 0.001 | 82.6 | 84.8 | 84.9 | 84.1 | 43.8 | 74.4 |
| 0.01 | 82.6 | 84.8 | 84.9 | 84.1 | 43.8 | 74.4 |
| 0.1 | 82.6 | 84.8 | 84.9 | 84.1 | 43.8 | 74.4 |
| 1 | 82.6 | 84.8 | 83.7 | 95.6 | 43.8 | 74.4 |
| 10 | 82.7 | 65.4 | 23.1 | 48.6 | 50.6 | 68 |
| 100 | 96.6 | 57.1 | 55.5 | 61.1 | 66 | 79.9 |
| 1e+03 | 136 | 76.4 | 69.6 | 78 | 78.3 | 89.3 |

### rosenbrock_d10: median final value (rows T0, columns step)

| T0 \ step | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 | 0.3 |
|---|---|---|---|---|---|---|
| 0.001 | 4.91 | 6.08 | 9.32 | 20.5 | 213 | 6.06e+03 |
| 0.01 | 4.2 | 6.15 | 9.32 | 20.5 | 213 | 6.06e+03 |
| 0.1 | 2.93 | 5.37 | 9.32 | 20.5 | 213 | 6.06e+03 |
| 1 | 4.2 | 2.9 | 9.1 | 20.5 | 213 | 6.06e+03 |
| 10 | 5.97 | 5.01 | 9.62 | 23.7 | 176 | 6.06e+03 |
| 100 | 13.4 | 11.1 | 13.4 | 35.2 | 258 | 6.06e+03 |
| 1e+03 | 80.4 | 20.2 | 19.9 | 48.8 | 365 | 1.02e+04 |

### tsp_n30: median final value (rows T0, columns step)

| T0 \ step | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 | 0.3 |
|---|---|---|---|---|---|---|
| 0.001 | 11 | 10.2 | 9.56 | 9.98 | 9.97 | 9.98 |
| 0.01 | 10.4 | 9.68 | 9.35 | 9.98 | 9.97 | 9.98 |
| 0.1 | 10.7 | 9.54 | 9.14 | 9 | 9.26 | 10.1 |
| 1 | 10.8 | 9.38 | 7.34 | 8.32 | 9.79 | 10.2 |
| 10 | 11.2 | 11.3 | 9.71 | 9.66 | 10.1 | 10.8 |
| 100 | 12 | 11.5 | 10.7 | 10.8 | 10.3 | 10.6 |
| 1e+03 | 12.6 | 11.5 | 10.7 | 10.7 | 11.3 | 11 |

## Tuners at equal budget (12 configurations x 5 SA runs each)

Tuning score = median final value over the 5 tuning seeds of the best configuration found (median [min, max] over 5 tuner repeats; grid is deterministic). Test = that configuration re-run on the reported seeds 0-9 (TSP: x 10 instances, value = gap % to the best tour known for the instance); median of runs, then median [min, max] over repeats.

| Problem | Tuner | Tuning score | Test | Chosen (T0, step), repeat 0 |
|---|---|---|---|---|
| rastrigin_d10 | Default SA (T=1, step=0.1) | — | 46 [46, 46] | (1, 0.1) |
| rastrigin_d10 | LLM, first answer only | 54.7 [43.8, 54.9] | 55.4 [46, 56.6] | (100, 0.02) |
| rastrigin_d10 | LLM tuner (12 configs) | 43.8 [43.8, 54] | 46 [41.5, 52.9] | (100, 0.04) |
| rastrigin_d10 | Random search (12 configs) | 41.5 [38.8, 44.2] | 45.4 [44.4, 53.6] | (4.36, 0.0931) |
| rastrigin_d10 | Grid search (12 configs) | 40.3 [40.3, 40.3] | 53.9 [53.9, 53.9] | (5.62, 0.0224) |
| rastrigin_d10 | Full 7 x 6 grid (42 configs) | — | 25.2 [25.2, 25.2] | (10, 0.01) |
| rosenbrock_d10 | Default SA (T=1, step=0.1) | — | 260 [260, 260] | (1, 0.1) |
| rosenbrock_d10 | LLM, first answer only | 258 [18.3, 1.49e+03] | 276 [19.2, 1.99e+03] | (100, 0.1) |
| rosenbrock_d10 | LLM tuner (12 configs) | 8.8 [4.68, 152] | 9.34 [7.78, 163] | (100, 0.002) |
| rosenbrock_d10 | Random search (12 configs) | 4.58 [4.19, 5.5] | 4.64 [2.94, 7.21] | (0.00176, 0.00111) |
| rosenbrock_d10 | Grid search (12 configs) | 5.58 [5.58, 5.58] | 4.33 [4.33, 4.33] | (5.62, 0.00282) |
| rosenbrock_d10 | Full 7 x 6 grid (42 configs) | — | 2.87 [2.87, 2.87] | (1, 0.003) |
| tsp_n30 | Default SA (T=1, step=0.1) | — | 111 [111, 111] | (1, 0.1) |
| tsp_n30 | LLM, first answer only | 10.1 [9.81, 10.6] | 119 [112, 133] | (10, 0.02) |
| tsp_n30 | LLM tuner (12 configs) | 9.91 [8.76, 10.5] | 119 [95.3, 137] | (1, 0.2) |
| tsp_n30 | Random search (12 configs) | 8.81 [7.51, 9.48] | 98.9 [71.2, 104] | (0.0628, 0.0138) |
| tsp_n30 | Grid search (12 configs) | 7.39 [7.39, 7.39] | 78.9 [78.9, 78.9] | (0.178, 0.0224) |
| tsp_n30 | Full 7 x 6 grid (42 configs) | — | 81.1 [81.1, 81.1] | (1, 0.01) |

## LLM reliability and cost

Proposal status per configuration slot: ok, clipped (out of range, clipped to the box), duplicate (already tried, as proposed), fallback (two unusable answers, slot spent on a random configuration). Parse errors count every unusable answer, including retried ones.

| Problem | Slots | ok | clipped | duplicate | fallback | Distinct configs per repeat | Calls | Parse errors | Tokens in | Tokens out | LLM wall s | SA s (LLM tuner) | SA s (random) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rastrigin_d10 | 60 | 43 | 2 | 15 | 0 | 4, 7, 8, 12, 12 of 12 | 60 | 0 | 44375 | 1991 | 171 | 132 | 131 |
| rosenbrock_d10 | 60 | 36 | 19 | 5 | 0 | 5, 7, 7, 8, 11 of 12 | 61 | 1 | 45897 | 2206 | 179 | 132 | 133 |
| tsp_n30 | 60 | 39 | 4 | 17 | 0 | 6, 7, 7, 10, 11 of 12 | 60 | 0 | 44632 | 1963 | 174 | 551 | 571 |

Total: 181 calls, 1 parse errors (0.6%), 134904 input + 6160 output tokens, 8.7 min of model wall-clock (2.9 s per call, CPU, qwen2.5:3b; Ollama's own timer reports 2.5 min, the rest is client and HTTP overhead).

## Do the model's reasons describe its proposals?

Keyword heuristic: in each reason, the words just before 'step' / 'temp' are read as 'increase' or 'decrease'; that claim is compared with the actual change from the same repeat's previous proposal.

| Parameter | Claim matches change | Claim contradicts change | Claimed a change, value unchanged |
|---|---|---|---|
| step | 42 | 17 | 32 |
| temperature | 20 | 4 | 45 |

91% of the 180 usable answers propose a temperature that is an exact power of ten; the most common value, T0 = 100, appears in 45% of them.

## Check: default SA here vs SA in the main study (same seeds, must match)

- rastrigin_d10: identical (10 runs)
- rosenbrock_d10: identical (10 runs)
- tsp_n30: identical (100 runs)
