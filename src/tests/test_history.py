import os
import json
import sys
import pytest
from unittest.mock import patch
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules import history

# Override HISTORY_DIR for testing
@pytest.fixture(autouse=True)
def patch_history_dir(tmp_path):
    test_dir = tmp_path / "userfiles"
    with patch.object(history, 'HISTORY_DIR', str(test_dir)):
        yield

def test_ensure_history_dir_creates_directory(tmp_path):
    test_dir = tmp_path / "userfiles"

    with patch.object(history, 'HISTORY_DIR', str(test_dir)):
        assert not test_dir.exists()
        history.ensure_history_dir()
        assert test_dir.exists()
        assert test_dir.is_dir()

def test_log_action_creates_file_and_logs_data(tmp_path):
    test_dir = tmp_path / "userfiles"
    with patch.object(history, 'HISTORY_DIR', str(test_dir)):
        username = "testuser"
        action_type = "merger"
        company = "ABC Corp"
        details = {
            "qty": 100,
            "cash": 5000,
            "swap_ratio": "1:2",
            "date": "2025-09-07"
        }

        history.log_action(username, action_type, company, details)

        file_path = os.path.join(test_dir, f"{username}_history.json")
        assert os.path.exists(file_path)

        with open(file_path, "r") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 1
        record = data[0]

        assert record["action_type"] == action_type
        assert record["company"] == company
        assert record["details"] == details
        assert record["date"] == "2025-09-07"
        assert "logged_at" in record

def test_log_action_appends_data(tmp_path):
    test_dir = tmp_path / "userfiles"
    with patch.object(history, 'HISTORY_DIR', str(test_dir)):
        username = "testuser"
        action1 = {
            "qty": 100, "cash": 5000, "swap_ratio": "1:2", "date": "2025-09-07"
        }
        action2 = {
            "qty": 200, "cash": 7000, "swap_ratio": "1:3", "date": "2025-09-08"
        }

        history.log_action(username, "merger", "ABC Corp", action1)
        history.log_action(username, "dividend", "XYZ Ltd", action2)

        file_path = os.path.join(test_dir, f"{username}_history.json")
        with open(file_path, "r") as f:
            data = json.load(f)

        assert len(data) == 2
        assert data[0]["details"] == action1
        assert data[1]["details"] == action2
