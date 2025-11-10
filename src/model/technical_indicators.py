import numpy as np

# -------------------------------
# Technical Indicators
# -------------------------------

def sma(series, period=14):
    return series.rolling(window=period, min_periods=period).mean()

def ema(series, period=14):
    return series.ewm(span=period, adjust=False).mean()

def rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(com=period-1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period-1, min_periods=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def macd(series, short=12, long=26, signal=9):
    ema_short = ema(series, short)
    ema_long = ema(series, long)
    macd_line = ema_short - ema_long
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist

def stochastic_oscillator(df, period=14):
    # Check if the dataframe has enough data points
    if len(df) < period:
        return np.nan  # Not enough data points for the calculation

    # Ensure 'price.close' column exists
    if 'price.close' not in df.columns:
        raise KeyError("'price.close' column not found in the DataFrame.")

    # Roll over the window to calculate the minimum and maximum values over the period
    low_min = df['price.close'].rolling(window=period).min()
    high_max = df['price.close'].rolling(window=period).max()

    # Avoid division by zero (if low_min == high_max)
    denominator = high_max - low_min
    denominator = denominator.replace(0, np.nan)  # Replace 0 denominator with NaN to avoid division by zero

    # Calculate the Stochastic Oscillator
    stochastic = 100 * (df['price.close'] - low_min) / denominator

    # Handle any resulting NaN values (e.g., from empty windows or division by zero)
    stochastic = stochastic.fillna(0)  # You can choose to fill NaN with 0 or any other appropriate value

    return stochastic

def roc(series, period=12):
    return (series.diff(period) / series.shift(period)) * 100

def volume_trading(series, period=14):
    return series.pct_change().rolling(window=period).std() * np.sqrt(period)
