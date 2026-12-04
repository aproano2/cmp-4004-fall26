"""Tests: python -m pytest code/tests -q   (desde la carpeta barrera/)"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as C                 # noqa: E402
import funsearch as F                  # noqa: E402
import tsp_algs as T                   # noqa: E402
from llm import LLM                    # noqa: E402
from problems import (CONTINUOUS, Budget, BudgetExhausted, TSPInstance,  # noqa: E402
                      rastrigin, rosenbrock, tsp_objective)


# --- problemas y presupuesto -------------------------------------------------

def test_global_minima_are_zero():
    assert rastrigin(np.zeros(10)) == pytest.approx(0)
    assert rosenbrock(np.ones(10)) == pytest.approx(0)


def test_budget_refuses_extra_evaluations():
    b = Budget(rastrigin, 3)
    for _ in range(3):
        b(np.zeros(2))
    with pytest.raises(BudgetExhausted):
        b(np.zeros(2))
    assert len(b.trace) == 3


@pytest.mark.parametrize("algo", list(C.ALGORITHMS))
@pytest.mark.parametrize("prob", list(CONTINUOUS))
def test_continuous_algorithms_spend_exactly_the_budget(algo, prob):
    f, bounds = CONTINUOUS[prob]
    b = Budget(f, 3_000)
    C.ALGORITHMS[algo](b, 5, bounds, np.random.default_rng(0))
    assert b.used == 3_000                       # ni una más, ni una menos
    assert np.all(np.diff(b.trace) <= 0)         # la traza es mejor-hasta-ahora


@pytest.mark.parametrize("algo", list(T.ALGORITHMS))
def test_tsp_algorithms_spend_exactly_the_budget_with_valid_tours(algo):
    inst = TSPInstance(12, seed=1)
    b = Budget(tsp_objective(inst), 2_000)       # tsp_objective lanza si el tour es inválido
    T.ALGORITHMS[algo](b, inst, np.random.default_rng(0))
    assert b.used == 2_000


def test_same_seed_same_result():
    f, bounds = CONTINUOUS["rastrigin"]
    out = []
    for _ in range(2):
        b = Budget(f, 2_000)
        C.pso(b, 5, bounds, np.random.default_rng(42))
        out.append(b.best)
    assert out[0] == out[1]


def test_order_crossover_always_valid():
    rng = np.random.default_rng(0)
    for _ in range(200):
        a, b = rng.permutation(15), rng.permutation(15)
        c = T.order_crossover(a, b, rng)
        assert sorted(c) == list(range(15))


def test_metaheuristic_beats_random_on_rastrigin_2d():
    f, bounds = CONTINUOUS["rastrigin"]
    res = {}
    for name in ("PSO", "RS"):
        vals = []
        for s in range(5):
            b = Budget(f, 2_000)
            C.ALGORITHMS[name](b, 2, bounds, np.random.default_rng(s))
            vals.append(b.best)
        res[name] = np.mean(vals)
    assert res["PSO"] < res["RS"]


def test_best_known_is_not_worse_than_nn():
    inst = TSPInstance(20)
    _, L = T.best_known_tour(inst, restarts=5)
    assert L <= inst.length(T.nearest_neighbour(inst.D, 0)) + 1e-9


# --- brazo LLM: esqueleto, sandbox y contabilidad ---------------------------

def test_skeleton_always_returns_valid_tour():
    D = F.make_instance(15, 0)
    rng = np.random.default_rng(0)
    tour = F.build_tour(D, lambda i, j, u, D, s: rng.random())
    assert sorted(tour) == list(range(15))


def test_seed_program_scores_exactly_one():
    assert F.evaluate_code(F.SEED_PROGRAM)["score"] == pytest.approx(1.0)


@pytest.mark.parametrize("code,status", [
    (None, "no_code"),
    ("def priority(i, j, unvisited, D, start)\n    return 1", "syntax_error"),
    ("import os\ndef priority(i, j, unvisited, D, start):\n    return 1.0", "rejected"),
    ("def priority(i, j, unvisited, D, start):\n    return open('x').read()", "rejected"),
    ("def priority(i, j, unvisited, D, start):\n    return D.__class__", "rejected"),
    ("def priority(i, j, unvisited, D, start):\n    return [1.0][j]", "runtime_error"),
    ("def priority(i, j, unvisited, D, start):\n    return float('nan')", "invalid_output"),
    ("def priority(i, j, unvisited, D, start):\n    while True:\n        pass", "timeout"),
])
def test_sandbox_classifies_failures(code, status):
    ev = F.evaluate_code(code, timeout=5)
    assert ev["status"] == status


def test_extract_code_renames_v2_and_keeps_helpers():
    text = ("Here you go:\n```python\nimport numpy as np\n\ndef helper(x):\n    return x\n\n"
            "def priority_v2(i, j, unvisited, D, start):\n    return -helper(D[i, j])\n```")
    code = F.extract_code(text)
    assert "def priority(" in code and "def helper" in code
    assert F.evaluate_code(code)["status"] == "ok"


def test_param_priority_with_zero_weights_is_nn():
    s, _ = F.score_priority(F.make_param_priority(np.zeros(4)), F.TRAIN_SPEC[:2])
    assert s == pytest.approx(1.0)


def test_ga_params_spends_exactly_its_budget():
    _, _, hist = F.ga_params(23, np.random.default_rng(0))
    assert len(hist) == 23


def test_funsearch_counts_failures_against_the_budget():
    good = "```python\ndef priority_v2(i, j, unvisited, D, start):\n    return -D[i, j] - 0.3 * D[j, start]\n```"
    script = [good, "no code here", "```python\ndef priority_v2(i, j, u, D, s)\n  return 1\n```",
              "```python\nimport os\ndef priority_v2(i, j, u, D, s):\n    return 0.0\n```", good]
    llm = LLM(backend="fake", script=script)
    rec, db = F.funsearch_run(llm, 0, 6, log=lambda *_: None)
    assert len(rec) == 6                                       # semilla + 5 muestras
    assert [r["status"] for r in rec] == ["seed", "ok", "no_code", "syntax_error",
                                          "rejected", "ok"]
    assert rec[-1]["duplicate"] is True                        # el mismo programa dos veces
    assert db[0][0] <= 1.0
