"""Графики matplotlib для страниц сайта.

Каждая функция рисует одну картинку и возвращает путь к png в static/plots/.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from stats import rolling_ao  # noqa: E402

PLOTS_DIR = Path(__file__).parent / "static" / "plots"

# DejaVu Sans кириллицу поддерживает, дополнительных шрифтов не нужно
plt.rcParams.update({
    "figure.dpi": 120,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.unicode_minus": False,
})


def _ensure_dir():
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def plot_trend(results, nickname):
    """Отдельные сборки + ao12 + ao100 на одном графике."""
    _ensure_dir()
    fig, ax = plt.subplots(figsize=(9, 4.2))
    attempts = np.arange(1, len(results) + 1)
    ao12 = rolling_ao(results, 12, 1, 10)
    ao100 = rolling_ao(results, 100, 5, 80)

    ax.scatter(attempts, results, s=8, alpha=0.3, label="сборки")
    ax.plot(attempts, ao12, color="#f39c12", lw=1.4, label="ao12")
    ax.plot(attempts, ao100, color="black", lw=2.2, label="ao100")
    ax.set_xlabel("номер сборки")
    ax.set_ylabel("время, сек")
    ax.set_title(f"Прогресс {nickname}")
    ax.legend()
    fig.tight_layout()

    path = PLOTS_DIR / f"trend_{nickname}.png"
    fig.savefig(path)
    plt.close(fig)
    return f"plots/{path.name}"


def plot_progress_comparison(players):
    """Столбики: среднее первых 100 против последних 100 у всех игроков."""
    _ensure_dir()
    fig, ax = plt.subplots(figsize=(9, 4.2))
    names = [p["nickname"] for p in players]
    first = [p["first100"] for p in players]
    last = [p["last100"] for p in players]

    x = np.arange(len(names))
    w = 0.38
    ax.bar(x - w / 2, first, w, color="#9ecae1", label="первые 100")
    ax.bar(x + w / 2, last, w, color="#3182bd", label="последние 100")
    for i, p in enumerate(players):
        ax.text(i, max(first[i], last[i]) + 1, f"-{p['improvement_pct']:.0f}%",
                ha="center", fontsize=10, color="#08519c")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=30, ha="right")
    ax.set_ylabel("время, сек")
    ax.set_title("Прогресс всех игроков за 1000 сборок")
    ax.legend()
    fig.tight_layout()

    path = PLOTS_DIR / "progress_all.png"
    fig.savefig(path)
    plt.close(fig)
    return f"plots/{path.name}"
