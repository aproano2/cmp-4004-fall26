import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    with (ROOT / "results" / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    trials = load("tuner_configs.csv")
    tests = load("tuner_test.csv")
    styles = [("grid", "Grilla", "#13795b"), ("random", "Aleatorio", "#ad5700"),
              ("llm", "Qwen2.5 3B", "#305cbb")]
    fig, (ax, ax_test) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for method, name, color in styles:
        rows = [r for r in trials if r["method"] == method]
        steps = [int(r["step"]) for r in rows]
        best = np.minimum.accumulate([float(r["score"]) for r in rows])
        ax.plot(steps, best, color=color, marker="o", label=name)
        row = next(r for r in tests if r["method"] == method)
        q1, med, q3 = [float(row[k]) for k in ["q25", "test_score", "q75"]]
        ax_test.errorbar(name, med, yerr=[[med - q1], [q3 - med]], fmt="o", capsize=6, color=color)

    ax.set(xlabel="Configuraciones evaluadas", ylabel="Mejor mediana de ajuste",
           title="Ajuste · 5 semillas")
    ax.set_xticks(steps)
    ax.legend(frameon=False)
    ax_test.set(ylabel="Costo final · mediana [P25, P75]", title="Validación · 10 semillas nuevas")
    for axis in (ax, ax_test):
        axis.grid(axis="y", alpha=0.25)
    fig.suptitle("Ajuste de PSO en Rastrigin 10D")
    fig.savefig(ROOT / "fig" / "tuner_comparison.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()

