"""Seasonal & Rolling Baseline Model (FR-02) in an import-safe module for joblib serialization."""

from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd


class SeasonalRollingBaseline:
    """
    FR-02: Interpretable seasonal & rolling baseline model.
    Uses item-slot rolling_7_mean_demand scaled by empirical day_type & event multipliers
    estimated strictly from the training partition (zero leakage).
    """

    def __init__(self) -> None:
        self.day_type_mult: Dict[str, float] = {}
        self.event_mult: float = 1.0
        self.global_mean: float = 50.0

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "SeasonalRollingBaseline":
        train_df = X.copy()
        train_df["y"] = y.values
        self.global_mean = float(train_df["y"].mean())

        base_ref = train_df["rolling_7_mean_demand"].replace(0, np.nan).fillna(self.global_mean)
        ratio = train_df["y"] / base_ref

        for dt, grp in train_df.groupby("day_type"):
            self.day_type_mult[str(dt)] = float(np.clip(ratio.loc[grp.index].median(), 0.4, 1.8))

        ev_rows = train_df[train_df["event_flag"] == 1]
        no_ev_rows = train_df[train_df["event_flag"] == 0]
        if not ev_rows.empty and not no_ev_rows.empty:
            self.event_mult = float(
                np.clip(
                    ratio.loc[ev_rows.index].mean() / max(0.1, ratio.loc[no_ev_rows.index].mean()),
                    0.8,
                    1.8,
                )
            )
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = []
        for row in X.itertuples(index=False):
            base = float(getattr(row, "rolling_7_mean_demand", self.global_mean))
            if base <= 0:
                base = self.global_mean
            dt_m = self.day_type_mult.get(str(row.day_type), 1.0)
            ev_m = self.event_mult if int(row.event_flag) == 1 else 1.0
            preds.append(max(1.0, base * dt_m * ev_m))
        return np.asarray(preds, dtype=float)
