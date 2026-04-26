import pandas as pd

from app.services import quant_service as quant_module


def test_quant_service_normalizes_volume_boll_kdj_macd_params():
    service = quant_module.QuantService()

    params = service._normalize_params(
        "volume_boll_kdj_macd",
        {
            "boll_window": 24,
            "boll_std": 2,
            "kdj_n": 9,
            "kdj_m1": 3,
            "kdj_m2": 3,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "volume_window": 15,
            "volume_multiplier": 1.5,
        },
    )

    assert params["boll_window"] == 24
    assert params["boll_std"] == 2.0
    assert params["volume_window"] == 15
    assert params["volume_multiplier"] == 1.5


def test_prepare_price_frame_keeps_volume_column():
    service = quant_module.QuantService()
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=3),
            "open": [10, 11, 12],
            "high": [10.5, 11.5, 12.5],
            "low": [9.5, 10.5, 11.5],
            "close": [10, 11, 12],
            "vol": [1000, 1500, 2000],
        }
    )

    prepared = service._prepare_price_frame(df)

    assert list(prepared.columns) == ["date", "open", "high", "low", "close", "vol"]
    assert prepared["vol"].tolist() == [1000, 1500, 2000]


def test_volume_boll_kdj_macd_strategy_enters_and_exits(monkeypatch):
    service = quant_module.QuantService()
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=5),
            "open": [10, 11, 12, 11, 10],
            "high": [10.2, 11.2, 12.2, 11.2, 10.2],
            "low": [9.8, 10.8, 11.8, 10.8, 9.8],
            "close": [10, 11, 12, 11, 10],
            "vol": [100, 200, 160, 120, 90],
        }
    )

    monkeypatch.setattr(
        quant_module,
        "boll",
        lambda close, n=20, k=2.0: pd.DataFrame(
            {
                "boll_mid": [9.0, 9.5, 10.5, 11.2, 10.8],
                "boll_upper": [11.0, 10.5, 11.5, 11.5, 11.0],
                "boll_lower": [7.0, 8.5, 9.5, 10.9, 10.6],
            }
        ),
    )
    monkeypatch.setattr(
        quant_module,
        "kdj",
        lambda high, low, close, n=9, m1=3, m2=3: pd.DataFrame(
            {
                "kdj_k": [10.0, 60.0, 70.0, 40.0, 35.0],
                "kdj_d": [20.0, 50.0, 60.0, 45.0, 40.0],
                "kdj_j": [-10.0, 80.0, 90.0, 30.0, 25.0],
            }
        ),
    )
    monkeypatch.setattr(
        quant_module,
        "macd",
        lambda close, fast=12, slow=26, signal=9: pd.DataFrame(
            {
                "dif": [0.0, 1.0, 1.1, 0.0, -0.2],
                "dea": [0.5, 0.5, 0.8, 0.2, 0.0],
                "macd_hist": [-0.5, 0.5, 0.3, -0.2, -0.2],
            }
        ),
    )

    result = service._build_volume_boll_kdj_macd_signals(
        df,
        {
            "boll_window": 20,
            "boll_std": 2.0,
            "kdj_n": 9,
            "kdj_m1": 3,
            "kdj_m2": 3,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "volume_window": 2,
            "volume_multiplier": 1.1,
        },
        {"max_position": 1.0},
    )

    assert result["target_position"].tolist() == [1.0, 1.0, 0.0, 0.0]
    assert result["entry_signal"].tolist() == [True, False, False, False]
    assert result["exit_signal"].tolist() == [False, False, True, True]
