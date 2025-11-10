import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.stock import Stock
from modules import utils
import pandas as pd
import datetime as dt
from unittest.mock import patch
@patch("modules.stock.utils.get_current_date", return_value=dt.date(2025, 9, 7))
@patch("modules.stock.utils.load_csv")
def test_load_current_stocks(mock_load_csv, mock_get_date):
    # Mock return values for utils.load_csv
    mock_stock_data = pd.DataFrame({
        "company.name": ["A", "B"],
        "date": ["2025-09-07", "2025-09-06"],
        "price": [100, 200]
    })
    mock_comp_info = pd.DataFrame({
        "Name": ["A", "B"],
        "Category": ["Tech", "Banking"]
    })

    # Return daily data for stock, then company info
    mock_load_csv.side_effect = [mock_stock_data, mock_comp_info]

    result = Stock.load_current_stocks()

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1
    assert result.iloc[0]["company.name"] == "A"
    assert result.iloc[0]["Category"] == "Tech"

@patch("modules.stock.Stock.load_current_stocks")
def test_get_stock_by_name_found(mock_load):
    mock_df = pd.DataFrame({
        "company.name": ["Alpha", "Beta"],
        "price.close": [100, 200]
    })
    mock_load.return_value = mock_df

    stock = Stock.get_stock_by_name("Alpha")
    assert stock["company.name"] == "Alpha"
    assert stock["price.close"] == 100

@patch("modules.stock.Stock.load_current_stocks")
def test_get_stock_by_name_not_found(mock_load):
    mock_df = pd.DataFrame({
        "company.name": ["Alpha", "Beta"]
    })
    mock_load.return_value = mock_df

    result = Stock.get_stock_by_name("Gamma")
    assert result is None

def test_filter_stocks_by_name_and_category():
    df = pd.DataFrame({
        "company.name": ["Apple", "Samsung", "BankX"],
        "Category": ["Tech", "Tech", "Finance"]
    })

    filtered = Stock.filter_stocks(df, name="apple", category="Tech")
    assert len(filtered) == 1
    assert filtered.iloc[0]["company.name"] == "Apple"

def test_filter_stocks_category_all():
    df = pd.DataFrame({
        "company.name": ["Apple", "Samsung"],
        "Category": ["Tech", "Tech"]
    })

    filtered = Stock.filter_stocks(df, category="All")
    assert len(filtered) == 2

@patch("modules.stock.utils.load_csv")
def test_get_OHLC(mock_load_csv):
    mock_df = pd.DataFrame({
        "company.name": ["TestCorp", "TestCorp", "OtherCorp"],
        "date": ["2025-09-05", "2025-09-06", "2025-09-07"],
        "price.max": [110, 115, 120],
        "price.min": [90, 95, 100],
        "price.close": [105, 110, 115],
        "price.prevClose": [100, 105, 110]
    })

    mock_load_csv.return_value = mock_df

    result = Stock.get_OHLC("TestCorp")

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 2
    assert all(col in result.columns for col in ["price.max", "price.min", "price.close", "price.prevClose"])
