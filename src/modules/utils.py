# src/modules/utils.py
import datetime as dt
import pandas as pd
import streamlit as st
import os
from modules import history
import psycopg2
import datetime as dt


# Updated database params
DB_PARAMS = {
    "dbname": "stock_simulation_final",
    "user": "postgres",
    "password": "1234",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_PARAMS)

def get_current_date(user_id):
    conn = get_connection()
    cur = conn.cursor()
    
    # Check if a row exists for the user_id
    cur.execute("SELECT simulation_date FROM app_state WHERE user_id = %s;", (user_id,))
    row = cur.fetchone()
    
    if row:
        # If the row exists, return the simulation_date
        current_date = row[0]
    else:
        # If no row exists for the user, insert a new row with the default date
        # Note: This shouldn't happen as the trigger should create it automatically
        current_date = dt.date(2010, 4, 15)
        cur.execute("INSERT INTO app_state (simulation_date, user_id) VALUES (%s, %s);", (current_date, user_id))
        conn.commit()
    
    cur.close()
    conn.close()
    return current_date


# Add days to the current simulation date
def add_days(days=1, user_id=None):
    # Ensure user_id is not None
    if user_id is None:
        raise ValueError("user_id cannot be None")
    
    # Get the current simulation date for the user
    current = get_current_date(user_id)
    
    # Calculate the new date by adding the specified number of days
    new_date = current + dt.timedelta(days=days)

    # Connect to the database
    conn = get_connection()
    cur = conn.cursor()
    
    # Debug: Print the current and new dates for verification
    print(f"Current date: {current}, New date: {new_date}, User ID: {user_id}")
    
    # Update the simulation date for the user_id
    try:
        cur.execute("""
            UPDATE app_state
            SET simulation_date = %s
            WHERE user_id = %s;
        """, (new_date, user_id))
        
        # Commit the changes
        conn.commit()
        
        # Debug: Check how many rows were affected
        rows_affected = cur.rowcount
        print(f"Rows affected: {rows_affected}")
        
        # If no rows were affected, log a warning
        if rows_affected == 0:
            print(f"Warning: No rows updated for user_id {user_id}.")
    
    except Exception as e:
        print(f"Error occurred: {e}")
        conn.rollback()  # Rollback in case of error
    
    finally:
        # Close the cursor and connection
        cur.close()
        conn.close()

    # Return the new date (optional)
    return new_date




def convertToDate(dateString: str) -> dt.date:
    dateString = dateString.strip()  # remove trailing newline or spaces
    year, month, day = map(int, dateString.split('-'))
    return dt.date(year, month, day)
    

def convertToString(date_obj: dt.date) -> str:
    return date_obj.strftime("%Y-%m-%d")



def load_csv(filename, filter_date=True, user_id=None):
    """
    Load CSV data and optionally filter it by date and user_id (if provided).
    
    :param filename: str - The name of the file to load.
    :param filter_date: bool - Whether to filter by the current date.
    :param user_id: int - Optional user_id to use for loading user-specific data (if relevant).
    :return: pd.DataFrame - The loaded and filtered data.
    """
    path = os.path.join("data", filename)

    if not os.path.exists(path):
        st.warning(f"{filename} not found in data folder")
        return pd.DataFrame()

    # Load CSV into DataFrame
    df = pd.read_csv(path)

    # Only filter by date if requested and if 'date' column exists
    if filter_date and 'date' in df.columns:
        current_date = get_current_date(user_id)  # Use user-specific date
        df['date'] = pd.to_datetime(df['date']).dt.date
        
        # Filter the DataFrame by the user's current date
        df = df[df['date'] == current_date]

    # Optionally, filter by user_id if it's part of the data
    if user_id and 'user_id' in df.columns:
        df = df[df['user_id'] == user_id]  # Filter by user_id (if relevant)

    return df



def difference_of_dates(fromDate, toDate):
    delta = toDate - fromDate
    return delta.days


def load_plot_csv(filename, filter_date=None):
    """
    Load CSV and return all rows up to the given date (inclusive).
    If filter_date is None, return entire CSV.
    """
    path = os.path.join("data", filename)
    if not os.path.exists(path):
        st.warning(f"{filename} not found in data folder")
        return pd.DataFrame()

    df = pd.read_csv(path)

    # Ensure 'date' column exists
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date']).dt.date
        if filter_date:
            df = df[df['date'] <= filter_date]
    else:
        st.warning(f"'date' column not found in {filename}")
    
    return df


