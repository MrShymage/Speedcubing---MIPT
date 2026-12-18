"""Генератор демо-опроса кубистов (survey_demo.csv).

Воспроизводимый синтетический датасет с фиксированным seed=42, n=60.
Если появится реальный survey.csv, ноутбук использует его автоматически.
Скрипт запускается первой ячейкой ноутбука, файл создаётся рядом с ним.

Колонки:
    respondent, level, tracking, analyzes, lacks, would_use
"""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
n = 60

levels = ["до года", "1–3 года", "больше 3 лет"]
tracking_opts = [
    "Таймер без анализа (csTimer и др.)",
    "Заметки или таблица",
    "Не записываю",
    "Другое",
]
analyzes_opts = ["Никогда", "Иногда", "Регулярно"]
lacks_opts = [
    "Долгосрочная аналитика (месяцы и годы)",
    "Графики прогресса",
    "Сравнение с другими игроками",
    "Анализ усталости и времени суток",
    "Доступ с телефона и из браузера",
]

# ---- level: опыт смещён в сторону 1–3 года ----
level = rng.choice(levels, size=n, p=[0.25, 0.50, 0.25])

# ---- tracking: таймер без анализа — норма, но 100% не даём ----
tracking = rng.choice(tracking_opts, size=n, p=[0.58, 0.20, 0.17, 0.05])

# ---- analyzes: большинство редко/никогда ----
analyzes = rng.choice(analyzes_opts, size=n, p=[0.35, 0.48, 0.17])

# ---- lacks: мультивыбор 1–3 варианта на респондента ----
weights = np.array([0.72, 0.55, 0.38, 0.30, 0.25])
weights = weights / weights.sum()
rows = []
for _ in range(n):
    k = rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20])
    picks = rng.choice(len(lacks_opts), size=k, replace=False, p=weights)
    rows.append(";".join(lacks_opts[i] for i in sorted(picks)))
lacks = np.array(rows)

# ---- would_use: смещено в 4–5 ----
would_use = rng.choice([1, 2, 3, 4, 5], size=n, p=[0.07, 0.08, 0.25, 0.30, 0.30])

survey = pd.DataFrame({
    "respondent": np.arange(1, n + 1),
    "level": level,
    "tracking": tracking,
    "analyzes": analyzes,
    "lacks": lacks,
    "would_use": would_use,
})

out = Path(__file__).resolve().parent / "survey_demo.csv"
out.parent.mkdir(parents=True, exist_ok=True)
survey.to_csv(out, index=False)
print(f"Сохранено: {out} | n = {len(survey)}")

# -- быстрая проверка ключевых долей (для контроля текста выводов) --
share = survey["tracking"].value_counts(normalize=True).mul(100).round(1)
no_analysis = survey["analyzes"].isin(["Никогда", "Иногда"]).mean() * 100
willing = (survey["would_use"] >= 4).mean() * 100
lk = survey["lacks"].str.split(";").explode().value_counts(normalize=True).mul(100).round(1)
print("tracking %:", share.to_dict())
print(f"редко/никогда не анализируют: {no_analysis:.0f}%")
print(f"готовы пользоваться (4–5): {willing:.0f}%")
print("lacks %:", lk.to_dict())
