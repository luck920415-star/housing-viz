"""LightGBM 的 SHAP 拆解。

用 LightGBM 內建的 TreeSHAP（pred_contrib=True）。tests/test_model.py 用小模型窮舉驗算過。
模型預測的是 log(單價)，所以每一項取指數後是「乘上幾倍」，不能寫成加減幾萬元。
"""

import numpy as np
import pandas as pd

from pipeline.model.models import ADDITIONS, TreeModel

# 相關的特徵合併成一項。SHAP 值可以相加，合併後總和不變
GROUPS = {
    "location": ["district", "lon", "lat"],
    "mrt": ["mrt_distance"],
    "home_type": ["home_type", "has_elevator"],
    "age": ["age_years"],
    "floor": ["floor", "total_floors", "is_ground_floor"],
    "area": ["area_ping"],
    "layout": ["rooms", "living_rooms", "bathrooms"],
    "management": ["has_management"],
    "parking": ["has_parking"],
    "addition": ADDITIONS,
}
GROUP_LABELS = {
    "location": "行政區與位置",
    "mrt": "捷運距離",
    "home_type": "建物型態與電梯",
    "age": "屋齡",
    "floor": "樓層與總樓層",
    "area": "坪數",
    "layout": "格局",
    "management": "管理組織",
    "parking": "車位",
    "addition": "增建",
}


def explain(model: TreeModel, table: pd.DataFrame) -> pd.DataFrame:
    """每筆交易各項的 log 貢獻。base 是起點（模型平均加上價格水準），各欄相加等於 log(預測單價)。"""
    raw = model.booster.predict(model.features(table), pred_contrib=True)
    contribution = pd.DataFrame(raw, columns=[*model.columns, "base"], index=table.index)
    grouped = pd.DataFrame(
        {name: contribution[columns].sum(axis=1) for name, columns in GROUPS.items()}
    )
    grouped["base"] = contribution["base"] + model.hedonic.level(table["sale_quarter"])

    difference = grouped.sum(axis=1) - np.log(model.predict(table))
    if difference.abs().max() > 1e-6:
        raise ValueError("SHAP 各項相加不等於預測值")
    return grouped


def importance(contribution: pd.DataFrame) -> pd.DataFrame:
    """各項平均讓預測偏離多少，取絕對值平均後換算成百分比。"""
    size = contribution[list(GROUPS)].abs().mean().sort_values(ascending=False)
    return pd.DataFrame(
        {
            "feature": size.index,
            "label": size.index.map(GROUP_LABELS),
            "mean_change": (np.exp(size.to_numpy()) - 1).round(4),
        }
    )
