# Generated tables (do not edit by hand)


## continuous: final error f - f*, median [IQR], 20 seeds

| instance | RandomSearch | HillClimb-R | GA | SA | PSO | ABC |
|---|---|---|---|---|---|---|
| rastrigin D=2 | 0.686 [0.234, 0.918] | ≤1e-12 [≤1e-12, ≤1e-12] | 7.15e-08 [1.92e-08, 3.86e-07] | 0.735 [0.563, 1.03] | ≤1e-12 [≤1e-12, ≤1e-12] | ≤1e-12 [≤1e-12, ≤1e-12] |
| rastrigin D=10 | 63.8 [59.9, 66.3] | 19.9 [16.9, 23.9] | 1.53e-08 [5.44e-09, 3.13e-08] | 30.3 [25.6, 48.3] | 6.96 [5.72, 9.2] | ≤1e-12 [≤1e-12, ≤1e-12] |
| rastrigin D=30 | 326 [318, 333] | 159 [152, 170] | 7.43e-08 [3.95e-08, 1.83e-07] | 101 [93.5, 133] | 63.2 [54.2, 86.6] | ≤1e-12 [≤1e-12, ≤1e-12] |
| rosenbrock D=2 | 0.0325 [0.0236, 0.0657] | 2.53e-03 [1.50e-07, 1.55] | 9.34e-05 [2.37e-05, 2.82e-04] | 0.016 [4.77e-04, 0.0701] | 3.67e-12 [≤1e-12, 1.51e-11] | 6.35e-03 [2.70e-03, 0.0192] |
| rosenbrock D=10 | 5.69e+03 [4.14e+03, 7.79e+03] | 0.0167 [0.0145, 1.52] | 3.63 [0.713, 6.61] | 0.674 [0.435, 4.17] | 0.187 [0.155, 0.388] | 0.03 [6.69e-03, 0.0404] |
| rosenbrock D=30 | 3.12e+05 [2.44e+05, 3.56e+05] | 2.45 [2.19, 3.05] | 70.4 [18.1, 74.1] | 18.4 [16.8, 20.3] | 5.42 [1.04, 13.8] | 0.0153 [4.57e-03, 0.0392] |


## continuous: final error f - f*, mean ± std

| instance | RandomSearch | HillClimb-R | GA | SA | PSO | ABC |
|---|---|---|---|---|---|---|
| rastrigin D=2 | 0.594 ± 0.402 | 0.199 ± 0.408 | 2.61e-07 ± 4.24e-07 | 0.789 ± 0.467 | ≤1e-12 ± ≤1e-12 | ≤1e-12 ± ≤1e-12 |
| rastrigin D=10 | 63.4 ± 3.97 | 20.8 ± 4.59 | 3.23e-08 ± 4.47e-08 | 34.8 ± 15.1 | 7.31 ± 3.37 | ≤1e-12 ± ≤1e-12 |
| rastrigin D=30 | 324 ± 17.4 | 159 ± 22.7 | 1.04e-07 ± 7.80e-08 | 109 ± 28.8 | 69.2 ± 26.1 | ≤1e-12 ± ≤1e-12 |
| rosenbrock D=2 | 0.0641 ± 0.072 | 1.42 ± 3 | 2.78e-04 ± 5.19e-04 | 0.058 ± 0.104 | 3.50e-11 ± 7.62e-11 | 0.016 ± 0.0261 |
| rosenbrock D=10 | 6.18e+03 ± 2.67e+03 | 4.91 ± 18 | 3.68 ± 2.83 | 4.65 ± 13 | 0.986 ± 1.64 | 0.0272 ± 0.0218 |
| rosenbrock D=30 | 3.08e+05 ± 6.65e+04 | 6.86 ± 18.4 | 51.5 ± 31.4 | 22.1 ± 17.1 | 7.93 ± 7.06 | 0.0396 ± 0.0665 |


## continuous: rank by median (1 = best)

| algorithm | rastr2 | rastr10 | rastr30 | rosen2 | rosen10 | rosen30 | mean rank |
|---|---|---|---|---|---|---|---|
| ABC | 2.0 | 1.0 | 1.0 | 4.0 | 2.0 | 1.0 | 1.83 |
| PSO | 2.0 | 3.0 | 3.0 | 1.0 | 3.0 | 3.0 | 2.5 |
| HillClimb-R | 2.0 | 4.0 | 5.0 | 3.0 | 1.0 | 2.0 | 2.83 |
| GA | 4.0 | 2.0 | 2.0 | 2.0 | 5.0 | 5.0 | 3.33 |
| SA | 6.0 | 5.0 | 4.0 | 5.0 | 4.0 | 4.0 | 4.67 |
| RandomSearch | 5.0 | 6.0 | 6.0 | 6.0 | 6.0 | 6.0 | 5.83 |


## continuous: Mann-Whitney U vs baselines (Holm-corrected)

