"""
One-time database migration script.
Run this ONCE from your project folder:  python migrate_db.py
It safely adds all new tables/columns without deleting existing data.
"""

import sqlite3
import os

DB_PATH = 'database.db'

def migrate():
    if not os.path.exists(DB_PATH):
        print(f"[INFO] No existing database found — will be created fresh when app starts.")
        print("[INFO] Just run: python app.py")
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    print("[1/9] Creating 'users' table if missing...")
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    print("[2/9] Adding 'user_id' to income table if missing...")
    try:
        c.execute("ALTER TABLE income ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        print("      -> Added user_id column to income.")
    except sqlite3.OperationalError:
        print("      -> Already exists, skipping.")

    print("[3/9] Adding 'user_id' to expenses table if missing...")
    try:
        c.execute("ALTER TABLE expenses ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        print("      -> Added user_id column to expenses.")
    except sqlite3.OperationalError:
        print("      -> Already exists, skipping.")

    print("[4/9] Recreating user_profile with user_id primary key...")
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_profile'")
    if c.fetchone():
        # Check if it uses id=1 style (old) or user_id style (new)
        c.execute("PRAGMA table_info(user_profile)")
        cols = [row[1] for row in c.fetchall()]
        if 'user_id' not in cols:
            # Rename old table, create new one, migrate data
            c.execute("ALTER TABLE user_profile RENAME TO user_profile_old")
            c.execute('''CREATE TABLE user_profile (
                user_id INTEGER PRIMARY KEY,
                name TEXT DEFAULT '',
                email TEXT DEFAULT '',
                currency TEXT DEFAULT 'INR',
                notify_overspend INTEGER DEFAULT 1,
                notify_daily INTEGER DEFAULT 1,
                notify_weekly INTEGER DEFAULT 1,
                notify_bill INTEGER DEFAULT 1,
                notify_ai INTEGER DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''')
            c.execute('''INSERT OR IGNORE INTO user_profile
                (user_id, name, email, currency, notify_overspend, notify_daily,
                 notify_weekly, notify_bill, notify_ai)
                SELECT id, name, email, currency, notify_overspend, notify_daily,
                 notify_weekly, notify_bill, notify_ai FROM user_profile_old''')
            c.execute("DROP TABLE user_profile_old")
            print("      -> Migrated user_profile to new schema.")
        else:
            print("      -> Already new schema, skipping.")
    else:
        c.execute('''CREATE TABLE user_profile (
            user_id INTEGER PRIMARY KEY,
            name TEXT DEFAULT '',
            email TEXT DEFAULT '',
            currency TEXT DEFAULT 'INR',
            notify_overspend INTEGER DEFAULT 1,
            notify_daily INTEGER DEFAULT 1,
            notify_weekly INTEGER DEFAULT 1,
            notify_bill INTEGER DEFAULT 1,
            notify_ai INTEGER DEFAULT 1,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        print("      -> Created fresh user_profile table.")

    print("[5/9] Recreating budget_settings with user_id + unique constraint...")
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='budget_settings'")
    if c.fetchone():
        c.execute("PRAGMA table_info(budget_settings)")
        cols = [row[1] for row in c.fetchall()]
        if 'user_id' not in cols:
            c.execute("ALTER TABLE budget_settings RENAME TO budget_settings_old")
            c.execute('''CREATE TABLE budget_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                category TEXT NOT NULL,
                limit_amount REAL NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category)
            )''')
            c.execute('''INSERT OR IGNORE INTO budget_settings (user_id, category, limit_amount)
                SELECT 1, category, limit_amount FROM budget_settings_old''')
            c.execute("DROP TABLE budget_settings_old")
            print("      -> Migrated budget_settings.")
        else:
            print("      -> Already new schema, skipping.")
    else:
        c.execute('''CREATE TABLE budget_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1,
            category TEXT NOT NULL,
            limit_amount REAL NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, category)
        )''')
        print("      -> Created fresh budget_settings table.")

    print("[6/9] Adding 'user_id' to bill_reminders if missing...")
    try:
        c.execute("ALTER TABLE bill_reminders ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        print("      -> Added user_id to bill_reminders.")
    except sqlite3.OperationalError:
        print("      -> Already exists, skipping.")

    print("[7/9] Adding 'user_id' to notification_logs if missing...")
    try:
        c.execute("ALTER TABLE notification_logs ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        print("      -> Added user_id to notification_logs.")
    except sqlite3.OperationalError:
        print("      -> Already exists, skipping.")

    print("[8/9] Adding 'user_id' to chat_history if missing...")
    try:
        c.execute("ALTER TABLE chat_history ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        print("      -> Added user_id to chat_history.")
    except sqlite3.OperationalError:
        print("      -> Already exists, skipping.")

    print("[9/9] Creating missing tables (bill_reminders, notification_logs, chat_history)...")
    c.execute('''CREATE TABLE IF NOT EXISTS bill_reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        due_date TEXT NOT NULL,
        frequency TEXT DEFAULT 'monthly',
        category TEXT DEFAULT 'Other',
        is_paid INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        type TEXT NOT NULL,
        message TEXT NOT NULL,
        level TEXT DEFAULT 'info',
        acknowledged INTEGER DEFAULT 0,
        sent_at TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')

    conn.commit()
    conn.close()

    print("\n✅ Migration complete! Your existing data has been preserved.")
    print("   All old income/expenses/settings are assigned to user_id=1.")
    print("   Now run:  python app.py")
    print("   Then register a new account at http://localhost:5000/register\n")

if __name__ == '__main__':
    migrate()
