import datetime as dt
import pytest
import pandas as pd
from unittest.mock import patch, mock_open, MagicMock
import sys,os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules import utils

# --- convertToDate and convertToString ---


def test_convert_to_date_valid():
    date_str = "2025-09-07"
    expected = dt.date(2025, 9, 7)
    assert utils.convertToDate(date_str) == expected



def test_convert_to_date_invalid():
    with pytest.raises(ValueError):
        utils.convertToDate("07/09/2025")

def test_convert_to_string():
    date = dt.date(2025, 9, 7)
    assert utils.convertToString(date) == "2025-09-07"
    
    assert utils.convertToString("2020-01-01") == dt.date(2020,1,1) 

# --- difference_of_dates ---

def test_difference_of_dates():
    d1 = dt.date(2025, 9, 1)
    d2 = dt.date(2025, 9, 7)
    assert utils.difference_of_dates(d1, d2) == 6

# --- get_current_date and add_days ---

@patch("builtins.open", new_callable=mock_open, read_data="2025-09-01")
@patch("os.path.exists", return_value=True)
def test_get_current_date(_, mock_file):
    assert utils.get_current_date() == dt.date(2025, 9, 1)

@patch("builtins.open", new_callable=mock_open, read_data="2025-09-01")
@patch("os.path.exists", return_value=True)
def test_add_days(mock_exists, mock_file):
    new_date = utils.add_days(2)
    assert new_date == dt.date(2025, 9, 3)
    # You can assert the written data as well
    mock_file().write.assert_called_with("2025-09-03")

# --- load_csv ---

@patch("modules.utils.pd.read_csv")
@patch("modules.utils.os.path.exists", return_value=True)
@patch("modules.utils.get_current_date", return_value=dt.date(2025, 9, 7))
def test_load_csv_filters_date(mock_date, mock_exists, mock_read_csv):
    df = pd.DataFrame({
        "date": ["2025-09-07", "2025-09-06"],
        "value": [100, 200]
    })
    mock_read_csv.return_value = df

    filtered_df = utils.load_csv("dummy.csv")

    assert isinstance(filtered_df, pd.DataFrame)
    assert len(filtered_df) == 1
    assert filtered_df.iloc[0]["value"] == 100

@patch("modules.utils.os.path.exists", return_value=False)
@patch("modules.utils.st.warning")
def test_load_csv_file_not_found(mock_warning, _):
    df = utils.load_csv("missing.csv")
    assert df.empty
    mock_warning.assert_called_once()

# --- load_plot_csv ---

@patch("modules.utils.pd.read_csv")
@patch("modules.utils.os.path.exists", return_value=True)
def test_load_plot_csv_filters_up_to_date(mock_exists, mock_read_csv):
    df = pd.DataFrame({
        "date": ["2025-09-05", "2025-09-07", "2025-09-08"],
        "value": [10, 20, 30]
    })
    mock_read_csv.return_value = df

    filtered = utils.load_plot_csv("plot.csv", filter_date=dt.date(2025, 9, 7))
    assert len(filtered) == 2
    assert filtered.iloc[-1]["value"] == 20