| problem | dim | A | B | median_A | median_B | A12 | p_holm | verdict |
|---|---|---|---|---|---|---|---|---|
| rastrigin | 2 | GA | RandomSearch | 7.15e-08 | 0.686 | 1.0 | 2.7e-06 | A better |
| rastrigin | 2 | SA | RandomSearch | 0.735 | 0.686 | 0.385 | 1.0e+00 | no sig. difference |
| rastrigin | 2 | PSO | RandomSearch | ≤1e-12 | 0.686 | 1.0 | 3.8e-07 | A better |
| rastrigin | 2 | ABC | RandomSearch | ≤1e-12 | 0.686 | 1.0 | 3.8e-07 | A better |
| rastrigin | 2 | GA | HillClimb-R | 7.15e-08 | ≤1e-12 | 0.2 | 1.0e-02 | A worse |
| rastrigin | 2 | SA | HillClimb-R | 0.735 | ≤1e-12 | 0.11 | 2.3e-04 | A worse |
| rastrigin | 2 | PSO | HillClimb-R | ≤1e-12 | ≤1e-12 | 0.6 | 4.0e-01 | no sig. difference |
| rastrigin | 2 | ABC | HillClimb-R | ≤1e-12 | ≤1e-12 | 0.6 | 4.0e-01 | no sig. difference |
| rastrigin | 10 | GA | RandomSearch | 1.53e-08 | 63.8 | 1.0 | 2.7e-06 | A better |
| rastrigin | 10 | SA | RandomSearch | 30.3 | 63.8 | 0.988 | 3.0e-06 | A better |
| rastrigin | 10 | PSO | RandomSearch | 6.96 | 63.8 | 1.0 | 2.7e-06 | A better |
| rastrigin | 10 | ABC | RandomSearch | ≤1e-12 | 63.8 | 1.0 | 3.8e-07 | A better |
| rastrigin | 10 | GA | HillClimb-R | 1.53e-08 | 19.9 | 1.0 | 2.7e-06 | A better |
| rastrigin | 10 | SA | HillClimb-R | 30.3 | 19.9 | 0.18 | 7.3e-03 | A worse |
| rastrigin | 10 | PSO | HillClimb-R | 6.96 | 19.9 | 1.0 | 2.7e-06 | A better |
| rastrigin | 10 | ABC | HillClimb-R | ≤1e-12 | 19.9 | 1.0 | 3.8e-07 | A better |
| rastrigin | 30 | GA | RandomSearch | 7.43e-08 | 326 | 1.0 | 2.7e-06 | A better |
| rastrigin | 30 | SA | RandomSearch | 101 | 326 | 1.0 | 2.7e-06 | A better |
| rastrigin | 30 | PSO | RandomSearch | 63.2 | 326 | 1.0 | 2.7e-06 | A better |
| rastrigin | 30 | ABC | RandomSearch | ≤1e-12 | 326 | 1.0 | 3.8e-07 | A better |
| rastrigin | 30 | GA | HillClimb-R | 7.43e-08 | 159 | 1.0 | 2.7e-06 | A better |
| rastrigin | 30 | SA | HillClimb-R | 101 | 159 | 0.918 | 1.2e-04 | A better |
| rastrigin | 30 | PSO | HillClimb-R | 63.2 | 159 | 0.992 | 2.7e-06 | A better |
| rastrigin | 30 | ABC | HillClimb-R | ≤1e-12 | 159 | 1.0 | 3.8e-07 | A better |
| rosenbrock | 2 | GA | RandomSearch | 9.34e-05 | 0.0325 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 2 | SA | RandomSearch | 0.016 | 0.0325 | 0.625 | 1.0e+00 | no sig. difference |
| rosenbrock | 2 | PSO | RandomSearch | 3.67e-12 | 0.0325 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 2 | ABC | RandomSearch | 6.35e-03 | 0.0325 | 0.825 | 6.4e-03 | A better |
| rosenbrock | 2 | GA | HillClimb-R | 9.34e-05 | 2.53e-03 | 0.552 | 1.0e+00 | no sig. difference |
| rosenbrock | 2 | SA | HillClimb-R | 0.016 | 2.53e-03 | 0.462 | 1.0e+00 | no sig. difference |
| rosenbrock | 2 | PSO | HillClimb-R | 3.67e-12 | 2.53e-03 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 2 | ABC | HillClimb-R | 6.35e-03 | 2.53e-03 | 0.452 | 1.0e+00 | no sig. difference |
| rosenbrock | 10 | GA | RandomSearch | 3.63 | 5.69e+03 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 10 | SA | RandomSearch | 0.674 | 5.69e+03 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 10 | PSO | RandomSearch | 0.187 | 5.69e+03 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 10 | ABC | RandomSearch | 0.03 | 5.69e+03 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 10 | GA | HillClimb-R | 3.63 | 0.0167 | 0.172 | 6.2e-03 | A worse |
| rosenbrock | 10 | SA | HillClimb-R | 0.674 | 0.0167 | 0.215 | 2.4e-02 | A worse |
| rosenbrock | 10 | PSO | HillClimb-R | 0.187 | 0.0167 | 0.33 | 5.4e-01 | no sig. difference |
| rosenbrock | 10 | ABC | HillClimb-R | 0.03 | 0.0167 | 0.558 | 1.0e+00 | no sig. difference |
| rosenbrock | 30 | GA | RandomSearch | 70.4 | 3.12e+05 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 30 | SA | RandomSearch | 18.4 | 3.12e+05 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 30 | PSO | RandomSearch | 5.42 | 3.12e+05 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 30 | ABC | RandomSearch | 0.0153 | 3.12e+05 | 1.0 | 2.7e-06 | A better |
| rosenbrock | 30 | GA | HillClimb-R | 70.4 | 2.45 | 0.138 | 1.5e-03 | A worse |
| rosenbrock | 30 | SA | HillClimb-R | 18.4 | 2.45 | 0.048 | 2.0e-05 | A worse |
| rosenbrock | 30 | PSO | HillClimb-R | 5.42 | 2.45 | 0.375 | 1.0e+00 | no sig. difference |
| rosenbrock | 30 | ABC | HillClimb-R | 0.0153 | 2.45 | 0.982 | 3.8e-06 | A better |


## tsp: final gap to optimum (%), median [IQR], 20 seeds

