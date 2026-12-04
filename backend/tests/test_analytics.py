import math
import pandas as pd
import pytest

from app.api.routes.core import metrics


def test_metrics_are_finite_for_positive_price_series():
    returns = pd.Series([0.01, -0.005, 0.012, 0.004, -0.002, 0.008])
    result = metrics(returns)
    assert result["observations"] == 6
    assert math.isfinite(result["annualized_return"])
    assert result["annualized_volatility"] > 0
    assert result["historical_cvar_95"] <= result["historical_var_95"]
    assert result["max_drawdown"] <= 0


def test_metrics_reject_single_observation():
    with pytest.raises(ValueError):
        metrics(pd.Series([0.01]))


def test_metrics_reject_empty_series():
    with pytest.raises(ValueError):
        metrics(pd.Series([], dtype=float))