def process_corporate_actions(u1, current_date):
    """
    Check mergers, dividends, and right shares for the given date and update user's portfolio/money.
    """
    # st.subheader("Corporate Actions Debug")
    # st.write(f"{u1.username}'s Portfolio before actions: {u1.portfolio}")
    

    # --- MERGERS ---
    try:
        mergers = pd.read_csv("C:\CSIT\Abhi Semester 7\project\\0 Program\\0_workingfile\src\data\merged_data_normalized_final.csv")
        # st.write("Mergers file loaded", mergers.shape)

        # Normalize date strings for comparison
        today_mergers = mergers[
            mergers['Joint Transaction Date'].astype(str).str.strip() == current_date.strftime("%Y-%m-%d")
        ]
        # st.write(f"Checking mergers for: {current_date}")
        # st.write("Today's mergers:", today_mergers)

        for _, row in today_mergers.iterrows():
            final_symbol = row['Final Merged']
            swap_ratio = row['Swap Ratio']  # e.g., "1:01:2"
            swap_parts = list(map(int, swap_ratio.split(":")))  # [1,1,2,...]

            total_qty = 0
            weighted_price_sum = 0
            updated = False

            # Loop over merger components
            for i in range(1, 6):
                merger_company = row.get(f'Merger {i}')
                # st.write(f"Checking merger component: {merger_company}")

                if merger_company and merger_company in u1.portfolio:
                    qty_old = u1.portfolio[merger_company]['quantity']
                    avg_price_old = u1.portfolio[merger_company]['avg_price']

                    swap_num = swap_parts[i-1] if i-1 < len(swap_parts) else 1
                    new_qty = qty_old * swap_num

                    total_qty += new_qty
                    weighted_price_sum += new_qty * avg_price_old
                    
                    

                    # st.write(f"Found in portfolio: {merger_company} | Old Qty={qty_old}, Swap={swap_num}, New Qty={new_qty}")

                    # Remove old company
                    del u1.portfolio[merger_company]
                    updated = True

            if updated and total_qty > 0:
                u1.portfolio[final_symbol] = {
                    'quantity': total_qty,
                    'avg_price': weighted_price_sum / total_qty
                }
                u1.update_json()
                # Log to history
                history.log_action(
                    u1.username,
                    "merger",
                    final_symbol,
                    {
                        "date": current_date.strftime("%Y-%m-%d"),
                        "merged_from": [row.get(f'Merger {i}') for i in range(1,6) if row.get(f'Merger {i}')],
                        "swap_ratio": swap_ratio,
                        "quantity": total_qty
                    }
                )
                # st.success(f"Merger applied: Portfolio updated with {final_symbol} → Qty={total_qty}")
            # else:
            #     st.warning(f"No matching portfolio companies found for merger into {final_symbol}")

    except FileNotFoundError:
        st.error("Merger data file not found.")

    # --- DIVIDENDS ---
    try:
        dividends = pd.read_csv("C:\CSIT\Abhi Semester 7\project\\0 Program\\0_workingfile\src\data\dividend.csv")
        today_dividends = dividends[dividends['Book Close'].astype(str).str.strip() == current_date.strftime("%Y-%m-%d")]
 
        for _, row in today_dividends.iterrows():
            company = row['Normalized name']
            st.write(company, row['Bonus %'], row['Cash %'])
            if company in u1.portfolio:
                qty = u1.portfolio[company]['quantity']
                bonus_pct = float(str(row['Bonus %']).replace('%','')) / 100
                cash_pct = float(str(row['Cash %']).replace('%','')) / 100
                bonus_qty = int(qty * bonus_pct)
                u1.portfolio[company]['quantity'] += bonus_qty
                cash_received = u1.portfolio[company]['avg_price'] * qty * cash_pct
                u1.money += cash_received
                u1.update_json()
                st.success(f"Dividend applied: {company}, Bonus={bonus_qty} shares, Cash={cash_received:.2f}")
                company= "NAN" if company is None else company
                
                # Log dividend to history
                history.log_action(
                    u1.username,
                    "dividend",
                    company,
                    {
                        "date": current_date.strftime("%Y-%m-%d"),
                        "bonus_qty": bonus_qty,
                        "cash_received": cash_received
                    }
                )
    except FileNotFoundError:
        st.error("Dividend data file not found.")

    # --- RIGHT SHARE ---
    try:
        rights = pd.read_csv("C:\CSIT\Abhi Semester 7\project\\0 Program\\0_workingfile\src\data\\right_share.csv")
        # st.dataframe(rights)
        today_rights = rights[rights['Book Closure Date'] == current_date.strftime("%Y-%m-%d")]
        # st.write("Today's right shares:", today_rights)

        for _, row in today_rights.iterrows():
            company = row['Name']
            if company in u1.portfolio:
                st.info(f" Right Share Available: {company}, Ratio={row['Ratio']}, Units={row['Units']}")
    except FileNotFoundError:
        st.error(" Right share data file not found.")

