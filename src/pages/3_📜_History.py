# pages/3_📜_History.py
import streamlit as st
import pandas as pd
from modules import utils
import datetime as dt

st.set_page_config(page_title="Transaction History", page_icon="📜", layout="wide")

# Authentication check
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.error("🔒 Please login first!")
    st.info("👈 Go to Home page to login")
    if st.button("Go to Login Page"):
        st.switch_page("pages/0_🏠_Home.py")
    st.stop()

user = st.session_state.user
user_id = user.uid

st.title("📜 Transaction History")

# Reload transactions from database
user._load_transactions()

if not user.transactions:
    st.info("📭 No transactions yet. Start trading to see your history!")
else:
    # Enhanced filter options
    st.write("### 🔍 Filter Transactions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Transaction type filter with all types
        transaction_types = ["All", "buy", "sell", "dividend", "merger", "right_share", "adjustment"]
        transaction_type = st.selectbox(
            "Transaction Type",
            transaction_types,
            format_func=lambda x: x.upper() if x != "All" else x
        )
    
    with col2:
        # Get unique symbols
        symbols = list(set([t['symbol'] for t in user.transactions if t['symbol']]))
        symbols.insert(0, "All")
        selected_symbol = st.selectbox("Stock Symbol", symbols)
    
    with col3:
        # Date range filter
        date_filter = st.selectbox(
            "Date Range",
            ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom"]
        )
    
    # Custom date range if selected
    if date_filter == "Custom":
        col_a, col_b = st.columns(2)
        with col_a:
            start_date = st.date_input("Start Date", value=dt.date.today() - dt.timedelta(days=30))
        with col_b:
            end_date = st.date_input("End Date", value=dt.date.today())
    
    st.divider()
    
    # Filter transactions
    filtered_transactions = user.transactions
    
    # Apply transaction type filter
    if transaction_type != "All":
        filtered_transactions = [t for t in filtered_transactions 
                               if t['type'].lower() == transaction_type.lower()]
    
    # Apply symbol filter
    if selected_symbol != "All":
        filtered_transactions = [t for t in filtered_transactions 
                               if t['symbol'] == selected_symbol]
    
    # Apply date filter
    if date_filter != "All Time":
        today = dt.date.today()
        if date_filter == "Last 7 Days":
            cutoff_date = today - dt.timedelta(days=7)
        elif date_filter == "Last 30 Days":
            cutoff_date = today - dt.timedelta(days=30)
        elif date_filter == "Last 90 Days":
            cutoff_date = today - dt.timedelta(days=90)
        elif date_filter == "Custom":
            cutoff_date = start_date
            filtered_transactions = [t for t in filtered_transactions 
                                   if start_date <= t['date'] <= end_date]
        
        if date_filter != "Custom":
            filtered_transactions = [t for t in filtered_transactions 
                                   if t['date'] >= cutoff_date]
    
    st.write(f"**Showing {len(filtered_transactions)} transactions**")
    
    # Display transactions
    for idx, transaction in enumerate(filtered_transactions):
        t_type = transaction['type']
        symbol = transaction['symbol']
        quantity = transaction['quantity']
        price = transaction['price']
        total = transaction['total_cost']
        date = transaction['date']
        
        with st.container():
            col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 2])
            
            with col1:
                # Different icons for different transaction types
                if t_type.lower() == 'buy':
                    st.write(f"🟢 **BUY** {symbol}")
                elif t_type.lower() == 'sell':
                    st.write(f"🔴 **SELL** {symbol}")
                elif t_type.lower() == 'dividend':
                    st.write(f"💰 **DIVIDEND** {symbol}")
                elif t_type.lower() == 'merger':
                    st.write(f"🔄 **MERGER** {symbol}")
                elif t_type.lower() == 'right_share':
                    st.write(f"📋 **RIGHT SHARE** {symbol}")
                else:
                    st.write(f"📝 **{t_type.upper()}** {symbol}")
            
            with col2:
                if quantity:
                    st.write(f"**Qty:** {quantity}")
                else:
                    st.write("—")
            
            with col3:
                if price > 0:
                    st.write(f"**Price:** Rs. {price:.2f}")
                else:
                    st.write("—")
            
            with col4:
                if total > 0:
                    st.write(f"**Total:** Rs. {total:.2f}")
                else:
                    st.write("—")
            
            with col5:
                st.write(f"📅 {date}")
            
            st.divider()
    
    # Enhanced Summary statistics
    st.subheader("📊 Summary Statistics")
    
    # Calculate statistics by transaction type
    buy_transactions = [t for t in user.transactions if t['type'].lower() == 'buy']
    sell_transactions = [t for t in user.transactions if t['type'].lower() == 'sell']
    dividend_transactions = [t for t in user.transactions if t['type'].lower() == 'dividend']
    
    total_bought = sum(t['total_cost'] for t in buy_transactions)
    total_sold = sum(t['total_cost'] for t in sell_transactions)
    total_dividends = sum(t['total_cost'] for t in dividend_transactions)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("🟢 Buy Transactions", len(buy_transactions))
        st.caption(f"Total: Rs. {total_bought:,.2f}")
    
    with col2:
        st.metric("🔴 Sell Transactions", len(sell_transactions))
        st.caption(f"Total: Rs. {total_sold:,.2f}")
    
    with col3:
        st.metric("💰 Dividends Received", len(dividend_transactions))
        st.caption(f"Total: Rs. {total_dividends:,.2f}")
    
    with col4:
        net_trading = total_sold - total_bought
        st.metric("📈 Net Trading P/L", f"Rs. {net_trading:,.2f}")
        if net_trading >= 0:
            st.caption("✅ Profit")
        else:
            st.caption("📉 Loss")
    
    # Most traded stocks
    st.divider()
    st.subheader("🏆 Most Traded Stocks")
    
    # Count transactions per stock
    stock_counts = {}
    for t in user.transactions:
        if t['symbol']:
            stock_counts[t['symbol']] = stock_counts.get(t['symbol'], 0) + 1
    
    if stock_counts:
        # Sort by count
        sorted_stocks = sorted(stock_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        for i, (symbol, count) in enumerate(sorted_stocks, 1):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{i}. {symbol}**")
            with col2:
                st.write(f"{count} transactions")
    
    # Export option
    st.divider()
    st.subheader("📥 Export Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📥 Export Filtered to CSV", use_container_width=True):
            df = pd.DataFrame(filtered_transactions)
            csv = df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"transactions_{user.username}_{dt.date.today()}.csv",
                mime="text/csv",
                use_container_width=True
            )
    
    with col2:
        if st.button("📊 Export All to Excel", use_container_width=True):
            # Create Excel with multiple sheets
            df_all = pd.DataFrame(user.transactions)
            
            # Use io.BytesIO for in-memory Excel file
            import io
            output = io.BytesIO()
            
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df_all.to_excel(writer, sheet_name='All Transactions', index=False)
                
                # Separate sheets for buy and sell
                if buy_transactions:
                    pd.DataFrame(buy_transactions).to_excel(writer, sheet_name='Buy', index=False)
                if sell_transactions:
                    pd.DataFrame(sell_transactions).to_excel(writer, sheet_name='Sell', index=False)
                if dividend_transactions:
                    pd.DataFrame(dividend_transactions).to_excel(writer, sheet_name='Dividends', index=False)
            
            excel_data = output.getvalue()
            
            st.download_button(
                label="Download Excel",
                data=excel_data,
                file_name=f"transactions_{user.username}_{dt.date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

# Additional analysis section
st.divider()
st.subheader("📈 Trading Performance")

if user.transactions:
    # Calculate metrics
    buy_txns = [t for t in user.transactions if t['type'].lower() == 'buy']
    sell_txns = [t for t in user.transactions if t['type'].lower() == 'sell']
    
    if buy_txns and sell_txns:
        # Average buy/sell amounts
        avg_buy = sum(t['total_cost'] for t in buy_txns) / len(buy_txns)
        avg_sell = sum(t['total_cost'] for t in sell_txns) / len(sell_txns)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Average Buy Size", f"Rs. {avg_buy:,.2f}")
        
        with col2:
            st.metric("Average Sell Size", f"Rs. {avg_sell:,.2f}")
        
        with col3:
            # Calculate win rate (sells that made profit)
            profitable_sells = 0
            for sell_txn in sell_txns:
                # Find corresponding buys for this symbol
                symbol = sell_txn['symbol']
                symbol_buys = [t for t in buy_txns if t['symbol'] == symbol]
                if symbol_buys:
                    avg_buy_price = sum(t['price'] for t in symbol_buys) / len(symbol_buys)
                    if sell_txn['price'] > avg_buy_price:
                        profitable_sells += 1
            
            win_rate = (profitable_sells / len(sell_txns) * 100) if sell_txns else 0
            st.metric("Win Rate", f"{win_rate:.1f}%")
            st.caption(f"{profitable_sells}/{len(sell_txns)} profitable sells")