# pages/1_📊_Browse_Stocks.py
import streamlit as st
from modules.stock import Stock
from modules.show_stock import plot_stock
from modules import utils
from decimal import Decimal
import time

st.set_page_config(page_title="Browse Stocks", page_icon="📊", layout="wide")

# Authentication check
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.error("🔒 Please login first!")
    st.info("👈 Go to Home page to login")
    if st.button("Go to Login Page"):
        st.switch_page("pages/0_🏠_Home.py")
    st.stop()

user = st.session_state.user
user_id = user.uid

# Get current date
current_date = utils.get_current_date(user_id)

st.title("📊 Browse Stocks")
st.subheader(f"📅 Current Date: {current_date}")

# Time Control Section
st.write("### ⏰ Time Controls")
col1, col2 = st.columns([4, 4])

with col1:
    if st.button("⏭️ Next Day", use_container_width=True):
        utils.add_days(1, user_id)
        try:
            utils.process_corporate_actions(user, current_date)
        except Exception as e:
            st.warning(f"⚠️ Corporate action processing: {str(e)}")
        st.session_state.user._load_portfolio()
        st.rerun()

with col2:
    if st.button("📅 Custom Skip", use_container_width=True):
        st.session_state.show_custom_skip = True

# Initialize custom skip state
if 'show_custom_skip' not in st.session_state:
    st.session_state.show_custom_skip = False

# Custom Skip Modal
if st.session_state.show_custom_skip:
    with st.expander("📅 Skip Multiple Days", expanded=True):
        days_to_skip = st.slider(
            "Select number of days to skip",
            min_value=1,
            max_value=100,
            value=7,
            help="Skip up to 100 days"
        )
        
        col_a, col_b = st.columns([1, 1])
        
        with col_a:
            if st.button("✅ Confirm Skip", use_container_width=True, type="primary"):
                start_date = current_date
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                corporate_actions_applied = 0
                errors = []
                
                for i in range(days_to_skip):
                    progress = (i + 1) / days_to_skip
                    progress_bar.progress(progress)
                    status_text.text(f"Processing day {i + 1}/{days_to_skip}...")
                    
                    utils.add_days(1, user_id)
                    try:
                        current = utils.get_current_date(user_id)
                        utils.process_corporate_actions(user, current)
                        corporate_actions_applied += 1
                    except Exception as e:
                        errors.append(f"Day {i+1}: {str(e)}")
                
                st.session_state.user._load_portfolio()
                
                progress_bar.empty()
                status_text.empty()
                
                end_date = utils.get_current_date(user_id)
                
                st.success(f"✅ Successfully advanced {days_to_skip} days!")
                st.info(f"📅 From {start_date} to {end_date}")
                
                if errors:
                    with st.expander("⚠️ View Errors"):
                        for error in errors:
                            st.warning(error)
                
                st.session_state.show_custom_skip = False
                time.sleep(2)
                st.rerun()
        
        with col_b:
            if st.button("❌ Cancel", use_container_width=True):
                st.session_state.show_custom_skip = False
                st.rerun()

st.divider()

# Display user balance
st.info(f"💰 Available Balance: **Rs. {user.money:,.2f}**")

# Initialize session state for stock selection
if 'selected_stock' not in st.session_state:
    st.session_state.selected_stock = None