def get_future_date(user_id, days_ahead):
    """Get the date X days in the future from current date"""
    current = get_current_date(user_id)
    future = current + dt.timedelta(days=days_ahead)
    return future

def get_simulation_summary(user_id, days_skipped, start_date, end_date):
    """
    Generate a comprehensive summary of what happened during the skipped period.
    Returns a dictionary with various statistics and events.
    """
    import pandas as pd
    
    summary = {
        "days_skipped": days_skipped,
        "start_date": start_date,
        "end_date": end_date,
        "best_performers": [],
        "worst_performers": [],
        "dividends_received": [],
        "mergers_occurred": [],
        "right_shares_available": [],
        "market_stats": {}
    }
    
    
    
    try:
        # Check for dividends during the period
        dividends_df = pd.read_csv("data/dividend.csv")
        dividends_df['Book Close'] = pd.to_datetime(dividends_df['Book Close']).dt.date
        
        period_dividends = dividends_df[
            (dividends_df['Book Close'] >= start_date) & 
            (dividends_df['Book Close'] <= end_date)
        ]
        
        summary['dividends_received'] = period_dividends.to_dict('records')
    
    except Exception as e:
        print(f"Error loading dividends: {e}")
    
    try:
        # Check for mergers during the period
        mergers_df = pd.read_csv("data/merged_data_normalized_final.csv")
        mergers_df['Joint Transaction Date'] = pd.to_datetime(mergers_df['Joint Transaction Date']).dt.date
        
        period_mergers = mergers_df[
            (mergers_df['Joint Transaction Date'] >= start_date) & 
            (mergers_df['Joint Transaction Date'] <= end_date)
        ]
        
        summary['mergers_occurred'] = period_mergers.to_dict('records')
    
    except Exception as e:
        print(f"Error loading mergers: {e}")
    
    try:
        # Check for right shares during the period
        rights_df = pd.read_csv("data/right_share.csv")
        rights_df['Book Closure Date'] = pd.to_datetime(rights_df['Book Closure Date']).dt.date
        
        period_rights = rights_df[
            (rights_df['Book Closure Date'] >= start_date) & 
            (rights_df['Book Closure Date'] <= end_date)
        ]
        
        summary['right_shares_available'] = period_rights.to_dict('records')
    
    except Exception as e:
        print(f"Error loading right shares: {e}")
    
    return summary

