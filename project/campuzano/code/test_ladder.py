"""python test_ladder.py"""
from arms import guided, parse
from ladder import bfs, check

W = frozenset("cold cord card ward warm wold zzzz".split())

assert bfs("cold", "warm", W)[0] == ["cold", "cord", "card", "ward", "warm"]
assert bfs("cold", "zzzz", W)[0] is None
assert check(["cold", "cord", "card", "ward", "warm"], "cold", "warm", W) == "ok"
assert check(["cold", "colt", "warm"], "cold", "warm", W) == "palabra_inexistente"
assert check(["cold", "card"], "cold", "warm", W) == "salto_ilegal"
assert check(["cold", "cord"], "cold", "warm", W) == "no_llega"
assert check(["cord", "card"], "cold", "warm", W) == "inicio_incorrecto"
assert check([], "cold", "warm", W) == "formato"
assert parse("Sure, here goes:\nCold -> cord → card\ndone") == ["cold", "cord", "card"]
path, status, bad = guided("cold", "warm", W, lambda c, options, s: "nope")
assert (path, status, bad) == (["cold"], "sin_presupuesto", 12)
path, status, _ = guided("cold", "warm", W, lambda c, options, s: options[0])
assert status == "ok" and check(path, "cold", "warm", W) == "ok"
print("OK")
