
from src.config import load_config, get_project_path


def test_load_config():

    config = load_config()

    assert config["project"]["name"] == "FinPulse"

    assert config["news"]["tickers"] == [
        "AAPL",
        "MSFT",
        "NVDA",
        "TSLA"
    ]

    assert config["news"]["fetch_interval_seconds"] == 900


def test_project_path():

    path = get_project_path("models/finbert")

    assert path.name == "finbert"
    assert path.is_absolute()
