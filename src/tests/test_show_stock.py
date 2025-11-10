import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules import show_stock
import pandas as pd
import datetime as dt
from unittest.mock import patch
@patch("modules.show_stock.st.plotly_chart")
@patch("modules.show_stock.utils.load_plot_csv")
@patch("modules.show_stock.utils.get_current_date")
def test_plot_stock_success(mock_get_date, mock_load_csv, mock_plotly_chart):
    mock_get_date.return_value = dt.date(2025, 9, 7)

    mock_df = pd.DataFrame({
        "company.name": ["TestStock"] * 10,
        "date": pd.date_range(start="2025-08-29", periods=10),
        "price.max": [110, 111, 112, 113, 114, 115, 116, 117, 118, 119],
        "price.min": [90, 91, 92, 93, 94, 95, 96, 97, 98, 99],
        "price.close": [100, 101, 102, 103, 104, 105, 106, 107, 108, 109],
        "price.prevClose": [99, 100, 101, 102, 103, 104, 105, 106, 107, 108]
    })

    mock_load_csv.return_value = mock_df

    show_stock.plot_stock("TestStock")

    mock_plotly_chart.assert_called_once()


@patch("modules.show_stock.st.warning")
@patch("modules.show_stock.utils.load_plot_csv")
@patch("modules.show_stock.utils.get_current_date")
def test_plot_stock_no_data(mock_get_date, mock_load_csv, mock_warning):
    mock_get_date.return_value = dt.date(2025, 9, 7)

    # Return empty DataFrame
    mock_df = pd.DataFrame(columns=[
        "company.name", "date", "price.max", "price.min", "price.close", "price.prevClose"
    ])
    mock_load_csv.return_value = mock_df

    show_stock.plot_stock("NonExistentStock")

    mock_warning.assert_called_once_with("No data available for this stock")
