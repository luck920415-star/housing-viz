"""模型表現的指標。誤差都以實際單價為分母。"""

import numpy as np
import pandas as pd


def percentage_error(actual: pd.Series, predicted: pd.Series) -> pd.Series:
    """正值代表猜得比實際高。"""
    return (predicted - actual) / actual


def summarize(actual: pd.Series, predicted: pd.Series) -> dict[str, float]:
    error = percentage_error(actual, predicted)
    return {
        "sales": len(error),
        "median_ape": round(float(error.abs().median()), 4),
        "mean_ape": round(float(error.abs().mean()), 4),
        "within_10_percent": round(float((error.abs() <= 0.1).mean()), 4),
        "median_error": round(float(error.median()), 4),
    }


def error_gap_interval(
    table: pd.DataFrame, other: str, best: str, repeats: int = 500, seed: int = 0
) -> tuple[float, float]:
    """兩個模型中位數誤差的差距（other 減 best）的 95% 區間。

    同一棟的交易互相影響，所以重抽時以棟為單位，不是以筆為單位。
    """
    random = np.random.default_rng(seed)
    errors = {
        name: percentage_error(table["unit_price"], table[name]).abs().to_numpy()
        for name in (other, best)
    }
    members = list(table.groupby("building").indices.values())
    gaps = []
    for _ in range(repeats):
        picked = random.integers(0, len(members), len(members))
        rows = np.concatenate([members[number] for number in picked])
        gaps.append(np.median(errors[other][rows]) - np.median(errors[best][rows]))
    low, high = np.percentile(gaps, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)
