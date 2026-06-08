"""
Database module for the Taxi Bot.
Handles all database operations using aiosqlite.
"""
import aiosqlite
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from config import Config


class Database:
    """Database handler for taxi bot operations."""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DB_PATH

    async def init(self):
        """Initialize database tables."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    phone TEXT,
                    car_number TEXT,
                    is_driver BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS drivers (
                    driver_id INTEGER PRIMARY KEY,
                    user_id INTEGER UNIQUE,
                    phone TEXT,
                    car_number TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    message_id INTEGER,
                    order_type TEXT,
                    from_location TEXT,
                    to_location TEXT,
                    seats INTEGER DEFAULT 4,
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS balances (
                    user_id INTEGER PRIMARY KEY,
                    balance INTEGER DEFAULT 0,
                    passengers_count INTEGER DEFAULT 0,
                    total_spent INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    amount INTEGER,
                    transaction_type TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS group_settings (
                    chat_id INTEGER PRIMARY KEY,
                    default_location TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS contacts (
                    contact_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    passenger_id INTEGER,
                    driver_id INTEGER,
                    order_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS locations (
                    location_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE,
                    aliases TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS active_connections (
                    connection_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    passenger_id INTEGER,
                    driver_id INTEGER,
                    order_id INTEGER,
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS spam_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action_type TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.commit()

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

    async def add_user(
        self,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str = None,
    ):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            """,
                (user_id, username, first_name, last_name),
            )
            await db.commit()

    async def register_driver(self, user_id: int, phone: str, car_number: str):
        """Register a user as a taxi driver."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO users (user_id, is_driver, phone, car_number)
                VALUES (?, 1, ?, ?)
            """,
                (user_id, phone, car_number),
            )
            await db.execute(
                """
                INSERT OR REPLACE INTO drivers (user_id, phone, car_number)
                VALUES (?, ?, ?)
            """,
                (user_id, phone, car_number),
            )
            await db.execute(
                """
                INSERT OR IGNORE INTO balances (user_id, balance)
                VALUES (?, ?)
            """,
                (user_id, Config.DRIVER_BONUS),
            )
            await db.commit()

    async def get_driver(self, user_id: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM drivers WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

    async def get_balance(self, user_id: int) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT balance FROM balances WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                return row["balance"]
            return 0

    async def update_balance(self, user_id: int, amount: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE balances 
                SET balance = balance + ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """,
                (amount, user_id),
            )
            await db.commit()

    async def deduct_for_passenger(self, user_id: int):
        """Deduct fee from driver's balance for accepting a passenger."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE balances 
                SET balance = balance - ?, 
                    passengers_count = passengers_count + 1,
                    total_spent = total_spent + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """,
                (Config.PASSENGER_FEE, Config.PASSENGER_FEE, user_id),
            )
            await db.execute(
                """
                INSERT INTO transactions (user_id, amount, transaction_type, description)
                VALUES (?, ?, 'passenger_fee', 'Yo''lovchi qabul qilindi')
            """,
                (user_id, -Config.PASSENGER_FEE),
            )
            await db.commit()

    async def add_transaction(
        self, user_id: int, amount: int, tx_type: str, description: str
    ):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO transactions (user_id, amount, transaction_type, description)
                VALUES (?, ?, ?, ?)
            """,
                (user_id, amount, tx_type, description),
            )
            await db.commit()

    async def get_group_location(self, chat_id: int) -> Optional[str]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT default_location FROM group_settings WHERE chat_id = ?",
                (chat_id,),
            )
            row = await cursor.fetchone()
            if row:
                return row["default_location"]
            return None

    async def set_group_location(self, chat_id: int, location: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO group_settings (chat_id, default_location, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """,
                (chat_id, location),
            )
            await db.commit()

    async def create_order(
        self,
        user_id: int,
        chat_id: int,
        message_id: int,
        order_type: str,
        from_loc: str,
        to_loc: str,
        seats: int = 4,
    ) -> int:
        """Create a new order in the database."""
        async with aiosqlite.connect(self.db_path) as db:
            expires_at = datetime.now().replace(minute=datetime.now().minute + Config.ORDER_EXPIRY_MINUTES)
            cursor = await db.execute(
                """
                INSERT INTO orders 
                (user_id, chat_id, message_id, order_type, from_location, to_location, seats, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    user_id,
                    chat_id,
                    message_id,
                    order_type,
                    from_loc,
                    to_loc,
                    seats,
                    expires_at,
                ),
            )
            await db.commit()
            return cursor.lastrowid

    async def get_active_orders(self, chat_id: int) -> list:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM orders 
                WHERE chat_id = ? AND status = 'active' AND expires_at > CURRENT_TIMESTAMP
            """,
                (chat_id,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def close_order(self, order_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE orders SET status = 'closed' WHERE order_id = ?", (order_id,)
            )
            await db.commit()

    async def decrease_seats(self, order_id: int) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE orders SET seats = seats - 1 WHERE order_id = ?
            """,
                (order_id,),
            )
            await db.commit()
            cursor = await db.execute("SELECT seats FROM orders WHERE order_id = ?", (order_id,))
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def check_spam(self, user_id: int) -> bool:
        """Check if user has exceeded spam limit."""
        async with aiosqlite.connect(self.db_path) as db:
            two_min_ago = datetime.now() - timedelta(minutes=Config.SPAM_TIME_WINDOW_MINUTES)
            cursor = await db.execute(
                """
                SELECT COUNT(*) FROM spam_log 
                WHERE user_id = ? AND timestamp > ?
            """,
                (user_id, two_min_ago),
            )
            row = await cursor.fetchone()
            count = row[0] if row else 0
            return count < Config.SPAM_MAX_ATTEMPTS

    async def log_spam(self, user_id: int, action_type: str):
        """Log user action for spam detection."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO spam_log (user_id, action_type) VALUES (?, ?)",
                (user_id, action_type),
            )
            await db.commit()

    async def has_active_order(self, user_id: int, order_type: str) -> bool:
        """Check if user has an active order of specified type."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                SELECT COUNT(*) FROM orders 
                WHERE user_id = ? AND order_type = ? AND status = 'active'
            """,
                (user_id, order_type),
            )
            row = await cursor.fetchone()
            return row[0] > 0 if row else False

    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Get user statistics including balance and passenger count."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM balances WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return {"balance": 0, "passengers_count": 0, "total_spent": 0}

    async def get_all_stats(self) -> Dict[str, Any]:
        """Get overall system statistics."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            users_count = await db.execute_scalar("SELECT COUNT(*) FROM users")
            drivers_count = await db.execute_scalar(
                "SELECT COUNT(*) FROM drivers"
            )
            active_orders = await db.execute_scalar(
                "SELECT COUNT(*) FROM orders WHERE status = 'active'"
            )
            total_revenue = await db.execute_scalar(
                "SELECT COALESCE(SUM(total_spent), 0) FROM balances"
            )
            today_tx = await db.execute_scalar(
                """
                SELECT COUNT(*) FROM transactions 
                WHERE DATE(created_at) = DATE('now')
            """
            )
            return {
                "users": users_count,
                "drivers": drivers_count,
                "active_orders": active_orders,
                "total_revenue": total_revenue,
                "today_transactions": today_tx,
            }

    async def cleanup_expired_orders(self):
        """Mark expired orders as expired."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE orders SET status = 'expired' 
                WHERE expires_at < CURRENT_TIMESTAMP AND status = 'active'
            """
            )
            await db.commit()