| instance | RandomSearch | NN+2opt | GA | SA | ACO | ABC |
|---|---|---|---|---|---|---|
| TSP-20 | 72.79 [69.52, 75.51] | 0.00 [0.00, 0.00] | 0.46 [0.00, 1.72] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| TSP-30 | 167.72 [162.88, 172.53] | 0.00 [0.00, 0.00] | 2.88 [0.00, 12.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| TSP-50 | 265.41 [260.08, 268.84] | 0.00 [0.00, 0.00] | 6.70 [3.82, 9.99] | 0.00 [0.00, 1.87] | 0.00 [0.00, 0.00] | 0.39 [0.00, 2.59] |


## tsp: final gap to optimum (%), mean ± std

| instance | RandomSearch | NN+2opt | GA | SA | ACO | ABC |
|---|---|---|---|---|---|---|
| TSP-20 | 72.22 ± 6.40 | 0.00 ± 0.00 | 1.00 ± 1.18 | 0.05 ± 0.14 | 0.00 ± 0.00 | 0.00 ± 0.00 |
| TSP-30 | 165.67 ± 8.95 | 0.00 ± 0.00 | 5.59 ± 5.90 | 0.91 ± 2.87 | 0.00 ± 0.00 | 0.00 ± 0.00 |
| TSP-50 | 265.28 ± 6.44 | 0.00 ± 0.00 | 6.90 ± 4.37 | 1.17 ± 1.86 | 0.00 ± 0.00 | 1.22 ± 1.33 |


## tsp: rank by median (1 = best)

| algorithm | TSP-20 | TSP-30 | TSP-50 | mean rank |
|---|---|---|---|---|
| ACO | 2.5 | 2.5 | 2.0 | 2.33 |
| NN+2opt | 2.5 | 2.5 | 2.0 | 2.33 |
| SA | 2.5 | 2.5 | 2.0 | 2.33 |
| ABC | 2.5 | 2.5 | 4.0 | 3.0 |
| GA | 5.0 | 5.0 | 5.0 | 5.0 |
| RandomSearch | 6.0 | 6.0 | 6.0 | 6.0 |


## tsp: Mann-Whitney U vs baselines (Holm-corrected)

| problem | dim | A | B | median_A | median_B | A12 | p_holm | verdict |
|---|---|---|---|---|---|---|---|---|
| tsp | 20 | GA | RandomSearch | 0.46 | 72.79 | 1.0 | 8.5e-07 | A better |
| tsp | 20 | SA | RandomSearch | 0.00 | 72.79 | 1.0 | 2.9e-07 | A better |
| tsp | 20 | ACO | RandomSearch | 0.00 | 72.79 | 1.0 | 1.9e-07 | A better |
| tsp | 20 | ABC | RandomSearch | 0.00 | 72.79 | 1.0 | 1.9e-07 | A better |
| tsp | 20 | GA | NN+2opt | 0.46 | 0.00 | 0.225 | 1.5e-03 | A worse |
| tsp | 20 | SA | NN+2opt | 0.00 | 0.00 | 0.45 | 9.8e-01 | no sig. difference |
| tsp | 20 | ACO | NN+2opt | 0.00 | 0.00 | 0.5 | 1.0e+00 | no sig. difference |
| tsp | 20 | ABC | NN+2opt | 0.00 | 0.00 | 0.5 | 1.0e+00 | no sig. difference |
| tsp | 30 | GA | RandomSearch | 2.88 | 167.72 | 1.0 | 8.8e-07 | A better |
| tsp | 30 | SA | RandomSearch | 0.00 | 167.72 | 1.0 | 4.4e-07 | A better |
| tsp | 30 | ACO | RandomSearch | 0.00 | 167.72 | 1.0 | 1.9e-07 | A better |
| tsp | 30 | ABC | RandomSearch | 0.00 | 167.72 | 1.0 | 1.9e-07 | A better |
| tsp | 30 | GA | NN+2opt | 2.88 | 0.00 | 0.175 | 2.6e-04 | A worse |
| tsp | 30 | SA | NN+2opt | 0.00 | 0.00 | 0.4 | 2.8e-01 | no sig. difference |
| tsp | 30 | ACO | NN+2opt | 0.00 | 0.00 | 0.5 | 1.0e+00 | no sig. difference |
| tsp | 30 | ABC | NN+2opt | 0.00 | 0.00 | 0.5 | 1.0e+00 | no sig. difference |
| tsp | 50 | GA | RandomSearch | 6.70 | 265.41 | 1.0 | 8.8e-07 | A better |
| tsp | 50 | SA | RandomSearch | 0.00 | 265.41 | 1.0 | 7.2e-07 | A better |
| tsp | 50 | ACO | RandomSearch | 0.00 | 265.41 | 1.0 | 1.9e-07 | A better |
| tsp | 50 | ABC | RandomSearch | 0.39 | 265.41 | 1.0 | 8.8e-07 | A better |
| tsp | 50 | GA | NN+2opt | 6.70 | 0.00 | 0.025 | 5.1e-07 | A worse |
| tsp | 50 | SA | NN+2opt | 0.00 | 0.00 | 0.3 | 1.7e-02 | A worse |
| tsp | 50 | ACO | NN+2opt | 0.00 | 0.00 | 0.5 | 1.0e+00 | no sig. difference |
| tsp | 50 | ABC | NN+2opt | 0.39 | 0.00 | 0.15 | 1.0e-04 | A worse |


## tsp: median gap % after a given number of evaluations (same run, cap unchanged)

| n | evals | RandomSearch | NN+2opt | GA | SA | ACO | ABC |
|---|---|---|---|---|---|---|---|
| 20 | 400 | 98.21 | 1.72 | 86.51 | 93.6 | 9.34 | 76.9 |
| 20 | 4000 | 87.39 | 0.46 | 5.96 | 66.72 | 0.0 | 0.46 |
| 20 | 20000 | 79.29 | 0.0 | 0.91 | 0.0 | 0.0 | 0.0 |
| 20 | 40000 | 72.79 | 0.0 | 0.46 | 0.0 | 0.0 | 0.0 |
| 30 | 600 | 204.61 | 5.49 | 164.31 | 186.1 | 24.56 | 157.53 |
| 30 | 6000 | 179.48 | 0.0 | 31.28 | 141.45 | 0.0 | 7.16 |
| 30 | 30000 | 170.54 | 0.0 | 2.88 | 1.78 | 0.0 | 0.0 |
| 30 | 60000 | 167.72 | 0.0 | 2.88 | 0.0 | 0.0 | 0.0 |
| 50 | 1000 | 298.94 | 4.23 | 226.21 | 272.21 | 44.56 | 244.75 |
| 50 | 10000 | 281.48 | 0.29 | 56.16 | 221.05 | 0.0 | 26.39 |
| 50 | 50000 | 271.88 | 0.0 | 7.23 | 7.91 | 0.0 | 2.16 |
| 50 | 100000 | 265.41 | 0.0 | 6.7 | 0.0 | 0.0 | 0.39 |


## tsp: evaluations to reach the optimum (A12 > .5 means A is faster)

| n | A | B | median_A | median_B | A12 | p | p_holm |
|---|---|---|---|---|---|---|---|
| 20 | ACO | NN+2opt | 865.0 | 6326.5 | 0.875 | 5e-05 | 0.00016 |
| 20 | ACO | ABC | 865.0 | 4260.5 | 0.9925 | 0.0 | 0.0 |
| 20 | SA | NN+2opt | 19229.0 | 6326.5 | 0.0425 | 0.0 | 0.0 |
| 20 | ABC | NN+2opt | 4260.5 | 6326.5 | 0.6475 | 0.11355 | 0.2271 |
| 30 | ACO | NN+2opt | 1201.5 | 1323.5 | 0.54625 | 0.62631 | 0.62631 |
| 30 | ACO | ABC | 1201.5 | 9917.5 | 1.0 | 0.0 | 0.0 |
| 30 | SA | NN+2opt | 31260.0 | 1323.5 | 0.0 | 0.0 | 0.0 |
| 30 | ABC | NN+2opt | 9917.5 | 1323.5 | 0.005 | 0.0 | 0.0 |
| 50 | ACO | NN+2opt | 5230.0 | 15262.0 | 0.9 | 2e-05 | 6e-05 |
| 50 | ACO | ABC | 5230.0 | inf | 1.0 | 0.0 | 0.0 |
| 50 | SA | NN+2opt | 89721.0 | 15262.0 | 0.0 | 0.0 | 0.0 |
| 50 | ABC | NN+2opt | inf | 15262.0 | 0.0225 | 0.0 | 0.0 |


## tsp: speed and success (median evals; inf = most runs never got there)

| dim | algorithm | optimal_runs | reached_1pct | reached_5pct | median_evals_to_5pct | median_evals_to_opt | wall_s_median |
|---|---|---|---|---|---|---|---|
| 20 | ABC | 20 | 20 | 20 | 2835.0 | 4260.5 | 0.17 |
| 20 | ACO | 20 | 20 | 20 | 493.0 | 865.0 | 0.5509999999999999 |
| 20 | ACO-noHeuristic | 0 | 0 | 4 | inf | inf | 0.5595 |
| 20 | ACO-noPheromone | 0 | 0 | 6 | inf | inf | 0.5175000000000001 |
| 20 | GA | 9 | 11 | 20 | 4111.0 | inf | 0.55 |
| 20 | NN+2opt | 20 | 20 | 20 | 86.0 | 6326.5 | 0.014 |
| 20 | RandomSearch | 0 | 0 | 0 | inf | inf | 0.014499999999999999 |
| 20 | SA | 18 | 20 | 20 | 15314.0 | 19229.0 | 0.042 |
| 30 | ABC | 20 | 20 | 20 | 6610.0 | 9917.5 | 0.2625 |
| 30 | ACO | 20 | 20 | 20 | 997.5 | 1201.5 | 0.925 |
| 30 | ACO-noHeuristic | 0 | 0 | 0 | inf | inf | 0.9045000000000001 |
| 30 | ACO-noPheromone | 0 | 0 | 0 | inf | inf | 0.9595 |
| 30 | GA | 7 | 7 | 12 | 17479.0 | inf | 0.8985000000000001 |
| 30 | NN+2opt | 20 | 20 | 20 | 659.0 | 1323.5 | 0.022 |
| 30 | RandomSearch | 0 | 0 | 0 | inf | inf | 0.031 |
| 30 | SA | 16 | 16 | 19 | 27241.0 | 31260.0 | 0.0615 |
| 50 | ABC | 6 | 11 | 20 | 23219.5 | inf | 0.4545 |
| 50 | ACO | 20 | 20 | 20 | 2293.5 | 5230.0 | 2.036 |
| 50 | ACO-noHeuristic | 0 | 0 | 0 | inf | inf | 2.0484999999999998 |
| 50 | ACO-noPheromone | 0 | 0 | 0 | inf | inf | 2.1005000000000003 |
| 50 | GA | 1 | 2 | 7 | inf | inf | 1.5270000000000001 |
| 50 | NN+2opt | 20 | 20 | 20 | 891.0 | 15262.0 | 0.032 |
| 50 | RandomSearch | 0 | 0 | 0 | inf | inf | 0.073 |
| 50 | SA | 12 | 12 | 18 | 54054.0 | 89721.0 | 0.118 |


## ACO ablation: gap %

| dim | algorithm | median | q25 | q75 | mean | std |
|---|---|---|---|---|---|---|
| 20 | ACO | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 20 | ACO-noHeuristic | 7.4 | 5.73 | 10.43 | 7.95 | 3.64 |
| 20 | ACO-noPheromone | 6.48 | 4.58 | 7.55 | 6.48 | 2.4 |
| 20 | RandomSearch | 72.79 | 69.52 | 75.51 | 72.22 | 6.4 |
| 30 | ACO | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 30 | ACO-noHeuristic | 58.28 | 51.52 | 63.08 | 57.99 | 6.43 |
| 30 | ACO-noPheromone | 26.84 | 25.01 | 29.66 | 26.77 | 3.8 |
| 30 | RandomSearch | 167.72 | 162.88 | 172.53 | 165.67 | 8.95 |
| 50 | ACO | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 50 | ACO-noHeuristic | 128.53 | 127.02 | 134.41 | 128.98 | 7.54 |
| 50 | ACO-noPheromone | 46.19 | 44.28 | 48.13 | 46.13 | 2.92 |
| 50 | RandomSearch | 265.41 | 260.08 | 268.84 | 265.28 | 6.44 |


## tsp: extra pairwise tests

| problem | dim | A | B | median_A | median_B | A12 | p | p_holm | verdict |
|---|---|---|---|---|---|---|---|---|---|
| tsp | 20 | ACO | ACO-noPheromone | 0.0 | 6.47739 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 20 | ACO | ACO-noHeuristic | 0.0 | 7.39578 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 20 | ACO | ABC | 0.0 | 0.0 | 0.5 | 1.0 | 1.0 | no sig. difference |
| tsp | 20 | SA | ABC | 0.0 | 0.0 | 0.45 | 0.16259 | 0.81293 | no sig. difference |
| tsp | 20 | SA | NN+2opt | 0.0 | 0.0 | 0.45 | 0.16259 | 0.81293 | no sig. difference |
| tsp | 30 | ACO | ACO-noPheromone | 0.0 | 26.84236 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 30 | ACO | ACO-noHeuristic | 0.0 | 58.28189 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 30 | ACO | ABC | 0.0 | 0.0 | 0.5 | 1.0 | 1.0 | no sig. difference |
| tsp | 30 | SA | ABC | 0.0 | 0.0 | 0.4 | 0.04013 | 0.28089 | no sig. difference |
| tsp | 30 | SA | NN+2opt | 0.0 | 0.0 | 0.4 | 0.04013 | 0.28089 | no sig. difference |
| tsp | 50 | ACO | ACO-noPheromone | 0.0 | 46.19445 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 50 | ACO | ACO-noHeuristic | 0.0 | 128.52574 | 1.0 | 0.0 | 0.0 | A better |
| tsp | 50 | ACO | ABC | 0.0 | 0.38549 | 0.85 | 1e-05 | 8e-05 | A better |
| tsp | 50 | SA | ABC | 0.0 | 0.38549 | 0.6075 | 0.2279 | 0.81293 | no sig. difference |
| tsp | 50 | SA | NN+2opt | 0.0 | 0.0 | 0.3 | 0.00209 | 0.01668 | A worse |


## separability diagnostic (median error)

| algorithm | dim | rastrigin | rastrigin_rot | rotated/original |
|---|---|---|---|---|
| ABC | 2 | ≤1e-12 | 0.0138 | 1.38e+10 |
| ABC | 10 | ≤1e-12 | 26.7 | 2.67e+13 |
| ABC | 30 | ≤1e-12 | 197 | 1.97e+14 |
| GA | 2 | 7.15e-08 | 3.93e-08 | 0.549 |
| GA | 10 | 1.53e-08 | 47.8 | 3.11e+09 |
| GA | 30 | 7.43e-08 | 193 | 2.6e+09 |
| HillClimb-R | 2 | ≤1e-12 | ≤1e-12 | 1 |
| HillClimb-R | 10 | 19.9 | 24.9 | 1.25 |
| HillClimb-R | 30 | 159 | 154 | 0.971 |
| PSO | 2 | ≤1e-12 | ≤1e-12 | 1 |
| PSO | 10 | 6.96 | 18.4 | 2.64 |
| PSO | 30 | 63.2 | 79.1 | 1.25 |
| RandomSearch | 2 | 0.686 | 0.686 | 1 |
| RandomSearch | 10 | 63.8 | 63.5 | 0.997 |
| RandomSearch | 30 | 326 | 329 | 1.01 |
| SA | 2 | 0.735 | 0.501 | 0.682 |
| SA | 10 | 30.3 | 29.8 | 0.984 |
| SA | 30 | 101 | 112 | 1.11 |


## continuous: median wall-clock seconds per run

| algorithm | 2 | 10 | 30 |
|---|---|---|---|
| ABC | 0.07 | 0.38 | 1.15 |
| GA | 0.01 | 0.07 | 0.36 |
| HillClimb-R | 0.05 | 0.27 | 0.84 |
| PSO | 0.01 | 0.03 | 0.14 |
| RandomSearch | 0.0 | 0.01 | 0.06 |
| SA | 0.06 | 0.33 | 1.03 |


## PSO grid, rastrigin D=10: median error over 5 tuning seeds

| swarm | w | c=0.5 | c=1.0 | c=1.49445 | c=2.0 | c=2.5 |
|---|---|---|---|---|---|---|
| 20 | 0.4 | 33.6 | 15.4 | 34.8 | 14.9 | 11 |
| 20 | 0.6 | 26 | 20.9 | 19.9 | 7.96 | 15.3 |
| 20 | 0.729 | 23.9 | 17.9 | 16.9 | 0.995 | 15.9 |
| 20 | 0.9 | 18.9 | 7.96 | 12.2 | 31.3 | 27.9 |
| 20 | 1.0 | 44.6 | 37.9 | 30.4 | 34.4 | 31.6 |
| 40 | 0.4 | 26.3 | 21.9 | 18.9 | 10.9 | 11.9 |
| 40 | 0.6 | 24.9 | 19.9 | 9.95 | 7.96 | 13.5 |
| 40 | 0.729 | 27.9 | 23.9 | 8.95 | 1.99 | 22 |
| 40 | 0.9 | 9.95 | 3.98 | 13.5 | 26.5 | 29.5 |
| 40 | 1.0 | 39.8 | 31.4 | 36.5 | 34.1 | 30 |
| 80 | 0.4 | 19.3 | 13.9 | 10.9 | 3.98 | 7.06 |
| 80 | 0.6 | 20.9 | 13.9 | 8.95 | 2.98 | 13.5 |
| 80 | 0.729 | 13.9 | 9.95 | 2.98 | 3.33 | 18.9 |
| 80 | 0.9 | 6.96 | 3.01 | 17.6 | 24.6 | 31.2 |
| 80 | 1.0 | 37 | 34.1 | 29.8 | 30.3 | 29.1 |


## PSO grid, rastrigin: five best configurations

| swarm | w | c | cell |
|---|---|---|---|
| 20 | 0.729 | 2.0 | 0.995 |
| 40 | 0.729 | 2.0 | 1.99 |
| 80 | 0.729 | 1.49445 | 2.98 |
| 80 | 0.6 | 2.0 | 2.98 |
| 80 | 0.9 | 1.0 | 3.01 |


## PSO grid, rosenbrock D=10: median error over 5 tuning seeds

| swarm | w | c=0.5 | c=1.0 | c=1.49445 | c=2.0 | c=2.5 |
|---|---|---|---|---|---|---|
| 20 | 0.4 | 3.12e+03 | 393 | 54 | 2.61 | 7.62 |
| 20 | 0.6 | 265 | 83.3 | 5.71 | 0.782 | 15.3 |
| 20 | 0.729 | 92 | 8.76 | 0.0348 | 4.61 | 27.3 |
| 20 | 0.9 | 5.51 | 4.42 | 12.6 | 135 | 107 |
| 20 | 1.0 | 410 | 223 | 227 | 147 | 182 |
| 40 | 0.4 | 340 | 67.5 | 11 | 2.95 | 8.56 |
| 40 | 0.6 | 72.2 | 9.55 | 3.6 | 3.47 | 17.1 |
| 40 | 0.729 | 9.34 | 4.83 | 0.226 | 6 | 34.5 |
| 40 | 0.9 | 0.446 | 3.47 | 14 | 96.2 | 154 |
| 40 | 1.0 | 337 | 258 | 239 | 184 | 96.1 |
| 80 | 0.4 | 149 | 26 | 7.67 | 0.682 | 9.14 |
| 80 | 0.6 | 9.61 | 6.83 | 1.62 | 4.15 | 15.1 |
| 80 | 0.729 | 8.48 | 3.37 | 1.05 | 6.56 | 44.3 |
| 80 | 0.9 | 0.0261 | 4.79 | 17.4 | 81.6 | 113 |
| 80 | 1.0 | 211 | 245 | 230 | 157 | 202 |


## PSO grid, rosenbrock: five best configurations

| swarm | w | c | cell |
|---|---|---|---|
| 80 | 0.9 | 0.5 | 0.0261 |
| 20 | 0.729 | 1.49445 | 0.0348 |
| 40 | 0.729 | 1.49445 | 0.226 |
| 40 | 0.9 | 0.5 | 0.446 |
| 80 | 0.4 | 2.0 | 0.682 |


## PSO grid: share of variance in log10(error) explained

| term | rastrigin | rosenbrock |
|---|---|---|
| c | 0.093 | 0.065 |
| c x swarm | 0.018 | 0.038 |
| seed (residual) | 0.325 | 0.213 |
| swarm | 0.013 | 0.025 |
| w | 0.181 | 0.254 |
| w x c | 0.268 | 0.344 |
| w x c x swarm | 0.086 | 0.04 |
| w x swarm | 0.016 | 0.02 |


## PSO tuned (grid winner at D=10) vs default, 20 evaluation seeds

| problem | dim | A | B | median_A | median_B | A12 | p | p_holm | verdict | w | c1 | swarm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rastrigin | 2 | PSO-tuned | PSO-default | ≤1e-12 | ≤1e-12 | 0.5 | 1.0 | 1.0 | no sig. difference | 0.729 | 2.0 | 20 |
| rastrigin | 10 | PSO-tuned | PSO-default | 1.51 | 6.96 | 0.89 | 3e-05 | 0.0001 | A better | 0.729 | 2.0 | 20 |
| rastrigin | 30 | PSO-tuned | PSO-default | 44.6 | 63.2 | 0.695 | 0.03605 | 0.10814 | no sig. difference | 0.729 | 2.0 | 20 |
| rosenbrock | 2 | PSO-tuned | PSO-default | 2.32e-06 | 3.67e-12 | 0.0 | 0.0 | 0.0 | A worse | 0.9 | 0.5 | 80 |
| rosenbrock | 10 | PSO-tuned | PSO-default | 0.174 | 0.187 | 0.56 | 0.52499 | 1.0 | no sig. difference | 0.9 | 0.5 | 80 |
| rosenbrock | 30 | PSO-tuned | PSO-default | 21 | 5.42 | 0.0625 | 0.0 | 1e-05 | A worse | 0.9 | 0.5 | 80 |


## POST-HOC checks: median error

| problem | dim | HillClimb-R | HC-coord | SA | SA-target0.2 | ABC | GA | PSO |
|---|---|---|---|---|---|---|---|---|
| rastrigin | 2 | ≤1e-12 | ≤1e-12 | 0.735 | 0.957 | ≤1e-12 | 7.15e-08 | ≤1e-12 |
| rastrigin | 10 | 19.9 | ≤1e-12 | 30.3 | 34.3 | ≤1e-12 | 1.53e-08 | 6.96 |
| rastrigin | 30 | 159 | ≤1e-12 | 101 | 101 | ≤1e-12 | 7.43e-08 | 63.2 |
| rastrigin_rot | 2 | ≤1e-12 | 0.995 | 0.501 | 0.892 | 0.0138 | 3.93e-08 | ≤1e-12 |
| rastrigin_rot | 10 | 24.9 | 52.2 | 29.8 | 26.9 | 26.7 | 47.8 | 18.4 |
| rastrigin_rot | 30 | 154 | 223 | 112 | 97.5 | 197 | 193 | 79.1 |
| rosenbrock | 2 | 2.53e-03 | 1.42 | 0.016 | 4.09e-04 | 6.35e-03 | 9.34e-05 | 3.67e-12 |
| rosenbrock | 10 | 0.0167 | 1.43 | 0.674 | 0.349 | 0.03 | 3.63 | 0.187 |
| rosenbrock | 30 | 2.45 | 1.42 | 18.4 | 16.7 | 0.0153 | 70.4 | 5.42 |


## POST-HOC tests

| problem | dim | A | B | median_A | median_B | A12 | p | p_holm | verdict |
|---|---|---|---|---|---|---|---|---|---|
| rastrigin | 2 | SA-target0.2 | SA | 0.957 | 0.735 | 0.5125 | 0.90311 | 1.0 | no sig. difference |
| rastrigin | 2 | SA-target0.2 | RandomSearch | 0.957 | 0.686 | 0.395 | 0.26162 | 1.0 | no sig. difference |
| rastrigin | 2 | HC-coord | HillClimb-R | ≤1e-12 | ≤1e-12 | 0.58 | 0.13807 | 1.0 | no sig. difference |
| rastrigin | 2 | ABC | HC-coord | ≤1e-12 | ≤1e-12 | 0.525 | 0.34211 | 1.0 | no sig. difference |
| rastrigin | 2 | GA | HC-coord | 7.15e-08 | ≤1e-12 | 0.0 | 0.0 | 0.0 | A worse |
| rastrigin | 2 | PSO | HC-coord | ≤1e-12 | ≤1e-12 | 0.525 | 0.34211 | 1.0 | no sig. difference |
| rastrigin | 10 | SA-target0.2 | SA | 34.3 | 30.3 | 0.5175 | 0.86043 | 1.0 | no sig. difference |
| rastrigin | 10 | SA-target0.2 | RandomSearch | 34.3 | 63.8 | 0.985 | 0.0 | 1e-05 | A better |
| rastrigin | 10 | HC-coord | HillClimb-R | ≤1e-12 | 19.9 | 1.0 | 0.0 | 0.0 | A better |
| rastrigin | 10 | ABC | HC-coord | ≤1e-12 | ≤1e-12 | 0.55 | 0.16259 | 1.0 | no sig. difference |
| rastrigin | 10 | GA | HC-coord | 1.53e-08 | ≤1e-12 | 0.0 | 0.0 | 0.0 | A worse |
| rastrigin | 10 | PSO | HC-coord | 6.96 | ≤1e-12 | 0.0 | 0.0 | 0.0 | A worse |
| rastrigin | 30 | SA-target0.2 | SA | 101 | 101 | 0.55 | 0.59786 | 1.0 | no sig. difference |
| rastrigin | 30 | SA-target0.2 | RandomSearch | 101 | 326 | 1.0 | 0.0 | 0.0 | A better |
| rastrigin | 30 | HC-coord | HillClimb-R | ≤1e-12 | 159 | 1.0 | 0.0 | 0.0 | A better |
| rastrigin | 30 | ABC | HC-coord | ≤1e-12 | ≤1e-12 | 0.625 | 0.0198 | 0.46302 | no sig. difference |
| rastrigin | 30 | GA | HC-coord | 7.43e-08 | ≤1e-12 | 0.05 | 0.0 | 2e-05 | A worse |
| rastrigin | 30 | PSO | HC-coord | 63.2 | ≤1e-12 | 0.0 | 0.0 | 0.0 | A worse |
| rastrigin_rot | 2 | SA-target0.2 | SA | 0.892 | 0.501 | 0.4425 | 0.5427 | 1.0 | no sig. difference |
| rastrigin_rot | 2 | SA-target0.2 | RandomSearch | 0.892 | 0.686 | 0.4375 | 0.50751 | 1.0 | no sig. difference |
| rastrigin_rot | 2 | HC-coord | HillClimb-R | 0.995 | ≤1e-12 | 0.17 | 0.00021 | 0.00637 | A worse |
| rastrigin_rot | 2 | ABC | HC-coord | 0.0138 | 0.995 | 0.7 | 0.03143 | 0.66002 | no sig. difference |
| rastrigin_rot | 2 | GA | HC-coord | 3.93e-08 | 0.995 | 0.7 | 0.03143 | 0.66002 | no sig. difference |
| rastrigin_rot | 2 | PSO | HC-coord | ≤1e-12 | 0.995 | 0.9 | 0.0 | 4e-05 | A better |
| rastrigin_rot | 10 | SA-target0.2 | SA | 26.9 | 29.8 | 0.495 | 0.96763 | 1.0 | no sig. difference |
| rastrigin_rot | 10 | SA-target0.2 | RandomSearch | 26.9 | 63.5 | 1.0 | 0.0 | 0.0 | A better |
| rastrigin_rot | 10 | HC-coord | HillClimb-R | 52.2 | 24.9 | 0.0475 | 0.0 | 4e-05 | A worse |
| rastrigin_rot | 10 | ABC | HC-coord | 26.7 | 52.2 | 0.9075 | 1e-05 | 0.00035 | A better |
| rastrigin_rot | 10 | GA | HC-coord | 47.8 | 52.2 | 0.6825 | 0.04986 | 0.84768 | no sig. difference |
| rastrigin_rot | 10 | PSO | HC-coord | 18.4 | 52.2 | 0.985 | 0.0 | 1e-05 | A better |
| rastrigin_rot | 30 | SA-target0.2 | SA | 97.5 | 112 | 0.6825 | 0.04986 | 0.84768 | no sig. difference |
| rastrigin_rot | 30 | SA-target0.2 | RandomSearch | 97.5 | 329 | 1.0 | 0.0 | 0.0 | A better |
| rastrigin_rot | 30 | HC-coord | HillClimb-R | 223 | 154 | 0.0325 | 0.0 | 2e-05 | A worse |
| rastrigin_rot | 30 | ABC | HC-coord | 197 | 223 | 0.7325 | 0.01234 | 0.30862 | no sig. difference |
| rastrigin_rot | 30 | GA | HC-coord | 193 | 223 | 0.7175 | 0.01929 | 0.46302 | no sig. difference |
| rastrigin_rot | 30 | PSO | HC-coord | 79.1 | 223 | 1.0 | 0.0 | 0.0 | A better |
| rosenbrock | 2 | SA-target0.2 | SA | 4.09e-04 | 0.016 | 0.66 | 0.08585 | 1.0 | no sig. difference |
| rosenbrock | 2 | SA-target0.2 | RandomSearch | 4.09e-04 | 0.0325 | 0.8325 | 0.00034 | 0.00981 | A better |
| rosenbrock | 2 | HC-coord | HillClimb-R | 1.42 | 2.53e-03 | 0.2525 | 0.00771 | 0.20051 | no sig. difference |
| rosenbrock | 2 | ABC | HC-coord | 6.35e-03 | 1.42 | 0.955 | 0.0 | 3e-05 | A better |
| rosenbrock | 2 | GA | HC-coord | 9.34e-05 | 1.42 | 1.0 | 0.0 | 0.0 | A better |
| rosenbrock | 2 | PSO | HC-coord | 3.67e-12 | 1.42 | 1.0 | 0.0 | 0.0 | A better |
| rosenbrock | 10 | SA-target0.2 | SA | 0.349 | 0.674 | 0.71 | 0.0239 | 0.52587 | no sig. difference |
| rosenbrock | 10 | SA-target0.2 | RandomSearch | 0.349 | 5.69e+03 | 1.0 | 0.0 | 0.0 | A better |
| rosenbrock | 10 | HC-coord | HillClimb-R | 1.43 | 0.0167 | 0.3025 | 0.03372 | 0.66002 | no sig. difference |
| rosenbrock | 10 | ABC | HC-coord | 0.03 | 1.43 | 0.8225 | 0.00051 | 0.01425 | A better |
| rosenbrock | 10 | GA | HC-coord | 3.63 | 1.43 | 0.3125 | 0.04388 | 0.78985 | no sig. difference |
| rosenbrock | 10 | PSO | HC-coord | 0.187 | 1.43 | 0.6275 | 0.17193 | 1.0 | no sig. difference |
| rosenbrock | 30 | SA-target0.2 | SA | 16.7 | 18.4 | 0.63 | 0.1636 | 1.0 | no sig. difference |
| rosenbrock | 30 | SA-target0.2 | RandomSearch | 16.7 | 3.12e+05 | 1.0 | 0.0 | 0.0 | A better |
| rosenbrock | 30 | HC-coord | HillClimb-R | 1.42 | 2.45 | 0.6275 | 0.17193 | 1.0 | no sig. difference |
| rosenbrock | 30 | ABC | HC-coord | 0.0153 | 1.42 | 0.9025 | 1e-05 | 0.00044 | A better |
| rosenbrock | 30 | GA | HC-coord | 70.4 | 1.42 | 0.055 | 0.0 | 5e-05 | A worse |
| rosenbrock | 30 | PSO | HC-coord | 5.42 | 1.42 | 0.2475 | 0.00656 | 0.17704 | no sig. difference |


## TSP robustness: 5 additional instances per size, 10 seeds

| dim | algorithm | mean_of_instance_medians | worst_instance | mean_rank | optimal_runs_of_50 |
|---|---|---|---|---|---|
| 20 | ABC | 0.0 | 0.0 | 2.7 | 50 |
| 20 | ACO | 0.24 | 1.21 | 3.1 | 44 |
| 20 | GA | 0.69 | 3.1 | 3.8 | 29 |
| 20 | NN+2opt | 0.0 | 0.0 | 2.7 | 50 |
| 20 | RandomSearch | 71.86 | 81.03 | 6.0 | 0 |
| 20 | SA | 0.0 | 0.0 | 2.7 | 45 |
| 30 | ABC | 0.12 | 0.59 | 2.2 | 40 |
| 30 | ACO | 0.0 | 0.0 | 1.9 | 45 |
| 30 | GA | 3.13 | 4.14 | 5.0 | 6 |
| 30 | NN+2opt | 0.08 | 0.39 | 2.2 | 39 |
| 30 | RandomSearch | 128.64 | 150.49 | 6.0 | 0 |
| 30 | SA | 1.44 | 2.77 | 3.7 | 15 |
| 50 | ABC | 1.54 | 3.39 | 3.2 | 4 |
| 50 | ACO | 0.43 | 1.12 | 1.7 | 23 |
| 50 | GA | 6.06 | 8.04 | 5.0 | 0 |
| 50 | NN+2opt | 1.39 | 3.01 | 2.1 | 11 |
| 50 | RandomSearch | 240.11 | 253.05 | 6.0 | 0 |
| 50 | SA | 1.19 | 1.9 | 3.0 | 9 |


## TSP robustness: per-instance median, wins / ties / losses over 5 instances

| A | B | n | A_wins | ties | A_losses |
|---|---|---|---|---|---|
| ACO | NN+2opt | 20 | 0 | 4 | 1 |
| ACO | NN+2opt | 30 | 1 | 4 | 0 |
| ACO | NN+2opt | 50 | 3 | 1 | 1 |
| SA | NN+2opt | 20 | 0 | 5 | 0 |
| SA | NN+2opt | 30 | 0 | 1 | 4 |
| SA | NN+2opt | 50 | 1 | 0 | 4 |
| ABC | NN+2opt | 20 | 0 | 5 | 0 |
| ABC | NN+2opt | 30 | 1 | 3 | 1 |
| ABC | NN+2opt | 50 | 1 | 0 | 4 |
| ACO | ABC | 20 | 0 | 4 | 1 |
| ACO | ABC | 30 | 1 | 4 | 0 |
| ACO | ABC | 50 | 4 | 0 | 1 |
