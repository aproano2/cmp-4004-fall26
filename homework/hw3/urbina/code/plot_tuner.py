import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

H3 = Path(__file__).resolve().parent.parent
RESULTS = H3 / "results"
FIG = H3 / "fig"


def load(name):
    with (RESULTS / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def best_so_far(rows):
    rows = sorted(rows, key=lambda r: int(r["step"]))
    return np.minimum.accumulate([float(r["score"]) for r in rows])


def main():
    suffix = sys.argv[1] if len(sys.argv) > 1 else ""
    rows = load(f"tuner_configs{suffix}.csv")
    tests = load(f"tuner_test{suffix}.csv")

    grid = best_so_far([r for r in rows if r["method"] == "grid"])
    llm_rows = [r for r in rows if r["method"] == "llm"]
    llm = best_so_far(llm_rows)
    reps = sorted({r["rep"] for r in rows if r["method"] == "random"})
    rand = np.array([best_so_far([r for r in rows if r["method"] == "random" and r["rep"] == rep])
                     for rep in reps])
    q25, med, q75 = np.percentile(rand, [25, 50, 75], axis=0)
    k = np.arange(1, len(grid) + 1)

    FIG.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.4))
    ax.plot(k, grid, color="#00b894", lw=2, marker="o", label="Grid search (3×3)")
    ax.plot(k, med, color="#f2a600", lw=2, marker="o", label="Búsqueda aleatoria (mediana de 10)")
    ax.fill_between(k, q25, q75, color="#f2a600", alpha=0.18, lw=0)
    ax.plot(k, llm, color="#257de0", lw=2, marker="o", label="LLM (qwen2.5:3b)")
    ax.set_xlabel("Configuraciones evaluadas")
    ax.set_ylabel("Mejor costo encontrado (mediana de 5 semillas)")
    ax.set_title(f"Ajuste de PSO en Rastrigin 10D con {len(grid)} configuraciones")
    ax.grid(alpha=0.25)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False)
    plt.tight_layout()
    fig.savefig(FIG / f"tuner_comparison{suffix}.png", dpi=180)
    plt.close(fig)

    def test_of(method):
        return [float(t["test_score"]) for t in tests if t["method"] == method]

    def tune_of(method):
        return [float(t["tune_score"]) for t in tests if t["method"] == method]

    print("| Método | Mejor costo (semillas de ajuste) | Costo en semillas nuevas |")
    print("|---|---:|---:|")
    for name, m in [("Grid search", "grid"), ("LLM", "llm")]:
        t = [x for x in tests if x["method"] == m][0]
        print(f"| {name} (n={t['n_particles']}, c={t['c1_c2']}) | {float(t['tune_score']):.2f} | {float(t['test_score']):.2f} |")
    a, b = np.percentile(tune_of("random"), [25, 75]), np.percentile(test_of("random"), [25, 75])
    print(f"| Búsqueda aleatoria, 10 repeticiones | {np.median(tune_of('random')):.2f} [{a[0]:.2f}, {a[1]:.2f}] "
          f"| {np.median(test_of('random')):.2f} [{b[0]:.2f}, {b[1]:.2f}] |")

    sources = [r["source"] for r in llm_rows[1:]]
    tin = [int(r["tokens_in"]) for r in llm_rows if r["tokens_in"]]
    tout = [int(r["tokens_out"]) for r in llm_rows if r["tokens_out"]]
    secs = [float(r["llm_seconds"]) for r in llm_rows if r["llm_seconds"]]
    print(f"\nPropuestas del LLM: {len(sources)}")
    for s in sorted(set(sources)):
        print(f"  {s}: {sources.count(s)}")
    print(f"Tokens de entrada: {sum(tin)}  Tokens de salida: {sum(tout)}  Segundos: {sum(secs):.1f}")
    print("\nPropuestas y razones:")
    for r in llm_rows:
        print(f"  {r['step']}. n={r['n_particles']} c={r['c1_c2']} -> {float(r['score']):.2f} [{r['source']}] {r['razon']}")


if __name__ == "__main__":
    main()