def get_user_specific_summary(user, start_date, end_date):
    """
    Generate personalized summary for the user's portfolio during the skipped period.
    """
    import pandas as pd
    
    user_summary = {
        "portfolio_changes": [],
        "missed_opportunities": [],
        "dividends_earned": [],
        "mergers_affected": [],
        "right_shares_eligible": [],
        "portfolio_performance": {}
    }
    
    if not user.portfolio:
        return user_summary
    
    try:
        # Load stock data for the period
        stocks_df = pd.read_csv("data/final_clean_data.csv")
        
        # Rename ONLY company.name to Name (Average Price already exists)
        stocks_df = stocks_df.rename(columns={
            'company.name': 'Name'
        })
        
        stocks_df['date'] = pd.to_datetime(stocks_df['date']).dt.date
        
        period_data = stocks_df[
            (stocks_df['date'] >= start_date) & 
            (stocks_df['date'] <= end_date)
        ]
        
        # Analyze each stock in user's portfolio
        for symbol, holdings in user.portfolio.items():
            stock_data = period_data[period_data['Name'] == symbol].sort_values('date').copy()
            
            if len(stock_data) >= 2:
                # Use .iloc to get single row, then access column value
                start_price = stock_data.iloc[0]['Average Price']
                end_price = stock_data.iloc[-1]['Average Price']
                highest_price = stock_data['Average Price'].max()
                lowest_price = stock_data['Average Price'].min()
                
                current_value = holdings['quantity'] * end_price
                purchase_value = holdings['quantity'] * holdings['avg_price']
                unrealized_gain = current_value - purchase_value
                unrealized_gain_pct = (unrealized_gain / purchase_value) * 100 if purchase_value > 0 else 0
                
                # Potential profit if sold at highest
                highest_value = holdings['quantity'] * highest_price
                missed_profit = highest_value - current_value
                
                user_summary['portfolio_changes'].append({
                    'symbol': symbol,
                    'quantity': holdings['quantity'],
                    'avg_price': holdings['avg_price'],
                    'start_price': float(start_price),
                    'end_price': float(end_price),
                    'highest_price': float(highest_price),
                    'lowest_price': float(lowest_price),
                    'current_value': float(current_value),
                    'unrealized_gain': float(unrealized_gain),
                    'unrealized_gain_pct': float(unrealized_gain_pct),
                    'missed_profit': float(missed_profit) if missed_profit > 0 else 0
                })
    
    except Exception as e:
        print(f"Error calculating user portfolio performance: {e}")
        import traceback
        traceback.print_exc()
    
    try:
        # Check dividends user received
        dividends_df = pd.read_csv("data/dividend.csv")
        dividends_df['Book Close'] = pd.to_datetime(dividends_df['Book Close'], errors='coerce').dt.date
        
        period_dividends = dividends_df[
            (dividends_df['Book Close'] >= start_date) & 
            (dividends_df['Book Close'] <= end_date)
        ]
        
        for _, div in period_dividends.iterrows():
            company = div.get('Normalized name')
            if pd.notna(company) and company in user.portfolio:
                qty = user.portfolio[company]['quantity']
                avg_price = user.portfolio[company]['avg_price']
                
                bonus_pct = 0
                if pd.notna(div.get('Bonus %')):
                    bonus_pct = float(str(div['Bonus %']).replace('%','')) / 100
                
                cash_pct = 0
                if pd.notna(div.get('Cash %')):
                    cash_pct = float(str(div['Cash %']).replace('%','')) / 100
                
                bonus_shares = int(qty * bonus_pct)
                cash_received = avg_price * qty * cash_pct
                
                user_summary['dividends_earned'].append({
                    'company': company,
                    'date': div['Book Close'],
                    'bonus_shares': bonus_shares,
                    'cash_received': float(cash_received),
                    'total_value': float((bonus_shares * avg_price) + cash_received)
                })
    
    except Exception as e:
        print(f"Error loading user dividends: {e}")
    
    try:
        # Check mergers affecting user
        mergers_df = pd.read_csv("data/merged_data_normalized_final.csv")
        mergers_df['Joint Transaction Date'] = pd.to_datetime(mergers_df['Joint Transaction Date'], errors='coerce').dt.date
        
        period_mergers = mergers_df[
            (mergers_df['Joint Transaction Date'] >= start_date) & 
            (mergers_df['Joint Transaction Date'] <= end_date)
        ]
        
        for _, merger in period_mergers.iterrows():
            affected = False
            affected_companies = []
            
            for i in range(1, 6):
                merger_company = merger.get(f'Merger {i}')
                if pd.notna(merger_company) and merger_company in user.portfolio:
                    affected = True
                    affected_companies.append(merger_company)
            
            if affected:
                user_summary['mergers_affected'].append({
                    'final_company': merger.get('Final Merged'),
                    'date': merger['Joint Transaction Date'],
                    'affected_holdings': affected_companies,
                    'swap_ratio': merger.get('Swap Ratio')
                })
    
    except Exception as e:
        print(f"Error loading user mergers: {e}")
    
    try:
        # Check right shares eligible
        rights_df = pd.read_csv("data/right_share.csv")
        rights_df['Book Closure Date'] = pd.to_datetime(rights_df['Book Closure Date'], errors='coerce').dt.date
        
        period_rights = rights_df[
            (rights_df['Book Closure Date'] >= start_date) & 
            (rights_df['Book Closure Date'] <= end_date)
        ]
        
        for _, right in period_rights.iterrows():
            company = right.get('Name')
            if pd.notna(company) and company in user.portfolio:
                user_summary['right_shares_eligible'].append({
                    'company': company,
                    'date': right['Book Closure Date'],
                    'ratio': right.get('Ratio'),
                    'units': right.get('Units'),
                    'owned_quantity': user.portfolio[company]['quantity']
                })
    
    except Exception as e:
        print(f"Error loading user right shares: {e}")
    
    return user_summary


