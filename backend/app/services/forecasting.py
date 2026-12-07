from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from xgboost import XGBRegressor


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    mask = y_true != 0
    if not np.any(mask):
        return None
    return round(float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100), 2)


def run_sales_forecasting(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    horizon_days: int = 30,
    granularity: str = "daily",
) -> Dict[str, Any]:
    rev = {v: k for k, v in col_map.items() if v and k in df.columns}
    date_col = rev.get("order_date")
    sales_col = rev.get("sales")

    if not date_col or not sales_col:
        return {
            "supported": False,
            "reason": "Sales forecasting requires mapped Order Date and Sales columns.",
        }

    work = df[[date_col, sales_col]].copy()
    work[date_col] = pd.to_datetime(work[date_col], errors="coerce", format="mixed")
    work[sales_col] = pd.to_numeric(
        work[sales_col].astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False),
        errors="coerce",
    )
    work = work.dropna(subset=[date_col, sales_col])

    if work.empty:
        return {"supported": False, "reason": "No valid date/sales records found."}

    freq = "D" if granularity == "daily" else "ME"
    ts = work.set_index(date_col)[sales_col].resample(freq).sum().fillna(0.0)

    if len(ts) < 12:
        return {
            "supported": False,
            "reason": f"Insufficient time periods ({len(ts)} {granularity} points). At least 12 periods are required for chronological train/test evaluation.",
        }

    # Supported horizons based on data span
    span_days = int((ts.index.max() - ts.index.min()).days)
    supported_horizons = [h for h in (7, 30, 90, 180) if span_days >= max(14, h // 2)]
    if not supported_horizons:
        supported_horizons = [7]
    if horizon_days not in supported_horizons:
        horizon_days = supported_horizons[-1]

    steps = horizon_days if granularity == "daily" else max(1, round(horizon_days / 30))

    # Strict chronological 80/20 split (no data leakage)
    split_idx = max(8, int(len(ts) * 0.8))
    train = ts.iloc[:split_idx]
    test = ts.iloc[split_idx:]

    y_test = test.values
    n_test = len(test)

    models_results: List[Dict[str, Any]] = []
    future_predictions: Dict[str, List[float]] = {}

    # 1. Baseline Model (Moving Average of last 7 periods)
    window = min(7, len(train))
    baseline_val = float(train.iloc[-window:].mean())
    baseline_test_pred = np.full(n_test, baseline_val)
    models_results.append({
        "model": "Baseline (Moving Average)",
        "mae": round(float(mean_absolute_error(y_test, baseline_test_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_test, baseline_test_pred)), 2),
        "mape": _safe_mape(y_test, baseline_test_pred),
    })
    future_predictions["Baseline (Moving Average)"] = [round(float(ts.iloc[-window:].mean()), 2)] * steps

    # 2. Statsmodels Exponential Smoothing
    try:
        es_model = ExponentialSmoothing(train.values, trend="add", seasonal=None).fit(optimized=True)
        es_test_pred = np.maximum(0.0, es_model.forecast(n_test))
        models_results.append({
            "model": "Statsmodels (Holt Exponential Smoothing)",
            "mae": round(float(mean_absolute_error(y_test, es_test_pred)), 2),
            "rmse": round(float(root_mean_squared_error(y_test, es_test_pred)), 2),
            "mape": _safe_mape(y_test, es_test_pred),
        })
        es_full = ExponentialSmoothing(ts.values, trend="add", seasonal=None).fit(optimized=True)
        future_predictions["Statsmodels (Holt Exponential Smoothing)"] = [
            round(float(max(0.0, v)), 2) for v in es_full.forecast(steps)
        ]
    except Exception:
        pass

    # 3. XGBoost Time-Series Regressor (lag features, chronological only)
    try:
        def _make_features(series: pd.Series) -> tuple[np.ndarray, np.ndarray]:
            vals = series.values
            idx = series.index
            X, y = [], []
            lags = min(4, len(vals) // 3)
            for i in range(lags, len(vals)):
                feats = [vals[i - j] for j in range(1, lags + 1)]
                feats.extend([idx[i].dayofweek, idx[i].month, idx[i].day])
                X.append(feats)
                y.append(vals[i])
            return np.array(X), np.array(y)

        X_all, y_all = _make_features(ts)
        if len(X_all) >= 10:
            xgb_split = max(6, int(len(X_all) * 0.8))
            X_tr, y_tr = X_all[:xgb_split], y_all[:xgb_split]
            X_te, y_te = X_all[xgb_split:], y_all[xgb_split:]
            xgb = XGBRegressor(n_estimators=80, max_depth=3, learning_rate=0.08, random_state=42)
            xgb.fit(X_tr, y_tr)
            xgb_pred = np.maximum(0.0, xgb.predict(X_te))
            models_results.append({
                "model": "XGBoost Regressor",
                "mae": round(float(mean_absolute_error(y_te, xgb_pred)), 2),
                "rmse": round(float(root_mean_squared_error(y_te, xgb_pred)), 2),
                "mape": _safe_mape(y_te, xgb_pred),
            })

            # Refit on full series for recursive future steps
            xgb_full = XGBRegressor(n_estimators=80, max_depth=3, learning_rate=0.08, random_state=42)
            xgb_full.fit(X_all, y_all)
            lags = min(4, len(ts) // 3)
            history = list(ts.values[-lags:])
            last_dt = ts.index[-1]
            xgb_future = []
            for s in range(1, steps + 1):
                next_dt = last_dt + (pd.Timedelta(days=s) if granularity == "daily" else pd.DateOffset(months=s))
                feats = [history[-j] for j in range(1, lags + 1)] + [next_dt.dayofweek, next_dt.month, next_dt.day]
                pred_val = float(max(0.0, xgb_full.predict(np.array([feats]))[0]))
                xgb_future.append(round(pred_val, 2))
                history.append(pred_val)
            future_predictions["XGBoost Regressor"] = xgb_future
    except Exception:
        pass

    # Select best model by lowest RMSE
    best_model = min(models_results, key=lambda m: m["rmse"])["model"]

    # Build combined historical + forecast series
    fmt = "%Y-%m-%d" if granularity == "daily" else "%Y-%m"
    historical_series = [
        {"date": dt.strftime(fmt), "actual": round(float(val), 2), "forecast": None, "type": "historical"}
        for dt, val in ts.tail(90).items()
    ]

    last_date = ts.index[-1]
    best_future = future_predictions[best_model]
    forecast_series = []
    for i, val in enumerate(best_future, start=1):
        dt = last_date + (pd.Timedelta(days=i) if granularity == "daily" else pd.DateOffset(months=i))
        forecast_series.append({
            "date": dt.strftime(fmt),
            "actual": None,
            "forecast": val,
            "type": "forecast",
        })

    return {
        "supported": True,
        "granularity": granularity,
        "horizon_days": horizon_days,
        "supported_horizons": supported_horizons,
        "best_model": best_model,
        "models_comparison": models_results,
        "series": historical_series + forecast_series,
        "evaluation_note": "Evaluated using strict chronological 80/20 train/test split without random shuffling.",
    }
