# database.py
import aiosqlite
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "anten_number.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id              INTEGER PRIMARY KEY,
                username        TEXT,
                full_name       TEXT,
                language        TEXT DEFAULT 'fa',
                balance         REAL DEFAULT 0,
                total_deposit   REAL DEFAULT 0,
                total_spent     REAL DEFAULT 0,
                orders_count    INTEGER DEFAULT 0,
                referral_code   TEXT UNIQUE,
                referred_by     INTEGER,
                referral_balance REAL DEFAULT 0,
                referral_count  INTEGER DEFAULT 0,
                is_banned       INTEGER DEFAULT 0,
                is_admin        INTEGER DEFAULT 0,
                created_at      REAL,
                last_active     REAL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER,
                service_type    TEXT,
                provider        TEXT,
                phone           TEXT,
                activation_id   TEXT,
                country         TEXT,
                price           REAL,
                status          TEXT DEFAULT 'pending',
                sms_code        TEXT,
                created_at      REAL,
                updated_at      REAL,
                completed_at    REAL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER,
                type            TEXT,
                amount          REAL,
                balance_before  REAL,
                balance_after   REAL,
                description     TEXT,
                order_id        INTEGER,
                payment_method  TEXT,
                payment_ref     TEXT,
                status          TEXT DEFAULT 'completed',
                created_at      REAL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS deposits (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER,
                amount          REAL,
                method          TEXT,
                status          TEXT DEFAULT 'pending',
                receipt         TEXT,
                admin_note      TEXT,
                created_at      REAL,
                reviewed_at     REAL,
                reviewed_by     INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id);
        """)
        try:
            await db.execute("ALTER TABLE users ADD COLUMN referral_paid INTEGER DEFAULT 0")
        except Exception:
            pass
        await db.commit()
        print("✅ دیتابیس آنتن نامبر آماده شد.")


# ==================== کاربران ====================

async def get_or_create_user(user_id: int, username: str = None, full_name: str = None, language: str = "fa"):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = await cursor.fetchone()
        now = time.time()

        if user:
            await db.execute(
                "UPDATE users SET username = ?, full_name = ?, last_active = ? WHERE id = ?",
                (username, full_name, now, user_id)
            )
            await db.commit()
            return dict(user)
        else:
            referral_code = f"ref{user_id}"
            await db.execute(
                """INSERT INTO users 
                   (id, username, full_name, language, referral_code, created_at, last_active)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, username, full_name, language, referral_code, now, now)
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            user = await cursor.fetchone()
            return dict(user)


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = await cursor.fetchone()
        return dict(user) if user else None


async def update_user_language(user_id: int, language: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET language = ? WHERE id = ?", (language, user_id))
        await db.commit()
async def update_balance(user_id: int, amount: float, tx_type: str, description: str = "", order_id: int = None):
    """تغییر موجودی با قفل — جلوگیری از دوبار خرج کردن"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("BEGIN IMMEDIATE")
        try:
            cursor = await db.execute("SELECT balance FROM users WHERE id = ?", (user_id,))
            row = await cursor.fetchone()
            if not row:
                await db.execute("ROLLBACK")
                return False

            balance_before = float(row["balance"])
            balance_after = balance_before + amount

            if balance_after < 0:
                await db.execute("ROLLBACK")
                return False

            await db.execute(
                "UPDATE users SET balance = ? WHERE id = ?",
                (balance_after, user_id)
            )

            if amount > 0 and tx_type == "deposit":
                await db.execute(
                    "UPDATE users SET total_deposit = total_deposit + ? WHERE id = ?",
                    (amount, user_id)
                )
            elif amount < 0 and tx_type == "order":
                await db.execute(
                    "UPDATE users SET total_spent = total_spent + ?, orders_count = orders_count + 1 WHERE id = ?",
                    (abs(amount), user_id)
                )

            await db.execute(
                """INSERT INTO transactions 
                   (user_id, type, amount, balance_before, balance_after, description, order_id, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, tx_type, amount, balance_before, balance_after, description, order_id, time.time())
            )
            await db.commit()
            return True
        except Exception:
            await db.execute("ROLLBACK")
            raise

async def get_balance(user_id: int) -> float:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT balance FROM users WHERE id = ?", (user_id,))
        row = await cursor.fetchone()
        return row[0] if row else 0.0


# ==================== سفارشات شماره ====================

async def create_number_order(
    user_id: int,
    service_type: str,
    provider: str,
    phone: str,
    activation_id: str,
    price: float,
    country: str = "any"
):
    now = time.time()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO orders 
               (user_id, service_type, provider, phone, activation_id, country, price, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting_sms', ?, ?)""",
            (user_id, service_type, provider, phone, activation_id, country, price, now, now)
        )
        await db.commit()
        return cursor.lastrowid


