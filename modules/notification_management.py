"""
Module 5: Notification Management Module
Handles all alert types: overspend, unusual spend, daily summary,
weekly/monthly report, bill reminders, and AI savings suggestions.
"""

from datetime import datetime, timedelta
from collections import defaultdict

RECOMMENDED_LIMITS = {
    'Housing':              0.30,
    'Food & Dining':        0.15,
    'Transportation':       0.10,
    'Healthcare':           0.08,
    'Entertainment':        0.05,
    'Shopping':             0.10,
    'Education':            0.10,
    'Utilities':            0.08,
    'Savings & Investment': 0.20,
    'Other':                0.05,
}


class NotificationManager:

    def check_overspending(self, total_income, total_expenses, category_breakdown) -> list:
        alerts = []

        if total_income == 0 and total_expenses > 0:
            alerts.append({
                'level': 'warning', 'icon': '⚠️', 'type': 'no_income',
                'message': 'You have recorded expenses but no income. Add your income for accurate analysis.'
            })
            return alerts

        if total_income > 0 and total_expenses > total_income:
            over = total_expenses - total_income
            alerts.append({
                'level': 'critical', 'icon': '🚨', 'type': 'overspend',
                'message': f'Warning: You are overspending! Expenses exceed income by ${over:,.2f}.'
            })

        if total_income > 0:
            for category, spent in category_breakdown.items():
                limit = RECOMMENDED_LIMITS.get(category, 0.10)
                rec_max = total_income * limit
                if spent > rec_max * 1.5:
                    alerts.append({
                        'level': 'critical', 'icon': '🔴', 'type': 'category_critical',
                        'message': (
                            f'{category} critically high: ${spent:,.2f} '
                            f'({spent/total_income*100:.1f}% of income). Max: ${rec_max:,.2f}.'
                        )
                    })
                elif spent > rec_max:
                    alerts.append({
                        'level': 'warning', 'icon': '🟡', 'type': 'category_warning',
                        'message': (
                            f'{category} over budget: ${spent:,.2f} vs recommended ${rec_max:,.2f} '
                            f'({limit*100:.0f}% of income).'
                        )
                    })

        if total_income > 0 and total_expenses <= total_income * 0.8:
            savings_rate = (total_income - total_expenses) / total_income * 100
            alerts.append({
                'level': 'success', 'icon': '✅', 'type': 'positive',
                'message': f'Great job! You are saving {savings_rate:.1f}% of your income.'
            })

        return alerts

    def get_daily_summary(self, expense_records: list, total_income: float) -> dict:
        """Generate a daily expense summary notification."""
        today = datetime.now().strftime('%Y-%m-%d')
        today_expenses = [r for r in expense_records if r['date'] == today]
        total_today = sum(r['amount'] for r in today_expenses)
        category_today = defaultdict(float)
        for r in today_expenses:
            category_today[r['category']] += r['amount']

        return {
            'type': 'daily_summary',
            'date': today,
            'total': round(total_today, 2),
            'transaction_count': len(today_expenses),
            'category_breakdown': {k: round(v, 2) for k, v in category_today.items()},
            'message': f"📅 Today's spending: ${total_today:,.2f} across {len(today_expenses)} transaction(s).",
            'level': 'info'
        }

    def get_weekly_report(self, expense_records: list, income_records: list) -> dict:
        """Generate a weekly budget report."""
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        week_start_str = week_start.strftime('%Y-%m-%d')
        today_str = today.strftime('%Y-%m-%d')

        week_expenses = [r for r in expense_records
                         if week_start_str <= r['date'] <= today_str]
        week_income = [r for r in income_records
                       if week_start_str <= r['date'] <= today_str]

        total_exp = sum(r['amount'] for r in week_expenses)
        total_inc = sum(r['amount'] for r in week_income)
        savings = total_inc - total_exp

        category_breakdown = defaultdict(float)
        for r in week_expenses:
            category_breakdown[r['category']] += r['amount']

        return {
            'type': 'weekly_report',
            'week_start': week_start_str,
            'week_end': today_str,
            'total_income': round(total_inc, 2),
            'total_expenses': round(total_exp, 2),
            'savings': round(savings, 2),
            'category_breakdown': {k: round(v, 2) for k, v in category_breakdown.items()},
            'message': (
                f"📊 This week: Income ${total_inc:,.2f} | Expenses ${total_exp:,.2f} | "
                f"Savings ${savings:,.2f}"
            ),
            'level': 'info'
        }

    def get_monthly_report(self, expense_records: list, income_records: list) -> dict:
        """Generate a monthly budget report."""
        month_prefix = datetime.now().strftime('%Y-%m')
        month_name = datetime.now().strftime('%B %Y')

        month_expenses = [r for r in expense_records if r['date'].startswith(month_prefix)]
        month_income = [r for r in income_records if r['date'].startswith(month_prefix)]

        total_exp = sum(r['amount'] for r in month_expenses)
        total_inc = sum(r['amount'] for r in month_income)
        savings = total_inc - total_exp
        savings_rate = (savings / total_inc * 100) if total_inc > 0 else 0

        category_breakdown = defaultdict(float)
        for r in month_expenses:
            category_breakdown[r['category']] += r['amount']

        return {
            'type': 'monthly_report',
            'month': month_name,
            'total_income': round(total_inc, 2),
            'total_expenses': round(total_exp, 2),
            'savings': round(savings, 2),
            'savings_rate': round(savings_rate, 1),
            'category_breakdown': {k: round(v, 2) for k, v in category_breakdown.items()},
            'message': (
                f"📆 {month_name}: Income ${total_inc:,.2f} | Expenses ${total_exp:,.2f} | "
                f"Savings ${savings:,.2f} ({savings_rate:.1f}%)"
            ),
            'level': 'info'
        }

    def get_bill_reminders(self, bill_reminders: list) -> list:
        """Get upcoming bill reminders (within next 7 days)."""
        today = datetime.now().date()
        alerts = []

        for bill in bill_reminders:
            try:
                due = datetime.strptime(bill['due_date'], '%Y-%m-%d').date()
                days_until = (due - today).days

                if days_until < 0:
                    alerts.append({
                        'type': 'bill_overdue', 'level': 'critical', 'icon': '🔔',
                        'bill_id': bill['id'],
                        'message': f"🚨 OVERDUE: {bill['title']} — ${bill['amount']:,.2f} was due {abs(days_until)} day(s) ago!"
                    })
                elif days_until == 0:
                    alerts.append({
                        'type': 'bill_due_today', 'level': 'critical', 'icon': '🔔',
                        'bill_id': bill['id'],
                        'message': f"🔔 Due TODAY: {bill['title']} — ${bill['amount']:,.2f}"
                    })
                elif days_until <= 3:
                    alerts.append({
                        'type': 'bill_soon', 'level': 'warning', 'icon': '📅',
                        'bill_id': bill['id'],
                        'message': f"📅 Due in {days_until} day(s): {bill['title']} — ${bill['amount']:,.2f}"
                    })
                elif days_until <= 7:
                    alerts.append({
                        'type': 'bill_upcoming', 'level': 'info', 'icon': '📌',
                        'bill_id': bill['id'],
                        'message': f"📌 Upcoming ({bill['due_date']}): {bill['title']} — ${bill['amount']:,.2f}"
                    })
            except Exception:
                pass

        return alerts

    def get_budget_limit_alerts(self, expense_records: list, budget_settings: dict) -> list:
        """Alert when spending crosses 80% or 100% of set monthly budget."""
        alerts = []
        if not budget_settings:
            return alerts

        month_prefix = datetime.now().strftime('%Y-%m')
        monthly_breakdown = defaultdict(float)
        for r in expense_records:
            if r['date'].startswith(month_prefix):
                monthly_breakdown[r['category']] += r['amount']

        for category, limit in budget_settings.items():
            if limit and float(limit) > 0:
                spent = monthly_breakdown.get(category, 0)
                pct = spent / float(limit) * 100
                if pct >= 100:
                    alerts.append({
                        'type': 'budget_exceeded', 'level': 'critical', 'icon': '🚨',
                        'message': f"🚨 {category} budget EXCEEDED! ${spent:,.2f} of ${float(limit):,.2f} ({pct:.0f}%)"
                    })
                elif pct >= 80:
                    alerts.append({
                        'type': 'budget_80pct', 'level': 'warning', 'icon': '⚠️',
                        'message': f"⚠️ {category} at {pct:.0f}% of budget (${spent:,.2f} / ${float(limit):,.2f})"
                    })

        return alerts

    def get_ai_savings_notification(self, total_income: float, category_breakdown: dict) -> dict:
        """Generate an AI savings suggestion notification."""
        if not category_breakdown or total_income == 0:
            return {}

        top = sorted(category_breakdown.items(), key=lambda x: x[1], reverse=True)
        suggestions = []
        for cat, amt in top[:2]:
            limit_pct = RECOMMENDED_LIMITS.get(cat, 0.10)
            if amt > total_income * limit_pct:
                save_amt = amt - total_income * limit_pct
                suggestions.append(f"Cut {cat} by ${save_amt:,.2f}")

        if suggestions:
            return {
                'type': 'ai_savings',
                'level': 'info',
                'icon': '🤖',
                'message': f"💡 AI Tip: {' | '.join(suggestions)} to optimize your budget."
            }
        return {
            'type': 'ai_savings',
            'level': 'success',
            'icon': '🤖',
            'message': "🤖 AI Tip: Your spending patterns look great! Consider investing extra savings."
        }

    def compile_all_notifications(self, total_income, total_expenses, category_breakdown,
                                   expense_records, income_records, bill_reminders,
                                   budget_settings, profile) -> list:
        """Compile all active notifications based on user preferences."""
        all_notifs = []
        prefs = profile or {}

        if prefs.get('notify_overspend', 1):
            all_notifs.extend(self.check_overspending(total_income, total_expenses, category_breakdown))

        if prefs.get('notify_bill', 1):
            all_notifs.extend(self.get_bill_reminders(bill_reminders))

        if budget_settings:
            all_notifs.extend(self.get_budget_limit_alerts(expense_records, budget_settings))

        if prefs.get('notify_ai', 1) and total_income > 0:
            tip = self.get_ai_savings_notification(total_income, category_breakdown)
            if tip:
                all_notifs.append(tip)

        return all_notifs
