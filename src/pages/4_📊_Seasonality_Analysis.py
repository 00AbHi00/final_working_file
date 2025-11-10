import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import f_oneway
from statsmodels.tsa.seasonal import STL
import numpy as np
import os

st.set_page_config(page_title="Seasonality Analysis", page_icon="📊", layout="wide")

# Authentication check
# if 'authenticated' not in st.session_state or not st.session_state.authenticated:
#     st.error("🔒 Please login first!")
#     st.info("👈 Go to Home page to login")
#     st.stop()

st.title("📊 Market Seasonality Analysis")
st.write("Analyze seasonal patterns and trends in different market sectors")

# --- Load Data ---
@st.cache_data
def load_data():
    try:
        df = pd.read_csv('data/seasonality/nepse_index_history_all_sector.csv')
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

        # Clean numeric columns
        numeric_cols = ['Open', 'High', 'Low', 'Close', 'Change', 'Percentage change', 'Turnover']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(',', '').astype(float)
        
        df = df.dropna(subset=['Date', 'Close', 'Category'])
        return df
    except FileNotFoundError:
        st.error("❌ Data file not found. Please ensure 'nepse_index_history_all_sector.csv' is in the 'data/seasonality/' folder.")
        return None

df = load_data()

if df is None:
    st.stop()

# --- Preprocess ---
df['Month'] = df['Date'].dt.month
df['MonthName'] = df['Date'].dt.strftime('%b')
df['YearMonth'] = df['Date'].dt.to_period('M').dt.to_timestamp()

st.divider()

# --- Select category ---
col1, col2 = st.columns([2, 1])
with col1:
    categories = sorted(df['Category'].unique())
    selected_cat = st.selectbox("📂 Select Sector/Category", categories)

# with col2:
#     st.metric("📅 Date Range", f"{df['Date'].min().date()} to {df['Date'].max().date()}")

cat_data = df[df['Category'] == selected_cat]

st.subheader(f"Analysis for: {selected_cat}")
st.write(f"Total data points: {len(cat_data)}")

st.divider()

# --- Tabs for different analyses ---
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend Analysis", "🔄 STL Decomposition", "📊 Monthly Patterns", "🔮 Forecast"])

with tab1:
    st.subheader("📈 Historical Trend")
    
    # Monthly averages
    monthly_avg = cat_data.groupby('YearMonth')['Close'].mean().reset_index()
    monthly_avg = monthly_avg.set_index('YearMonth').asfreq('MS')
    monthly_avg['Close'] = monthly_avg['Close'].interpolate()
    
    st.line_chart(monthly_avg['Close'])
    
    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📊 Average Close", f"{cat_data['Close'].mean():.2f}")
    with col2:
        st.metric("📈 Max Close", f"{cat_data['Close'].max():.2f}")
    with col3:
        st.metric("📉 Min Close", f"{cat_data['Close'].min():.2f}")
    with col4:
        volatility = cat_data['Close'].std()
        st.metric("📊 Std Dev", f"{volatility:.2f}")

with tab2:
    st.subheader("🔄 STL Decomposition (Seasonal-Trend-Loess)")
    st.write("This decomposes the time series into trend, seasonal, and residual components")
    
    if len(monthly_avg) < 24:
        st.warning("⚠️ Not enough data for STL decomposition (need at least 24 months)")
    else:
        try:
            # STL decomposition
            stl = STL(monthly_avg['Close'], seasonal=13)
            res = stl.fit()
            
            fig, axs = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
            
            axs[0].plot(res.observed, color='blue')
            axs[0].set_title('Observed', fontsize=12, fontweight='bold')
            axs[0].grid(True, alpha=0.3)
            
            axs[1].plot(res.trend, color='green')
            axs[1].set_title('Trend', fontsize=12, fontweight='bold')
            axs[1].grid(True, alpha=0.3)
            
            axs[2].plot(res.seasonal, color='orange')
            axs[2].set_title('Seasonal', fontsize=12, fontweight='bold')
            axs[2].grid(True, alpha=0.3)
            
            axs[3].plot(res.resid, color='red')
            axs[3].set_title('Residual', fontsize=12, fontweight='bold')
            axs[3].grid(True, alpha=0.3)
            
            plt.tight_layout()
            st.pyplot(fig)
            
            # Store results for forecast tab
            if 'stl_res' not in st.session_state:
                st.session_state.stl_res = {}
            st.session_state.stl_res[selected_cat] = res
            
        except Exception as e:
            st.error(f"❌ Error in STL decomposition: {str(e)}")