# --- Stock List View ---
if st.session_state.selected_stock is None:
    df_stocks = Stock.load_current_stocks(user_id)

    if df_stocks.empty:
        st.warning("⚠️ No stock data available for today.")
        st.info("💡 Try advancing to the next day using the time controls above.")
        st.stop()

    # Calculate global min and max prices once
    global_min_price = float(df_stocks['Average Price'].min())
    global_max_price = float(df_stocks['Average Price'].max())
    if global_min_price == global_max_price:
        global_min_price -= 1
        global_max_price += 1

    # --- Filters ---
    st.write("### 🔍 Search & Filter")
    col1, col2 = st.columns(2)

    with col1:
        search_name = st.text_input("🔎 Search by Name", placeholder="Enter stock name...")

    with col2:
        categories = ["All"] + sorted(df_stocks['Category'].dropna().unique())
        selected_category = st.selectbox("📂 Filter by Category", categories)

    # --- Global Price Range Slider ---
    min_price, max_price = st.slider(
        "💵 Price Range",
        global_min_price,
        global_max_price,
        (global_min_price, global_max_price),
        format="Rs. %.2f"
    )

    # --- Apply filters AFTER setting slider ---
    filtered_stocks = df_stocks.copy()

    if search_name.strip():
        filtered_stocks = filtered_stocks[
            filtered_stocks['company.name'].str.contains(search_name, case=False)
        ]

    if selected_category.lower() != "all":
        filtered_stocks = filtered_stocks[
            filtered_stocks['Category'].str.lower() == selected_category.lower()
        ]

    # Apply the slider range to the filtered list
    filtered_stocks = filtered_stocks[
        (filtered_stocks['Average Price'] >= min_price) &
        (filtered_stocks['Average Price'] <= max_price)
    ]

    st.write(f"**Showing {len(filtered_stocks)} stocks**")
    st.divider()

    if filtered_stocks.empty:
        st.warning("No stocks match your filters")
    else:
        for idx, row in filtered_stocks.iterrows():
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                with col1:
                    st.write(f"**📈 {row['Name']}**")
                    st.caption(f"Category: {row['Category']}")
                with col2:
                    st.metric("💰 Price", f"Rs. {row['Average Price']:.2f}")
                with col3:
                    st.metric("📊 Available Shares", f"{int(row['tradedShares']):,}")
                with col4:
                    if st.button("👁️ View", key=f"view_{idx}", use_container_width=True):
                        st.session_state.selected_stock = row['Name']
                        st.rerun()
                st.divider()


# --- Stock Detail / Buy View ---
else:
    stock_name = st.session_state.selected_stock
    
    if st.button("⬅️ Back to Stock List"):
        st.session_state.selected_stock = None
        st.rerun()
    
    st.title(f"📈 {stock_name}")
    
    stock_row = Stock.get_stock_by_name(stock_name, user_id)
    
    if stock_row is None:
        st.error("❌ Stock data not found.")
        st.info("This stock might not have data for the current date.")
        if st.button("🔙 Go Back"):
            st.session_state.selected_stock = None
            st.rerun()
    else:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("💰 Current Price", f"Rs. {stock_row['Average Price']:.2f}")
        with col2:
            st.metric("📊 Available Shares", f"{int(stock_row['tradedShares']):,}")
        with col3:
            st.metric("📂 Category", stock_row['Category'])
        
        st.divider()
        
        st.subheader("📉 Historical Data")
        try:
            plot_stock(stock_name, user_id)
        except Exception as e:
            st.warning(f"⚠️ Could not load chart: {str(e)}")
        
        st.divider()
        
        df = Stock.load_stock_data(stock_name, user_id)
        if not df.empty:
            try:
                Stock.display_technical_indicators(df)
            except Exception as e:
                st.warning(f"⚠️ Could not load indicators: {str(e)}")
        
        st.divider()
        
        st.subheader("🛒 Buy Shares")
        
        max_qty = int(stock_row['tradedShares'])
        
        col1, col2 = st.columns(2)
        
        with col1:
            quantity = st.number_input(
                "Quantity to buy (min 10)",
                min_value=10,
                max_value=max_qty,
                value=10,
                step=10
            )
        
        with col2:
            total_cost = user.total_buy_cost(stock_row['Average Price'], quantity)
            st.metric("💵 Total Cost", f"Rs. {total_cost:,.2f}")
        
        if total_cost > user.money:
            st.error(f"❌ Insufficient funds! You need Rs. {total_cost - user.money:,.2f} more.")
        else:
            st.success(f"✅ You can afford {quantity} shares")
            
            if st.button(f"✅ Confirm Purchase: {quantity} shares", use_container_width=True, type="primary"):
                try:
                    success = user.buy(stock_row, quantity)
                    if success:
                        st.success(f"🎉 Successfully bought {quantity} shares of {stock_name}!")
                        st.balloons()
                        
                        st.session_state.user = user
                        st.info(f"💰 New Balance: Rs. {user.money:,.2f}")
                        
                        time.sleep(2)
                        st.session_state.selected_stock = None
                        st.rerun()
                    else:
                        st.error("❌ Purchase failed. Please try again.")
                except Exception as e:
                    st.error(f"❌ Error during purchase: {str(e)}")