async def update_order_status(order_id: int, status: str, sms_code: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        now = time.time()
        if sms_code:
            await db.execute(
                "UPDATE orders SET status = ?, sms_code = ?, updated_at = ?, completed_at = ? WHERE id = ?",
                (status, sms_code, now, now, order_id)
            )
        else:
            await db.execute(
                "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, order_id)
            )
        await db.commit()


async def get_user_orders(user_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_user_transactions(user_id: int, limit: int = 15):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM transactions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ==================== رفرال ====================

async def set_referred_by(user_id: int, referrer_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT referred_by FROM users WHERE id = ?", (user_id,))
        row = await cursor.fetchone()
        if row and row[0] is None and user_id != referrer_id:
            await db.execute(
                "UPDATE users SET referred_by = ? WHERE id = ?",
                (referrer_id, user_id)
            )
            await db.commit()
            return True
        return False

async def give_referral_bonus(referrer_id: int, bonus_amount: float, referred_id: int) -> bool:
    if referrer_id == referred_id or bonus_amount <= 0:
        return False

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        try:
            cursor = await db.execute(
                "SELECT referred_by, referral_paid FROM users WHERE id = ?",
                (referred_id,)
            )
            row = await cursor.fetchone()
            if not row:
                await db.execute("ROLLBACK")
                return False

            referred_by, referral_paid = row[0], row[1]
            if referred_by != referrer_id or referral_paid:
                await db.execute("ROLLBACK")
                return False

            await db.execute(
                "UPDATE users SET referral_paid = 1 WHERE id = ?",
                (referred_id,)
            )

            await db.execute(
                """UPDATE users SET 
                   balance = balance + ?,
                   referral_balance = referral_balance + ?,
                   referral_count = referral_count + 1
                   WHERE id = ?""",
                (bonus_amount, bonus_amount, referrer_id)
            )

            cursor = await db.execute("SELECT balance FROM users WHERE id = ?", (referrer_id,))
            bal_row = await cursor.fetchone()
            balance_after = bal_row[0] if bal_row else bonus_amount
            balance_before = balance_after - bonus_amount

            await db.execute(
                """INSERT INTO transactions 
                   (user_id, type, amount, balance_before, balance_after, description, created_at)
                   VALUES (?, 'referral', ?, ?, ?, ?, ?)""",
                (referrer_id, bonus_amount, balance_before, balance_after,
                 f"پاداش دعوت کاربر {referred_id}", time.time())
            )
            await db.commit()
            return True
        except Exception:
            await db.execute("ROLLBACK")
            raise

async def get_referral_stats(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT referral_count, referral_balance, referral_code FROM users WHERE id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


# ==================== توابع ادمین پیشرفته ====================

async def set_ban_status(user_id: int, banned: bool) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned = ? WHERE id = ?", (1 if banned else 0, user_id))
        await db.commit()
        return True


async def get_order_by_id(order_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def refund_order(order_id: int, admin_id: int) -> bool:
    order = await get_order_by_id(order_id)
    if not order or order["status"] in ("refunded", "canceled", "cancelled"):
        return False

    success = await update_balance(
        user_id=order["user_id"],
        amount=float(order["price"]),
        tx_type="refund",
        description=f"بازگشت وجه سفارش #{order_id} توسط ادمین",
        order_id=order_id
    )
    if success:
        await update_order_status(order_id, "refunded")
    return success


async def get_waiting_sms_orders(limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM orders WHERE status = 'waiting_sms' ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in await cursor.fetchall()]


async def get_orders_by_status(status: str = None, limit: int = 15):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if status:
            cursor = await db.execute(
                "SELECT * FROM orders WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
            )
        return [dict(r) for r in await cursor.fetchall()]


async def get_global_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        users = (await (await db.execute("SELECT COUNT(*) FROM users")).fetchone())[0]
        banned = (await (await db.execute("SELECT COUNT(*) FROM users WHERE is_banned = 1")).fetchone())[0]
        orders = (await (await db.execute("SELECT COUNT(*) FROM orders")).fetchone())[0]
        waiting = (await (await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'waiting_sms'")).fetchone())[0]
        completed = (await (await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'completed'")).fetchone())[0]
        refunded = (await (await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'refunded'")).fetchone())[0]
        total_balance = (await (await db.execute("SELECT SUM(balance) FROM users")).fetchone())[0] or 0
        total_spent = (await (await db.execute("SELECT SUM(total_spent) FROM users")).fetchone())[0] or 0
        total_deposit = (await (await db.execute("SELECT SUM(total_deposit) FROM users")).fetchone())[0] or 0

        today_start = time.time() - (time.time() % 86400)
        orders_today = (await (await db.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at >= ?", (today_start,)
        )).fetchone())[0]
        revenue_today = (await (await db.execute(
            "SELECT COALESCE(SUM(price),0) FROM orders WHERE created_at >= ? AND status NOT IN ('refunded','canceled','cancelled')",
            (today_start,)
        )).fetchone())[0] or 0

        return {
            "users": users,
            "banned": banned,
            "orders": orders,
            "waiting": waiting,
            "completed": completed,
            "refunded": refunded,
            "total_balance": total_balance,
            "total_spent": total_spent,
            "total_deposit": total_deposit,
            "orders_today": orders_today,
            "revenue_today": revenue_today,
        }


async def get_top_users(by: str = "spent", limit: int = 10):
    """by: spent | deposit | referral | balance"""
    col_map = {
        "spent": "total_spent",
        "deposit": "total_deposit",
        "referral": "referral_count",
        "balance": "balance",
    }
    col = col_map.get(by, "total_spent")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            f"SELECT id, username, full_name, balance, total_spent, total_deposit, referral_count, orders_count "
            f"FROM users ORDER BY {col} DESC LIMIT ?",
            (limit,)
        )
        return [dict(r) for r in await cursor.fetchall()]


async def get_recent_transactions(limit: int = 15):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM transactions ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return [dict(r) for r in await cursor.fetchall()]


async def search_user(query: str):
    """جستجو با آیدی عددی یا یوزرنیم"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if query.isdigit():
            cursor = await db.execute("SELECT * FROM users WHERE id = ?", (int(query),))
            row = await cursor.fetchone()
            return dict(row) if row else None
        else:
            q = query.lstrip("@").lower()
            cursor = await db.execute(
                "SELECT * FROM users WHERE LOWER(username) = ? LIMIT 1", (q,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None


async def set_order_sms_code(order_id: int, sms_code: str):
    await update_order_status(order_id, "completed", sms_code=sms_code)
    return True