def get_market_summary(start_date, end_date):
    """
    Generate basic overall market summary during the skipped period.
    Returns simplified statistics about market performance.
    """
    import pandas as pd
    
    market_summary = {
        "best_performers": [],
        "worst_performers": [],
        "dividend_count": 0,
        "dividend_companies": [],
        "merger_count": 0,
        "market_stats": {}
    }
    
    try:
        # Load stock data for the period
        stocks_df = pd.read_csv("data/final_clean_data.csv")
        
        # Rename ONLY company.name to Name (Average Price already exists)
        stocks_df = stocks_df.rename(columns={
            'company.name': 'Name'
        })
        
        stocks_df['date'] = pd.to_datetime(stocks_df['date']).dt.date
        
        period_data = stocks_df[
            (stocks_df['date'] >= start_date) & 
            (stocks_df['date'] <= end_date)
        ]
        
        if not period_data.empty:
            performance = []
            for stock in period_data['Name'].unique():
                if pd.isna(stock):
                    continue
                    
                stock_data = period_data[period_data['Name'] == stock].sort_values('date').copy()
                if len(stock_data) >= 2:
                    start_price = stock_data.iloc[0]['Average Price']
                    end_price = stock_data.iloc[-1]['Average Price']
                    
                    change_pct = ((end_price - start_price) / start_price) * 100 if start_price > 0 else 0
                    
                    performance.append({
                        'stock': stock,
                        'start_price': float(start_price),
                        'end_price': float(end_price),
                        'change': float(change_pct),
                        'category': stock_data.iloc[0].get('Category', 'Unknown')
                    })
            
            # Sort by performance
            performance.sort(key=lambda x: x['change'], reverse=True)
            
            # Top 5 and bottom 5
            market_summary['best_performers'] = performance[:5]
            market_summary['worst_performers'] = performance[-5:]
            
            # Calculate market statistics
            positive_movers = [p for p in performance if p['change'] > 0]
            negative_movers = [p for p in performance if p['change'] < 0]
            
            market_summary['market_stats'] = {
                'avg_change': sum(p['change'] for p in performance) / len(performance) if performance else 0,
                'total_stocks': len(performance),
                'gainers': len(positive_movers),
                'losers': len(negative_movers),
                'unchanged': len(performance) - len(positive_movers) - len(negative_movers),
                'max_gain': performance[0]['change'] if performance else 0,
                'max_loss': performance[-1]['change'] if performance else 0
            }
    
    except Exception as e:
        print(f"Error calculating market performance: {e}")
        import traceback
        traceback.print_exc()
    
    try:
        # Count dividends
        dividends_df = pd.read_csv("data/dividend.csv")
        dividends_df['Book Close'] = pd.to_datetime(dividends_df['Book Close'], errors='coerce').dt.date
        
        # Remove rows with invalid dates
        dividends_df = dividends_df.dropna(subset=['Book Close'])
        
        period_dividends = dividends_df[
            (dividends_df['Book Close'] >= start_date) & 
            (dividends_df['Book Close'] <= end_date)
        ]
        
        market_summary['dividend_count'] = len(period_dividends)
        market_summary['dividend_companies'] = period_dividends['Normalized name'].dropna().tolist()
    
    except Exception as e:
        print(f"Error loading dividends: {e}")
    
    try:
        # Count mergers
        mergers_df = pd.read_csv("data/merged_data_normalized_final.csv")
        mergers_df['Joint Transaction Date'] = pd.to_datetime(mergers_df['Joint Transaction Date'], errors='coerce').dt.date
        
        # Remove rows with invalid dates
        mergers_df = mergers_df.dropna(subset=['Joint Transaction Date'])
        
        period_mergers = mergers_df[
            (mergers_df['Joint Transaction Date'] >= start_date) & 
            (mergers_df['Joint Transaction Date'] <= end_date)
        ]
        
        market_summary['merger_count'] = len(period_mergers)
    
    except Exception as e:
        print(f"Error loading mergers: {e}")
    
    return market_summary

def get_last_traded_price(stock_name, user_id, current_date):
    """
    Get the last available price for a stock if not traded on current date.
    Returns a dict with price info and trading status.
    """
    import pandas as pd
    
    try:
        stocks_df = pd.read_csv("data/final_clean_data.csv")
        stocks_df = stocks_df.rename(columns={'company.name': 'Name'})
        stocks_df['date'] = pd.to_datetime(stocks_df['date']).dt.date
        
        # Filter for this stock only
        stock_data = stocks_df[stocks_df['Name'] == stock_name].sort_values('date', ascending=False)
        
        if stock_data.empty:
            return None
        
        # Check if traded today
        today_data = stock_data[stock_data['date'] == current_date]
        
        if not today_data.empty:
            # Traded today
            return {
                'price': float(today_data.iloc[0]['Average Price']),
                'traded_today': True,
                'last_traded_date': current_date,
                'tradedShares': float(today_data.iloc[0]['tradedShares'])
            }
        else:
            # Not traded today, get last traded price
            past_data = stock_data[stock_data['date'] < current_date]
            
            if not past_data.empty:
                last_row = past_data.iloc[0]
                return {
                    'price': float(last_row['Average Price']),
                    'traded_today': False,
                    'last_traded_date': last_row['date'],
                    'tradedShares': 0
                }
            else:
                return None
                
    except Exception as e:
        print(f"Error getting last traded price: {e}")
        return None