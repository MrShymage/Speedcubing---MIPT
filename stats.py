"""Статистика по правилам WCA: single, ao5, ao12, ao100, PB и прочее.

Формулы сознательно те же, что использовались в ноутбуке с анализом,
чтобы цифры на сайте и в презентации совпадали.
"""
import numpy as np
import pandas as pd


def result_row(row):
    """Итоговое время с учётом штрафа: DNF -> None, +2 -> время + 2."""
    if row["penalty"] == "DNF":
        return None
    if row["penalty"] == "+2":
        return row["time_sec"] + 2
    return row["time_sec"]


def load_solves(conn_rows):
    """Превращает строки из БД в DataFrame с колонками attempt/result."""
    df = pd.DataFrame(conn_rows, columns=["user_id", "nickname", "puzzle",
                                          "attempt_no", "time_sec", "penalty"])
    if df.empty:
        df = pd.DataFrame(columns=["user_id", "nickname", "puzzle",
                                   "attempt_no", "time_sec", "penalty"])
    df["result"] = [result_row(r) for _, r in df.iterrows()] if not df.empty else []
    return df


def rolling_ao(series, window, trim, min_count):
    """Скользящее среднее aoN: у окна отбрасываются trim лучших и trim худших.

    DNF (NaN) в окно не попадают. Пока валидных результатов меньше min_count,
    среднее не считается. Для ao12: window=12, trim=1, min_count=10.
    """
    vals = np.asarray(series, dtype=float)
    out = np.full(len(vals), np.nan)
    for i in range(len(vals)):
        window_vals = vals[max(0, i - window + 1): i + 1]
        window_vals = window_vals[~np.isnan(window_vals)]
        if len(window_vals) < min_count:
            continue
        if len(window_vals) > 2 * trim:
            window_vals = np.sort(window_vals)[trim:-trim]
        out[i] = window_vals.mean()
    return out


def user_summary(df):
    """Краткая сводка по одному игроку: PB, последние средние, доля DNF."""
    results = df["result"].dropna()
    summary = {
        "solves": len(df),
        "dnf_pct": round((df["penalty"] == "DNF").mean() * 100, 1) if len(df) else 0.0,
        "best_single": round(results.min(), 2) if len(results) else None,
        "mean_all": round(results.mean(), 2) if len(results) else None,
        "ao5": None, "ao12": None, "ao100": None,
        "pb_ao12": None,
    }
    if df.empty:
        return summary

    res = df["result"].to_numpy(dtype=float)
    for name, window, trim, min_count in (("ao5", 5, 1, 5),
                                          ("ao12", 12, 1, 10),
                                          ("ao100", 100, 5, 80)):
        ao = rolling_ao(res, window, trim, min_count)
        valid = ao[~np.isnan(ao)]
        # берём последнее окно, где набралось достаточно валидных сборок
        # (если последние попытки все DNF, среднее не должно пропадать)
        summary[name] = round(valid[-1], 2) if len(valid) else None
        if name == "ao12":
            summary["pb_ao12"] = round(valid.min(), 2) if len(valid) else None
    return summary


def progress_bars(df):
    """Первые 100 и последние 100 сборок — для сравнения прогресса."""
    results = df.sort_values("attempt_no")["result"].dropna()
    if len(results) < 100:
        return None
    first = results.head(100).mean()
    last = results.tail(100).mean()
    return {
        "first100": round(first, 2),
        "last100": round(last, 2),
        "improvement_pct": round((first - last) / first * 100, 1),
    }
