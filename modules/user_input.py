"""
Module 1: User Data Input Module
Handles validation of all user-submitted financial data + auth.
"""

import re
from datetime import datetime

VALID_CATEGORIES = [
    'Housing', 'Food & Dining', 'Transportation', 'Healthcare',
    'Entertainment', 'Shopping', 'Education', 'Utilities',
    'Savings & Investment', 'Other'
]

VALID_PAYMENT_METHODS = ['Cash', 'Credit Card', 'Debit Card', 'Bank Transfer', 'UPI', 'Other']
VALID_CURRENCIES = ['INR', 'USD', 'EUR', 'GBP', 'CAD', 'AUD', 'JPY', 'Other']


def validate_register_input(username, password, confirm_password):
    if not username or not username.strip():
        return False, "Username is required."
    if not re.match(r'^[A-Za-z ]+$', username.strip()):
        return False, "Username must contain only letters and spaces."
    if len(username.strip()) < 2 or len(username.strip()) > 50:
        return False, "Username must be 2–50 characters."
    if not password:
        return False, "Password is required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if not re.search(r'[A-Za-z]', password):
        return False, "Password must contain at least one letter."
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number."
    if password != confirm_password:
        return False, "Passwords do not match."
    return True, ""


def validate_login_input(username, password):
    if not username or not username.strip():
        return False, "Username is required."
    if not password:
        return False, "Password is required."
    return True, ""


def validate_income_input(amount, source, date):
    if not amount or not str(amount).strip():
        return False, "Income amount is required."
    if not source or not source.strip():
        return False, "Income source is required."
    if not date or not str(date).strip():
        return False, "Date is required."
    try:
        amount_float = float(amount)
        if amount_float <= 0:
            return False, "Income amount must be greater than zero."
        if amount_float > 100_000_000:
            return False, "Income amount seems unrealistically large. Please check."
    except ValueError:
        return False, "Income amount must be a valid number."
    try:
        parsed_date = datetime.strptime(str(date).strip(), '%Y-%m-%d')
        if parsed_date.year > datetime.now().year + 1:
            return False, "Date cannot be more than one year in the future."
    except ValueError:
        return False, "Date must be in YYYY-MM-DD format."
    if len(source.strip()) > 100:
        return False, "Income source description is too long (max 100 characters)."
    return True, ""


def validate_expense_input(amount, category, date):
    if not amount or not str(amount).strip():
        return False, "Expense amount is required."
    if not category or not category.strip():
        return False, "Expense category is required."
    if not date or not str(date).strip():
        return False, "Date is required."
    try:
        amount_float = float(amount)
        if amount_float <= 0:
            return False, "Expense amount must be greater than zero."
        if amount_float > 10_000_000:
            return False, "Expense amount seems unusually large. Please check."
    except ValueError:
        return False, "Expense amount must be a valid number."
    if category.strip() not in VALID_CATEGORIES:
        return False, f"Invalid category. Choose from: {', '.join(VALID_CATEGORIES)}"
    try:
        parsed_date = datetime.strptime(str(date).strip(), '%Y-%m-%d')
        if parsed_date.year > datetime.now().year + 1:
            return False, "Date cannot be more than one year in the future."
    except ValueError:
        return False, "Date must be in YYYY-MM-DD format."
    return True, ""


def validate_profile_input(name, email, currency):
    if not name or not name.strip():
        return False, "Name is required."
    if not email or not email.strip():
        return False, "Email is required."
    if '@' not in email or '.' not in email:
        return False, "Please enter a valid email address."
    if currency not in VALID_CURRENCIES:
        return False, f"Invalid currency. Choose from: {', '.join(VALID_CURRENCIES)}"
    return True, ""


def validate_budget_settings(monthly_limit, category_limits):
    try:
        limit = float(monthly_limit)
        if limit <= 0:
            return False, "Monthly budget limit must be greater than zero."
    except (ValueError, TypeError):
        return False, "Monthly budget limit must be a valid number."
    for cat, val in category_limits.items():
        if val:
            try:
                v = float(val)
                if v < 0:
                    return False, f"Category limit for {cat} cannot be negative."
            except (ValueError, TypeError):
                return False, f"Category limit for {cat} must be a valid number."
    return True, ""


def validate_bill_reminder(title, amount, due_date, frequency):
    if not title or not title.strip():
        return False, "Bill title is required."
    try:
        amt = float(amount)
        if amt <= 0:
            return False, "Bill amount must be greater than zero."
    except (ValueError, TypeError):
        return False, "Bill amount must be a valid number."
    try:
        datetime.strptime(str(due_date).strip(), '%Y-%m-%d')
    except ValueError:
        return False, "Due date must be in YYYY-MM-DD format."
    valid_freqs = ['once', 'daily', 'weekly', 'monthly', 'yearly']
    if frequency not in valid_freqs:
        return False, f"Frequency must be one of: {', '.join(valid_freqs)}"
    return True, ""