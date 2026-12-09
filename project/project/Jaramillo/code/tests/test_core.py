import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import arms  # noqa: E402
from solver import count_solutions, solve  # noqa: E402
from sudoku import make_puzzle, verify  # noqa: E402


def test_generated_puzzles_have_unique_solution():
    for n, clues, k in [(4, 6, False), (6, 14, False), (9, 30, False), (6, 4, True)]:
        p = make_puzzle(n, clues, seed=7, killer=k)
        assert count_solutions(p, limit=2) == 1
        assert verify(p, p["solution"]) == (True, "ok")


def test_solver_variants_agree_with_ground_truth():
    p = make_puzzle(9, 10, seed=3, killer=True)
    for kw in [{}, {"use_ac3": False}, {"use_ac3": False, "use_mrv": False}]:
        sol, _ = solve(p, **kw)
        assert sol == p["solution"]


def test_verifier_rejects_bad_answers():
    p = make_puzzle(4, 6, seed=1)
    bad = [row[:] for row in p["solution"]]
    bad[0][0], bad[0][1] = bad[0][1], bad[0][0]
    assert not verify(p, bad)[0]
    assert verify(p, [[1, 2]])[1] == "malformed"


def test_unsat_puzzle_returns_none():
    p = make_puzzle(4, 6, seed=1)
    p["cages"] = [{"cells": [[0, 0], [0, 1]], "sum": 100}]
    assert solve(p)[0] is None


def test_extract_grid_takes_last_block():
    text = "1 2 3 4\nnoise\n4 3 2 1\n2 1 4 3\n3 4 1 2\n1 2 3 4"
    assert arms.extract_grid(text, 4)[0] == [4, 3, 2, 1]


def test_hybrid_feedback_loop_recovers(monkeypatch):
    p = make_puzzle(6, 4, seed=5, killer=True)
    good = {"n": 6,
            "givens": [[r + 1, c + 1, v] for r, row in enumerate(p["grid"]) for c, v in enumerate(row) if v],
            "cages": [{"cells": [[r + 1, c + 1] for r, c in cg["cells"]], "sum": cg["sum"]} for cg in p["cages"]]}
    bad = json.loads(json.dumps(good))
    bad["cages"][0]["sum"] += 50
    calls = []

    def fake(prompt, **kw):
        calls.append(1)
        spec = bad if len(calls) == 1 else good
        return {"text": json.dumps(spec), "tokens_in": 1, "tokens_out": 1, "seconds": 0.0}

    monkeypatch.setattr(arms.llm, "complete", fake)
    row = arms.run_hybrid(p, seed=0)
    assert row["correct"] and row["round_log"] == "unsat|ok" and not row["correct_round1"]


def test_json_repair_and_cage_bounds():
    assert arms._clue_item('{"given": [9, 2, 9}]', 9)[0] == ("given", (9, 2, 9))
    assert arms._clue_item('{"cage": {"cells": [[1, 1], [1, 2]], "sum": 30}}', 9)[1] == "bad_sum"


def test_partition_suspects_find_the_short_cage():
    p = make_puzzle(6, 4, seed=5, killer=True)
    items = [("cage", (tuple((r + 1, c + 1) for r, c in cg["cells"]), cg["sum"])) for cg in p["cages"]]
    assert arms._partition_suspects(items, 6) == {}
    big = max(range(len(items)), key=lambda i: len(items[i][1][0]))
    cells, s = items[big][1]
    items[big] = ("cage", (cells[:-1], s))
    assert big in arms._partition_suspects(items, 6)


def test_tiling_repair_completes_a_short_cage():
    p = make_puzzle(6, 4, seed=5, killer=True)
    items = [("given", (r + 1, c + 1, v)) for r, row in enumerate(p["grid"]) for c, v in enumerate(row) if v]
    items += [("cage", (tuple((r + 1, c + 1) for r, c in cg["cells"]), cg["sum"])) for cg in p["cages"]]
    big = max(range(len(items)), key=lambda i: len(items[i][1][0]) if items[i][0] == "cage" else 0)
    cells, s = items[big][1]
    items[big] = ("cage", (cells[1:], s))  # the LLM dropped the first cell
    fixed = arms._repair_tiling(items, 6)
    assert fixed is not None and set(fixed[big][1][0]) == set(cells)


def test_takes_last_complete_json_object():
    text = ('{"cage": {"cells": [[2, 5], [3, 5]], "sum": 9}}\nThe previous JSON was wrong.\n'
            '{"cage": {"cells": [[2, 5], [3, 5], [4, 5]], "sum": 15}}')
    item, err, _ = arms._clue_item(text, 9)
    assert err is None and item == ("cage", (((2, 5), (3, 5), (4, 5)), 15))
