# # Decimal error needs to be fixed other wise exactly how i wanted

# import streamlit as st
# from modules.user import User
# from modules.stock import Stock
# from modules.show_stock import plot_stock
# from modules import utils
# from decimal import Decimal
# # import modules.history as history

# # -----------------------------
# # Load / Create User with Password
# # -----------------------------
# if 'user' not in st.session_state:
#     st.subheader("Login / Register")
#     username_input = st.text_input("Username")
#     password_input = st.text_input("Password", type="password")
    
#     col1, col2 = st.columns(2)
    
#     with col1:
#         if st.button("Login"):
#             if not username_input.strip() or not password_input.strip():
#                 st.warning("Enter both username and password")
#             else:
#                 try:
#                     # Attempt to load existing user
#                     u = User.load(username_input, password_input)  # pass both username and password
#                     if u:
#                         st.session_state['user'] = u
#                         st.success(f"Welcome back, {u.username}!")
#                         st.rerun()
#                     else:
#                         st.error("Incorrect username or password.")
#                 except Exception as e:
#                     print(f"Error: {str(e)}")

#     with col2:
#         if st.button("Create New User"):
#             if not username_input.strip() or not password_input.strip():
#                 st.warning("Enter both username and password")
#             else:
#                 try:
#                     # Create new user
#                     u = User.create(username_input, password_input)  # Create user and save to DB
#                     st.session_state['user'] = u
#                     st.success(f"New account created for {u.username}!")
#                     st.rerun()
#                 except Exception as e:
#                     print('Error')
#                     st.error(f"Error: {str(e)}")


# # -----------------------------
# # Main Dashboard (if user loaded)
# # -----------------------------
# if 'user' in st.session_state:
#     u1 = st.session_state['user']
#     user_id = u1.uid
#     current_date = utils.get_current_date(user_id)  # Pass user_id to get current date
#     st.subheader(f"Current Date: {current_date}")

#     if st.button("Next Day"):
#         utils.add_days(1,user_id)  # Move to the next day
#         utils.process_corporate_actions(u1, current_date)  # Apply corporate actions for the user
#         st.rerun()

#     if 'selected_stock' not in st.session_state:
#         st.session_state['selected_stock'] = None

#     # --- Stock List View ---
#     if st.session_state['selected_stock'] is None:
#         st.title("Stock Market Simulation")
#         st.subheader(f"{u1.username}'s Portfolio")
#         st.write(u1.portfolio)
#         st.write(f"Remaining Money: Rs. {u1.money:.2f}")

#         df_stocks = Stock.load_current_stocks(u1.uid)
#         if df_stocks.empty:
#             st.warning("No stock data available today.")
#             st.stop()

#         search_name = st.text_input("Search by Name")
#         categories = ["All"] + sorted(df_stocks['Category'].dropna().unique())
#         selected_category = st.selectbox("Filter by Category", categories)

#         filtered_stocks = Stock.filter_stocks(df_stocks, name=search_name, category=selected_category)

#         min_price, max_price = st.slider(
#             "Price Range",
#             0.0, float(df_stocks['Average Price'].max()),
#             (0.0, float(df_stocks['Average Price'].max()))
#         )
#         filtered_stocks = filtered_stocks[
#             (filtered_stocks['Average Price'] >= min_price) &
#             (filtered_stocks['Average Price'] <= max_price)
#         ]
#         st.write(f"Showing {len(filtered_stocks)} stocks for {current_date}")

#         for idx, row in filtered_stocks.iterrows():
#             col1, col2 = st.columns([3, 1])
#             with col1:
#                 st.write(f"**{row['Name']}** | Category: {row['Category']} | Price: {row['Average Price']}")
#             with col2:
#                 if st.button("View & Buy", key=f"view_{idx}"):
#                     st.session_state['selected_stock'] = row['Name']
#                     st.rerun()

#     # --- Stock Detail / Buy View ---
#     else:
#         stock_name = st.session_state['selected_stock']
#         st.title(f"Stock Details: {stock_name}")

#         stock_row = Stock.get_stock_by_name(stock_name,user_id)
#         if stock_row is None:
#             st.error("Stock data not found.")
#         else:
#             st.write(f"Price: {stock_row['Average Price']}")
#             st.write(f"Available Shares: {stock_row['tradedShares']}")
#             st.subheader("Historical Data")
#             plot_stock(stock_name,user_id)
            
