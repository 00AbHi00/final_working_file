# src/modules/user.py
import psycopg2
import datetime as dt
import streamlit as st
import hashlib
import modules.utils as utils

DB_PARAMS = {
    "dbname": "stock_simulation_final",  # Updated database name
    "user": "postgres",
    "password": "1234",
    "host": "localhost",
    "port": 5432
}

class User:
    def __init__(self, uid, username, password=None, money=100000, name=None, email=None):
        self.uid = uid
        self.username = username
        self.password = password
        self.money = float(money)
        self.name = name  # Added for watchlist system
        self.email = email  # Added for watchlist system
        self.portfolio = {}
        self.transactions = []

        # Connect to DB
        self.conn = psycopg2.connect(**DB_PARAMS)
        self.conn.autocommit = True
        self.cursor = self.conn.cursor()

        # Load existing user data if uid is provided
        if uid is not None:
            self._load_portfolio()
            self._load_transactions()
    
    @staticmethod
    def hash_password(password):
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    @staticmethod
    def verify_password(input_password, stored_hash):
        """Verify password against stored hash. Also handles legacy plain text passwords."""
        # Try hashed comparison first
        if User.hash_password(input_password) == stored_hash:
            return True
        # Fallback: check if it's a plain text password (for backward compatibility)
        if input_password == stored_hash:
            return True
        return False
    
    # --- Create New User ---
    @staticmethod
    def create(username, password, email, name=None):
        """Creates a new user in the database with hashed password. Email is required."""
        # Connect to DB
        conn = psycopg2.connect(**DB_PARAMS)
        conn.autocommit = True
        cursor = conn.cursor()

        # Email is now required, no auto-generation
        if not email or not email.strip():
            cursor.close()
            conn.close()
            raise ValueError("Email is required")
        
        # Use username as name if not provided
        if name is None:
            name = username

        # Check if the username already exists
        cursor.execute("SELECT 1 FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            raise ValueError("Username already exists")
        
        # Check if the email already exists
        cursor.execute("SELECT 1 FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            raise ValueError("Email already exists")

        # Hash the password before storing
        hashed_password = User.hash_password(password)

        # Insert new user into the database and get the generated uid
        cursor.execute(
            "INSERT INTO users (username, name, email, password, money) VALUES (%s, %s, %s, %s, %s) RETURNING uid",
            (username, name, email, hashed_password, 100000)
        )
        
        # Get the newly created user's uid
        uid = cursor.fetchone()[0]
        
        # Create user object with the actual uid from database
        user = User(uid=uid, username=username, money=100000, password=hashed_password, name=name, email=email)
        
        # Note: app_state is auto-created by database trigger

        # Close DB connection
        cursor.close()
        conn.close()

        return user
    
    @staticmethod
    def load(username_input, password_input):
        """ Load user from database by username, verify password, return User object """
        conn = psycopg2.connect(**DB_PARAMS)
        cursor = conn.cursor()

        cursor.execute("SELECT uid, username, name, email, money, password FROM users WHERE username = %s", (username_input,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            uid, username, name, email, money, stored_pwd = result
            
            # Verify password (supports both hashed and legacy plain text)
            if User.verify_password(password_input, stored_pwd):
                # If password is verified but was plain text, migrate it to hashed
                if password_input == stored_pwd:
                    # This is a legacy plain text password, update it
                    conn = psycopg2.connect(**DB_PARAMS)
                    cursor = conn.cursor()
                    hashed_pwd = User.hash_password(password_input)
                    cursor.execute("UPDATE users SET password = %s WHERE uid = %s", (hashed_pwd, uid))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    stored_pwd = hashed_pwd
                
                # Create a User object with the loaded data
                user = User(uid=uid, username=username, money=float(money), 
                           password=stored_pwd, name=name, email=email)
                return user
            else:
                return None
        else:
            return None
    
    @staticmethod
    def load_by_email(email_input, password_input):
        """ Load user from database by email, verify password, return User object """
        conn = psycopg2.connect(**DB_PARAMS)
        cursor = conn.cursor()

        cursor.execute("SELECT uid, username, name, email, money, password FROM users WHERE email = %s", (email_input,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            uid, username, name, email, money, stored_pwd = result
            
            # Verify password (supports both hashed and legacy plain text)
            if User.verify_password(password_input, stored_pwd):
                # If password is verified but was plain text, migrate it to hashed
                if password_input == stored_pwd:
                    # This is a legacy plain text password, update it
                    conn = psycopg2.connect(**DB_PARAMS)
                    cursor = conn.cursor()
                    hashed_pwd = User.hash_password(password_input)
                    cursor.execute("UPDATE users SET password = %s WHERE uid = %s", (hashed_pwd, uid))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    stored_pwd = hashed_pwd
                
                # Create a User object with the loaded data
                user = User(uid=uid, username=username, money=float(money), 
                           password=stored_pwd, name=name, email=email)
                return user
            else:
                return None
        else:
            return None

    # --- Portfolio and Transactions ---
    def _load_portfolio(self):
        """Load portfolio from the portfolio table (cached) or rebuild from transactions"""
        # Try to load from portfolio table first
        self.cursor.execute(
            "SELECT symbol, quantity, avg_price FROM portfolio WHERE user_id = %s",
            (self.uid,)
        )
        rows = self.cursor.fetchall()
        
        if rows:
            # Portfolio exists in cache
            self.portfolio = {
                symbol: {'quantity': quantity, 'avg_price': float(avg_price)}
                for symbol, quantity, avg_price in rows
            }
        else:
            # Rebuild portfolio from transaction history
            self._rebuild_portfolio_from_transactions()

    def _rebuild_portfolio_from_transactions(self):
        """Rebuild portfolio from transaction_history table"""
        self.cursor.execute(
            """SELECT symbol, transaction_type, quantity, price 
               FROM transaction_history 
               WHERE user_id = %s AND transaction_type IN ('buy', 'sell')
               ORDER BY transaction_date ASC, created_at ASC""",
            (self.uid,)
        )
        rows = self.cursor.fetchall()
        portfolio = {}
        
        for symbol, tx_type, quantity, price in rows:
            if symbol not in portfolio:
                portfolio[symbol] = {'quantity': 0, 'total_cost': 0.0}
            
            if tx_type == 'buy':
                portfolio[symbol]['total_cost'] += float(price) * quantity
                portfolio[symbol]['quantity'] += quantity
            elif tx_type == 'sell':
                portfolio[symbol]['quantity'] -= quantity
                if portfolio[symbol]['quantity'] <= 0:
                    del portfolio[symbol]
        
        # Calculate average prices
        for symbol in portfolio:
            if portfolio[symbol]['quantity'] > 0:
                portfolio[symbol]['avg_price'] = portfolio[symbol]['total_cost'] / portfolio[symbol]['quantity']
                del portfolio[symbol]['total_cost']
            else:
                del portfolio[symbol]
        
        self.portfolio = portfolio
        
        # Save to portfolio table
        self._sync_portfolio_to_db()

    def _sync_portfolio_to_db(self):
        """Sync in-memory portfolio to database portfolio table"""
        # Delete all existing portfolio entries for this user
        self.cursor.execute("DELETE FROM portfolio WHERE user_id = %s", (self.uid,))
        
        # Insert current portfolio
        for symbol, data in self.portfolio.items():
            self.cursor.execute(
                """INSERT INTO portfolio (user_id, symbol, quantity, avg_price)
                   VALUES (%s, %s, %s, %s)
                   ON CONFLICT (user_id, symbol) DO UPDATE SET
                   quantity = EXCLUDED.quantity,
                   avg_price = EXCLUDED.avg_price,
                   last_updated = CURRENT_TIMESTAMP""",
                (self.uid, symbol, data['quantity'], data['avg_price'])
            )

    def _load_transactions(self):
        self.cursor.execute(
            """SELECT transaction_type, symbol, quantity, price, amount, transaction_date 
               FROM transaction_history 
               WHERE user_id = %s 
               ORDER BY transaction_date DESC, created_at DESC""",
            (self.uid,)
        )
        rows = self.cursor.fetchall()
        self.transactions = [
            {
                "type": t[0],
                "symbol": t[1],
                "quantity": t[2],
                "price": float(t[3]) if t[3] else 0.0,
                "total_cost": float(t[4]) if t[4] else 0.0,
                "date": t[5]
            }
            for t in rows
        ]

    # --- Record Transaction ---
    def _record_transaction(self, t_type, symbol, quantity, price, total_cost, metadata=None):
        current_date = utils.get_current_date(self.uid)
        
        self.cursor.execute(
            """INSERT INTO transaction_history 
               (user_id, transaction_type, symbol, quantity, price, amount, transaction_date, metadata) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (self.uid, t_type, symbol, quantity, float(price), float(total_cost), current_date, 
             psycopg2.extras.Json(metadata) if metadata else None)
        )
        
        self.transactions.insert(0, {
            "type": t_type,
            "symbol": symbol,
            "quantity": quantity,
            "price": float(price),
            "total_cost": float(total_cost),
            "date": current_date
        })

    # --- Buy / Sell ---
    def total_buy_cost(self, price_per_share, quantity):
        return float(price_per_share) * quantity

    def total_sell_proceeds(self, avg_price, current_price, quantity):
        return float(current_price) * quantity

    def buy(self, stock_row, quantity):
        if quantity < 10:
            st.warning("You must buy at least 10 shares.")
            return False

        total_cost = self.total_buy_cost(stock_row['Average Price'], quantity)
        
        if total_cost > self.money:
            st.error(f"Not enough money. Required: Rs. {total_cost:.2f}, Available: Rs. {self.money:.2f}")
            return False

        self.money -= total_cost
        symbol = stock_row['company.name']

        if symbol in self.portfolio:
            existing = self.portfolio[symbol]
            total_quantity = existing['quantity'] + quantity
            new_avg_price = ((existing['avg_price'] * existing['quantity']) + (float(stock_row['Average Price']) * quantity)) / total_quantity
            self.portfolio[symbol]['quantity'] = total_quantity
            self.portfolio[symbol]['avg_price'] = float(new_avg_price)
        else:
            self.portfolio[symbol] = {'quantity': quantity, 'avg_price': float(stock_row['Average Price'])}

        self._record_transaction('buy', symbol, quantity, float(stock_row['Average Price']), total_cost)
        self.cursor.execute("UPDATE users SET money=%s WHERE uid=%s", (self.money, self.uid))
        
        # Update portfolio table
        self._sync_portfolio_to_db()

        return True

    def sell(self, stock_obj, quantity):
        if quantity < 10:
            st.warning("You must sell at least 10 shares.")
            return False

        symbol = stock_obj.symbol
        if symbol not in self.portfolio or self.portfolio[symbol]['quantity'] < quantity:
            st.warning("Not enough shares to sell")
            return False

        avg_price = self.portfolio[symbol]['avg_price']
        current_price = stock_obj.getPrice()
        total_proceeds = self.total_sell_proceeds(avg_price, current_price, quantity)

        self.portfolio[symbol]['quantity'] -= quantity
        if self.portfolio[symbol]['quantity'] == 0:
            del self.portfolio[symbol]

        self.money += total_proceeds

        self._record_transaction('sell', symbol, quantity, float(current_price), total_proceeds)
        self.cursor.execute("UPDATE users SET money=%s WHERE uid=%s", (self.money, self.uid))
        
        # Update portfolio table
        self._sync_portfolio_to_db()
        
        return True

    # --- Close DB connection ---
    def close(self):
        self.cursor.close()
        self.conn.close()