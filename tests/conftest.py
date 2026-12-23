import pytest
import src.monitoring.monitor as monitor
from src.orchestration.retry_queue import initialize_retry_table
from src.orchestration.run_tracker import initialize_run_tables


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    test_database = tmp_path / "test_finpulse.db"
    monkeypatch.setattr(monitor, "DB_PATH", test_database)
    initialize_run_tables()
    initialize_retry_table()
    return test_database