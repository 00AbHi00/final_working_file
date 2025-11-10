# pages/2_💼_Portfolio.py
import streamlit as st
from modules.stock import Stock
from decimal import Decimal
from modules import utils

st.set_page_config(page_title="My Portfolio", page_icon="💼", layout="wide")

# Authentication check
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.error("🔒 Please login first!")
    st.info("👈 Go to Home page to login")
    if st.button("Go to Login Page"):
        st.switch_page("pages/0_🏠_Home.py")
    st.stop()

user = st.session_state.user
user_id = user.uid
current_date = utils.get_current_date(user_id)

st.title("💼 My Portfolio")

# Display balance
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("💰 Available Balance", f"Rs. {user.money:,.2f}")
with col2:
    portfolio_count = len(user.portfolio)
    st.metric("📊 Total Stocks", portfolio_count)
with col3:
    # Calculate total portfolio value using last traded price
    total_value = 0
    for symbol, info in user.portfolio.items():
        price_info = utils.get_last_traded_price(symbol, user_id, current_date)
        if price_info is not None:
            current_price = price_info['price']
            total_value += current_price * info['quantity']
    st.metric("📈 Portfolio Value", f"Rs. {total_value:,.2f}")

st.divider()

if not user.portfolio:
    st.info("📭 Your portfolio is empty. Start buying stocks!")
else:
    st.subheader("📊 Your Holdings")
    
    for symbol, info in user.portfolio.items():
        # Get last traded price info
        price_info = utils.get_last_traded_price(symbol, user_id, current_date)
        
        if price_info is not None:
            current_price = price_info['price']
            traded_today = price_info['traded_today']
            last_traded_date = price_info['last_traded_date']
            
            avg_price = info['avg_price']
            quantity = info['quantity']
            
            # Calculate profit/loss
            current_value = current_price * quantity
            invested_value = avg_price * quantity
            pnl = current_value - invested_value
            pnl_percent = (pnl / invested_value) * 100 if invested_value > 0 else 0
            
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1])
                
                with col1:
                    st.write(f"### 📈 {symbol}")
                    st.caption(f"Quantity: {quantity}")
                    if not traded_today:
                        st.warning(f"⚠️ Not traded today (Last: {last_traded_date})")
                
                with col2:
                    st.metric("💰 Avg Price", f"Rs. {avg_price:.2f}")
                
                with col3:
                    label = "📊 Current Price" if traded_today else "📊 Last Price"
                    st.metric(label, f"Rs. {current_price:.2f}")
                
                with col4:
                    if pnl >= 0:
                        st.metric("💹 P/L", f"Rs. {pnl:.2f}", f"+{pnl_percent:.2f}%")
                    else:
                        st.metric("📉 P/L", f"Rs. {pnl:.2f}", f"{pnl_percent:.2f}%")
                
                with col5:
                    if traded_today:
                        with st.expander("🔽 Sell"):
                            sell_qty = st.number_input(
                                f"Quantity",
                                min_value=10,
                                max_value=quantity,
                                value=min(10, quantity),
                                step=10,
                                key=f"sell_qty_{symbol}"
                            )
                            
                            sell_proceeds = user.total_sell_proceeds(avg_price, current_price, sell_qty)
                            sell_pnl = (current_price - avg_price) * sell_qty
                            
                            st.write(f"**💵 Proceeds:** Rs. {sell_proceeds:,.2f}")
                            
                            if sell_pnl >= 0:
                                st.success(f"**Profit:** Rs. {sell_pnl:.2f}")
                            else:
                                st.error(f"**Loss:** Rs. {abs(sell_pnl):.2f}")
                            
                            if st.button(f"✅ Confirm Sell", key=f"confirm_sell_{symbol}", use_container_width=True):
                                # Create stock object for selling
                                stock_obj = type('StockObj', (), {})()
                                stock_obj.symbol = symbol
                                stock_obj.getPrice = lambda: current_price
                                
                                success = user.sell(stock_obj, sell_qty)
                                if success:
                                    st.success(f"✅ Sold {sell_qty} shares of {symbol}!")
                                    st.session_state.user = user
                                    st.rerun()
                    else:
                        st.info("🚫 Cannot sell\n(Not been traded today)")
                
                st.divider()
        else:
            # Stock data not found at all
            with st.container():
                st.error(f"❌ {symbol} - No price data available")
                st.divider()

st.divider()

# Portfolio Summary
if user.portfolio:
    st.subheader("📊 Portfolio Summary")
    
    total_invested = sum(info['avg_price'] * info['quantity'] for info in user.portfolio.values())
    total_current = 0
    
    # Calculate current value using last traded price
    for symbol, info in user.portfolio.items():
        price_info = utils.get_last_traded_price(symbol, user_id, current_date)
        if price_info is not None:
            total_current += price_info['price'] * info['quantity']
    
    total_pnl = total_current - total_invested
    total_pnl_percent = (total_pnl / total_invested) * 100 if total_invested > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("💼 Total Invested", f"Rs. {total_invested:,.2f}")
    with col2:
        st.metric("📈 Current Value", f"Rs. {total_current:,.2f}")
    with col3:
        if total_pnl >= 0:
            st.metric("💹 Total P/L", f"Rs. {total_pnl:.2f}", f"+{total_pnl_percent:.2f}%")
        else:
            st.metric("📉 Total P/L", f"Rs. {total_pnl:.2f}", f"{total_pnl_percent:.2f}%")
    with col4:
        net_worth = user.money + total_current
        st.metric("💎 Net Worth", f"Rs. {net_worth:,.2f}")