with tab3:
    st.subheader("📊 Monthly Patterns")
    
    # Average Close by Month
    monthly_by_month = cat_data.groupby('Month')['Close'].mean().reset_index()
    monthly_by_month['MonthName'] = monthly_by_month['Month'].apply(
        lambda x: pd.Timestamp(month=x, day=1, year=2020).strftime('%b')
    )
    monthly_by_month = monthly_by_month.sort_values('Month')
    
    fig2, ax2 = plt.subplots(figsize=(12, 6))
    sns.barplot(x='MonthName', y='Close', data=monthly_by_month, ax=ax2, palette='viridis')
    ax2.set_title(f'Average Close Price by Month - {selected_cat}', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Month', fontsize=12)
    ax2.set_ylabel('Average Close Price', fontsize=12)
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, v in enumerate(monthly_by_month['Close']):
        ax2.text(i, v, f'{v:.1f}', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    st.pyplot(fig2)
    
    st.divider()
    
    # ANOVA Test
    st.write("#### 📊 Statistical Test (ANOVA)")
    st.write("Testing if there are significant differences between months")
    
    groups = [group['Close'].values for _, group in cat_data.groupby('Month')]
    f_stat, p_val = f_oneway(*groups)
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("F-statistic", f"{f_stat:.3f}")
    with col2:
        st.metric("p-value", f"{p_val:.5f}")
    
    if p_val < 0.05:
        st.success("✅ Significant differences exist between months (p < 0.05)")
        st.write("This suggests that certain months have statistically different average prices")
    else:
        st.info("ℹ️ No significant differences between months detected (p >= 0.05)")
        st.write("Monthly variations may be due to random fluctuations")
    
    # Show best and worst months
    st.divider()
    col1, col2 = st.columns(2)
    
    best_month = monthly_by_month.loc[monthly_by_month['Close'].idxmax()]
    worst_month = monthly_by_month.loc[monthly_by_month['Close'].idxmin()]
    
    with col1:
        st.success(f"📈 **Best Month:** {best_month['MonthName']} (Avg: {best_month['Close']:.2f})")
    with col2:
        st.error(f"📉 **Worst Month:** {worst_month['MonthName']} (Avg: {worst_month['Close']:.2f})")

with tab4:
    st.subheader("🔮 Simple Trend Forecast")
    st.write("6-month forecast based on trend extrapolation")
    
    # Check if STL was computed
    if 'stl_res' in st.session_state and selected_cat in st.session_state.stl_res:
        res = st.session_state.stl_res[selected_cat]
    else:
        # Compute STL for forecast
        if len(monthly_avg) >= 24:
            stl = STL(monthly_avg['Close'], seasonal=13)
            res = stl.fit()
        else:
            st.warning("⚠️ Not enough data for forecasting (need at least 24 months)")
            st.stop()
    
    forecast_horizon = st.slider("Forecast Horizon (months)", 3, 12, 6)
    
    trend = res.trend.dropna()
    
    if len(trend) < 3:
        st.warning("⚠️ Not enough valid trend data for forecasting")
    else:
        # Calculate simple linear trend
        last_value = trend.iloc[-1]
        prev_value = trend.iloc[-2]
        step = last_value - prev_value
        
        # Create forecast
        future_trend = [last_value + step * (i + 1) for i in range(forecast_horizon)]
        
        forecast_dates = pd.date_range(
            start=monthly_avg.index[-1] + pd.DateOffset(months=1),
            periods=forecast_horizon,
            freq='MS'
        )
        
        forecast_df = pd.DataFrame({
            'Date': forecast_dates,
            'Close': future_trend,
            'Type': 'Forecast'
        })
        
        # Cap downside movement to max 10% below current Close
        last_real_close = monthly_avg['Close'].iloc[-1]
        min_allowed = last_real_close * 0.90
        forecast_df['Close'] = forecast_df['Close'].apply(lambda x: max(x, min_allowed))
        
        hist_df = monthly_avg.reset_index().rename(columns={'YearMonth': 'Date'})
        hist_df['Type'] = 'Historical'
        
        # Create continuous forecast line
        forecast_df_cont = pd.concat([
            pd.DataFrame({'Date': [hist_df.iloc[-1]['Date']], 
                         'Close': [hist_df.iloc[-1]['Close']], 
                         'Type': ['Forecast']}),
            forecast_df
        ])
        
        # Plot forecast
        fig3, ax3 = plt.subplots(figsize=(14, 6))
        
        # Plot historical data
        ax3.plot(hist_df['Date'], hist_df['Close'], 
                color='blue', linewidth=2, label='Historical', marker='o', markersize=3)
        
        # Plot forecast
        ax3.plot(forecast_df_cont['Date'], forecast_df_cont['Close'], 
                color='orange', linewidth=2, linestyle='--', label='Forecast', marker='s', markersize=4)
        
        ax3.set_title(f"📈 Market Trend Forecast for {selected_cat}", fontsize=14, fontweight='bold')
        ax3.set_xlabel("Date", fontsize=12)
        ax3.set_ylabel("Average Close Price", fontsize=12)
        ax3.legend(fontsize=11)
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        st.pyplot(fig3)
        
        st.write("#### 📋 Forecast Values")
        forecast_display = forecast_df.copy()
        forecast_display['Date'] = forecast_display['Date'].dt.strftime('%Y-%m')
        st.dataframe(
            forecast_display.style.format({'Close': '{:.2f}'}).background_gradient(subset=['Close'], cmap='RdYlGn'),
            use_container_width=True
        )
        
        # Trend interpretation
        st.divider()
        col1, col2, col3 = st.columns(3)
        
        current_price = last_real_close
        forecast_end_price = forecast_df['Close'].iloc[-1]
        price_change = forecast_end_price - current_price
        price_change_pct = (price_change / current_price) * 100
        
        with col1:
            st.metric("📊 Current Price", f"{current_price:.2f}")
        with col2:
            st.metric("🔮 Forecast End Price", f"{forecast_end_price:.2f}", 
                     f"{price_change_pct:+.2f}%")
        with col3:
            if price_change > 0:
                st.success(f"📈 Upward Trend\n+{price_change:.2f}")
            elif price_change < 0:
                st.error(f"📉 Downward Trend\n{price_change:.2f}")
            else:
                st.info("➡️ Stable Trend")

st.divider()
st.caption("⚠️ Disclaimer: This analysis is for educational purposes only. Past performance does not guarantee future results.")