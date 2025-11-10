# modules/history.py
import psycopg2
import datetime as dt
import json

DB_PARAMS = {
    "dbname": "stock_simulation_final",  # Updated database name
    "user": "postgres",
    "password": "1234",
    "host": "localhost",
    "port": 5432
}

class HistoryLogger:
    def __init__(self):
        self.conn = psycopg2.connect(**DB_PARAMS)
        self.conn.autocommit = True
        self.cursor = self.conn.cursor()

    @staticmethod
    def log_action(user_id, action, symbol, quantity, price, action_date, total_amount, metadata=None):
        """
        Logs the action to the database using the new unified schema.
        
        :param user_id: int - The user's ID
        :param action: str - Transaction type: 'buy', 'sell', 'dividend', 'merger', etc.
        :param symbol: str - Stock symbol
        :param quantity: int - Number of shares
        :param price: float - Price per share
        :param action_date: date or datetime - Transaction date
        :param total_amount: float - Total transaction amount
        :param metadata: dict - Optional additional data (for dividends, mergers, etc.)
        """
        try:
            conn = psycopg2.connect(**DB_PARAMS)
            conn.autocommit = True
            cursor = conn.cursor()

            # Ensure action_date is properly formatted as date (not datetime)
            if isinstance(action_date, dt.datetime):
                formatted_date = action_date.date()
            elif isinstance(action_date, dt.date):
                formatted_date = action_date
            else:
                formatted_date = dt.date.today()

            # Convert metadata to JSON if provided
            metadata_json = None
            if metadata:
                metadata_json = json.dumps(metadata)

            # Insert into transaction_history table (new schema)
            cursor.execute(
                """
                INSERT INTO transaction_history 
                (user_id, transaction_type, symbol, quantity, price, amount, transaction_date, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (user_id, action, symbol, quantity, float(price), float(total_amount), 
                 formatted_date, metadata_json)
            )

            cursor.close()
            conn.close()

        except psycopg2.DatabaseError as e:
            print(f"Database Error logging action: {e}")
            raise
        except Exception as e:
            print(f"Unexpected error: {e}")
            raise

    def fetch_user_history(self, user_id, limit=None, transaction_type=None):
        """
        Return history entries for a given user from the new schema.
        
        :param user_id: int - User ID
        :param limit: int - Optional limit on number of records
        :param transaction_type: str - Optional filter by transaction type
        :return: list of transaction dictionaries
        """
        query = """
            SELECT transaction_date, transaction_type, symbol, quantity, price, amount, metadata, created_at
            FROM transaction_history 
            WHERE user_id=%s
        """
        params = [user_id]
        
        if transaction_type:
            query += " AND transaction_type = %s"
            params.append(transaction_type)
        
        query += " ORDER BY transaction_date DESC, created_at DESC"
        
        if limit:
            query += f" LIMIT {int(limit)}"
        
        self.cursor.execute(query, tuple(params))
        rows = self.cursor.fetchall()
        
        return [
            {
                "date": row[0].strftime("%Y-%m-%d") if isinstance(row[0], dt.date) else str(row[0]),
                "type": row[1],
                "symbol": row[2],
                "quantity": row[3],
                "price": float(row[4]) if row[4] else 0.0,
                "amount": float(row[5]) if row[5] else 0.0,
                "metadata": json.loads(row[6]) if row[6] else None,
                "created_at": row[7].strftime("%Y-%m-%d %H:%M:%S") if isinstance(row[7], dt.datetime) else str(row[7])
            }
            for row in rows
        ]

    def get_transaction_summary(self, user_id):
        """
        Get summary statistics for user's transactions.
        
        :param user_id: int - User ID
        :return: dict with summary statistics
        """
        self.cursor.execute(
            """
            SELECT 
                transaction_type,
                COUNT(*) as count,
                SUM(amount) as total_amount,
                SUM(quantity) as total_quantity
            FROM transaction_history
            WHERE user_id = %s
            GROUP BY transaction_type
            ORDER BY transaction_type
            """,
            (user_id,)
        )
        
        rows = self.cursor.fetchall()
        
        summary = {}
        for row in rows:
            summary[row[0]] = {
                'count': row[1],
                'total_amount': float(row[2]) if row[2] else 0.0,
                'total_quantity': row[3] if row[3] else 0
            }
        
        return summary

    def get_transactions_by_date_range(self, user_id, start_date, end_date):
        """
        Get transactions within a date range.
        
        :param user_id: int - User ID
        :param start_date: date - Start date
        :param end_date: date - End date
        :return: list of transactions
        """
        self.cursor.execute(
            """
            SELECT transaction_date, transaction_type, symbol, quantity, price, amount, metadata
            FROM transaction_history
            WHERE user_id = %s 
            AND transaction_date BETWEEN %s AND %s
            ORDER BY transaction_date DESC, created_at DESC
            """,
            (user_id, start_date, end_date)
        )
        
        rows = self.cursor.fetchall()
        
        return [
            {
                "date": row[0].strftime("%Y-%m-%d") if isinstance(row[0], dt.date) else str(row[0]),
                "type": row[1],
                "symbol": row[2],
                "quantity": row[3],
                "price": float(row[4]) if row[4] else 0.0,
                "amount": float(row[5]) if row[5] else 0.0,
                "metadata": json.loads(row[6]) if row[6] else None
            }
            for row in rows
        ]

    def get_transactions_by_symbol(self, user_id, symbol):
        """
        Get all transactions for a specific stock symbol.
        
        :param user_id: int - User ID
        :param symbol: str - Stock symbol
        :return: list of transactions
        """
        self.cursor.execute(
            """
            SELECT transaction_date, transaction_type, quantity, price, amount, metadata
            FROM transaction_history
            WHERE user_id = %s AND symbol = %s
            ORDER BY transaction_date DESC, created_at DESC
            """,
            (user_id, symbol)
        )
        
        rows = self.cursor.fetchall()
        
        return [
            {
                "date": row[0].strftime("%Y-%m-%d") if isinstance(row[0], dt.date) else str(row[0]),
                "type": row[1],
                "quantity": row[2],
                "price": float(row[3]) if row[3] else 0.0,
                "amount": float(row[4]) if row[4] else 0.0,
                "metadata": json.loads(row[5]) if row[5] else None
            }
            for row in rows
        ]

    def close(self):
        """Close database connection"""
        self.cursor.close()
        self.conn.close()

# Convenience function for backward compatibility
def log_action(username, action_type, symbol, details):
    """
    Legacy function for logging corporate actions (dividends, mergers, etc.)
    Maintains backward compatibility with existing code.
    
    :param username: str - Username (will be converted to user_id)
    :param action_type: str - 'dividend', 'merger', 'right_share', etc.
    :param symbol: str - Stock symbol
    :param details: dict - Additional details to store in metadata
    """
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cursor = conn.cursor()
        
        # Get user_id from username
        cursor.execute("SELECT uid FROM users WHERE username = %s", (username,))
        result = cursor.fetchone()
        
        if not result:
            print(f"Warning: User '{username}' not found")
            cursor.close()
            conn.close()
            return
        
        user_id = result[0]
        
        # Extract date from details or use today
        action_date = details.get('date', dt.date.today())
        if isinstance(action_date, str):
            action_date = dt.datetime.strptime(action_date, "%Y-%m-%d").date()
        
        # Determine quantity and amount based on action type
        quantity = details.get('quantity', 0)
        amount = 0.0
        
        if action_type == 'dividend':
            # For dividends, amount is the cash received
            amount = details.get('cash_received', 0.0)
        elif action_type == 'merger':
            # For mergers, use the quantity of new shares
            quantity = details.get('quantity', 0)
        
        # Insert the transaction
        cursor.execute(
            """
            INSERT INTO transaction_history 
            (user_id, transaction_type, symbol, quantity, price, amount, transaction_date, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (user_id, action_type, symbol, quantity, 0.0, amount, action_date, json.dumps(details))
        )
        
        conn.commit()
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error logging action: {e}")
        if conn:
            conn.rollback()
        raise