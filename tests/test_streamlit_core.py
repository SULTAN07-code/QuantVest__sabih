import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from app import return_metrics, optimize_portfolio

def test_metrics_returns_expected_keys():
    stats = return_metrics(pd.Series([0.01, -0.005, 0.012, 0.003]))
    assert stats["Observations"] == 4
    assert "Maximum drawdown" in stats
    assert stats["Historical CVaR 95% (daily)"] <= stats["Historical VaR 95% (daily)"]

def test_optimizer_allocations_sum_to_one():
    prices = pd.DataFrame({
        "AAA": [100,101,102,101,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,123,124,125,126,127,128,129,130,131,132,133,134,135,136,137,138,139,140,141,142,143,144,145,146,147,148],
        "BBB": [100,99,101,102,101,103,102,104,105,104,106,107,106,108,109,108,110,111,110,112,113,112,114,115,114,116,117,116,118,119,118,120,121,120,122,123,122,124,125,124,126,127,126,128,129,128,130,131,130,132]
    })
    _, min_var, max_sharpe, _ = optimize_portfolio(prices, 0.12, 0.0, 1.0)
    assert abs(min_var["Weight"].sum() - 1) < 1e-5
    assert abs(max_sharpe["Weight"].sum() - 1) < 1e-5
