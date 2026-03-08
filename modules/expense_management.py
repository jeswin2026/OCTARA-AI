"""
Module 2: Expense Management Module
Multi-user aware — all queries scoped to a user_id.
"""

import sqlite3
from datetime import datetime

DB_PATH = 'database.db'


class ExpenseManager:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id

    def _get_connection(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def add_income(self, amount, source, date):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO income (user_id,amount,source,date) VALUES (?,?,?,?)',
                  (self.user_id, amount, source.strip(), date.strip()))
        conn.commit(); rid = c.lastrowid; conn.close(); return rid

    def get_all_income(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM income WHERE user_id=? ORDER BY date ASC', (self.user_id,))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def delete_income(self, income_id):
        conn = self._get_connection()
        conn.execute('DELETE FROM income WHERE id=? AND user_id=?', (income_id, self.user_id))
        conn.commit(); conn.close()

    def add_expense(self, amount, category, date, description='', payment_method='Cash'):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO expenses (user_id,amount,category,date,description,payment_method) VALUES (?,?,?,?,?,?)',
                  (self.user_id, amount, category.strip(), date.strip(), description.strip(), payment_method.strip()))
        conn.commit(); rid = c.lastrowid; conn.close(); return rid

    def get_all_expenses(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM expenses WHERE user_id=? ORDER BY date ASC', (self.user_id,))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def get_expenses_by_category(self, category):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM expenses WHERE user_id=? AND category=? ORDER BY date ASC', (self.user_id, category))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def get_expenses_by_date(self, date):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM expenses WHERE user_id=? AND date=? ORDER BY created_at ASC', (self.user_id, date))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def get_expenses_by_month(self, year_month):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM expenses WHERE user_id=? AND strftime('%Y-%m',date)=? ORDER BY date ASC",
                  (self.user_id, year_month))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def delete_expense(self, expense_id):
        conn = self._get_connection()
        conn.execute('DELETE FROM expenses WHERE id=? AND user_id=?', (expense_id, self.user_id))
        conn.commit(); conn.close()

    def get_profile(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM user_profile WHERE user_id=?', (self.user_id,))
        row = c.fetchone(); conn.close()
        if row: return dict(row)
        return {'user_id': self.user_id, 'name': '', 'email': '', 'currency': 'INR',
                'notify_overspend': 1, 'notify_daily': 1, 'notify_weekly': 1, 'notify_bill': 1, 'notify_ai': 1}

    def save_profile(self, name, email, currency, notify_overspend=1, notify_daily=1,
                     notify_weekly=1, notify_bill=1, notify_ai=1):
        conn = self._get_connection()
        conn.execute('''INSERT INTO user_profile (user_id,name,email,currency,notify_overspend,
            notify_daily,notify_weekly,notify_bill,notify_ai) VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET name=excluded.name,email=excluded.email,
            currency=excluded.currency,notify_overspend=excluded.notify_overspend,
            notify_daily=excluded.notify_daily,notify_weekly=excluded.notify_weekly,
            notify_bill=excluded.notify_bill,notify_ai=excluded.notify_ai''',
            (self.user_id, name, email, currency, notify_overspend, notify_daily,
             notify_weekly, notify_bill, notify_ai))
        conn.commit(); conn.close()

    def get_budget_settings(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM budget_settings WHERE user_id=?', (self.user_id,))
        rows = c.fetchall(); conn.close()
        return {dict(r)['category']: dict(r)['limit_amount'] for r in rows}

    def save_budget_setting(self, category, limit_amount):
        conn = self._get_connection()
        conn.execute('''INSERT INTO budget_settings (user_id,category,limit_amount) VALUES (?,?,?)
            ON CONFLICT(user_id,category) DO UPDATE SET limit_amount=excluded.limit_amount''',
            (self.user_id, category, limit_amount))
        conn.commit(); conn.close()

    def add_bill_reminder(self, title, amount, due_date, frequency='monthly', category='Other'):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('INSERT INTO bill_reminders (user_id,title,amount,due_date,frequency,category) VALUES (?,?,?,?,?,?)',
                  (self.user_id, title.strip(), amount, due_date.strip(), frequency, category))
        conn.commit(); rid = c.lastrowid; conn.close(); return rid

    def get_all_bill_reminders(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM bill_reminders WHERE user_id=? AND is_paid=0 ORDER BY due_date ASC', (self.user_id,))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def mark_bill_paid(self, bill_id):
        conn = self._get_connection()
        conn.execute('UPDATE bill_reminders SET is_paid=1 WHERE id=? AND user_id=?', (bill_id, self.user_id))
        conn.commit(); conn.close()

    def delete_bill_reminder(self, bill_id):
        conn = self._get_connection()
        conn.execute('DELETE FROM bill_reminders WHERE id=? AND user_id=?', (bill_id, self.user_id))
        conn.commit(); conn.close()

    def log_notification(self, notif_type, message, level='info'):
        conn = self._get_connection()
        conn.execute('INSERT INTO notification_logs (user_id,type,message,level,sent_at) VALUES (?,?,?,?,?)',
                     (self.user_id, notif_type, message, level, datetime.now().isoformat()))
        conn.commit(); conn.close()

    def get_notification_logs(self, limit=50):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM notification_logs WHERE user_id=? ORDER BY sent_at DESC LIMIT ?',
                  (self.user_id, limit))
        rows = [dict(r) for r in c.fetchall()]; conn.close(); return rows

    def acknowledge_notification(self, log_id):
        conn = self._get_connection()
        conn.execute('UPDATE notification_logs SET acknowledged=1 WHERE id=? AND user_id=?',
                     (log_id, self.user_id))
        conn.commit(); conn.close()

    def save_chat_message(self, role, content):
        conn = self._get_connection()
        conn.execute('INSERT INTO chat_history (user_id,role,content,created_at) VALUES (?,?,?,?)',
                     (self.user_id, role, content, datetime.now().isoformat()))
        conn.commit(); conn.close()

    def get_chat_history(self, limit=20):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM chat_history WHERE user_id=? ORDER BY created_at DESC LIMIT ?',
                  (self.user_id, limit))
        rows = [dict(r) for r in c.fetchall()]; conn.close()
        return list(reversed(rows))

    def clear_chat_history(self):
        conn = self._get_connection()
        conn.execute('DELETE FROM chat_history WHERE user_id=?', (self.user_id,))
        conn.commit(); conn.close()
