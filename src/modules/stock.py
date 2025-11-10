# src/modules/stock.py
import pandas as pd
import numpy as np
from modules import utils
import datetime as dt
from modules.algorithm.technical_indicators import sma, ema, rsi, macd, stochastic_oscillator, roc, volatility
import streamlit as st
import predict as lg

class Stock:
    def __init__(self, name, symbol=None, category=None):
        self.name = name
        self.symbol = symbol
        self.category = category
        self.quantity = 0
        
    def load_stock_data(stock_name, user_id):
        """
        Load stock data for a specific stock, filtered by current date and stock name.
        
        :param stock_name: str - The name of the stock (e.g., 'AAPL').
        :param user_id: int - The user ID to filter the data.
        :return: pd.DataFrame - The filtered stock data.
        """
        try:
            # Get the current date for the user
            current_date = utils.get_current_date(user_id)
            
            # Ensure current_date is a datetime object (if it's a datetime.date, convert to datetime64)
            if isinstance(current_date, dt.date):
                current_date = pd.to_datetime(current_date)
            
            # Load the CSV data using the existing utility function
            df = utils.load_csv("final_clean_data.csv", filter_date=False, user_id=user_id)
            print('totoal',df)
            
            # Make sure 'date' is in datetime format
            df['date'] = pd.to_datetime(df['date'])

            # Filter the DataFrame by stock name and date (before current date)
            df = df[(df['company.name'] == stock_name) & (df['date'] <= current_date)]

            # Check if there are enough rows left after filtering
            if df.shape[0] < 14:
                st.warning(f"Warning: Not enough data for {stock_name} before {current_date}.")
            
            return df
        except Exception as e:
            st.error(f"Error loading data for {stock_name}: {e}")
            return pd.DataFrame()
    
        
    @staticmethod
    def load_current_stocks(user_id=None):
        """
        Load today's stocks with category info merged from company info.
        """
        # Load daily stock data (date column required)
        df_stocks = utils.load_csv("final_clean_data.csv", filter_date=True, user_id=user_id)


        # Load company info (no date column)
        df_comp = utils.load_csv("final_comp_info.csv", filter_date=False, user_id=user_id)

        # Merge to get category
        df_merged = df_stocks.merge(
            df_comp[['Name', 'Category']],
            left_on='company.name',
            right_on='Name',
            how='left'
        )

        # Get the current simulation date for the user
        current_date = utils.get_current_date(user_id)

        # Ensure current_date is a datetime.date object
        if isinstance(current_date, dt.datetime):
            current_date = current_date.date()  # Convert to date if it's a datetime object

        # Ensure 'date' column in df_merged is a datetime.date object
        df_merged['date'] = pd.to_datetime(df_merged['date']).dt.date

        # Only keep stocks for the current date
        df_today = df_merged[df_merged['date'] == current_date]

        
        return df_today
    
    
    def display_technical_indicators(df):
        """
        Calculate and display the technical indicators for the stock data.

        :param df: pd.DataFrame - The stock data DataFrame containing columns like 'date', 'price.close', etc.
        """
        
        # Check if DataFrame is empty
        if df.empty:
            st.error("No data available for this stock.")
            return

        # Ensure 'price.close' exists in the DataFrame
        if 'price.close' not in df.columns:
            st.error("Missing 'price.close' column in the data.")
            return

        # Convert 'date' to datetime if it's not already
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        
        # Ensure 'price.close' is numeric and handle any conversion issues
        df['price.close'] = pd.to_numeric(df['price.close'], errors='coerce')

        # Drop rows with NaN values in 'price.close' or 'date' (if any)
        df = df.dropna(subset=['price.close', 'date'])

        # Sort DataFrame by date in ascending order (if it's not already sorted)
        df = df.sort_values(by='date')

        # Check if there's enough data for calculations (at least 14 data points)
        if len(df) < 14:
            st.error("Not enough data to calculate technical indicators. Please provide at least 14 data points.")
            return

        
        
        # Calculate each technical indicator
        df['SMA'] = sma(df['price.close'], period=14)
        df['EMA'] = ema(df['price.close'], period=14)
        df['RSI'] = rsi(df['price.close'], period=14)
        df['MACD'], df['Signal'], df['Hist'] = macd(df['price.close'])
        df['Stochastic Oscillator'] = stochastic_oscillator(df)
        df['ROC'] = roc(df['price.close'], period=12)
        df['VOL'] = volatility(df['price.close'], period=14)
        
        
        
        # Display the last 10 rows of calculated indicators
        st.subheader("Technical Indicators")
        st.write(df[['date', 'SMA', 'EMA', 'RSI', 'MACD', 'Signal', 'Hist', 'Stochastic Oscillator', 'ROC', 'VOL']].tail(10))

        # Display a line chart for selected indicators (SMA, EMA, etc.)
        st.subheader("Indicator Charts")
        st.line_chart(df[['SMA', 'EMA', 'RSI']])

        # Display MACD or others as needed
        st.subheader("MACD and Signal Line Chart")
        st.line_chart(df[['MACD', 'Signal']])
        xlg= lg.LogisticPredictor("logistic_model.pkl")
        df_features= df[['SMA', 'EMA', 'RSI', 'MACD', 'ROC', 'VOL']]
        df_valid = df_features.dropna()

        # Get the last valid row (as a 2D array)
        if not df_valid.empty:
            last_row = df_valid.tail(1)  # keeps DataFrame structure
            classify, prob = xlg.predict_new_data(last_row)

            st.subheader("Latest Prediction")
            st.write("Predicted Class:", classify['Prediction'].iloc[-1])
            st.write("Probability:", classify['Probability'].iloc[-1])
        else:
            st.warning("No valid technical indicator data yet to predict.")
        print(df_features)
        classify, prob = xlg.predict_new_data(df_features)


    

    @staticmethod
    def get_stock_by_name(name,user_id):
        df = Stock.load_current_stocks(user_id)
        row = df[df["company.name"] == name]
        if not row.empty:
            return row.iloc[0]
        return None

    @staticmethod
    def filter_stocks(df, name=None, category=None):
        """
        Filter DataFrame by stock name or category
        """
        filtered = df
        if name:
            filtered = filtered[filtered['company.name'].str.contains(name, case=False)]
        if category and category.lower() != "all":
            filtered = filtered[filtered['Category'].str.lower() == category.lower()]
        return filtered

    @staticmethod
    def get_OHLC(stock_name):
        """
        Return past OHLC data for a given stock.
        """
        # Load entire stock history (all dates)
        df_stocks = utils.load_csv("final_clean_data.csv", filter_date=False)

        # Filter for the stock
        df_stock = df_stocks[df_stocks['company.name'] == stock_name].copy()
        if df_stock.empty:
            return pd.DataFrame()

        # Ensure datetime
        df_stock['date'] = pd.to_datetime(df_stock['date'])

        # Select relevant OHLC columns
        df_ohlc = df_stock[['date', 'price.max', 'price.min', 'price.close', 'price.prevClose']].sort_values('date')

        return df_ohlc