#             df=Stock.load_stock_data(stock_name,user_id)
            
#             # use stock name to display technical indicators values here
#             Stock.display_technical_indicators(df)
            
#             max_qty = int(stock_row['tradedShares'])
#             quantity = st.number_input("Quantity to buy", min_value=10, max_value=max_qty, value=10)
#             total_cost = u1.total_buy_cost(stock_row['Average Price'], quantity)
#             st.info(f"Total cost for {quantity} shares: Rs. {total_cost:.2f}")

#             if total_cost > u1.money:
#                 st.warning(f"You do not have enough funds to buy {quantity} shares.")
#             else:
#                 if st.button(f"Confirm Buy {quantity} shares of {stock_name}"):
#                     success = u1.buy(stock_row, quantity)
#                     if success:
#                         st.success(f"Bought {quantity} shares of {stock_name}. Remaining money: Rs. {u1.money:.2f}")
#                         # his=history.HistoryLogger()
                          
#                             #  log_action(user_id, action, amount, action_date, symbol, quantity, price, tp):
#                         cur= utils.get_current_date(user_id)  
#                         print('u1',u1)
#                         # his.log_action(user_id,
#                         #     "buy",
#                         #     stock_name,
#                         #     quantity,
#                         #     float(stock_row['Average Price']),
#                         #     cur,
#                         #     total_cost
                            
#                         # )
#                         st.rerun()

#             if st.button("Back to Stock List"):
#                 st.session_state['selected_stock'] = None
#                 st.rerun()

#     # --- Sell from Portfolio ---
#     st.subheader("Sell Stocks from Portfolio")
#     if u1.portfolio:
#         for symbol, info in u1.portfolio.items():
#             col1, col2 = st.columns([3, 1])
#             with col1:
#                 st.write(f"**{symbol}** | Quantity: {info['quantity']} | Avg Price: {info['avg_price']}")
#             with col2:
#                 sell_qty = st.number_input(
#                     f"Quantity to sell ({symbol})",
#                     min_value=10, max_value=info['quantity'],
#                     value=min(10, info['quantity']),
#                     key=f"sell_{symbol}"
#                 )
#                 stock_row = Stock.get_stock_by_name(symbol,user_id)
#                 if stock_row is not None:
#                     stock_obj = type('StockObj', (), {})()
#                     stock_obj.symbol = symbol
#                     stock_obj.getPrice = lambda: stock_row['Average Price']
#                     stock_obj.quantity = stock_row['tradedShares']

#                     total_proceeds = u1.total_sell_proceeds(info['avg_price'], stock_obj.getPrice(), sell_qty)
#                     st.info(f"💰 You will receive Rs. {total_proceeds:.2f} for selling {sell_qty} shares")
#                     price_decimal = Decimal(stock_obj.getPrice())
#                     avg_price_decimal = Decimal(str(info['avg_price']))

#                     if avg_price_decimal > price_decimal:
#                         value = round((avg_price_decimal - price_decimal) * Decimal(sell_qty), 2)
#                         st.error('You are currently in Loss')
#                         st.write('Total Loss', value)
#                     else:
#                         value = round((price_decimal - avg_price_decimal) * Decimal(sell_qty), 2)
#                         st.success('You are currently in Profit')
#                         st.write('Total Profit', value)

#                     if sell_qty > info['quantity']:
#                         st.warning(f"You don't have enough shares of {symbol} to sell.")
#                     else:
#                         if st.button(f"Confirm Sell {sell_qty} shares of {symbol}", key=f"confirm_sell_{symbol}"):
#                             u1.sell(stock_obj, sell_qty)
#                             # his=history.HistoryLogger()
                            
                            
#                             # def log_action(user_id, action, amount, action_date, symbol, quantity, price, tp):
#                             # his.log_action(
#                             #     user_id,
#                             #     "sell",
#                             #     symbol,
#                             #     sell_qty,
#                             #     current_date.strftime("%Y-%m-%d"),
#                             #     sell_qty,
#                             #     stock_obj.getPrice(),
#                             #     total_proceeds        
#                             # )
#                             st.rerun()
#     else:
#         st.write("Your portfolio is empty.")
