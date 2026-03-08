"""
AI Budget Advisor - Main Flask Application
With user authentication (register/login/logout) and per-user data isolation.
Currency default: INR (₹)
"""

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, jsonify, session)
from modules.user_input import (
    validate_income_input, validate_expense_input,
    validate_profile_input, validate_budget_settings, validate_bill_reminder,
    validate_register_input, validate_login_input,
    VALID_CATEGORIES, VALID_PAYMENT_METHODS, VALID_CURRENCIES
)
from modules.expense_management import ExpenseManager
from modules.budget_analysis import BudgetAnalyzer
from modules.report_generation import ReportGenerator
from modules.notification_management import NotificationManager
import sqlite3
import os
import json
import hashlib
import secrets
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'budget_advisor_secret_2024_inr')

CURRENCY_SYMBOL = {'INR': '₹', 'USD': '$', 'EUR': '€', 'GBP': '£',
                   'CAD': 'CA$', 'AUD': 'A$', 'JPY': '¥', 'Other': '¤'}


# ─── DB Init ───────────────────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Income — multi-user
    c.execute('''CREATE TABLE IF NOT EXISTS income (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        amount REAL NOT NULL,
        source TEXT NOT NULL,
        date TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # Expenses — multi-user
    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        date TEXT NOT NULL,
        description TEXT,
        payment_method TEXT DEFAULT 'Cash',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # User profile — one per user
    c.execute('''CREATE TABLE IF NOT EXISTS user_profile (
        user_id INTEGER PRIMARY KEY,
        name TEXT DEFAULT '',
        email TEXT DEFAULT '',
        currency TEXT DEFAULT 'INR',
        notify_overspend INTEGER DEFAULT 1,
        notify_daily INTEGER DEFAULT 1,
        notify_weekly INTEGER DEFAULT 1,
        notify_bill INTEGER DEFAULT 1,
        notify_ai INTEGER DEFAULT 1,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # Budget settings — per user + category (unique pair)
    c.execute('''CREATE TABLE IF NOT EXISTS budget_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        category TEXT NOT NULL,
        limit_amount REAL NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, category),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS bill_reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        due_date TEXT NOT NULL,
        frequency TEXT DEFAULT 'monthly',
        category TEXT DEFAULT 'Other',
        is_paid INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        type TEXT NOT NULL,
        message TEXT NOT NULL,
        level TEXT DEFAULT 'info',
        acknowledged INTEGER DEFAULT 0,
        sent_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 1,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    conn.commit()
    conn.close()


init_db()


# ─── Auth Helpers ──────────────────────────────────────────────────────────────

def hash_password(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def current_user_id() -> int:
    return session.get('user_id', 0)


def get_currency_symbol() -> str:
    uid = current_user_id()
    if not uid:
        return '₹'
    mgr = ExpenseManager(uid)
    profile = mgr.get_profile()
    return CURRENCY_SYMBOL.get(profile.get('currency', 'INR'), '₹')


# ─── Context Helper ────────────────────────────────────────────────────────────

def get_full_context(user_id: int):
    manager  = ExpenseManager(user_id)
    analyzer = BudgetAnalyzer()
    reporter = ReportGenerator()
    notifier = NotificationManager()

    all_income   = manager.get_all_income()
    all_expenses = manager.get_all_expenses()
    profile      = manager.get_profile()
    budget_settings  = manager.get_budget_settings()
    bill_reminders   = manager.get_all_bill_reminders()

    total_income   = analyzer.calculate_total_income(all_income)
    total_expenses = analyzer.calculate_total_expenses(all_expenses)
    savings        = analyzer.calculate_savings(total_income, total_expenses)
    category_breakdown  = analyzer.get_category_breakdown(all_expenses)
    recommendations     = analyzer.get_recommendations(total_income, total_expenses, category_breakdown)
    spending_patterns   = analyzer.detect_spending_patterns(all_expenses)
    savings_suggestions = analyzer.get_savings_suggestions(total_income, category_breakdown)
    prediction          = analyzer.predict_monthly_spending(all_expenses)
    today_spending      = analyzer.get_todays_spending(all_expenses)
    month_spending      = analyzer.get_this_month_spending(all_expenses)

    report = reporter.generate_summary_report(total_income, total_expenses, savings, category_breakdown)

    alerts = notifier.compile_all_notifications(
        total_income, total_expenses, category_breakdown,
        all_expenses, all_income, bill_reminders, budget_settings, profile
    )

    daily_summary  = notifier.get_daily_summary(all_expenses, total_income)
    weekly_report  = notifier.get_weekly_report(all_expenses, all_income)
    monthly_report = notifier.get_monthly_report(all_expenses, all_income)

    currency_symbol = CURRENCY_SYMBOL.get(profile.get('currency', 'INR'), '₹')

    return dict(
        total_income=total_income, total_expenses=total_expenses,
        savings=savings, category_breakdown=category_breakdown,
        recommendations=recommendations, spending_patterns=spending_patterns,
        savings_suggestions=savings_suggestions, prediction=prediction,
        today_spending=today_spending, month_spending=month_spending,
        report=report, alerts=alerts, daily_summary=daily_summary,
        weekly_report=weekly_report, monthly_report=monthly_report,
        recent_expenses=all_expenses[-10:][::-1],
        recent_income=all_income[-5:][::-1],
        profile=profile, budget_settings=budget_settings,
        bill_reminders=bill_reminders,
        categories=VALID_CATEGORIES,
        payment_methods=VALID_PAYMENT_METHODS,
        currencies=VALID_CURRENCIES,
        currency_symbol=currency_symbol,
        session_username=session.get('username', ''),
    )


# ─── Auth Routes ───────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')
        is_valid, err = validate_register_input(username, password, confirm)
        if not is_valid:
            flash(err, 'error')
            return render_template('register.html')
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('SELECT id FROM users WHERE username=?', (username,))
        if c.fetchone():
            conn.close()
            flash('Username already taken. Please choose another.', 'error')
            return render_template('register.html')
        salt = secrets.token_hex(16)
        pw_hash = hash_password(password, salt)
        c.execute('INSERT INTO users (username, password_hash, salt) VALUES (?,?,?)',
                  (username, pw_hash, salt))
        conn.commit()
        user_id = c.lastrowid
        conn.close()
        # Create default profile
        mgr = ExpenseManager(user_id)
        mgr.save_profile(username, '', 'INR')
        session['user_id'] = user_id
        session['username'] = username
        flash(f'Welcome, {username}! Your account has been created.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        is_valid, err = validate_login_input(username, password)
        if not is_valid:
            flash(err, 'error')
            return render_template('login.html')
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('SELECT id, password_hash, salt FROM users WHERE username=?', (username,))
        row = c.fetchone()
        conn.close()
        if not row or hash_password(password, row[2]) != row[1]:
            flash('Invalid username or password.', 'error')
            return render_template('login.html')
        session['user_id'] = row[0]
        session['username'] = username
        flash(f'Welcome back, {username}!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─── Main Routes ───────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return redirect(url_for('login'))


@app.route('/home')
@login_required
def home():
    uid      = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()
    notifier = NotificationManager()

    all_income   = manager.get_all_income()
    all_expenses = manager.get_all_expenses()
    profile      = manager.get_profile()
    budget_settings = manager.get_budget_settings()
    bill_reminders  = manager.get_all_bill_reminders()

    total_income   = analyzer.calculate_total_income(all_income)
    total_expenses = analyzer.calculate_total_expenses(all_expenses)
    savings        = analyzer.calculate_savings(total_income, total_expenses)
    category_breakdown = analyzer.get_category_breakdown(all_expenses)
    month_spending     = analyzer.get_this_month_spending(all_expenses)

    alerts = notifier.compile_all_notifications(
        total_income, total_expenses, category_breakdown,
        all_expenses, all_income, bill_reminders, budget_settings, profile
    )

    cs = CURRENCY_SYMBOL.get(profile.get('currency', 'INR'), '₹')

    return render_template('home.html',
        session_username=session.get('username', ''),
        profile=profile,
        total_income=total_income,
        total_expenses=total_expenses,
        savings=savings,
        month_spending=month_spending,
        alerts=alerts,
        currencies=VALID_CURRENCIES,
        currency_symbol=cs,
        currency_symbols=CURRENCY_SYMBOL,
    )


@app.route('/set-currency', methods=['POST'])
@login_required
def set_currency():
    currency = request.form.get('currency', 'INR')
    manager  = ExpenseManager(current_user_id())
    profile  = manager.get_profile()
    manager.save_profile(
        profile.get('name', ''),
        profile.get('email', ''),
        currency,
        notify_overspend=profile.get('notify_overspend', 1),
        notify_daily=profile.get('notify_daily', 1),
        notify_weekly=profile.get('notify_weekly', 1),
        notify_bill=profile.get('notify_bill', 1),
        notify_ai=profile.get('notify_ai', 1),
    )
    flash(f'Currency updated to {currency}!', 'success')
    return redirect(url_for('home'))


@app.route('/dashboard')
@login_required
def dashboard():
    ctx = get_full_context(current_user_id())
    return render_template('dashboard.html', **ctx)


@app.route('/add-income', methods=['GET', 'POST'])
@login_required
def add_income():
    cs = get_currency_symbol()
    if request.method == 'POST':
        amount = request.form.get('amount')
        source = request.form.get('source')
        date   = request.form.get('date')
        is_valid, error_msg = validate_income_input(amount, source, date)
        if not is_valid:
            flash(error_msg, 'error')
            return render_template('add_income.html', currency_symbol=cs)
        ExpenseManager(current_user_id()).add_income(float(amount), source, date)
        flash('Income added successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('add_income.html', currency_symbol=cs)


@app.route('/add-expense', methods=['GET', 'POST'])
@login_required
def add_expense():
    cs = get_currency_symbol()
    if request.method == 'POST':
        amount         = request.form.get('amount')
        category       = request.form.get('category')
        date           = request.form.get('date')
        description    = request.form.get('description', '')
        payment_method = request.form.get('payment_method', 'Cash')
        is_valid, error_msg = validate_expense_input(amount, category, date)
        if not is_valid:
            flash(error_msg, 'error')
            return render_template('add_expense.html', categories=VALID_CATEGORIES,
                                   payment_methods=VALID_PAYMENT_METHODS, currency_symbol=cs)
        ExpenseManager(current_user_id()).add_expense(
            float(amount), category, date, description, payment_method)
        flash('Expense recorded successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('add_expense.html', categories=VALID_CATEGORIES,
                           payment_methods=VALID_PAYMENT_METHODS, currency_symbol=cs)


@app.route('/delete-expense/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    ExpenseManager(current_user_id()).delete_expense(expense_id)
    flash('Expense deleted.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/delete-income/<int:income_id>', methods=['POST'])
@login_required
def delete_income(income_id):
    ExpenseManager(current_user_id()).delete_income(income_id)
    flash('Income record deleted.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    manager = ExpenseManager(current_user_id())
    if request.method == 'POST':
        name     = request.form.get('name', '')
        email    = request.form.get('email', '')
        currency = request.form.get('currency', 'INR')
        is_valid, err = validate_profile_input(name, email, currency)
        if not is_valid:
            flash(err, 'error')
        else:
            manager.save_profile(
                name, email, currency,
                notify_overspend=int(request.form.get('notify_overspend', 0)),
                notify_daily=int(request.form.get('notify_daily', 0)),
                notify_weekly=int(request.form.get('notify_weekly', 0)),
                notify_bill=int(request.form.get('notify_bill', 0)),
                notify_ai=int(request.form.get('notify_ai', 0)),
            )
            flash('Profile saved!', 'success')
            return redirect(url_for('profile'))
    return render_template('profile.html',
                           profile=manager.get_profile(),
                           currencies=VALID_CURRENCIES,
                           currency_symbol=get_currency_symbol(),
                           session_username=session.get('username', ''))


@app.route('/budget-settings', methods=['GET', 'POST'])
@login_required
def budget_settings():
    manager = ExpenseManager(current_user_id())
    cs = get_currency_symbol()
    if request.method == 'POST':
        category_limits = {}
        for cat in VALID_CATEGORIES:
            val = request.form.get(f'limit_{cat}', '').strip()
            if val:
                category_limits[cat] = val
        monthly = request.form.get('monthly_limit', '0')
        is_valid, err = validate_budget_settings(monthly or '999999', category_limits)
        if not is_valid:
            flash(err, 'error')
        else:
            for cat, val in category_limits.items():
                if val:
                    manager.save_budget_setting(cat, float(val))
            if monthly and float(monthly) > 0:
                manager.save_budget_setting('_monthly_total', float(monthly))
            flash('Budget settings saved!', 'success')
            return redirect(url_for('budget_settings'))
    return render_template('budget_settings.html',
                           categories=VALID_CATEGORIES,
                           budget_settings=manager.get_budget_settings(),
                           currency_symbol=cs)


@app.route('/bills', methods=['GET', 'POST'])
@login_required
def bills():
    manager = ExpenseManager(current_user_id())
    cs = get_currency_symbol()
    if request.method == 'POST':
        title     = request.form.get('title', '')
        amount    = request.form.get('amount', '')
        due_date  = request.form.get('due_date', '')
        frequency = request.form.get('frequency', 'monthly')
        category  = request.form.get('category', 'Other')
        is_valid, err = validate_bill_reminder(title, amount, due_date, frequency)
        if not is_valid:
            flash(err, 'error')
        else:
            manager.add_bill_reminder(title, float(amount), due_date, frequency, category)
            flash('Bill reminder added!', 'success')
            return redirect(url_for('bills'))
    return render_template('bills.html',
                           bills=manager.get_all_bill_reminders(),
                           categories=VALID_CATEGORIES,
                           currency_symbol=cs)


@app.route('/bills/paid/<int:bill_id>', methods=['POST'])
@login_required
def mark_bill_paid(bill_id):
    ExpenseManager(current_user_id()).mark_bill_paid(bill_id)
    flash('Bill marked as paid!', 'success')
    return redirect(url_for('bills'))


@app.route('/bills/delete/<int:bill_id>', methods=['POST'])
@login_required
def delete_bill(bill_id):
    ExpenseManager(current_user_id()).delete_bill_reminder(bill_id)
    flash('Bill reminder deleted.', 'success')
    return redirect(url_for('bills'))


@app.route('/notifications')
@login_required
def notifications():
    manager = ExpenseManager(current_user_id())
    logs = manager.get_notification_logs(100)
    return render_template('notifications.html', logs=logs,
                           currency_symbol=get_currency_symbol(),
                           session_username=session.get('username', ''))


@app.route('/notifications/acknowledge/<int:log_id>', methods=['POST'])
@login_required
def acknowledge_notification(log_id):
    ExpenseManager(current_user_id()).acknowledge_notification(log_id)
    return jsonify({'status': 'ok'})


@app.route('/analytics')
@login_required
def analytics():
    uid = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()
    all_expenses = manager.get_all_expenses()
    all_income   = manager.get_all_income()
    total_income       = analyzer.calculate_total_income(all_income)
    total_expenses     = analyzer.calculate_total_expenses(all_expenses)
    category_breakdown = analyzer.get_category_breakdown(all_expenses)
    daily_spending     = analyzer.get_daily_spending(all_expenses)
    monthly_spending   = analyzer.get_monthly_spending(all_expenses)
    prediction         = analyzer.predict_monthly_spending(all_expenses)
    savings_suggestions = analyzer.get_savings_suggestions(total_income, category_breakdown)
    cs = get_currency_symbol()
    return render_template('analytics.html',
                           daily_spending=daily_spending,
                           monthly_spending=monthly_spending,
                           category_breakdown=category_breakdown,
                           prediction=prediction,
                           savings_suggestions=savings_suggestions,
                           total_income=total_income,
                           total_expenses=total_expenses,
                           currency_symbol=cs,
                           session_username=session.get('username', ''))


@app.route('/data-explorer')
@login_required
def data_explorer():
    uid      = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()
    notifier = NotificationManager()

    all_income   = manager.get_all_income()
    all_expenses = manager.get_all_expenses()
    profile      = manager.get_profile()
    budget_settings  = manager.get_budget_settings()
    notif_logs   = manager.get_notification_logs(200)

    total_income   = analyzer.calculate_total_income(all_income)
    total_expenses = analyzer.calculate_total_expenses(all_expenses)
    savings        = analyzer.calculate_savings(total_income, total_expenses)
    category_breakdown  = analyzer.get_category_breakdown(all_expenses)
    monthly_spending    = analyzer.get_monthly_spending(all_expenses)
    prediction          = analyzer.predict_monthly_spending(all_expenses)
    spending_patterns   = analyzer.detect_spending_patterns(all_expenses)
    savings_suggestions = analyzer.get_savings_suggestions(total_income, category_breakdown)
    today_spending      = analyzer.get_todays_spending(all_expenses)
    month_spending      = analyzer.get_this_month_spending(all_expenses)

    # Week spending
    from datetime import timedelta
    now = datetime.now()
    week_start = (now - timedelta(days=now.weekday())).strftime('%Y-%m-%d')
    today_str  = now.strftime('%Y-%m-%d')
    week_spending = round(sum(
        r['amount'] for r in all_expenses if week_start <= r['date'] <= today_str
    ), 2)

    # Monthly category spending (current month)
    month_prefix = now.strftime('%Y-%m')
    from collections import defaultdict
    monthly_cat_spending = defaultdict(float)
    for r in all_expenses:
        if r['date'].startswith(month_prefix):
            monthly_cat_spending[r['category']] += r['amount']

    # Savings rate
    savings_rate = round((savings / total_income * 100) if total_income > 0 else 0, 1)

    # Chronological transaction history (income + expenses merged)
    transaction_history = []
    for r in all_income:
        transaction_history.append({
            'type': 'income', 'date': r['date'], 'label': r['source'],
            'amount': r['amount'], 'description': '', 'payment_method': '',
            'created_at': r.get('created_at', '')
        })
    for r in all_expenses:
        transaction_history.append({
            'type': 'expense', 'date': r['date'], 'label': r['category'],
            'amount': r['amount'], 'description': r.get('description', ''),
            'payment_method': r.get('payment_method', ''),
            'created_at': r.get('created_at', '')
        })
    transaction_history.sort(key=lambda x: (x['date'], x['created_at']), reverse=True)

    # Unique months for filters
    income_months  = sorted(set(r['date'][:7] for r in all_income), reverse=True)
    expense_months = sorted(set(r['date'][:7] for r in all_expenses), reverse=True)
    notif_types    = sorted(set(l['type'] for l in notif_logs))

    # Category colour map
    cat_colors = {
        'Housing':'#6366f1','Food & Dining':'#10b981','Transportation':'#f59e0b',
        'Healthcare':'#ef4444','Entertainment':'#8b5cf6','Shopping':'#3b82f6',
        'Education':'#ec4899','Utilities':'#14b8a6','Savings & Investment':'#059669','Other':'#94a3b8'
    }

    cs = CURRENCY_SYMBOL.get(profile.get('currency', 'INR'), '₹')

    return render_template('data_explorer.html',
        profile=profile, session_username=session.get('username',''),
        currency_symbol=cs,
        all_income=all_income, all_expenses=all_expenses,
        income_count=len(all_income), expense_count=len(all_expenses),
        total_income=total_income, total_expenses=total_expenses, savings=savings,
        category_breakdown=category_breakdown, monthly_spending=monthly_spending,
        prediction=prediction, spending_patterns=spending_patterns,
        savings_suggestions=savings_suggestions,
        today_spending=today_spending, week_spending=week_spending,
        month_spending=month_spending, savings_rate=savings_rate,
        monthly_cat_spending=dict(monthly_cat_spending),
        budget_settings=budget_settings,
        transaction_history=transaction_history,
        income_months=income_months, expense_months=expense_months,
        notif_logs=notif_logs, notif_types=notif_types,
        cat_colors=cat_colors,
        categories=VALID_CATEGORIES, payment_methods=VALID_PAYMENT_METHODS,
    )


@app.route('/chat')
@login_required
def chat():
    manager = ExpenseManager(current_user_id())
    history = manager.get_chat_history(30)
    return render_template('chat.html', history=history,
                           currency_symbol=get_currency_symbol(),
                           session_username=session.get('username', ''))


@app.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    data    = request.get_json()
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'error': 'Empty message'}), 400

    uid      = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()

    all_income   = manager.get_all_income()
    all_expenses = manager.get_all_expenses()
    total_income   = analyzer.calculate_total_income(all_income)
    total_expenses = analyzer.calculate_total_expenses(all_expenses)
    savings        = analyzer.calculate_savings(total_income, total_expenses)
    category_breakdown  = analyzer.get_category_breakdown(all_expenses)
    patterns            = analyzer.detect_spending_patterns(all_expenses)
    predictions         = analyzer.predict_monthly_spending(all_expenses)
    savings_suggestions = analyzer.get_savings_suggestions(total_income, category_breakdown)

    profile  = manager.get_profile()
    currency = profile.get('currency', 'INR')
    cs       = CURRENCY_SYMBOL.get(currency, '₹')

    system_prompt = f"""You are an AI personal finance advisor integrated into a budget tracking app.
You have access to the user's real financial data (currency: {currency}, symbol: {cs}):

- Total Income: {cs}{total_income:,.2f}
- Total Expenses: {cs}{total_expenses:,.2f}
- Net Savings: {cs}{savings:,.2f}
- Savings Rate: {(savings/total_income*100) if total_income > 0 else 0:.1f}%
- Spending by Category: {json.dumps(category_breakdown, indent=2)}
- Spending Patterns: {chr(10).join(patterns)}
- Month Prediction: {json.dumps(predictions, indent=2)}
- AI Savings Suggestions: {chr(10).join(savings_suggestions)}
- User Currency: {currency}

Be conversational, friendly, and specific with numbers. Use {cs} symbol for amounts.
Answer questions about budget, spending habits, savings, and financial advice.
Keep answers concise (2-4 sentences) unless asked for detail.
Do not make up data not provided above."""

    history  = manager.get_chat_history(10)
    messages = [{'role': h['role'], 'content': h['content']} for h in history]
    messages.append({'role': 'user', 'content': message})
    manager.save_chat_message('user', message)

    import urllib.request
    payload = json.dumps({
        'model': 'claude-sonnet-4-20250514',
        'max_tokens': 1000,
        'system': system_prompt,
        'messages': messages
    }).encode('utf-8')

    req = urllib.request.Request(
        'https://api.anthropic.com/v1/messages',
        data=payload,
        headers={
            'Content-Type': 'application/json',
            'x-api-key': os.environ.get('ANTHROPIC_API_KEY', ''),
            'anthropic-version': '2023-06-01'
        },
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode('utf-8'))
            reply = result['content'][0]['text']
    except Exception as e:
        reply = f"I'm having trouble connecting right now. Please try again. (Error: {str(e)[:80]})"

    manager.save_chat_message('assistant', reply)
    manager.log_notification('chat', f'User asked: {message[:100]}', 'info')
    return jsonify({'reply': reply})


@app.route('/api/chat/clear', methods=['POST'])
@login_required
def clear_chat():
    ExpenseManager(current_user_id()).clear_chat_history()
    return jsonify({'status': 'ok'})


@app.route('/api/chart-data')
@login_required
def chart_data():
    uid = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()
    all_expenses = manager.get_all_expenses()
    all_income   = manager.get_all_income()
    category_breakdown = analyzer.get_category_breakdown(all_expenses)
    total_income       = analyzer.calculate_total_income(all_income)
    total_expenses     = analyzer.calculate_total_expenses(all_expenses)
    daily_spending     = analyzer.get_daily_spending(all_expenses)
    monthly_spending   = analyzer.get_monthly_spending(all_expenses)
    return jsonify({
        'categories':      list(category_breakdown.keys()),
        'amounts':         list(category_breakdown.values()),
        'total_income':    total_income,
        'total_expenses':  total_expenses,
        'savings':         total_income - total_expenses,
        'daily_dates':     list(daily_spending.keys())[-14:],
        'daily_amounts':   list(daily_spending.values())[-14:],
        'monthly_labels':  list(monthly_spending.keys()),
        'monthly_amounts': list(monthly_spending.values()),
    })


@app.route('/api/notifications')
@login_required
def api_notifications():
    uid = current_user_id()
    manager  = ExpenseManager(uid)
    analyzer = BudgetAnalyzer()
    notifier = NotificationManager()
    all_income   = manager.get_all_income()
    all_expenses = manager.get_all_expenses()
    total_income       = analyzer.calculate_total_income(all_income)
    total_expenses     = analyzer.calculate_total_expenses(all_expenses)
    category_breakdown = analyzer.get_category_breakdown(all_expenses)
    profile        = manager.get_profile()
    budget_settings = manager.get_budget_settings()
    bill_reminders  = manager.get_all_bill_reminders()
    alerts = notifier.compile_all_notifications(
        total_income, total_expenses, category_breakdown,
        all_expenses, all_income, bill_reminders, budget_settings, profile
    )
    critical = sum(1 for a in alerts if a.get('level') == 'critical')
    warning  = sum(1 for a in alerts if a.get('level') == 'warning')
    return jsonify({'total': len(alerts), 'critical': critical, 'warning': warning, 'alerts': alerts})



@app.context_processor
def inject_now():
    return {"now": datetime.now(), "now_date": datetime.now().strftime("%Y-%m-%d")}


if __name__ == '__main__':
    app.run(debug=True, port=5000)
